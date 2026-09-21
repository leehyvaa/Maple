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

    def test_locked_or_exploring_equipment_is_not_reclaimed(self):
        self.h.lua.execute('''
            local inventory = { items = { sword = { locked = true, templateId = "SWORD" } }, equippedByCharacter = {} }
            local locked = mutation:Evaluate({ gold = 1, wallet = {} }, inventory, nil, nil,
                { { kind = "EQUIPMENT", id = "sword", quantity = "1" } }, true, nil)
            assert(locked.code == "ASSET_IN_USE")
            inventory.items.sword.locked = false
            inventory.equippedByCharacter.hero = { weapon = "sword", armor = "", accessory = "" }
            local running = mutation:BlockedEquipment(inventory, { characters = { hero = { runLockId = "run-1" } } },
                { { kind = "EQUIPMENT", id = "sword" } }, true)
            assert(running == "ASSET_IN_USE")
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
