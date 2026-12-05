"""Mana refinery and resource node extras (2026-10-26).

The real ManaRefineryDomainLogic counts one stone per production interval per equipped resonator, stops at the
slot cap, banks a removed resonator's finished stones and keeps partial progress across a sale. The real
FacilityStatePolicyLogic accepts lifecycle records written before the refinery (no fields) and rejects a declared
future refinery schema. The real ResourceNodeHarvestDomainLogic yields grade blooms, the grade resonator and a
normal-monster skill stone into the carried bag, once per mining key. Rolls and storage are ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


def refinery_harness():
    h = create_harness()
    h.load_class('ManaRefineryDomainLogic')
    h.lua.execute('''
        d = _ManaRefineryDomainLogic
        rules = d:GetRules()
        H = rules.intervalMs
        function lifecycle(level) return { facilities = { scout = 1, clinic = 1, academy = 1, refinery = level } } end
    ''')
    return h


class ManaRefineryDomain(unittest.TestCase):
    def test_authored_rules(self):
        h = refinery_harness()
        h.lua.execute('''
            assert(rules.intervalMs == 3600000 and rules.slotCap == 12 and rules.maxSlots == 10)
        ''')

    def test_level_opens_slots_and_equip_rejects_locked_or_occupied(self):
        h = refinery_harness()
        h.lua.execute('''
            local life = lifecycle(2)
            assert(d:GetSlotCount(life, rules.maxSlots) == 2)
            assert(d:GetSlotCount({}, rules.maxSlots) == 1, 'a record without the refinery is level 1')
            assert(d:Equip(life, 3, 'mana_resonator_low', 0, rules).code == 'MANA_REFINERY_SLOT_LOCKED')
            assert(d:Equip(life, 1, 'low_ore', 0, rules).code == 'MANA_RESONATOR_INVALID')
            assert(d:Equip(life, 1, 'mana_resonator_low', 0, rules).ok)
            assert(d:Equip(life, 1, 'mana_resonator_mid', 0, rules).code == 'MANA_REFINERY_SLOT_OCCUPIED')
            assert(d:GetValidationCode(life.manaRefinery) == 'OK')
        ''')

    def test_production_counts_whole_hours_and_stops_at_the_cap(self):
        h = refinery_harness()
        h.lua.execute('''
            local life = lifecycle(3)
            assert(d:Equip(life, 1, 'mana_resonator_low', 1000, rules).ok)
            assert(d:Equip(life, 2, 'mana_resonator_high', 1000, rules).ok)
            local slot = life.manaRefinery.slots['1']
            assert(d:CountProduced(slot, 1000 + H - 1, rules) == 0)
            assert(d:GetNextMs(slot, 1000 + H - 1, rules) == 1)
            assert(d:CountProduced(slot, 1000 + H * 3 + 5, rules) == 3)
            assert(d:CountProduced(slot, 1000 + H * 40, rules) == 12, 'capped at the slot cap')
            assert(d:GetNextMs(slot, 1000 + H * 40, rules) == 0, 'a full slot has no next stone')
            assert(d:CountProduced(slot, 0, rules) == 0, 'a clock that ran backwards counts nothing')
            local pending = d:CountPending(life, 1000 + H * 2, rules)
            assert(pending.low_mana_stone == 2 and pending.high_mana_stone == 2 and pending.mid_mana_stone == 0)
        ''')

    def test_sale_keeps_partial_progress_and_restarts_a_full_slot(self):
        h = refinery_harness()
        h.lua.execute('''
            local life = lifecycle(2)
            d:Equip(life, 1, 'mana_resonator_mid', 0, rules)
            d:Equip(life, 2, 'mana_resonator_low', 0, rules)
            local now = H * 2 + H // 2
            life.manaRefinery.slots['2'].sinceMs = now - H * 20
            local sold = d:Collect(life, now, rules)
            assert(sold.mid_mana_stone == 2 and sold.low_mana_stone == 12)
            assert(d:CountPending(life, now, rules).mid_mana_stone == 0, 'nothing is sold twice')
            assert(life.manaRefinery.slots['1'].sinceMs == H * 2, 'the half-made stone keeps its progress')
            assert(d:CountProduced(life.manaRefinery.slots['1'], H * 3, rules) == 1)
            assert(life.manaRefinery.slots['2'].sinceMs == now, 'a full slot starts counting again from the sale')
        ''')

    def test_unequip_banks_finished_stones_for_the_next_sale(self):
        h = refinery_harness()
        h.lua.execute('''
            local life = lifecycle(1)
            d:Equip(life, 1, 'mana_resonator_high', 0, rules)
            local removed = d:Unequip(life, 1, H * 5 + 10, rules)
            assert(removed.ok and removed.resonatorId == 'mana_resonator_high' and removed.banked == 5)
            assert(life.manaRefinery.slots['1'] == nil)
            assert(d:Unequip(life, 1, H * 6, rules).code == 'MANA_REFINERY_SLOT_EMPTY')
            assert(d:CountPending(life, H * 9, rules).high_mana_stone == 5, 'banked stones no longer grow')
            assert(d:Collect(life, H * 9, rules).high_mana_stone == 5)
            assert(d:CountPending(life, H * 9, rules).high_mana_stone == 0)
        ''')

    def test_validation_refuses_future_or_malformed_records(self):
        h = refinery_harness()
        h.lua.execute('''
            assert(d:GetValidationCode(nil) == 'OK', 'a record without the refinery is new')
            assert(d:GetValidationCode({ schemaVersion = 2 }) == 'MANA_REFINERY_SCHEMA_UNSUPPORTED')
            assert(d:GetValidationCode({ schemaVersion = 1, slots = { schemaVersion = 1,
                ['1'] = { resonatorId = 'low_ore', sinceMs = 0 } } }) == 'MANA_REFINERY_SLOT_INVALID')
            assert(d:GetValidationCode({ schemaVersion = 1, bank = { schemaVersion = 1, low_mana_stone = -1 } })
                == 'MANA_REFINERY_BANK_INVALID')
        ''')


class LifecycleCompatibility(unittest.TestCase):
    def test_released_records_load_and_keep_the_refinery_fields(self):
        h = create_harness()
        h.lua.execute('''
            _CharacterProgressionRepositoryLogic = { GetGrowthPolicyCatalog = function() return {} end,
                EnsureLoaded = function() return true end, GetLifecycleFacilityCount = function() return 10 end,
                GetLifecycleFacility = function(_, level) return { level = level, slots = level } end }
            _MonsterSkillCatalogLogic = { Get = function() return nil end }
        ''')
        h.load_class('FacilityStatePolicyLogic')
        h.lua.execute('''
            local p = _FacilityStatePolicyLogic
            assert(p.CurrentSchemaVersion == 5, 'the lifecycle schema version is unchanged for rollback')
            -- A released record (no refinery fields) still validates and gains only the level default.
            local old = p:CreateState()
            old.facilities.refinery = nil
            old.facilities.scout = 4
            assert(p:GetValidationCode(old) == 'OK')
            local normalized = p:NormalizeState(old)
            assert(normalized.facilities.refinery == 1 and normalized.facilities.scout == 4)
            assert(normalized.manaRefinery == nil, 'no refinery record is written until one is used')
            -- A record with a refinery keeps its level and slots through normalization.
            normalized.facilities.refinery = 6
            normalized.manaRefinery = { schemaVersion = 1, slots = { schemaVersion = 1,
                ['2'] = { resonatorId = 'mana_resonator_mid', sinceMs = 5, stored = 0 } }, bank = { schemaVersion = 1 } }
            local again = p:NormalizeState(normalized)
            assert(again.facilities.refinery == 6 and again.manaRefinery.slots['2'].resonatorId == 'mana_resonator_mid')
            normalized.manaRefinery.schemaVersion = 3
            assert(p:GetValidationCode(normalized) == 'LIFECYCLE_SCHEMA_UNSUPPORTED', 'a future refinery header blocks saves')
            normalized.manaRefinery.schemaVersion = 1
            normalized.facilities.refinery = -1
            assert(p:GetValidationCode(normalized) == 'LIFECYCLE_STATE_INVALID')
        ''')


def harvest_harness(roll):
    h = create_harness()
    h.lua.execute('''
        rollValue = %d
        _SettlementRewardPolicyLogic = { StableRewardRoll = function(_, run, salt, range)
            if string.find(salt, 'skill%%-stone%%-pick') then return 0 end
            return math.min(range - 1, rollValue) end }
        _MergedDungeonPolicyLogic = { ResolveNodeDungeonId = function() return 'DUN_X' end }
        _DungeonContentRepositoryLogic = {
            GetDungeonMonsterPool = function(_, dungeonId, kind)
                assert(dungeonId == 'DUN_X' and kind == 'NORMAL')
                return { { monsterId = 'M1' }, { monsterId = 'M2' } } end,
            GetMonsterDropEntries = function(_, monsterId, table)
                if monsterId == 'M1' then return { { itemKind = 'SKILL_STONE', itemTemplateId = 'skill_stone.slash', minGradeOrder = 1 },
                    { itemKind = 'GOLD', itemTemplateId = '' } } end
                return { { itemKind = 'SKILL_STONE', itemTemplateId = 'skill_stone.late', minGradeOrder = 4 } } end }
        bag = {}
        _ManualProgressionCargoSupportLogic = { AddRecoveredItem = function(_, party, item, key)
            if bag[key] ~= nil then return { ok = true, duplicate = true } end
            bag[key] = item
            return { ok = true } end }
    ''' % roll)
    h.load_class('ResourceNodeHarvestDomainLogic')
    return h


class ResourceNodeHarvest(unittest.TestCase):
    def test_grade_blooms_follow_the_authored_shares(self):
        h = harvest_harness(9999)
        h.lua.execute('''
            local r = _ResourceNodeHarvestDomainLogic
            local function blooms(grade)
                local out = {}
                for _, b in ipairs(r:BuildBlooms({}, 10, grade, 'k')) do out[b.itemId] = b.quantity end
                return out
            end
            local g1, g2, g3, g4 = blooms(1), blooms(2), blooms(3), blooms(4)
            assert(g1.mana_bloom_green == 5 and g1.mana_bloom_blue == nil and g1.mana_bloom_violet == nil)
            assert(g2.mana_bloom_green == 2 and g2.mana_bloom_blue == 2)
            assert(g3.mana_bloom_green == nil and g3.mana_bloom_blue == 3 and g3.mana_bloom_violet == 1)
            assert(g4.mana_bloom_blue == 2 and g4.mana_bloom_violet == 2)
            assert(r:ResolveTier(4) == 3 and r:ResolveTier(1) == 1)
        ''')

    def test_lucky_rolls_add_the_grade_resonator_and_a_normal_monster_stone_once(self):
        h = harvest_harness(0)
        h.lua.execute('''
            local r = _ResourceNodeHarvestDomainLogic
            local party = {}
            local first = r:ApplyHarvestExtras({}, party, 'N1', 10, 2, 'mine:N1:1')
            assert(first.ok)
            assert(bag['mine:N1:1:resonator'].templateId == 'mana_resonator_mid')
            local stone = bag['mine:N1:1:skill-stone']
            assert(stone.templateId == 'skill_stone.slash' and stone.skillId == 'slash', 'grade-gated stones are left out')
            assert(bag['mine:N1:1:bloom:mana_bloom_green'].quantity == 3, 'a lucky roll rounds the share up')
            local again = r:ApplyHarvestExtras({}, party, 'N1', 10, 2, 'mine:N1:1')
            assert(again.ok and #again.added == 0, 'a retried stage adds nothing')
        ''')

    def test_unlucky_rolls_give_blooms_only(self):
        h = harvest_harness(9999)
        h.lua.execute('''
            local items = _ResourceNodeHarvestDomainLogic:BuildHarvestItems({}, 'N1', 4, 1, 'mine:N1:2')
            assert(#items == 1 and items[1].templateId == 'mana_bloom_green' and items[1].quantity == 2)
        ''')


if __name__ == '__main__':
    unittest.main()
