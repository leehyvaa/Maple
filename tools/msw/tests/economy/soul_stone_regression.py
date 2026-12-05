"""Soul stones (2026-10-22): engraving migration, combat totals, equip rules, crafting grant, engraving target.

Released-format inventory copies run through the authored policy and support methods. Catalog
reads (engraving rule values, equipment templates) are narrow ports; nothing touches DataStorage.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SoulStoneRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlayerInventorySupportLogic', {
            'BuildEquippedCombatBonuses', 'GetPayloadCompatibilityCode', 'FindEngravingTarget',
            'BuildPrepareChaosEngraving', 'BuildResolveChaosEngraving', 'BuildApplyEngravingRefine',
            'BuildApplySoulStoneEquip', 'BuildApplySoulStoneUnequip', 'SupportGrantSoulStonesOnce'})
        self.h.lua.execute('''
            _SkillEconomyCatalogLogic = {
                ResolveEngravingPower = function(_, opt, tier) return 10 end,
                RollChaosOption = function(_, slot) return { optionType = slot == 'WEAPON' and 'STAT_STR' or 'PHYSICAL_REDUCTION' } end,
                RollEngravingTier = function() return 'T5' end,
                ResolveValue = function(_, opt, tier) return tier == 'T5' and 19 or 42 end,
                GetEngravingRule = function(_, tier) return { rank = tonumber(string.sub(tier or 'T0', 2)) or 0 } end }
            _EquipmentCatalogLogic = { EnsureLoaded = function() return true end, GetOwned = function() return {} end,
                ProjectCurrentItem = function(_, item) return copy(item) end }
            _SkillGrowthRuleCatalogLogic = { GetEquipmentSlotLevelScore = function() return 0 end }
            _CombatElementKeyLogic = { Normalize = function(_, v) return v or '' end }
            local sequence = 0
            _UtilLogic = { NewGuid = function() sequence = sequence + 1 return 'guid-' .. sequence end }
            policy, support = _SoulStonePolicyLogic, _PlayerInventorySupportLogic
            function sockets(opt, tier, value)
                return { { socketIndex = 1, optionType = opt, tier = tier, value = value, occupied = true },
                    { socketIndex = 2, optionType = '', tier = '', value = 0, occupied = false },
                    { socketIndex = 3, optionType = '', tier = '', value = 0, occupied = false } }
            end
            function released()
                return { schemaVersion = 2, dataVersion = 5, growthDataVersion = 3, capacity = 60,
                    items = { schemaVersion = 1,
                        blade = { itemInstanceId = 'blade', kind = 'EQUIPMENT', slot = 'WEAPON', templateId = 'wp',
                            boundCharacterId = 'hero', bonuses = { attack = 5 }, equipmentLevel = 3,
                            engravingSockets = sockets('PHYSICAL_REDUCTION', 'T7', 42) },
                        plate = { itemInstanceId = 'plate', kind = 'EQUIPMENT', slot = 'ARMOR', templateId = 'ar',
                            boundCharacterId = '', bonuses = {}, equipmentLevel = 1 },
                        ring = { itemInstanceId = 'ring', kind = 'EQUIPMENT', slot = 'ACCESSORY', templateId = 'ac',
                            boundCharacterId = '', bonuses = {}, equipmentLevel = 1, locked = true } },
                    equippedByCharacter = { schemaVersion = 1, hero = { weapon = 'blade', armor = '', accessory = '' } },
                    stackables = { schemaVersion = 1, engraving_scroll_chaos = 2, engraving_refine_stone = 1 },
                    appliedOps = { schemaVersion = 1 },
                    pendingEngravingChoice = { schemaVersion = 1, token = 'held', itemInstanceId = 'ring', socketIndex = 1,
                        candidateSocket = { socketIndex = 1, optionType = 'EVASION', tier = 'T5', value = 19, occupied = true } } }
            end
            function migrate(data)
                local moved = policy:MigrateEngravedEquipment(data)
                assert(moved.ok, moved.code)
                data.soulStoneDataVersion = 1
                policy:RepairBindings(data)
                return moved
            end
            hero = { characterId = 'hero', level = 10, runLockId = '' }
            ally = { characterId = 'ally', level = 10, runLockId = '' }
        ''')

    def test_engraved_and_pending_equipment_move_to_unequipped_stones_once(self):
        self.h.lua.execute('''
            local data = released()
            local before = support:BuildEquippedCombatBonuses(data, 'hero')
            assert(before.physicalReductionBp == 42 and before.engravingPowerScore == 10)
            local moved = migrate(data)
            assert(moved.created == 2 and moved.cleared == 2)
            local stone = data.soulStones['soul-migrated:blade']
            assert(stone.color == 'RED' and stone.slot == 'WEAPON' and stone.boundCharacterId == '')
            assert(stone.engravingSockets[1].value == 42 and stone.origin == 'MIGRATED')
            assert(data.items.blade.engravingSockets[1].occupied == false)
            assert(data.soulStoneMigration.items.blade.sockets[1].value == 42)
            assert(data.soulStones['soul-migrated:plate'] == nil, 'blank equipment gets no stone')
            local pendingStone = data.soulStones['soul-migrated:ring']
            assert(pendingStone.color == 'GREEN' and data.pendingEngravingChoice.itemInstanceId == 'soul-migrated:ring')
            assert(data.pendingEngravingChoice.targetKind == 'SOUL_STONE' and data.pendingEngravingChoice.token == 'held')
            assert(data.equippedByCharacter.hero.weapon == 'blade', 'equipment stays equipped')
            local again = policy:MigrateEngravedEquipment(data)
            assert(again.ok and again.created == 0 and again.cleared == 0)
            local after = support:BuildEquippedCombatBonuses(data, 'hero')
            assert(after.physicalReductionBp == 0 and after.engravingPowerScore == 0, 'unequipped stone adds nothing')
            assert(after.soulStoneBonuses.physicalReductionBp == 0)
            data.dataVersion = 9
            assert(support:BuildApplySoulStoneEquip(data, hero, nil, 'hero', '', 'soul-migrated:blade', 9, 'equip-1').mutated)
            local worn = support:BuildEquippedCombatBonuses(data, 'hero')
            assert(worn.physicalReductionBp == before.physicalReductionBp)
            assert(worn.engravingPowerScore == before.engravingPowerScore)
            assert(worn.soulStoneBonuses.physicalReductionBp == 42 and worn.attack == 5)
        ''')

    def test_retry_after_partial_failure_keeps_one_stone_and_original(self):
        self.h.lua.execute('''
            local data = released()
            data.items.broken = { itemInstanceId = 'broken', kind = 'EQUIPMENT', slot = 'BELT', bonuses = {},
                engravingSockets = sockets('ACCURACY', 'T2', 4) }
            local raw = _HttpService:JSONEncode(data)
            local failed = policy:MigrateEngravedEquipment(data)
            assert(not failed.ok and failed.code == 'SOUL_STONE_SLOT_UNKNOWN')
            data = _HttpService:JSONDecode(raw)
            data.items.broken = nil
            migrate(data)
            local count = 0
            for id in pairs(data.soulStones) do if id ~= 'schemaVersion' then count = count + 1 end end
            assert(count == 2)
        ''')

    def test_equip_trades_places_and_respects_run_lock(self):
        self.h.lua.execute('''
            local data = released(); migrate(data)
            data.soulStones.red2 = policy:BuildSoulStone('red2', 'RED', 'CRAFTED', '')
            data.dataVersion = 1
            assert(support:BuildApplySoulStoneEquip(data, ally, nil, 'ally', '', 'red2', 1, 'a').mutated)
            assert(support:BuildApplySoulStoneEquip(data, hero, nil, 'hero', '', 'soul-migrated:blade', 2, 'b').mutated)
            local moved = support:BuildApplySoulStoneEquip(data, hero, ally, 'hero', 'ally', 'red2', 3, 'c')
            assert(moved.mutated and moved.previousSoulStoneId == 'soul-migrated:blade')
            assert(data.equippedSoulStonesByCharacter.hero.red == 'red2')
            assert(data.equippedSoulStonesByCharacter.ally.red == 'soul-migrated:blade')
            assert(data.soulStones['soul-migrated:blade'].boundCharacterId == 'ally')
            assert(support:BuildApplySoulStoneEquip(data, hero, ally, 'hero', 'ally', 'red2', 4, 'c').mutated == false, 'same action replays')
            local locked = { characterId = 'ally', level = 1, runLockId = 'run-1' }
            local refused = support:BuildApplySoulStoneEquip(data, hero, locked, 'hero', 'ally', 'soul-migrated:blade', 4, 'd')
            assert(not refused.ok and refused.code == 'CHARACTER_RUN_LOCKED')
            local off = support:BuildApplySoulStoneUnequip(data, hero, 'hero', 'RED', 4, 'e')
            assert(off.mutated and data.equippedSoulStonesByCharacter.hero.red == '' and data.soulStones.red2.boundCharacterId == '')
            data.equippedSoulStonesByCharacter.hero.blue = 'red2'
            assert(policy:RepairBindings(data) and data.equippedSoulStonesByCharacter.hero.blue == '', 'wrong color slot dropped')
        ''')

    def test_grant_is_receipt_keyed_and_capped(self):
        self.h.lua.execute('''
            local data = released(); migrate(data)
            local first = support:SupportGrantSoulStonesOnce(data, 'craft-1', 'BLUE', 2, 10)
            assert(first.ok and first.mutated and #first.soulStoneIds == 2)
            assert(data.soulStones['soul-crafted:craft-1:1'].color == 'BLUE')
            local replay = support:SupportGrantSoulStonesOnce(data, 'craft-1', 'BLUE', 2, 10)
            assert(replay.ok and not replay.mutated)
            local full = support:SupportGrantSoulStonesOnce(data, 'craft-2', 'RED', 7, 10)
            assert(not full.ok and full.code == 'SOUL_STONE_CAPACITY_FULL')
            assert(not support:SupportGrantSoulStonesOnce(data, 'craft-3', 'PURPLE', 1, 10).ok)
        ''')

    def test_engraving_targets_stones_after_the_move(self):
        self.h.lua.execute('''
            local data = released(); migrate(data)
            data.soulStones.blank = policy:BuildSoulStone('blank', 'RED', 'CRAFTED', '')
            data.pendingEngravingChoice = nil
            local refused = support:BuildPrepareChaosEngraving(data, 'blade', 2, data.dataVersion, 'p0', 'engraving_scroll_chaos')
            assert(not refused.ok and refused.code == 'ITEM_NOT_FOUND', 'equipment is no longer an engraving target')
            local prepared = support:BuildPrepareChaosEngraving(data, 'blank', 2, data.dataVersion, 'p1', 'engraving_scroll_chaos')
            assert(prepared.ok and prepared.mutated and data.stackables.engraving_scroll_chaos == 1)
            local resolved = support:BuildResolveChaosEngraving(data, prepared.pendingChoice.token, 'APPLY_CANDIDATE', data.dataVersion, 'r1')
            assert(resolved.ok and resolved.itemMutated and data.soulStones.blank.engravingSockets[2].optionType == 'STAT_STR')
            local refined = support:BuildApplyEngravingRefine(data, 'blank', 2, true, data.dataVersion, 'f1', 'engraving_refine_stone')
            assert(refined.ok and refined.mutated and data.stackables.engraving_refine_stone == 0)
        ''')

    def test_migrated_pending_choice_resolves_onto_its_stone(self):
        self.h.lua.execute('''
            local data = released(); migrate(data)
            local resolved = support:BuildResolveChaosEngraving(data, 'held', 'APPLY_CANDIDATE', data.dataVersion, 'r-old')
            assert(resolved.ok and resolved.itemMutated)
            assert(data.soulStones['soul-migrated:ring'].engravingSockets[1].optionType == 'EVASION')
            assert(data.items.ring.engravingSockets[1].occupied == false)
        ''')

    def test_format_gate_accepts_four_and_blocks_future_or_bad_branches(self):
        self.h.lua.execute('''
            local data = released(); migrate(data)
            assert(support:GetPayloadCompatibilityCode(data) == 'OK')
            data.growthDataVersion = 5
            assert(support:GetPayloadCompatibilityCode(data) == 'INVENTORY_GROWTH_SCHEMA_UNSUPPORTED')
            data.growthDataVersion = 4
            data.soulStones.schemaVersion = 2
            assert(support:GetPayloadCompatibilityCode(data) == 'INVENTORY_NESTED_SCHEMA_UNSUPPORTED')
            data.soulStones = 'malformed'
            assert(support:GetPayloadCompatibilityCode(data) == 'INVENTORY_STATE_INVALID')
        ''')

    def test_new_account_starters_wear_empty_stones_and_released_accounts_get_none(self):
        # 2026-10-24: only the new-account default carries starter stones; a regrant never duplicates or rebinds.
        self.h.load_class('InventoryDefaultDataDomainLogic', {'GrantStarterSoulStones'})
        self.h.lua.execute('''
            _CharacterProgressionRepositoryLogic = { GetStarterRoster = function()
                return { { characterId = 'char-a' }, { characterId = 'char-b' }, { characterId = 'char-c' } } end }
            local data = { soulStones = { schemaVersion = 1 }, equippedSoulStonesByCharacter = { schemaVersion = 1 } }
            _InventoryDefaultDataDomainLogic:GrantStarterSoulStones(data)
            local count = 0
            for id, stone in pairs(data.soulStones) do
                if id ~= 'schemaVersion' then
                    count = count + 1
                    assert(stone.origin == 'STARTER' and not policy:HasOccupiedSocket(stone.engravingSockets), id)
                end
            end
            assert(count == 9, count)
            for _, stem in ipairs({ 'a', 'b', 'c' }) do
                local worn = policy:EquippedSoulStones(data, 'char-' .. stem)
                assert(#worn == 3 and worn[1].color == 'RED' and worn[2].color == 'BLUE' and worn[3].color == 'GREEN', stem)
                assert(data.equippedSoulStonesByCharacter['char-' .. stem].red == 'soul-starter:' .. stem .. '-red')
            end
            data.equippedSoulStonesByCharacter['char-a'].red = ''
            _InventoryDefaultDataDomainLogic:GrantStarterSoulStones(data)
            count = 0
            for id in pairs(data.soulStones) do if id ~= 'schemaVersion' then count = count + 1 end end
            assert(count == 9 and data.equippedSoulStonesByCharacter['char-a'].red == 'soul-starter:a-red')
            local live = released(); migrate(live)
            for id in pairs(live.soulStones) do assert(string.find(id, 'soul-starter:', 1, true) == nil, id) end
        ''')


if __name__ == '__main__':
    unittest.main()
