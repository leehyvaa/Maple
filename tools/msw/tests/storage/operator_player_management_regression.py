"""Operator player directory, paging, and reclaim checks. Native storage is not contacted."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class OperatorPlayerManagementTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        for name in ['OperatorAccountFieldCatalogLogic', 'OperatorAssetMutationLogic',
                     'OperatorAccountReadAdapterLogic', 'OperatorPlayerDirectoryLogic']:
            self.h.load_class(name)
        self.h.lua.execute('''
            catalog = _OperatorAccountFieldCatalogLogic
            mutation = _OperatorAssetMutationLogic
            adapter = _OperatorAccountReadAdapterLogic
            directory = _OperatorPlayerDirectoryLogic
            _OperationalFlagLogic = { IsFeatureEnabled = function() return false end }
        ''')

    def test_missing_wallet_is_not_zero_and_shortfall_rejects_all(self):
        self.h.lua.execute('''
            local missing = mutation:Evaluate({ gold = 10, wallet = {} }, { stackables = {} }, nil, nil,
                { { kind = "WALLET", id = "dimension_crystal", quantity = "5" } }, false)
            assert(missing.ok == false and missing.code == "ASSET_NOT_FOUND")
            local short = mutation:Evaluate({ gold = 10, wallet = { dimension_crystal = 4 } }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "11" } }, false)
            assert(short.code == "INSUFFICIENT_ASSET")
            local ok = mutation:Evaluate({ gold = 10, wallet = { dimension_crystal = 4 } }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "4" }, { kind = "WALLET", id = "dimension_crystal", quantity = "1" } }, false)
            assert(ok.ok and ok.changes[1].after == "6" and ok.changes[2].after == "3")
            local bad = mutation:Evaluate({ gold = 10, wallet = {} }, { stackables = {} }, nil, nil,
                { { kind = "GOLD", id = "gold", quantity = "0" } }, false)
            assert(bad.code == "ARGUMENT_INVALID")
        ''')

    def test_collection_page_passes_the_old_sample_cap(self):
        self.h.lua.execute('''
            local collection = {}
            for index = 1, 30 do collection[string.format("id%02d", index)] = { level = index } end
            local first = adapter:PageCollection(collection, "", 25)
            assert(first.ok and first.totalKnownCount == 30 and first.returnedCount == 25 and first.enumerationComplete == false)
            local second = adapter:PageCollection(collection, first.nextCursor, 25)
            assert(second.returnedCount == 5 and second.enumerationComplete == true and second.rows[5].id == "id30")
        ''')

    def test_unknown_level_is_excluded_from_numeric_filter(self):
        self.h.lua.execute('''
            local summary = { profileCode = "A", expeditionName = "새벽", progression = { level = nil, legacy = true },
                resources = { gold = nil, wallet = {}, energyStored = nil }, facilities = {}, counts = {} }
            local request = { filters = { { field = "expeditionLevel", ["operator"] = "gte", value = "10" } } }
            assert(directory:Matches(summary, request) == false)
            summary.progression.level = 12
            assert(directory:Matches(summary, request) == true)
            local named = { searchField = "expeditionName", searchOperator = "contains", searchValue = "새벽", filters = {} }
            assert(directory:Matches(summary, named) == true)
            named.searchValue = "다른"
            assert(directory:Matches(summary, named) == false)
        ''')

    def test_reclaim_unlocks_unequips_and_ends_the_expedition_without_reward(self):
        self.h.lua.execute('''
            _MasterDataValueLogic.CopyJsonSafe = function(_, value) return value end
            local inventory = { items = { sword = { locked = true, templateId = "SWORD" } },
                equippedByCharacter = { hero = { weapon = "sword", armor = "", accessory = "" } } }
            local evaluated = mutation:Evaluate({ gold = 1, wallet = {} }, inventory, nil, nil,
                { { kind = "EQUIPMENT", id = "sword", quantity = "1" } }, true)
            assert(evaluated.ok and evaluated.changes[1].wasLocked and evaluated.changes[1].equippedOwner == "hero")
            assert(evaluated.changes[1].snapshot.templateId == "SWORD" and evaluated.changes[1].snapshot.locked == true)
            evaluated.changes[1].snapshot.locked = false
            assert(inventory.items.sword.locked == true)
            local characters = { characters = { { characterId = "hero", runLockId = "run-9" } }, dataVersion = 1 }
            local activeRun = { state = "ACTIVE_WAITING_INPUT", dataVersion = 1,
                run = { runId = "run-9", state = "ACTIVE_WAITING_INPUT", memberIds = { "hero" } } }
            local pending = { jobs = { ["AUTO:squad"] = { jobType = "AUTO_EXPLORATION", snapshot = { memberIds = { "hero" } } } }, dataVersion = 1 }
            local release = mutation:ReleaseForReclaim(inventory, characters, activeRun, pending, evaluated.changes)
            assert(release.endedRunId == "run-9" and activeRun.state == "NONE" and activeRun.run.state == "NONE")
            assert(characters.characters[1].runLockId == "")
            assert(pending.jobs["AUTO:squad"] == nil)
            local applied = mutation:Apply({ gold = 1, wallet = {} }, inventory, nil, nil, evaluated, true)
            assert(applied.ok and inventory.items.sword == nil and inventory.equippedByCharacter.hero.weapon == "")
        ''')

    def test_audit_period_and_target_filters_do_not_invent_matches(self):
        self.h.load_class('OperatorAccountAuditStorageLogic')
        self.h.lua.execute('''
            local audit = _OperatorAccountAuditStorageLogic
            local record = { operationId = "op-1", action = "RECLAIM_ASSETS", phase = "RESULT", effectState = "COMMITTED",
                atUtcMs = 5000, target = { profileCode = "TARGET" }, reason = { caseId = "CASE" } }
            assert(audit:MatchesRecord(record, { fromUtcMs = 1000, toUtcMs = 9000, targetProfileCode = "TARGET" }))
            assert(audit:MatchesRecord(record, { fromUtcMs = 6000 }) == false)
            assert(audit:MatchesRecord(record, { targetProfileCode = "OTHER" }) == false)
            assert(audit:MatchesRecord(record, { caseId = "CASE", action = "RECLAIM_ASSETS" }))
        ''')

    def test_between_filter_accepts_a_range_before_number_conversion(self):
        self.h.lua.execute('''
            assert(directory:CompareNumber(150, "between", "100:200", false) == true)
            assert(directory:CompareNumber(50, "between", "100:200", false) == false)
            assert(directory:CompareNumber(nil, "between", "1:2", false) == false)
            local rows = {
                { profileCode = "B", progression = { level = nil } },
                { profileCode = "A", progression = { level = 2 } },
                { profileCode = "C", progression = { level = 9 } } }
            directory:SortMatches(rows, "expeditionLevel", "asc")
            assert(rows[1].profileCode == "A" and rows[2].profileCode == "C" and rows[3].profileCode == "B")
        ''')

    def test_reclaim_forecast_does_not_mutate_until_release(self):
        self.h.lua.execute('''
            _MasterDataValueLogic.CopyJsonSafe = function(_, value) return value end
            local inventory = { items = { sword = { locked = true, templateId = "SWORD" } },
                equippedByCharacter = { hero = { weapon = "sword", armor = "", accessory = "" } } }
            local evaluated = mutation:Evaluate({ gold = 1, wallet = {} }, inventory, nil, nil,
                { { kind = "EQUIPMENT", id = "sword", quantity = "1" } }, true)
            local characters = { characters = { { characterId = "hero", runLockId = "run-9" } }, dataVersion = 1 }
            local activeRun = { state = "ACTIVE", dataVersion = 1, run = { runId = "run-9", state = "ACTIVE", memberIds = { "hero" } } }
            local pending = { jobs = { ["AUTO:squad"] = { jobType = "AUTO_EXPLORATION", snapshot = { memberIds = { "hero" } } } }, dataVersion = 1 }
            local impact = mutation:BuildReclaimImpact(inventory, characters, activeRun, pending, evaluated.changes)
            assert(impact.wouldUnlock and impact.wouldUnequip and impact.endedRunId == "run-9" and #impact.endedJobs == 1)
            assert(activeRun.state == "ACTIVE" and pending.jobs["AUTO:squad"] ~= nil and characters.characters[1].runLockId == "run-9")
            local plain = mutation:BuildReclaimImpact(inventory, nil, nil, nil, {
                { kind = "GOLD", id = "gold", quantity = 1, wasLocked = false, equippedOwner = "" } })
            assert(plain.endedRunId == "" and plain.wouldUnequip == false)
        ''')

    def test_personal_mail_command_does_not_use_the_live_template_path_when_disabled(self):
        self.h.load_class('OperatorCompensationMailLogic')
        self.h.lua.execute('''
            queued = false
            _PersonalMailDeliveryLogic = { Queue = function() queued = true return { ok = true, code = "OK" } end }
            _OperatorAccountFieldCatalogLogic.FeatureOn = function(_, flag) return false end
            local result = _OperatorCompensationMailLogic:QueueFromCommand("operator", { "mailuser", "user", "TEMPLATE", "delivery-id" })
            assert(result.ok == false and result.code == "FEATURE_DISABLED" and queued == false)
        ''')


if __name__ == '__main__':
    unittest.main()
