"""Retired-career page archive (2026-10-15): careers leave the Characters value for separate page keys.
Actual RetiredCareerArchiveStorageLogic, CharacterMetaDomainLogic reconcile/upsert, Packed8191 codec,
PersistenceUnitOfWorkLogic.Commit and PlayerSaveCoordinatorComponent.WriteAtomicKeysAndWait execute.
User DataStorage, the account layout and the ops journal are explicit test doubles; this is not native billing evidence.
"""
import json
import sys
import unittest
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def retired_snapshot(index):
    rid = lambda: uuid.UUID(int=index * 7919 + 17).hex
    return {
        "characterId": "char-%04d" % index, "displayName": "대원%d" % index, "baseName": "대원%d" % index,
        "nameSource": "GENERATED", "templateId": "starter_guardian", "level": 30 + index % 20, "promotion": 1,
        "levelVersion": 2, "personalityTag": "BOLD", "loyalty": 77,
        "appearance": {"schemaVersion": 5, "poolVersion": 6, "hairRuid": rid(), "faceRuid": rid(),
                       "coatRuid": rid(), "pantsRuid": rid(), "shoesRuid": rid(), "gloveRuid": rid(),
                       "bodyRuid": rid(), "hairIndex": 400 + index, "faceIndex": 700 + index,
                       "outfitMode": "COAT_PANTS", "appearanceStyle": "MASCULINE"},
        "career": {"schemaVersion": 1, "expeditionCount": 10 + index, "victoryCount": index, "monsterKills": 100 * index,
                   "bossWins": index % 3, "maxLevel": 30, "lastRunId": uuid.UUID(int=index).hex,
                   "relationshipCarryMilli": 400,
                   "milestones": {"schemaVersion": 1, "FIRST_EXPEDITION": True, "VETERAN_10": True}},
    }


class RetiredCareerArchiveRegression(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class("MasterDataValueLogic", {"IsInteger", "CopyValue", "ReadStoragePages", "ContainsEveryKey"})
        h.load_class("PersistenceTextKeyCodecLogic")
        h.load_class("CharacterMetaDomainLogic", {"PreserveRetiredCareer", "UpsertRetiredCareer", "ReconcileRetiredCareers"})
        h.load_class("CharacterMetaDomainSupportLogic", {"ClearRetiredLoyalty"})
        h.load_class("CharacterDomainLogic", {"ConvertLegacyLevel"})
        h.load_class("RetiredCareerArchiveStorageLogic")
        # Production lends the store live Characters data plus that aggregate's session cache.
        h.load_class("CharacterMetaApplicationLogic", {"RetiredArchiveHandle"})
        self.lua = h.lua
        self.lua.execute(r'''
        _PersistenceRuntimePolicyCatalogLogic = {GetDataStorageSetMaxBytes = function() return 300000 end}
        archiveStore, archiveReads, archiveReadKeys, failRead = {}, 0, {}, nil
        function archivePages(values)
            local datas = {}
            for key, raw in pairs(values) do table.insert(datas, {KeyInfo = {Key = key}, Value = raw}) end
            return {IsLastPage = true, GetCurrentPageDatas = function() return datas end}
        end
        archiveStorage = {BatchGetAndWait = function(self, keys)
            archiveReads = archiveReads + 1
            archiveReadKeys = keys
            if failRead ~= nil then return failRead, nil end
            local found = {}
            for _, key in ipairs(keys) do if archiveStore[key] ~= nil then found[key] = archiveStore[key] end end
            return 0, archivePages(found)
        end}
        _DataStorageService = {GetUserDataStorage = function(self, profile)
            assert(profile == "profile-archive") return archiveStorage end}
        function newOwner(data)
            local characters = {data = data}
            function characters:GetData() return self.data end
            local owner = {PlayerComponent = {ProfileCode = "profile-archive"}, characters = characters}
            function owner:GetComponent(name)
                if name == "script.CharacterDataComponent" then return self.characters end
                return nil
            end
            return owner
        end
        function archiveHandle(owner) return _CharacterMetaApplicationLogic:RetiredArchiveHandle(owner) end
        function openStage(owner) return _RetiredCareerArchiveStorageLogic:OpenStage(owner, archiveHandle(owner)) end
        function projectEntries(owner, meta)
            return _RetiredCareerArchiveStorageLogic:ProjectEntries(owner, archiveHandle(owner), meta)
        end
        function liveMeta()
            return {schemaVersion = 1, retirementSnapshots = {schemaVersion = 1},
                retiredCareers = {schemaVersion = 1, entries = {schemaVersion = 1}, order = {"__ORDER_SENTINEL__"}}}
        end
        -- One claimed retirement through the same calls the claim use case makes, committing on success.
        function retire(owner, snapshot, jobId, claimedAt, commitOk)
            local data, pending = owner.characters.data, {lifecycle = {jobs = {}}}
            data.characterMeta.retirementSnapshots[jobId] = snapshot
            pending.lifecycle.jobs[jobId] = {kind = "RETIRE", state = "CLAIMED", claimedAtUtcMs = claimedAt}
            local opened = openStage(owner)
            assert(opened.ok, tostring(opened.code))
            local before = _HttpService:JSONEncode(data)
            local working = _HttpService:JSONDecode(before)
            local changed = _CharacterMetaDomainLogic:ReconcileRetiredCareers(working, pending, opened.stage.store)
            assert(changed and working.characterMeta.retirementSnapshots[jobId] == nil)
            local prepared = _RetiredCareerArchiveStorageLogic:PrepareCommit(opened.stage, working.characterMeta)
            assert(prepared.ok and prepared.changed, tostring(prepared.code))
            if commitOk == false then return prepared end
            for _, write in ipairs(prepared.writes) do archiveStore[write.key] = write.raw end
            owner.characters.data = working
            _RetiredCareerArchiveStorageLogic:ApplyCommitted(archiveHandle(owner), opened.stage)
            return prepared
        end
        ''')
        self.g = self.lua.globals()
        self.archive = self.g._RetiredCareerArchiveStorageLogic

    def run_lua(self, code):
        return self.lua.execute(code)

    def snapshot(self, index):
        return self.lua.eval("function(raw) return _HttpService:JSONDecode(raw) end")(
            json.dumps(retired_snapshot(index), ensure_ascii=False))

    def test_live_account_without_pointer_reads_nothing_and_lists_legacy_only(self):
        # Every live account today: no pointer, no page key read, no Characters change.
        self.run_lua(r'''
            local data = {characters = {}, characterMeta = liveMeta()}
            data.characterMeta.retiredCareers.entries.old = {characterId = "old", retired = true}
            table.insert(data.characterMeta.retiredCareers.order, "old")
            local before = _HttpService:JSONEncode(data)
            local owner = newOwner(data)
            local projected = projectEntries(owner, data.characterMeta)
            assert(projected.ok and #projected.records == 1 and projected.records[1].characterId == "old")
            assert(not _RetiredCareerArchiveStorageLogic:NeedsStage(data, {lifecycle = {jobs = {}}}))
            assert(archiveReads == 0, "no page read without a pointer")
            assert(_HttpService:JSONEncode(data) == before, "the Characters value is untouched")
        ''')

    def test_first_retirement_writes_one_page_and_a_fixed_pointer_without_growing_legacy(self):
        self.g.firstSnapshot = self.snapshot(1)
        self.run_lua(r'''
            local owner = newOwner({characters = {}, characterMeta = liveMeta()})
            local prepared = retire(owner, firstSnapshot, "JOB_1", 500)
            assert(archiveReads == 0, "an empty archive is created without reading")
            assert(#prepared.writes == 1)
            local meta = owner.characters.data.characterMeta
            local pointer = meta.retiredCareers.archive
            assert(pointer.schemaVersion == 1 and pointer.pages == 1 and pointer.count == 1)
            assert(prepared.writes[1].key == "retiredcareer:v1:" .. pointer.archiveId .. ":1")
            assert(#meta.retiredCareers.order == 1, "legacy in-value store does not grow")
            local projected = projectEntries(owner, meta)
            local entry = projected.records[1]
            assert(projected.ok and #projected.records == 1 and entry.characterId == "char-0001")
            assert(entry.retired == true and entry.retiredAtUtcMs == 500 and entry.loyalty == nil)
            assert(entry.career.relationshipCarryMilli == nil and entry.career.expeditionCount == 11)
            assert(archiveReads == 0, "the committed cache serves the same session")
        ''')

    def test_pages_fill_in_order_and_each_retirement_rewrites_only_its_page(self):
        snapshots = [self.snapshot(i) for i in range(1, 11)]
        self.g.snapshots = self.lua.table_from(snapshots)
        self.run_lua(r'''
            local owner = newOwner({characters = {}, characterMeta = liveMeta()})
            local written = {}
            for index = 1, 10 do
                local prepared = retire(owner, snapshots[index], "JOB_" .. index, 1000 + index)
                assert(#prepared.writes == 1)
                table.insert(written, prepared.writes[1].key)
            end
            local pointer = owner.characters.data.characterMeta.retiredCareers.archive
            assert(pointer.pages == 2 and pointer.count == 10, tostring(pointer.pages))
            assert(written[8] == "retiredcareer:v1:" .. pointer.archiveId .. ":1")
            assert(written[9] == "retiredcareer:v1:" .. pointer.archiveId .. ":2", "the ninth starts page 2")
            assert(written[10] == written[9])
        ''')
        # A full page lowers its credit tier through the shared Packed8191 codec.
        stored = {k: v for k, v in self.g.archiveStore.items()}
        full = next(v for k, v in stored.items() if k.endswith(":1"))
        self.assertIn("RETIRED_CAREER_PAGE_PACKED_8191_1", full)
        self.assertLessEqual(len(full.encode("utf-8")), 8000)

    def test_cold_session_reads_every_named_page_once_and_restores_order(self):
        snapshots = [self.snapshot(i) for i in range(1, 13)]
        self.g.snapshots = self.lua.table_from(snapshots)
        self.run_lua(r'''
            local writer = newOwner({characters = {}, characterMeta = liveMeta()})
            for index = 1, 11 do retire(writer, snapshots[index], "JOB_" .. index, index) end
            local persisted = _HttpService:JSONEncode(writer.characters.data)
            local cold = newOwner(_HttpService:JSONDecode(persisted))
            archiveReads = 0
            local projected = projectEntries(cold, cold.characters.data.characterMeta)
            assert(projected.ok and #projected.records == 11, tostring(projected.code))
            for index = 1, 11 do
                assert(projected.records[index].characterId == string.format("char-%04d", index))
            end
            assert(archiveReads == 1 and #archiveReadKeys == 2, "one batch read for the two named pages")
            projectEntries(cold, cold.characters.data.characterMeta)
            assert(archiveReads == 1, "cached for the rest of the session")
            -- Appending after a cold load rewrites only the last page.
            local prepared = retire(cold, snapshots[12], "JOB_12", 12)
            local pointer = cold.characters.data.characterMeta.retiredCareers.archive
            assert(#prepared.writes == 1 and prepared.writes[1].key == "retiredcareer:v1:" .. pointer.archiveId .. ":2")
            assert(pointer.pages == 2 and pointer.count == 12 and archiveReads == 1)
        ''')

    def test_unreadable_or_inconsistent_archive_is_refused_never_treated_as_empty(self):
        self.g.snapshots = self.lua.table_from([self.snapshot(i) for i in range(1, 4)])
        self.run_lua(r'''
            local writer = newOwner({characters = {}, characterMeta = liveMeta()})
            for index = 1, 3 do retire(writer, snapshots[index], "JOB_" .. index, index) end
            local persisted = _HttpService:JSONEncode(writer.characters.data)
            local pointer = writer.characters.data.characterMeta.retiredCareers.archive
            local key = "retiredcareer:v1:" .. pointer.archiveId .. ":1"
            local good = archiveStore[key]
            local function cold() return newOwner(_HttpService:JSONDecode(persisted)) end
            failRead = 1000004
            local timeout = openStage(cold())
            assert(not timeout.ok and timeout.code == "RETIRED_ARCHIVE_READ_1000004", tostring(timeout.code))
            failRead = nil
            archiveStore[key] = nil
            assert(openStage(cold()).code == "RETIRED_ARCHIVE_PAGE_MISSING")
            archiveStore[key] = string.gsub(good, pointer.archiveId, "otherarchive")
            assert(not openStage(cold()).ok, "another archive's page")
            archiveStore[key] = good
            local miscounted = _HttpService:JSONDecode(persisted)
            miscounted.characterMeta.retiredCareers.archive.count = 5
            assert(openStage(newOwner(miscounted)).code == "RETIRED_ARCHIVE_COUNT_MISMATCH")
            local broken = _HttpService:JSONDecode(persisted)
            broken.characterMeta.retiredCareers.archive = {schemaVersion = 2, archiveId = "x", pages = 1, count = 1}
            assert(openStage(newOwner(broken)).code == "RETIRED_ARCHIVE_POINTER_INVALID")
            local unavailable = projectEntries(newOwner(broken), broken.characterMeta)
            assert(not unavailable.ok and #unavailable.records == 0, "the snapshot reports unavailable, not empty")
            assert(openStage(cold()).ok, "a healthy archive opens again")
        ''')

    def test_failed_commit_keeps_the_session_cache_and_a_pointer_change_during_read_is_detected(self):
        self.g.snapshots = self.lua.table_from([self.snapshot(i) for i in range(1, 3)])
        self.run_lua(r'''
            local owner = newOwner({characters = {}, characterMeta = liveMeta()})
            retire(owner, snapshots[1], "JOB_1", 1)
            local before = _HttpService:JSONEncode(owner.characters.data)
            local pagesBefore = 0
            for _, _ in pairs(archiveStore) do pagesBefore = pagesBefore + 1 end
            retire(owner, snapshots[2], "JOB_2", 2, false)
            local meta = owner.characters.data.characterMeta
            assert(meta.retiredCareers.archive.count == 1 and meta.retirementSnapshots.JOB_2 ~= nil,
                "an uncommitted retirement keeps the published pointer and its waiting snapshot")
            local projected = projectEntries(owner, meta)
            assert(#projected.records == 1, "an unacknowledged page never enters the cache")
            -- A pointer published while the cold read yielded must not be replaced by older pages.
            local cold = newOwner(_HttpService:JSONDecode(before))
            local storage = archiveStorage.BatchGetAndWait
            archiveStorage.BatchGetAndWait = function(self, keys)
                cold.characters.data.characterMeta.retiredCareers.archive.count = 9
                return storage(self, keys)
            end
            local raced = openStage(cold)
            archiveStorage.BatchGetAndWait = storage
            assert(raced.code == "RETIRED_ARCHIVE_CHANGED" or raced.code == "RETIRED_ARCHIVE_COUNT_MISMATCH", tostring(raced.code))
        ''')

    def test_legacy_record_stays_in_place_and_projection_lists_each_character_once(self):
        self.g.legacySnapshot = self.snapshot(5)
        self.g.newSnapshot = self.snapshot(6)
        self.run_lua(r'''
            local meta = liveMeta()
            _CharacterMetaDomainLogic:PreserveRetiredCareer(meta, {characterId = "char-0005", level = 1}, 0)
            local owner = newOwner({characters = {}, characterMeta = meta})
            -- A claimed snapshot for a character already in the legacy store completes it there.
            retireLegacyOnly = function()
                local data = owner.characters.data
                data.characterMeta.retirementSnapshots.JOB_L = legacySnapshot
                local opened = openStage(owner)
                local changed = _CharacterMetaDomainLogic:ReconcileRetiredCareers(data,
                    {lifecycle = {jobs = {JOB_L = {kind = "RETIRE", state = "CLAIMED", claimedAtUtcMs = 7}}}}, opened.stage.store)
                local prepared = _RetiredCareerArchiveStorageLogic:PrepareCommit(opened.stage, data.characterMeta)
                return changed, prepared
            end
            local changed, prepared = retireLegacyOnly()
            assert(changed and not prepared.changed and #prepared.writes == 0, "no page for a legacy-owned career")
            assert(owner.characters.data.characterMeta.retiredCareers.entries["char-0005"].career.expeditionCount == 15)
            retire(owner, newSnapshot, "JOB_N", 8)
            local projected = projectEntries(owner, owner.characters.data.characterMeta)
            assert(#projected.records == 2 and projected.records[1].characterId == "char-0005"
                and projected.records[2].characterId == "char-0006")
        ''')

    def test_unit_of_work_commits_archive_pages_only_with_their_domain(self):
        self.h.load_class("PersistenceUnitOfWorkLogic", {"Commit", "ChangedEntries", "Rollback", "CanBufferExploration"})
        self.run_lua(r'''
            -- a68c9f651: Commit first runs the composed owned-write policy, which decodes real Characters JSON.
            OLD = '{"schemaVersion":2,"characters":[]}'
            NEW = '{"schemaVersion":2,"characters":[],"characterMeta":{"retiredCareers":{"archive":{"count":1}}}}'
            restored, saves = 0, {}
            target = {PayloadJson = NEW}
            function target:RestorePayload(raw) restored = restored + 1 self.PayloadJson = raw end
            manager = {MarkDomainsDirty = function() end,
                SaveDomainsAtomicAndWait = function() error("archive writes must not use the plain save") end,
                SaveDomainsWithArchiveAndWait = function(self, keys, reason, writes)
                    table.insert(saves, {keys = keys, reason = reason, writes = writes}) return saveResult end}
            local function unit() target.PayloadJson = NEW
                return {ok = true, manager = manager, entries = {{target = target, domainKey = "Characters", payloadJson = OLD}}} end
            local writes = {{key = "retiredcareer:v1:a:1", raw = "{}"}}
            saveResult = true
            local committed = _PersistenceUnitOfWorkLogic:Commit(unit(), {reason = "RETIREMENT_CLAIM", archiveWrites = writes})
            assert(committed.ok and #saves == 1 and saves[1].keys[1] == "Characters" and saves[1].writes == writes)
            for _, options in ipairs({{deferKeys = {"Characters"}}, {operatorReceipt = {}}, {paidReceipt = {}}, {forceSave = true}}) do
                options.archiveWrites = writes
                local refused = _PersistenceUnitOfWorkLogic:Commit(unit(), options)
                assert(not refused.ok and refused.code == "PERSISTENCE_ARCHIVE_COMMIT_INVALID" and target.PayloadJson == OLD)
            end
            local unchanged = {ok = true, manager = manager, entries = {{target = target, domainKey = "Characters", payloadJson = OLD}}}
            target.PayloadJson = OLD
            assert(_PersistenceUnitOfWorkLogic:Commit(unchanged, {archiveWrites = writes}).code == "PERSISTENCE_ARCHIVE_COMMIT_INVALID",
                "pages never land without the pointer that names them")
            saveResult = false
            local failed = _PersistenceUnitOfWorkLogic:Commit(unit(), {reason = "RETIREMENT_CLAIM", archiveWrites = writes})
            assert(not failed.ok and failed.code == "SAVE_FAILED" and target.PayloadJson == OLD, "rolled back")
        ''')

    def test_coordinator_adds_pages_to_the_same_transaction_and_rejects_domain_keys(self):
        self.h.load_class("PlayerSaveCoordinatorComponent", {
            "WriteAtomicKeysAndWait", "PrepareResourcesForPersistence", "BuildByteReport",
            "SnapshotGenerations", "AcknowledgeSaved",
            "ConfirmExplorationPreparation", "IsDirty", "GetStorageKeys"})
        self.h.load_class("PersistenceAccountLayoutLogic", {"Groups", "Anchor"})
        self.run_lua(r'''
            transacted = nil
            _PersistenceDomainRegistryLogic = {ResourcesKey = "Resources", PlayerCoreKey = "PlayerCore",
                PendingJobsKey = "PendingJobs", LeagueKey = "League", ActiveRunKey = "ActiveRun",
                GetDescriptor = function(_, key)
                    local known = {Characters = true, PendingJobs = true, PlayerCore = true, Resources = true, QuestProgress = true}
                    return known[key] and {maxBytes = 262144, warnBytes = 196608} or nil end,
                CollectPayloadsResult = function(_, entity, keys)
                    local values = {} for _, k in ipairs(keys) do values[k] = '{"schemaVersion":2}' end
                    return {ok = true, values = values} end,
                -- a68c9f651: Characters/Squads writes are decoded for the composed owned-write policy.
                DecodePayloads = function(_, values, keys) return {ok = true, values = values} end}
            _PersistenceAccountLayoutLogic.Prepare = function(self, layout, values, keys) return {ok = true, values = values, keys = keys} end
            _PersistenceAccountLayoutLogic.Acknowledge = function(self, layout, physical, keys) return keys end
            _LiveOpsJournalStorageLogic = {
                Prepare = function() return {ok = true, changeCount = 0, key = "opsjournal", raw = "{}", balances = {}} end}
            coord = _PlayerSaveCoordinatorComponent
            _LiveOpsJournalStorageLogic.Write = function(self, entity, values, journal, reason)
                transacted = values
                local keys = {} for key, _ in pairs(values) do table.insert(keys, key) end
                return {code = 0, keys = keys}
            end
            coord.Entity = {PlayerComponent = {ProfileCode = "profile-archive"}, GetComponent = function() return nil end}
            coord._T = {accountLayout = {bundles = {}, confirmed = {}}, liveOpsBalances = {}}
            coord.DomainGenerations = {Characters = 1}
            coord.SavedDomainGenerations = {}
            coord.DataGeneration, coord.SavedGeneration = 1, 0
            coord.IsDirty = function() return false end
            local ok = coord:WriteAtomicKeysAndWait({"Characters"}, "RETIREMENT_CLAIM", nil, nil,
                {{key = "retiredcareer:v1:abc:1", raw = '{"page":1}'}})
            assert(ok and transacted["retiredcareer:v1:abc:1"] == '{"page":1}' and transacted.Characters ~= nil
                and transacted.opsjournal ~= nil, "pages, the pointer domain and the journal share one transaction")
            for _, bad in ipairs({"Characters", "PendingJobs", "", string.rep("k", 101)}) do
                transacted = nil
                assert(not coord:WriteAtomicKeysAndWait({"Characters"}, "RETIREMENT_CLAIM", nil, nil,
                    {{key = bad, raw = "{}"}}) and transacted == nil, "rejected key " .. bad)
            end
            assert(not coord:WriteAtomicKeysAndWait({"Characters"}, "R", nil, {}, {{key = "retiredcareer:v1:a:1", raw = "{}"}}),
                "never together with an operator receipt")
        ''')

    def test_characters_codec_round_trips_the_pointer_exactly(self):
        sys.path.insert(0, str(ROOT / "tools/msw/probes"))
        from credit_full_flow_probe import CodecMeter
        meter = CodecMeter()
        logical = {"schemaVersion": 2, "dataVersion": 4, "characters": [],
                   "characterMeta": {"schemaVersion": 1, "retirementSnapshots": {"schemaVersion": 1},
                                     "retiredCareers": {"schemaVersion": 1, "entries": {"schemaVersion": 1},
                                                        "order": ["__ORDER_SENTINEL__"],
                                                        "archive": {"schemaVersion": 1, "archiveId": "abc123",
                                                                    "pages": 3, "count": 17}}}}
        raw = json.dumps(logical, separators=(",", ":"))
        stored = meter.encode("Characters", raw)
        self.assertEqual(json.loads(meter.decode("Characters", stored)), logical)


if __name__ == "__main__":
    unittest.main(verbosity=2)
