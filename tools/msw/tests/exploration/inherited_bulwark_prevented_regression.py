"""Inherited bulwark stages must store their own prevented damage.

The resolver and AfterHit are production Lua. Expected amounts are recomputed
from the authored half-up formula and the fixed hit/crit rolls, using current authored CSV parameters, independently of the prevented map under test.
"""
from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

import combat_evolution_deadline_regression as evolution_tests


BASIS = 10000
HALF_UP = 5000
REDUCTION_CAP = 8000
VARIANCE_MIN = 9000
VARIANCE_RANGE = 2001


def mul_bp(value, bp):
    if value <= 0 or bp <= 0:
        return 0
    return (value * bp + HALF_UP) // BASIS


def resolve_damage(offense, reduction, *, damage_type="PHYSICAL", coefficient=BASIS, flat=0,
                   hit_roll=5000, crit_roll=5000, dodge=0, crit_bp=0, crit_damage=15000):
    dodge_cap = 3000
    raw_dodge = max(0, min(dodge_cap, dodge))
    if hit_roll < raw_dodge:
        return {"hit": False, "critical": False, "amount": 0}
    if damage_type == "PHYSICAL":
        offense = mul_bp(offense, BASIS)
    scaled = mul_bp(offense, coefficient) + flat
    mitigated = max(1, scaled)
    if damage_type == "TRUE":
        reduction = 0
    reduction = max(0, min(REDUCTION_CAP, reduction))
    mitigated = max(1, mul_bp(mitigated, BASIS - reduction))
    amount = mul_bp(mitigated, BASIS)
    variance = VARIANCE_MIN + ((abs(hit_roll) * 31 + abs(crit_roll) * 17) % VARIANCE_RANGE)
    amount = mul_bp(amount, variance)
    critical = crit_roll < crit_bp
    if critical:
        amount = mul_bp(amount, crit_damage)
    return {"hit": True, "critical": critical, "amount": max(1, amount)}


def store_gain(prevented, store_bp, base_hp, cap_bp, existing=0):
    cap = base_hp * cap_bp // BASIS
    return min(cap, existing + prevented * store_bp // BASIS)


class InheritedBulwarkPreventedRegression(unittest.TestCase):
    def setUp(self):
        evolution_tests.CombatEvolutionDeadlineRegression.setUp(self)
        catalog = Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv"
        with catalog.open(encoding="utf-8-sig", newline="") as stream:
            self.rules = {row["stageSkillId"]: json.loads(row["parametersJson"])
                          for row in csv.DictReader(stream) if row["familyId"] == "bulwark"}
        self.lua.execute("""
            _HeadlessCombatResultLogic.NextRandom = function(self, rng)
                rng.drawIndex = (rng.drawIndex or 0) + 1
                rollCursor = (rollCursor or 0) + 1
                return rollValue or 5000
            end

            function stageById(unit, skillId)
                for _, state in ipairs(unit.evolutions) do
                    if state.rule.stageSkillId == skillId then return state end
                end
                return nil
            end

            function armDefender(nativeId, inheritedIds, hp)
                setupDuel('PARTY', hp or 10000)
                rollCursor = 0
                lastPrevented = nil
                rollValue = 5000
                second.uniqueSkillId = nativeId
                second.uniqueSkillLevel = 1
                second.inheritedUniqueSkillIds = inheritedIds or {}
                assert(_UniqueSkillEvolutionCombatLogic:Initialize(second))
                first.resolvingSkill = first.basicSkill
                second.basicSkill = first.basicSkill
            end

            function strike(damageType)
                local before = rng.drawIndex
                local effect = {kind='DAMAGE', damageType=damageType or 'PHYSICAL', coefficientBp=10000}
                _HeadlessCombatEffectLogic:ApplyDamageKindEffect(first, second, effect,
                    units, projectiles, cues, 1, rng, 10000)
                drawDelta = rng.drawIndex - before
            end

            function snapshot()
                local stages = {}
                for _, state in ipairs(second.evolutions) do
                    table.insert(stages, {id=state.rule.stageSkillId, family=state.rule.family,
                        stored=state.stored, reductionBp=state.reductionBp or 0,
                        storeBp=state.rule.parameters.storeBp, storeCapBp=state.rule.parameters.storeCapBp,
                        baseHp=state.baseHp})
                end
                local damage = {}
                for _, cue in ipairs(cues) do
                    if cue.type == 'DAMAGE' or cue.type == 'MISS' then
                        table.insert(damage, {type=cue.type, amount=cue.amount or 0, sourceId=cue.sourceId,
                            targetId=cue.targetId})
                    end
                end
                return _HttpService:JSONEncode({hp=second.hp, attackerHp=first.hp, reduction=second.physicalReductionBp or 0,
                    magicReduction=second.magicReductionBp or 0, drawDelta=drawDelta or 0, stages=stages, cues=damage,
                    prevented=lastPrevented})
            end

            local resolve = _CombatDamageCalculationLogic.ResolveDamageKindModifiers
            _CombatDamageCalculationLogic.ResolveDamageKindModifiers = function(self, source, target, effect, rng, basisPoints)
                local result = resolve(self, source, target, effect, rng, basisPoints)
                local prevented = result.evolutionPreventedByStage
                if prevented ~= nil and next(prevented) ~= nil then lastPrevented = prevented end
                return result
            end
        """)

    def hit(self, native, inherited=None, hp=10000, damage_type="PHYSICAL"):
        inherited = inherited or []
        self.lua.globals().armDefender(native, self.lua.table_from(inherited), hp)
        self.lua.globals().strike(damage_type)
        return json.loads(self.lua.globals().snapshot())

    def stage(self, result, skill_id):
        stage = next(row for row in result["stages"] if row["id"] == skill_id)
        rule = self.rules[skill_id]
        for field in ("reductionBp", "storeBp", "storeCapBp"):
            self.assertEqual(stage[field], rule[field])
        return stage

    def reduction(self, *stage_ids):
        return sum(self.rules[skill_id]["reductionBp"] for skill_id in stage_ids)

    def gain(self, skill_id, prevented, base_hp=10000):
        rule = self.rules[skill_id]
        return store_gain(prevented, rule["storeBp"], base_hp, rule["storeCapBp"])

    def test_formula_replica_matches_authored_resolver(self):
        payload = json.loads(self.lua.execute("""
            local attacker = {attack=100, magic=200, accuracyBp=0, criticalBp=0}
            local defender = {dodgeBp=0, physicalReductionBp=500, magicReductionBp=500}
            local effect = {damageType='PHYSICAL', coefficientBp=10000, flatDamage=0}
            local result = _CombatFormulaLogic:ResolveDamage(attacker, defender, effect, 5000, 5000)
            return _HttpService:JSONEncode({hit=result.hit, amount=result.amount, critical=result.critical==true})
        """))
        self.assertEqual(payload, {"hit": True, "critical": False, "amount": 103})
        self.assertEqual(resolve_damage(100, 500), {"hit": True, "critical": False, "amount": 103})

    def test_native_bulwark_stage_three_keeps_hp_store_and_spend(self):
        result = self.hit("unique_v2_bulwark_s3")
        dealt = resolve_damage(100, self.reduction("unique_v2_bulwark_s3"))
        prevented = resolve_damage(100, 0)["amount"] - dealt["amount"]
        bulwark = self.stage(result, "unique_v2_bulwark_s3")
        self.assertEqual(result["hp"], 10000 - dealt["amount"])
        self.assertGreater(prevented, 0)
        self.assertEqual(bulwark["stored"], store_gain(prevented, bulwark["storeBp"], bulwark["baseHp"], bulwark["storeCapBp"]))
        self.assertEqual(bulwark["stored"], self.gain("unique_v2_bulwark_s3", prevented))
        self.assertEqual(result["drawDelta"], 2)
        self.assertEqual(len([cue for cue in result["cues"] if cue["type"] == "DAMAGE"]), 2)
        stored = bulwark["stored"]
        self.lua.execute("""
            local before = second.evolutions[1].stored
            second.resolvingSkill = second.basicSkill
            local effect = {kind='DAMAGE', damageType='PHYSICAL', coefficientBp=10000}
            _HeadlessCombatEffectLogic:ApplyDamageKindEffect(second, first, effect,
                units, projectiles, cues, 2, rng, 10000)
            spent = before > 0 and second.evolutions[1].stored == 0
        """)
        self.assertGreater(stored, 0)
        self.assertTrue(self.lua.globals().spent)

    def test_inherited_bulwark_stores_the_same_marginal_prevention(self):
        native = self.hit("unique_v2_bulwark_s3")
        inherited = self.hit("unique_v2_vitality_s1", ["unique_v2_bulwark_s3"])
        swapped = self.hit("unique_v2_bulwark_s3", ["unique_v2_vitality_s1"])
        dealt = resolve_damage(100, self.reduction("unique_v2_bulwark_s3"))
        prevented = resolve_damage(100, 0)["amount"] - dealt["amount"]
        for result in (native, inherited, swapped):
            bulwark = self.stage(result, "unique_v2_bulwark_s3")
            self.assertEqual(result["hp"], 10000 - dealt["amount"])
            self.assertEqual(result["prevented"]["unique_v2_bulwark_s3"], prevented)
            self.assertEqual(bulwark["stored"], self.gain("unique_v2_bulwark_s3", prevented))
            self.assertEqual(result["drawDelta"], 2)

    def test_two_bulwark_stages_do_not_copy_the_first_contribution(self):
        result = self.hit("unique_v2_bulwark_s1", ["unique_v2_bulwark_s3"])
        reversed_order = self.hit("unique_v2_bulwark_s3", ["unique_v2_bulwark_s1"])
        ids = ("unique_v2_bulwark_s1", "unique_v2_bulwark_s3")
        reduction = self.reduction(*ids)
        actual = resolve_damage(100, reduction)["amount"]
        marginal = {skill_id: resolve_damage(100, reduction - self.reduction(skill_id))["amount"] - actual
                    for skill_id in ids}
        total = resolve_damage(100, 0)["amount"] - actual
        self.assertNotEqual(marginal[ids[0]], marginal[ids[1]], "stages must have distinct contributions")
        self.assertNotEqual(sum(marginal.values()), total, "marginal values must not split the total")
        for sample in (result, reversed_order):
            self.assertEqual(sample["hp"], 10000 - actual)
            self.assertEqual(sample["prevented"]["unique_v2_bulwark_s1"], marginal[ids[0]])
            self.assertEqual(sample["prevented"]["unique_v2_bulwark_s3"], marginal[ids[1]])
            self.assertEqual(self.stage(sample, "unique_v2_bulwark_s1")["stored"], 0)
            self.assertEqual(self.stage(sample, "unique_v2_bulwark_s3")["stored"], self.gain(ids[1], marginal[ids[1]]))
            self.assertEqual(sample["drawDelta"], 2)

    def test_direct_map_does_not_broadcast_the_legacy_number(self):
        self.lua.execute("""
            armDefender('unique_v2_bulwark_s1', {'unique_v2_bulwark_s3'}, 10000)
            local effect = {kind='DAMAGE', damageType='PHYSICAL', coefficientBp=10000}
            local preventedByStage = {unique_v2_bulwark_s1=1000, unique_v2_bulwark_s3=10}
            _UniqueSkillEvolutionCombatLogic:AfterHit(first, second, effect, units, cues, 1, rng, 50, 1000, preventedByStage)
            distinctStores = {stageById(second, 'unique_v2_bulwark_s1').stored,
                stageById(second, 'unique_v2_bulwark_s3').stored}
            armDefender('unique_v2_bulwark_s1', {'unique_v2_bulwark_s3'}, 10000)
            _UniqueSkillEvolutionCombatLogic:AfterHit(first, second, effect, units, cues, 1, rng, 50, 1000,
                {unique_v2_bulwark_s1=1000})
            missingStageStore = stageById(second, 'unique_v2_bulwark_s3').stored
            armDefender('unique_v2_bulwark_s3', {}, 10000)
            _UniqueSkillEvolutionCombatLogic:AfterHit(first, second, effect, units, cues, 1, rng, 50, 10, nil)
            legacyStore = stageById(second, 'unique_v2_bulwark_s3').stored
        """)
        self.assertEqual([value for _, value in self.lua.globals().distinctStores.items()], [0, 3])
        self.assertEqual(self.lua.globals().missingStageStore, 0)
        self.assertEqual(self.lua.globals().legacyStore, 3)

    def test_cap_boundary_does_not_invent_a_split_and_small_hits_store_nothing(self):
        self.lua.execute("""
            armDefender('unique_v2_bulwark_s1', {'unique_v2_bulwark_s3'}, 10000)
            second.physicalReductionBp = 7600 + second.physicalReductionBp
            second.magicReductionBp = 7600 + second.magicReductionBp
        """)
        self.lua.globals().strike("PHYSICAL")
        capped = json.loads(self.lua.globals().snapshot())
        self.assertEqual(capped["prevented"]["unique_v2_bulwark_s1"], 0)
        self.assertEqual(capped["prevented"]["unique_v2_bulwark_s3"], 0)
        self.assertEqual(self.stage(capped, "unique_v2_bulwark_s3")["stored"], 0)
        self.assertEqual(capped["hp"], 10000 - resolve_damage(100, 8000)["amount"])
        self.assertEqual(resolve_damage(100, 7600)["amount"] - resolve_damage(100, 8000)["amount"], 4)
        self.lua.globals().armDefender("unique_v2_bulwark_s3", self.lua.table_from([]), 10000)
        self.lua.execute("first.attack = 1")
        self.lua.globals().strike("PHYSICAL")
        small = json.loads(self.lua.globals().snapshot())
        self.assertEqual(resolve_damage(1, self.reduction("unique_v2_bulwark_s3"))["amount"], 1)
        self.assertEqual(resolve_damage(1, 0)["amount"], 1)
        self.assertEqual(small["hp"], 9999)
        self.assertEqual(self.stage(small, "unique_v2_bulwark_s3")["stored"], 0)

    def test_miss_magic_and_critical_follow_the_same_rolls(self):
        self.lua.execute("""
            armDefender('unique_v2_vitality_s1', {'unique_v2_bulwark_s3'}, 10000)
            second.dodgeBp = 3000
            rollCursor = 0
            rollValue = 0
        """)
        self.lua.globals().strike("PHYSICAL")
        missed = json.loads(self.lua.globals().snapshot())
        self.assertEqual(missed["hp"], 10000)
        self.assertEqual(self.stage(missed, "unique_v2_bulwark_s3")["stored"], 0)
        self.assertEqual([cue["type"] for cue in missed["cues"]], ["MISS"])
        self.assertEqual(missed["drawDelta"], 2)

        self.lua.globals().armDefender("unique_v2_vitality_s1", self.lua.table_from(["unique_v2_bulwark_s3"]), 10000)
        self.lua.execute("first.magic = 200; first.attack = 100; rollValue = 5000")
        self.lua.globals().strike("MAGICAL")
        magical = json.loads(self.lua.globals().snapshot())
        prevented = resolve_damage(200, 0)["amount"] - resolve_damage(200, self.reduction("unique_v2_bulwark_s3"))["amount"]
        self.assertEqual(magical["hp"], 10000 - resolve_damage(200, self.reduction("unique_v2_bulwark_s3"))["amount"])
        self.assertEqual(magical["prevented"]["unique_v2_bulwark_s3"], prevented)
        self.assertEqual(self.stage(magical, "unique_v2_bulwark_s3")["stored"], self.gain("unique_v2_bulwark_s3", prevented))

        self.lua.execute("""
            armDefender('unique_v2_vitality_s1', {'unique_v2_bulwark_s3'}, 10000)
            first.criticalBp = 10000
            first.attack = 100
        """)
        self.lua.globals().strike("PHYSICAL")
        critical = json.loads(self.lua.globals().snapshot())
        crit_prevented = resolve_damage(100, 0, crit_bp=10000)["amount"] - resolve_damage(100, self.reduction("unique_v2_bulwark_s3"), crit_bp=10000)["amount"]
        self.assertGreater(crit_prevented, 0)
        self.assertEqual(critical["hp"], 10000 - resolve_damage(100, self.reduction("unique_v2_bulwark_s3"), crit_bp=10000)["amount"])
        self.assertEqual(self.stage(critical, "unique_v2_bulwark_s3")["stored"], self.gain("unique_v2_bulwark_s3", crit_prevented))
        self.assertEqual(critical["drawDelta"], 2)

    def test_reflection_does_not_recurse_or_draw_extra_numbers(self):
        result = self.hit("unique_v2_bulwark_s2", ["unique_v2_bulwark_s3"])
        self.assertEqual(result["drawDelta"], 2)
        damage = [cue for cue in result["cues"] if cue["type"] == "DAMAGE"]
        self.assertEqual(len(damage), 3)
        self.assertLess(result["attackerHp"], 10000)
        self.assertEqual(self.stage(result, "unique_v2_bulwark_s2")["stored"], 0)
        prevented = (resolve_damage(100, self.reduction("unique_v2_bulwark_s2"))["amount"]
                     - resolve_damage(100, self.reduction("unique_v2_bulwark_s2", "unique_v2_bulwark_s3"))["amount"])
        self.assertEqual(self.stage(result, "unique_v2_bulwark_s3")["stored"], self.gain("unique_v2_bulwark_s3", prevented))


if __name__ == "__main__":
    unittest.main(verbosity=2)
