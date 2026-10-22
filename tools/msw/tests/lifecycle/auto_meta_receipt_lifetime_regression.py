"""ACKed automatic expedition receipts cannot exhaust the Characters budget.

Actual meta producer, auto finalization, ACK, aggregate payloads, UoW and codec/
byte report execute in Lua 5.4. Completed-run inputs, JSON/Entity/clock, identity
normalization, fact storage and atomic acknowledgements are local ports. The
large-history case supplies a valid-size stored-history fixture; it does not
simulate thousands of full expeditions or native persistence.
"""
import json
import unittest
import promotion_overflow_claim_regression as overflow

ROOT, h, lua, g = overflow.ROOT, overflow.h, overflow.lua, overflow.g


class base:
    # 2026-10-21: the promotion personality retry fixture this suite was layered on was removed with the
    # personality choice. Its shared character-meta setup (everything except personality) now lives here.
    base = overflow


for name, methods in {
    "CharacterMetaApplicationLogic": {"FindOwner", "ValidateRequest", "CommitUnitOfWork"},
    "CharacterMetaDomainLogic": {"NormalizeMeta", "EnsureCharacterMetaEnvelope", "NormalizeCareerArchive",
        "DeduplicateGeneratedNames", "FindCharacter", "MarkMetaOperation"},
}.items():
    overflow.extend(name, methods)
relationship = {r["ruleId"]: int(r["numberValue"]) for r in overflow.rows("CharacterRelationshipRuleData.csv")
    if r["numberValue"].lstrip("-").isdigit()}
g._CharacterRelationshipCatalogLogic = lua.table_from({
    "EnsureLoaded": lambda _: True, "GetInteger": lambda _, key: relationship[key]})
lua.execute('''
owner.PlayerComponent.UserId = "test-user"
_UserService = {UserEntities = {Values = {owner}}}
components["script.PlayerIdentityComponent"] = {MatchesCurrentPlayer = function() return true end}
function _CharacterMetaApplicationLogic:BuildResponse(operation, ok, code, entity, reveal)
    return {operation = operation, ok = ok, code = code}
end
''')
selections = {
    "ExplorationSettlementServiceLogic": {"ApplyAutoCharacterMeta", "ClaimAutoFinalizeResponse", "AutoEnvelope"},
    "CharacterMetaDomainLogic": {"BuildAutoFacts", "ProcessExpedition"},
    "CharacterMetaDomainSupportLogic": {"ProcessExpeditionMembers", "BuildProcessExpedition",
        "NormalizeCharacterCareerAndLoyalty", "NormalizeCharacterLoyalty", "ClearRetiredLoyalty"},
    "CharacterMetaDomainPolicyLogic": {"MarkRunProcessed"},
    "FacilityJobApplicationLogic": {"AcknowledgeAutoExploration"},
    "PendingJobComponent": {"AcknowledgeAutoExploration", "AutoJobKey", "GetAutoJobFromData",
        "HasAppliedOperation", "MarkAppliedOperation", "NormalizeAutoExplorationState",
        "ProjectAutoJobForClient", "RefreshAutoExploration"},
    "PendingJobSupportLogic": {"SupportNormalizeAppliedOperations", "SupportNormalizePersistedSquadIds"},
    "MasterDataValueLogic": {"CopyJsonSafe", "IsInteger"},
    "PersistenceCodecAliasCatalogLogic": {"EnsureLoaded", "GetDeclaredRowCount", "FailLoad",
        "BuildLookupMaps", "GetAliasKeyByProperty", "GetFingerprint", "TryLoadCandidate",
        "BuildReleasedDictionaries", "GetPropertyByFingerprint"},
    "PlayerSaveCoordinatorComponent": {"BuildByteReport"},
}
# Load the proposed pure helper when it exists; the same test also runs before
# the fix, when the producer never calls a pruning helper.
meta_source = (ROOT / "RootDesk/MyDesk/Character/Domain/CharacterMetaDomainLogic.mlua").read_text(encoding="utf-8")
if "method boolean PruneSettledAutoRunIds(" in meta_source:
    selections["CharacterMetaDomainLogic"].add("PruneSettledAutoRunIds")
for name, methods in selections.items():
    base.base.extend(name, methods)

# Stored-byte limits use the complete current codec, including account packing.
# A partial method list would miss helper calls and bypass the production writer flags.
for name in ("PersistenceRecordShapeCodecLogic", "PersistenceTextKeyCodecLogic", "PersistencePayloadCodecLogic"):
    h.load_class(name)


def dataset(name):
    rows = base.base.rows(name + ".csv")
    return lua.table_from({"GetRowCount": lambda _: len(rows),
        "GetCell": lambda _, index, key: rows[index - 1].get(key, "")})


g._DataService = lua.table_from({"GetTable": lambda _, name: dataset(name)})
row = next(r for r in base.base.rows("PersistenceDomainData.csv") if r["domainKey"] == "Characters")
descriptor = {key: int(value) if key in {"schemaVersion", "warnBytes", "maxBytes"} else value
    for key, value in row.items()}
g.characterDescriptor = lua.table_from(descriptor)

lua.execute("""
local originalDescriptor = _PersistenceDomainRegistryLogic.GetDescriptor
function _PersistenceDomainRegistryLogic:GetDescriptor(key)
    if key == "Characters" then return characterDescriptor end
    return originalDescriptor(self, key)
end
function _CharacterMetaDomainLogic:NormalizeCharacter(character, profile)
    return _CharacterMetaDomainSupportLogic:NormalizeCharacterCareerAndLoyalty(character)
end
function encodedCharacters(raw)
    local encoded = _PersistencePayloadCodecLogic:EncodePayload(raw or characters.PayloadJson, characterDescriptor)
    assert(encoded.ok, tostring(encoded.code))
    return encoded
end
local originalSave = manager.SaveDomainsAtomicAndWait
function manager:SaveDomainsAtomicAndWait(keys, reason)
    if enforceBudget then
        local encoded = encodedCharacters()
        local report = _PlayerSaveCoordinatorComponent:BuildByteReport(
            {Characters = encoded.storedJson}, {"Characters"})
        if report.overLimitKey ~= "" then
            budgetRejects = budgetRejects + 1
            return false
        end
    end
    return originalSave(self, keys, reason)
end
function receiptFixture()
    fixture("")
    outbox:RestorePayload("{}")
    stageFails, drainCalls, enforceBudget, budgetRejects = false, 0, false, 0
    local data = characters:CreateWorkingCopy()
    data.characters[1].baseName, data.characters[1].displayName = "Fixture", "Fixture"
    _CharacterMetaDomainLogic:EnsureCharacterMetaEnvelope(data, 10, 10)
    _CharacterMetaDomainLogic:NormalizeMeta(data, owner.PlayerComponent.ProfileCode)
    characters:ReplaceData(data)
    saved, attempts, saveFails = payloads(), 0, false
end
-- Retention storage is outside this ACK/repair boundary; keep cleanup inert in this fixture.
_AutoSnapshotRetentionLogic = _AutoSnapshotRetentionLogic or {}
_AutoSnapshotRetentionLogic.Cleanup = function() return {changed = false} end
function legacySettlementFixture(resultStatus)
    receiptFixture()
    local data = pending:CreateWorkingCopy()
    local result = nil
    if resultStatus ~= "NIL" then
        result = {status = resultStatus, code = resultStatus == "BLOCKED" and "INVENTORY_FULL" or "OK"}
    end
    data.jobs[pending:AutoJobKey("B")] = {
        jobId = "legacy-blocked", jobType = "AUTO_EXPLORATION", state = "SETTLEMENT", version = 4,
        snapshot = {schemaVersion = 1, squadId = "B"}, result = result,
        transitionTrace = {{state = "CLAIMABLE", atUtcMs = 1}, {state = "SIMULATING", atUtcMs = 2},
            {state = "SETTLEMENT", atUtcMs = 3}}
    }
    pending:ReplaceData(data)
    saved, attempts = payloads(), 0
end
function completeAuto(id, squad)
    local unit = _PersistenceUnitOfWorkLogic:Begin(owner, {
        {target = characters, domainKey = "Characters"}, {target = pending, domainKey = "PendingJobs"},
        {target = outbox, domainKey = "GameplayFactOutbox"}
    })
    assert(unit.ok)
    local data = pending:CreateWorkingCopy()
    -- Already-completed input from the simulation/settlement stage. No rewards
    -- are generated by this fixture; the actual finalizer compacts and saves it.
    local job = {jobId = id, state = "SETTLEMENT", completeAtUtcMs = 1234,
        snapshot = {schemaVersion = 1, squadId = squad},
        result = {status = "COMPLETE", replay = {memberIds = {starter.characterId},
            playerPartyId = "P01", parties = {P01 = {monsterKills = 2}}},
            settlement = {cargo = {retainedBp = 9000}}}}
    data.jobs[pending:AutoJobKey(squad)] = job
    pending:ReplaceData(data)
    local app = _ExplorationSettlementServiceLogic
    app:ApplyAutoCharacterMeta(owner, characters, pending, data, job)
    return app:ClaimAutoFinalizeResponse(owner, unit, {pending = pending, resources = resources}, data,
        {ok = true, code = "OK", mutated = true, job = job}, {mutated = false}, id)
end
function ackAuto(id, squad, action)
    return _FacilityJobApplicationLogic:AcknowledgeAutoExploration(owner, squad, id, action or ("ack:" .. id))
end
function receipts() return characters:CreateWorkingCopy().characterMeta.lastSettledAutoRunIds end
function receiptCount()
    local count = 0
    for key, _ in pairs(receipts()) do if key ~= "schemaVersion" then count = count + 1 end end
    return count
end
function careerCount() return characters:CreateWorkingCopy().characters[1].career.expeditionCount end
""")


class AutoMetaReceiptLifetimeRegression(unittest.TestCase):
    def test_ack_requires_completed_settlement(self):
        for status in ("BLOCKED", "NIL", "PENDING"):
            with self.subTest(status=status):
                g.resultStatus = status
                lua.execute("""
                    legacySettlementFixture(resultStatus)
                    local before, count = payloads(), attempts
                    local result = ackAuto("legacy-blocked", "B", "hq-end:" .. resultStatus)
                    assert(not result.ok and result.code == "AUTO_JOB_NOT_SETTLED")
                    assertUnchanged(before)
                    assert(attempts == count)
                    assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
                """)

    def test_rejected_legacy_blocked_ack_can_still_repair_to_claimable(self):
        lua.execute("""
            legacySettlementFixture("BLOCKED")
            local rejected = ackAuto("legacy-blocked", "B", "hq-end-blocked")
            assert(not rejected.ok and rejected.code == "AUTO_JOB_NOT_SETTLED")
            local repaired = pending:RefreshAutoExploration("B", "legacy-blocked", DateTime.UtcNow.Elapsed)
            assert(repaired.ok and repaired.mutated)
            assert(repaired.job.state == "CLAIMABLE" and repaired.job.result.status == "PENDING")
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
        """)

    def test_completed_settlement_ack_still_deletes_the_job(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("complete-ack", "B").ok)
            assert(ackAuto("complete-ack", "B", "ack-complete").ok)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
        """)

    def test_completed_ack_save_failure_restores_job_then_retry_succeeds(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("complete-ack-retry", "B").ok)
            local before = payloads()
            saveFails = true
            local failed = ackAuto("complete-ack-retry", "B", "ack-complete-retry")
            assert(not failed.ok and failed.code == "SAVE_FAILED")
            assertUnchanged(before)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] ~= nil)
            saveFails = false
            assert(ackAuto("complete-ack-retry", "B", "ack-complete-retry").ok)
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
        """)

    def test_repeated_completion_and_ack_keeps_only_the_last_receipt(self):
        lua.execute("""
            receiptFixture()
            for index = 1, 100 do
                local id = string.format("auto:00000000-0000-0000-0000-%012d", index)
                assert(completeAuto(id, "B").ok)
                assert(ackAuto(id, "B").ok)
                local count = attempts
                assert(ackAuto(id, "B").ok)
                assert(attempts == count, "duplicate ACK saved again")
            end
            assert(pending:CreateWorkingCopy().jobs["AUTO:B"] == nil)
            assert(careerCount() == 100 and characters:CreateWorkingCopy().characters[1].loyalty == 100)
            assert(receiptCount() == 1, "ACKed receipts keep accumulating")
        """)

    def test_live_job_and_legacy_slot_markers_survive_other_completions(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("kept-A", "A").ok)
            local data = characters:CreateWorkingCopy()
            data.characterMeta.lastSettledAutoRunIds["AUTO:A"] = "kept-A"
            characters:ReplaceData(data)
            saved = payloads()
            assert(completeAuto("old-B", "B").ok)
            assert(ackAuto("old-B", "B").ok)
            assert(completeAuto("new-B", "B").ok)
            local marks = receipts()
            assert(marks["kept-A"] == "kept-A" and marks["AUTO:A"] == "kept-A")
            assert(marks["new-B"] == "new-B" and marks["old-B"] == nil)
            assert(careerCount() == 3)
            local current = pending:CreateWorkingCopy()
            assert(not _ExplorationSettlementServiceLogic:ApplyAutoCharacterMeta(
                owner, characters, pending, current, current.jobs["AUTO:A"]))
            assert(careerCount() == 3)
        """)

    def test_failed_cleanup_commit_restores_old_receipt_then_retry_succeeds(self):
        lua.execute("""
            receiptFixture()
            assert(completeAuto("old", "B").ok)
            assert(ackAuto("old", "B").ok)
            local before = payloads()
            saveFails = true
            local result = completeAuto("new", "B")
            assert(not result.ok and result.code == "SAVE_FAILED")
            assertUnchanged(before)
            assert(receipts().old == "old" and receipts().new == nil and careerCount() == 1)
            saveFails = false
            assert(completeAuto("new", "B").ok)
            assert(receipts().old == nil and receipts().new == "new" and careerCount() == 2)
            assert(saved.Characters == characters.PayloadJson)
        """)

    def test_valid_near_limit_history_can_commit_the_next_expedition(self):
        lua.execute("receiptFixture()")
        opening = json.loads(g.characters.PayloadJson)

        def history(count):
            data = json.loads(json.dumps(opening))
            data["characterMeta"]["lastSettledAutoRunIds"] = {"schemaVersion": 1, **{
                f"auto:00000000-0000-0000-0000-{i:012d}": f"auto:00000000-0000-0000-0000-{i:012d}"
                for i in range(1, count + 1)}}
            data["characters"][0]["career"]["expeditionCount"] = count
            data["characters"][0]["loyalty"] = min(count, 100)
            return json.dumps(data, ensure_ascii=False, separators=(",", ":"))

        low, high = 1, 4000
        while low < high:
            middle = (low + high + 1) // 2
            size = g.encodedCharacters(history(middle))["storedBytes"]
            if size <= descriptor["maxBytes"]:
                low = middle
            else:
                high = middle - 1
        # This is a bulk historical fixture below the current real stored-byte
        # cap, not a claim that a native service accepted an oversized value.
        g.nearLimitRaw, g.historicalCount = history(low), low
        lua.execute("""
            characters:RestorePayload(nearLimitRaw)
            assert(encodedCharacters().storedBytes <= characterDescriptor.maxBytes)
            saved = payloads()
            enforceBudget = true
            local result = completeAuto("auto:99999999-9999-9999-9999-999999999999", "B")
            assert(result.ok, "old receipts blocked next settlement: " .. tostring(result.code))
            assert(budgetRejects == 0 and receiptCount() == 1)
            assert(careerCount() == historicalCount + 1)
            assert(encodedCharacters().storedBytes < characterDescriptor.warnBytes)
            assert(saved.Characters == characters.PayloadJson)
        """)


class AutoLeagueAckRecoveryRegression(unittest.TestCase):
    """Actual ACK, identity/scoring/settlement and UoW; terminal inputs/storage are ports.

    This does not execute claim producers, native storage or cold reconnect.
    Season placement, chest/catalog availability and client view are explicit ports.
    """

    @classmethod
    def setUpClass(cls):
        from mlua_test_harness import create_harness
        cls.harness = create_harness()
        cls.lua = cls.harness.lua
        selections = {
            "FacilityJobApplicationLogic": {"AcknowledgeAutoExploration"},
            "PendingJobComponent": {"Hydrate", "GetData", "RestorePayload", "ReplaceData",
                "CreateWorkingCopy", "AcknowledgeAutoExploration", "GetAutoJobFromData",
                "ProjectAutoJobForClient"},
            "PendingJobSupportLogic": {"SupportNormalizeAppliedOperations"},
            "PlayerLeagueComponent": {"Hydrate", "GetData", "RestorePayload", "Store",
                "SetPendingMatch", "SetPendingSettlement", "HasPendingSettlement"},
            "LeagueApplicationSupportLogic": {"SettleAutoMatch"},
            "LeagueProjectionSupportLogic": {"BuildAutoRunSummary"},
            "LeagueMatchDomainLogic": {"BuildPerformanceScoreBreakdown"},
            "AutoSnapshotRetentionLogic": {"RetainAcknowledgedDetail", "Cleanup"},
        }
        for name, methods in selections.items():
            cls.harness.load_class(name, methods)
        values = {r["ruleKey"]: int(r["value"]) for r in base.base.rows("LeagueRuleData.csv")
            if r["enabled"] == "true"}
        cls.lua.globals()._LeagueCatalogLogic = cls.lua.table_from({
            "GetRuleInteger": lambda _, key: values[key]})
        policies = {r["policyKey"]: int(r["numberValue"]) for r in
            base.base.rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"}
        cls.lua.globals()._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
        cls.lua.execute('''
            _PersistenceDomainRegistryLogic.LeagueKey = "League"
            _PersistenceHooksLogic:RegisterSaveCoordinatorStatePort(function()
                return {present=true,writeInProgress=false} end)
            _PersistenceHooksLogic:RegisterDomainDirtyPort(function() end)
            _LeagueTicketPolicyLogic = {NormalizeTicketState=function(_, ticket) return ticket end}
            _ExpeditionProfileDomainLogic = {ResolveDisplay=function() return {} end}
            _UtcSchedulePolicyLogic.NowUtcMs = function() return 1000 end
            _LeagueProjectionSupportLogic.BuildLeagueView = function(_, data)
                return _MasterDataValueLogic:CopyValue(data) end
            _LeagueRewardChestDomainLogic = {Roll=function()
                chestCalls = chestCalls + 1
                if chestFails then return nil end
                return {schemaVersion=1,grantOperationId="league-chest:fixture",
                    slots={{slot=1,itemId="gold",amount=5}},pickedSlot=0}
            end}
            _LeagueSeasonDomainLogic = {ApplyRegularRound=function(_, season, score)
                season.currentRound = season.currentRound + 1
                season.lastScore = score
                return {ok=true,roundIndex=season.currentRound-1}
            end}
            _LeaguePromotionDomainLogic = {ResolveCompletionIfDue=function()
                return {ok=not completionFails,code="COMPLETION_UNAVAILABLE"} end}
            _AutoSnapshotRetentionLogic.LoadArchive = function() return nil end
            pending, league = _PendingJobComponent, _PlayerLeagueComponent
            resources, inventory = {PayloadJson="wallet-before"}, {PayloadJson="inventory-before"}
            characters = {PayloadJson="characters-before"}
            components = {
                ["script.PendingJobComponent"]=pending, ["script.PlayerLeagueComponent"]=league,
                ["script.PlayerCoreDataComponent"]={GetExpeditionProfile=function() return {} end},
                ["script.CharacterDataComponent"]=characters, ["script.SquadDataComponent"]={},
                ["script.PlayerInventoryComponent"]=inventory, ["script.PlayerRunStateComponent"]={},
                ["script.PlayerResourceComponent"]=resources,
            }
            manager = {LoadComplete=true,LoadSucceeded=true,MarkDomainsDirty=function() end}
            components["script.PlayerDBManagerComponent"] = manager
            owner = {GetComponent=function(_, name) return components[name] end}
            pending.Entity, league.Entity = owner, owner
            function manager:SaveDomainsAtomicAndWait(keys, reason)
                assert(reason == "AUTO_SETTLEMENT_ACK")
                writes = writes + 1
                local selected = {}
                for _, key in ipairs(keys) do selected[key] = true end
                assert(selected.PendingJobs, "ACK omitted PendingJobs")
                if league.PayloadJson ~= savedLeague then
                    assert(selected.League, "league settlement omitted from ACK transaction")
                end
                if league:GetData().lastSettledRunId == "auto:finished" then
                    assert(selected.League, "already-dirty matching settlement omitted from ACK")
                end
                if saveFails then return false end
                savedPending, savedLeague = pending.PayloadJson, league.PayloadJson
                return true
            end
            function ackFixture()
                chestCalls,writes,chestFails,saveFails,completionFails = 0,0,false,false,false
                pending:Hydrate(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,
                    appliedOps={schemaVersion=1,entries={schemaVersion=1}},
                    appliedOpOrder={"__ORDER_SENTINEL__"},jobs={schemaVersion=1,["AUTO:B"]={
                        storageModel="EPHEMERAL_RUN_V1",jobId="auto:finished",jobType="AUTO_EXPLORATION",
                        state="SETTLEMENT",dungeonId="D1",startedAtUtcMs=20,
                        snapshot={squadId="B",memberIds={"c1","c2","c3"}},
                        result={status="COMPLETE",report={summary={outcomeCode="SUCCESS",
                            exitCode="CENTRAL_GATE",bossDefeated=true,rivalDefeatCount=1}},
                            settlement={cargo={explorationScore=2}}}}}}))
                league:Hydrate(_HttpService:JSONEncode({schemaVersion=1,dataVersion=1,hasSeason=true,
                    season={seasonIndex=1,tierId="BRONZE",phase="REGULAR",currentRound=1},
                    ticket={balance=3},pendingSettlement={active=false},pendingMatch={active=true,
                        progressMode="AUTO",squadId="B",memberIds={"c1","c2","c3"},dungeonId="D1",
                        startedAtUtcMs=10,phase="REGULAR",roundIndex=1,clientActionId="entry"}}))
                savedPending,savedLeague = pending.PayloadJson,league.PayloadJson
            end
            function ack() return _FacilityJobApplicationLogic:AcknowledgeAutoExploration(
                owner,"B","auto:finished","ack-finished") end
            function assertPreserved()
                assert(pending.PayloadJson == savedPending and league.PayloadJson == savedLeague)
                assert(not pending:HasAppliedOperation(pending:GetData(),"ack-finished"))
                assert(pending:GetData().jobs["AUTO:B"] ~= nil)
                assert(resources.PayloadJson == "wallet-before" and inventory.PayloadJson == "inventory-before"
                    and characters.PayloadJson == "characters-before", "ACK granted exploration rewards")
            end
            function assertSettled()
                local data = league:GetData()
                assert(data.lastSettledRunId == "auto:finished" and data.season.currentRound == 2)
                assert(not data.pendingMatch.active and data.pendingSettlement.active)
                local score = data.pendingSettlement.playerScoreBreakdown
                assert(score.base == 8000 and score.resource == 240 and score.rivalDefeat == 300
                    and score.bossBonus == 6000 and score.total == 14540)
                assert(data.ticket.balance == 3 and #data.pendingSettlement.rewardChest.slots == 1)
                assert(pending:GetData().jobs["AUTO:B"] == nil)
                assert(pending:HasAppliedOperation(pending:GetData(),"ack-finished"))
                assert(pending.PayloadJson == savedPending and league.PayloadJson == savedLeague)
                assert(resources.PayloadJson == "wallet-before" and inventory.PayloadJson == "inventory-before")
            end
        ''')

    def setUp(self):
        self.lua.execute("ackFixture()")

    def test_chest_failure_preserves_job_and_receipt_then_retry_commits_both(self):
        self.lua.execute('''
            chestFails=true
            local failed=ack()
            assert(not failed.ok and failed.code == "LEAGUE_REWARD_CHEST_UNAVAILABLE")
            assert(_HttpService:JSONDecode(failed.payloadJson).job.jobId == "auto:finished")
            assertPreserved(); assert(writes == 0)
            chestFails=false
            assert(ack().ok); assertSettled(); assert(writes == 1)
            local count=chestCalls
            assert(ack().ok and writes == 1 and chestCalls == count)
        ''')

    def test_atomic_save_failure_restores_league_job_and_retention_reference(self):
        self.lua.execute('''
            local data=pending:CreateWorkingCopy()
            local job=data.jobs["AUTO:B"]
            job.snapshotRetained=true; job.snapshotStorageKey="auto-snapshot:auto:finished"
            job.snapshotPurgeAtUtcMs=100000
            pending:ReplaceData(data); savedPending=pending.PayloadJson
            saveFails=true
            local failed=ack()
            assert(not failed.ok and failed.code == "SAVE_FAILED")
            assertPreserved(); assert(writes == 1)
            saveFails=false
            assert(ack().ok); assertSettled(); assert(writes == 2)
            assert(pending:GetData().autoSnapshotArchive["auto:finished"].purgeAtUtcMs == 100000)
            local count=chestCalls
            assert(ack().ok and writes == 2 and chestCalls == count)
        ''')

    def test_post_round_failure_rolls_back_before_retry(self):
        self.lua.execute('''
            completionFails=true
            local failed=ack()
            assert(not failed.ok and failed.code == "COMPLETION_UNAVAILABLE")
            assertPreserved(); assert(writes == 0 and league:GetData().season.currentRound == 1)
            completionFails=false
            assert(ack().ok); assertSettled(); assert(writes == 1)
        ''')

    def test_manual_no_entry_and_unrelated_auto_keep_ordinary_ack(self):
        for change in ('data.pendingMatch.active=false', 'data.pendingMatch.progressMode="MANUAL"',
                       'data.pendingMatch.squadId="A"', 'data.pendingMatch.dungeonId="other"',
                       'data.pendingMatch.memberIds={"c3","c2","c1"}', 'data.pendingMatch.startedAtUtcMs=21'):
            with self.subTest(change=change):
                self.lua.execute('ackFixture(); local data=league:GetData(); ' + change + '''
                    league:Store(data); savedLeague=league.PayloadJson
                    assert(ack().ok and chestCalls == 0 and writes == 1)
                    assert(league.PayloadJson == savedLeague and league:GetData().season.currentRound == 1)
                    assert(pending:GetData().jobs["AUTO:B"] == nil)
                ''')

    def test_wrong_job_rejected_and_completed_receipt_wins_over_new_job(self):
        self.lua.execute('''
            local rejected=_FacilityJobApplicationLogic:AcknowledgeAutoExploration(owner,"B","wrong","bad-ack")
            assert(not rejected.ok and rejected.code == "AUTO_JOB_CHANGED")
            assertPreserved(); assert(writes == 0 and chestCalls == 0)
            local data=pending:CreateWorkingCopy()
            data.jobs["AUTO:B"].jobId="auto:new"
            data.jobs["AUTO:B"].state="RUNNING"
            pending:MarkAppliedOperation(data,"ack-finished")
            pending:ReplaceData(data); savedPending=pending.PayloadJson
            assert(ack().ok and writes == 0 and chestCalls == 0)
            assert(pending.PayloadJson == savedPending and league.PayloadJson == savedLeague)
        ''')

    def test_already_settled_entry_ack_does_not_score_again(self):
        self.lua.execute('''
            assert(_LeagueApplicationSupportLogic:SettleAutoMatch(owner,"auto:finished",
                pending:GetData().jobs["AUTO:B"],"claim-finished").ok)
            -- Keep savedLeague at its old bytes: this hook has only marked RAM dirty.
            local settledVersion=league:GetData().dataVersion
            saveFails=true
            local failed=ack()
            assert(not failed.ok and failed.code == "SAVE_FAILED")
            assert(pending.PayloadJson == savedPending and league:GetData().dataVersion == settledVersion)
            assert(league:GetData().pendingSettlement.active and league:GetData().season.currentRound == 2)
            saveFails=false
            local count=chestCalls
            assert(ack().ok); assertSettled()
            assert(chestCalls == count and writes == 2)
        ''')

    def test_matching_entry_domain_failure_keeps_ack_retryable(self):
        self.lua.execute('''
            local core=components["script.PlayerCoreDataComponent"]
            components["script.PlayerCoreDataComponent"]=nil
            local failed=ack()
            assert(not failed.ok and failed.code == "LEAGUE_DOMAIN_MISSING")
            assertPreserved(); assert(writes == 0 and chestCalls == 0)
            components["script.PlayerCoreDataComponent"]=core
            assert(ack().ok); assertSettled()
        ''')

    def test_expired_detail_keeps_identity_for_league_settlement_and_ack_retry(self):
        self.lua.execute('''
            local draft=pending:CreateWorkingCopy()
            local job=draft.jobs["AUTO:B"]
            job.snapshotRetained=true; job.snapshotStorageKey="auto-snapshot:auto:finished"
            job.snapshotPurgeAtUtcMs=1000
            -- SupportStartAutoExploration runs this same cleanup before starting another squad.
            -- Native archive deletion is a port; Cleanup and subsequent ACK are actual methods.
            local deletes=0
            _AutoSnapshotRetentionLogic.DeleteArchive=function(_, _, key)
                assert(key == "auto-snapshot:auto:finished")
                deletes=deletes+1
                return {ok=true,code="OK"}
            end
            local cleaned=_AutoSnapshotRetentionLogic:Cleanup(owner,draft,1000)
            assert(cleaned.changed and deletes == 1 and not job.snapshotRetained)
            assert(job.snapshot.purged and job.snapshot.squadId == 'B')
            assert(table.concat(job.snapshot.memberIds,',') == 'c1,c2,c3')
            pending:ReplaceData(draft); savedPending=pending.PayloadJson
            pending:RestorePayload(savedPending)
            saveFails=true
            local failed=ack()
            assert(not failed.ok and failed.code == 'SAVE_FAILED')
            assertPreserved(); assert(writes == 1 and deletes == 1)
            saveFails=false
            assert(ack().ok); assertSettled()
            assert(writes == 2 and deletes == 1)
            local count=chestCalls
            assert(ack().ok and writes == 2 and chestCalls == count and deletes == 1)
        ''')

    def test_legacy_purged_identity_is_preserved_without_inventing_league_members(self):
        self.lua.execute('''
            local draft=pending:CreateWorkingCopy()
            local job=draft.jobs['AUTO:B']
            job.snapshotRetained=false
            job.snapshotStorageKey='auto-snapshot:auto:finished'
            job.snapshot={schemaVersion=1,purged=true,storageKey=job.snapshotStorageKey}
            pending:ReplaceData(draft); savedPending=pending.PayloadJson
            local failed=ack()
            assert(not failed.ok and failed.code == 'LEAGUE_MATCH_JOB_MISMATCH')
            assertPreserved(); assert(writes == 0 and chestCalls == 0)
            local retried=ack()
            assert(not retried.ok and retried.code == "LEAGUE_MATCH_JOB_MISMATCH")
            assertPreserved(); assert(writes == 0)
            -- Neither deleted member IDs nor a new score are fabricated from the current entry.
            assert(pending:GetData().jobs["AUTO:B"].snapshot.memberIds == nil)
            assert(league:GetData().pendingMatch.active and not league:GetData().pendingSettlement.active)
        ''')

if __name__ == "__main__":
    unittest.main(verbosity=2)
