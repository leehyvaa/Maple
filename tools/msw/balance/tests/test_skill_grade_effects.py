"""Frozen passive grade inputs execute through V2, separate from win-rate evidence.

The controlled fixture checks the health trigger and once-per-battle semantics.
No changed skill is allowed to acquire a new utility credit or to bypass normal
catalog limits just because a target population score is difficult to reach.
"""
from __future__ import annotations

import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/exploration'))
from tools.msw.balance.power_host import PowerHost
from tools.msw.tests.exploration import monster_skill_regression as legacy


class SkillGradeEffectTests(unittest.TestCase):
    def setUp(self):
        # These IDs now have new authored V2 behaviors. The heal/guard contract
        # belongs to saved V1 parameters kept in the frozen regression corpus.
        fixture = legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals')
        fixture.setUp()
        self.h = fixture.h
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/SkillMasteryRuleData.csv').open(encoding='utf-8-sig') as stream:
            levels = {int(row['masteryLevel']): self.h.lua.table_from({
                key: int(row[key]) for key in ('powerBp', 'sensitiveBp')
            }) for row in csv.DictReader(stream)}
        self.h.lua.globals()._SkillGrowthRuleCatalogLogic.GetMasteryLevel = lambda _, level: levels.get(level)

    def call(self, owner, method, *args):
        obj = self.h.lua.globals()['_' + owner]
        values = [self.h.lua.table_from(arg, recursive=True) if isinstance(arg, (dict, list)) else arg for arg in args]
        return obj[method](obj, *values)

    def plain(self, value):
        codec = self.h.lua.globals()._HttpService
        return json.loads(codec.JSONEncode(codec, value))

    def test_low_health_heal_and_shield_use_authored_amounts_only_once(self):
        for identifier in ("skill_monster_mon_fire_pyrope", "skill_monster_invader_g4_scout"):
            with self.subTest(skill=identifier):
                self.h.lua.globals().gradeSkillId = identifier
                result = self.h.lua.execute('''
                    setup(string.sub(gradeSkillId,#'skill_monster_'+1))
                    local unit = a
                    local state = {units=units,rng={state=282701,drawIndex=0}}
                    local passive = nil
                    for _, candidate in ipairs(unit.monsterPassives or {}) do
                        if candidate.id == gradeSkillId then passive = candidate end
                    end
                    assert(passive ~= nil, "authored equipped passive is missing")
                    local p = passive.p
                    local expectedHeal = math.floor(unit.maxHp * p.healBp / 10000)
                    local start = math.max(1, math.min(
                        math.floor(unit.maxHp * p.thresholdBp / 10000),
                        unit.maxHp - expectedHeal - 1))
                    unit.hp = start
                    local cues = {}
                    _MonsterSkillV2CombatLogic:TickIncomingEffects(state.units, cues, 1, state.rng)
                    local gained = unit.hp - start
                    local shield = 0
                    for _, entry in ipairs(unit.shieldStacks or {}) do
                        shield = shield + entry.amount
                    end
                    local firstCues = #cues
                    unit.hp = start
                    _MonsterSkillV2CombatLogic:TickIncomingEffects(state.units, cues, 2, state.rng)
                    local secondShield = 0
                    for _, entry in ipairs(unit.shieldStacks or {}) do
                        secondShield = secondShield + entry.amount
                    end
                    return {gained=gained, expectedHeal=expectedHeal,
                        shield=shield, expectedShield=p.passive=="LOW_HEAL_SHIELD"
                            and math.floor(unit.maxHp*p.shieldBp/10000) or 0,
                        secondGain=unit.hp-start, secondShield=secondShield,
                        used=passive.used, extraCues=#cues-firstCues}
                ''')
                self.assertGreater(result["gained"], 0)
                self.assertEqual(result["gained"], result["expectedHeal"])
                self.assertEqual(result["shield"], result["expectedShield"])
                self.assertEqual(result["secondGain"], 0)
                self.assertEqual(result["secondShield"], result["shield"])
                self.assertEqual(result["extraCues"], 0)
                self.assertTrue(result["used"])

    def test_shared_master_and_runtime_have_identical_parameters_and_descriptions(self):
        host = PowerHost(ROOT)
        master = json.loads((ROOT / "master/monster_skills.json").read_text(encoding="utf-8"))
        rows = {r["skillId"]: r for r in host.rows("MonsterSkillData")}
        self.assertEqual({r["skillId"] for r in master}, set(rows))
        for definition in master:
            identifier = definition["skillId"]
            with self.subTest(skill=identifier):
                row = rows[identifier]
                self.assertEqual(definition["parameters"], json.loads(row["parametersJson"]))
                self.assertEqual(definition["description"], row["description"])
                actual = host.call("MonsterSkillCatalogLogic", "Get", identifier)
                self.assertIsNotNone(actual)
                self.assertEqual(actual.grade, definition["grade"])
                # Lua has one empty-table representation; convert both sides identically.
                self.assertEqual(host.plain(actual.parameters), host.plain(host.table(definition["parameters"])))
        host.verify()

    def test_rebalanced_passive_mastery_keeps_caps_triggers_and_catalog_immutable(self):
        for identifier in ("skill_monster_mon_fire_pyrope", "skill_monster_invader_g4_scout"):
            rule = self.call("MonsterSkillCatalogLogic", "Get", identifier)
            parameters = self.plain(rule.parameters)
            effect = {"op": "MONSTER_PASSIVE", "parameters": parameters}
            before = json.dumps(effect, sort_keys=True)
            for level in range(1, 11):
                with self.subTest(skill=identifier, mastery=level):
                    rate = self.call("SkillMasteryScalingLogic", "GetPowerBp", level)
                    scaled = self.plain(self.call(
                        "SkillMasteryScalingLogic", "ScaleMonsterPassive", effect, level))["parameters"]
                    for key, cap in (("healBp", 5000), ("shieldBp", 3000)):
                        expected = min(cap, int(parameters[key] * rate / 10000 + .5))
                        self.assertEqual(scaled[key], expected)
                    for key in ("passive", "thresholdBp", "durationSec", "intervalSec"):
                        self.assertEqual(scaled[key], parameters[key])
                    self.assertEqual(json.dumps(effect, sort_keys=True), before)
            self.assertEqual(self.plain(self.call(
                "MonsterSkillCatalogLogic", "Get", identifier).parameters), parameters)


if __name__ == "__main__":
    unittest.main(verbosity=2)
