"""Soul stone inventory round trip: candidate -> live 24652947a -> candidate (2026-10-23).

The released inventory reader refuses growthDataVersion above 3, so the soul stone move is marked by
soulStoneDataVersion. Both trees run their authored inventory load/migrate/validate/save methods; the
live tree is extracted with git archive. Only unrelated catalog/conversion work is ported, and the
encoder refuses nested empty tables like MSW's. Nothing touches DataStorage or account data.
"""
import io
import sys
import tarfile
import tempfile
import subprocess
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
import mlua_test_harness as harness_module

LIVE = '24652947a'

PORTS = '''
    local encode = _HttpService.JSONEncode
    local function reject_empty(value, path)
        if type(value) ~= 'table' then return end
        if path ~= '' and next(value) == nil then error('LEA-3001 LuaTableToJsonType.UnknownType at ' .. path) end
        for key, child in pairs(value) do reject_empty(child, path .. '/' .. tostring(key)) end
    end
    _HttpService.JSONEncode = function(service, value) reject_empty(value, '') return encode(service, value) end
    _InventoryDefaultDataDomainLogic = { BuildDefaultStackables = function() return { schemaVersion = 1 } end,
        EnsureStarterEquipment = function() end }
    _SkillProjectionDomainLogic = { NormalizeSkillStoneStackables = function() return false end,
        ConvertLegacyFragments = function() return false end }
    _ResourceLedgerDomainLogic = { ReportMisfiledBalances = function() end }
    _EquipmentCatalogLogic = { EnsureLoaded = function() return true end, GetOwned = function() return {} end }
    inventory = _PlayerInventoryComponent
    function stones(data)
        local ids = {}
        for id, _ in pairs(data.soulStones or {}) do if id ~= 'schemaVersion' then table.insert(ids, id) end end
        table.sort(ids)
        return table.concat(ids, ',')
    end
'''

RELEASED = '''{"schemaVersion":2,"dataVersion":7,"growthDataVersion":3,"capacity":200,"lastActionId":"",
 "items":{"schemaVersion":1,
  "blade":{"itemInstanceId":"blade","kind":"EQUIPMENT","templateId":"wp_rust_sword","slot":"WEAPON",
   "boundCharacterId":"hero","equipmentLevel":3,"bonuses":{"attack":5},
   "engravingSockets":[{"socketIndex":1,"optionType":"STAT_STR","tier":"T7","value":42,"occupied":true},
    {"socketIndex":2,"optionType":"","tier":"","value":0,"occupied":false},
    {"socketIndex":3,"optionType":"","tier":"","value":0,"occupied":false}]},
  "ring":{"itemInstanceId":"ring","kind":"EQUIPMENT","templateId":"ac_ring","slot":"ACCESSORY",
   "boundCharacterId":"","equipmentLevel":1,"bonuses":{"evasionBp":10}}},
 "equippedByCharacter":{"schemaVersion":1,"hero":{"weapon":"blade","armor":"","accessory":""}},
 "stackables":{"schemaVersion":1,"mastery_stone":17,"engraving_scroll_chaos":2},
 "appliedOps":{"schemaVersion":1,"old-grant":true},
 "pendingEngravingChoice":{"schemaVersion":1,"token":"held","itemInstanceId":"ring","socketIndex":1,
  "candidateSocket":{"socketIndex":1,"optionType":"EVASION","tier":"T5","value":19,"occupied":true}}}'''


class SoulStoneLiveRollback(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.live_tree = tempfile.TemporaryDirectory(prefix='de-soul-stone-live-')
        cls.live_root = Path(cls.live_tree.name)
        archive = subprocess.check_output(['git', 'archive', '--format=tar', LIVE, 'RootDesk/MyDesk'], cwd=ROOT)
        with tarfile.open(fileobj=io.BytesIO(archive)) as source:
            for entry in source.getmembers():
                if entry.isfile() and entry.name.endswith(('.mlua', '.csv')):
                    target = cls.live_root / entry.name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(source.extractfile(entry).read())

    @classmethod
    def tearDownClass(cls):
        cls.live_tree.cleanup()

    def tree(self, live):
        with patch.object(harness_module, 'ROOT', self.live_root if live else ROOT):
            h = harness_module.create_harness()
            for name in ('MasterDataValueLogic', 'SkillCatalogCodecLogic', 'InventoryOperationCatalogLogic',
                         'InventoryEquipmentBindingPolicyLogic', 'PersistencePayloadCacheLogic'):
                h.load_class(name)
            if not live:
                h.load_class('SoulStonePolicyLogic')
            h.load_class('PlayerInventorySupportLogic', {'BuildMigrateToCurrent', 'GetPayloadCompatibilityCode'})
            h.load_class('PlayerInventoryComponent', {'Hydrate', 'GetData', 'CreateWorkingCopy', 'RestorePayload',
                                                      'ReplaceData', 'MigrateToCurrent', 'ValidatePayload'})
        h.lua.execute(PORTS)
        return h

    def candidate_save(self, raw):
        """Candidate migrates a released inventory, then plays: wears the stone, crafts tactical gear."""
        head = self.tree(False)
        head.lua.globals().raw = raw
        head.lua.execute('''
            inventory:Hydrate(raw)
            local migrated = inventory:MigrateToCurrent()
            assert(migrated.ok and migrated.changed, tostring(migrated.code))
            assert(inventory:ValidatePayload())
            local data = inventory:CreateWorkingCopy()
            data.equippedSoulStonesByCharacter.hero = { red = 'soul-migrated:blade', blue = '', green = '' }
            data.soulStones['soul-migrated:blade'].boundCharacterId = 'hero'
            data.stackables.tg_heal_potion_1 = 2
            inventory:ReplaceData(data)
            assert(inventory:ValidatePayload())
            saved = inventory.PayloadJson
        ''')
        return head.lua.globals().saved

    def live_round(self, saved):
        """Live 24652947a loads, validates, migrates and saves a gameplay change over the whole payload."""
        live = self.tree(True)
        live.lua.globals().raw = saved
        live.lua.execute('''
            assert(_SoulStonePolicyLogic == nil, 'live tree must not know soul stones')
            inventory:Hydrate(raw)
            assert(_PlayerInventorySupportLogic:GetPayloadCompatibilityCode(inventory:GetData()) == 'OK')
            assert(inventory:ValidatePayload(), 'live save validation refused the candidate inventory')
            local migrated = inventory:MigrateToCurrent()
            assert(migrated.ok, tostring(migrated.code))
            local data = inventory:CreateWorkingCopy()
            data.stackables.mastery_stone = data.stackables.mastery_stone + 1
            data.dataVersion = data.dataVersion + 1
            inventory:ReplaceData(data)
            assert(inventory:ValidatePayload())
            local kept = inventory:GetData()
            assert(kept.growthDataVersion == 3 and kept.soulStoneDataVersion == 1)
            assert(stones(kept) == 'soul-migrated:blade,soul-migrated:ring')
            assert(kept.equippedSoulStonesByCharacter.hero.red == 'soul-migrated:blade')
            assert(kept.soulStoneMigration.items.blade.sockets[1].value == 42)
            assert(kept.stackables.tg_heal_potion_1 == 2 and kept.stackables.mastery_stone == 18)
            assert(kept.pendingEngravingChoice.itemInstanceId == 'soul-migrated:ring')
            saved = inventory.PayloadJson
        ''')
        return live.lua.globals().saved

    def test_candidate_save_survives_live_and_returns_without_a_second_migration(self):
        saved = self.live_round(self.candidate_save(RELEASED))
        head = self.tree(False)
        head.lua.globals().raw = saved
        head.lua.execute('''
            inventory:Hydrate(raw)
            local again = inventory:MigrateToCurrent()
            assert(again.ok, tostring(again.code))
            local data = inventory:GetData()
            assert(data.growthDataVersion == 3 and data.soulStoneDataVersion == 1)
            assert(stones(data) == 'soul-migrated:blade,soul-migrated:ring', 'migration ran again: ' .. stones(data))
            local stone = data.soulStones['soul-migrated:blade']
            assert(stone.engravingSockets[1].value == 42 and stone.engravingSockets[1].optionType == 'STAT_STR')
            assert(stone.boundCharacterId == 'hero' and data.equippedSoulStonesByCharacter.hero.red == stone.soulStoneId)
            assert(data.items.blade.engravingSockets[1].occupied == false)
            assert(data.pendingEngravingChoice.token == 'held' and data.pendingEngravingChoice.targetKind == 'SOUL_STONE')
            assert(data.stackables.tg_heal_potion_1 == 2 and data.stackables.mastery_stone == 18)
            assert(not inventory:MigrateToCurrent().changed, 'reload is not repeat-safe')
        ''')

    def test_growth_four_save_normalizes_once_and_then_loads_on_live(self):
        # Saves written before 2026-10-23 carry growthDataVersion 4: live refuses them as they are.
        head = self.tree(False)
        head.lua.globals().raw = RELEASED
        head.lua.execute('''
            inventory:Hydrate(raw)
            assert(inventory:MigrateToCurrent().ok)
            local data = inventory:CreateWorkingCopy()
            data.growthDataVersion = 4
            data.soulStoneDataVersion = nil
            data.equippedSoulStonesByCharacter.hero = { red = 'soul-migrated:blade', blue = '', green = '' }
            data.soulStones['soul-migrated:blade'].boundCharacterId = 'hero'
            data.stackables.tg_heal_potion_1 = 2
            old_four = _HttpService:JSONEncode(data)
            inventory:Hydrate(old_four)
            local normalized = inventory:MigrateToCurrent()
            assert(normalized.ok and normalized.changed, tostring(normalized.code))
            local after = inventory:GetData()
            assert(after.growthDataVersion == 3 and after.soulStoneDataVersion == 1)
            assert(stones(after) == 'soul-migrated:blade,soul-migrated:ring', 'normalization re-ran the move')
            assert(after.soulStones['soul-migrated:blade'].engravingSockets[1].value == 42)
            assert(not inventory:MigrateToCurrent().changed)
            normalized_json = inventory.PayloadJson
        ''')
        live = self.tree(True)
        live.lua.globals().old_four = head.lua.globals().old_four
        live.lua.execute('''
            inventory:Hydrate(old_four)
            assert(_PlayerInventorySupportLogic:GetPayloadCompatibilityCode(inventory:GetData())
                == 'INVENTORY_GROWTH_SCHEMA_UNSUPPORTED')
            assert(not inventory:ValidatePayload())
        ''')
        self.live_round(head.lua.globals().normalized_json)

    def test_unknown_marker_version_is_refused_before_save(self):
        head = self.tree(False)
        head.lua.globals().raw = self.candidate_save(RELEASED)
        head.lua.execute('''
            local data = _HttpService:JSONDecode(raw)
            data.soulStoneDataVersion = 2
            local future = _HttpService:JSONEncode(data)
            inventory:Hydrate(future)
            assert(not inventory:ValidatePayload())
            local result = inventory:MigrateToCurrent()
            assert(not result.ok and result.code == 'INVENTORY_SOUL_STONE_SCHEMA_UNSUPPORTED')
            assert(inventory.PayloadJson == future, 'refused payload was replaced')
        ''')


if __name__ == '__main__':
    unittest.main()
