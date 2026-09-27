"""Production checks for numeric grade balancing, separate from win-rate evidence.

The controlled fixture checks the health trigger and once-per-battle semantics.
No changed skill is allowed to acquire a new utility credit or to bypass normal
catalog limits just because a target population score is difficult to reach.
"""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from tools.msw.balance.power_calibration_host import CalibrationHost
from tools.msw.balance.power_simulator import base_build

ROOT = Path(__file__).resolve().parents[4]


class SkillGradeEffectTests(unittest.TestCase):
    def setUp(self):
        self.host = CalibrationHost(ROOT)

    def tearDown(self):
        self.host.verify()

    def test_low_health_heal_and_shield_use_authored_amounts_only_once(self):
        for identifier in ("skill_monster_mon_fire_pyrope", "skill_monster_invader_g4_scout"):
            with self.subTest(skill=identifier):
                build = base_build("physical", 20)
                build["character"]["skillSlots"]["slot1"] = identifier
                self.host.lua.globals().gradeSnapshot = self.host.table(
                    self.host.freeze(build, omit_unique=True))
                self.host.lua.globals().gradeSkillId = identifier
                result = self.host.lua.execute('''
                    local state = _HeadlessCombatLogic:InitializeBattleState(
                        {gradeSnapshot}, {kind="RIVAL",monsters={}}, 282701)
                    assert(state ~= nil and not state.invalid)
                    local unit = state.units[1]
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
                    _MonsterSkillCombatLogic:Tick(state.units, cues, 1, state.rng)
                    local gained = unit.hp - start
                    local shield = 0
                    for _, entry in ipairs(unit.shieldStacks or {}) do
                        shield = shield + entry.amount
                    end
                    local firstCues = #cues
                    unit.hp = start
                    _MonsterSkillCombatLogic:Tick(state.units, cues, 2, state.rng)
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
        master = json.loads((ROOT / "master/monster_skills.json").read_text(encoding="utf-8"))
        rows = {r["skillId"]: r for r in self.host.rows("MonsterSkillData")}
        self.assertEqual({r["skillId"] for r in master}, set(rows))
        for definition in master:
            identifier = definition["skillId"]
            with self.subTest(skill=identifier):
                row = rows[identifier]
                self.assertEqual(definition["parameters"], json.loads(row["parametersJson"]))
                self.assertEqual(definition["description"], row["description"])
                actual = self.host.call("MonsterSkillCatalogLogic", "Get", identifier)
                self.assertIsNotNone(actual)
                self.assertEqual(actual.grade, definition["grade"])
                self.assertEqual(self.host.plain(actual.parameters), definition["parameters"])

    def test_rebalanced_passive_mastery_keeps_caps_triggers_and_catalog_immutable(self):
        for identifier in ("skill_monster_mon_fire_pyrope", "skill_monster_invader_g4_scout"):
            rule = self.host.call("MonsterSkillCatalogLogic", "Get", identifier)
            parameters = self.host.plain(rule.parameters)
            effect = {"op": "MONSTER_PASSIVE", "parameters": parameters}
            before = json.dumps(effect, sort_keys=True)
            for level in range(1, 11):
                with self.subTest(skill=identifier, mastery=level):
                    rate = self.host.call("SkillMasteryScalingLogic", "GetPowerBp", level)
                    scaled = self.host.plain(self.host.call(
                        "SkillMasteryScalingLogic", "ScaleMonsterPassive", effect, level))["parameters"]
                    for key, cap in (("healBp", 5000), ("shieldBp", 3000)):
                        expected = min(cap, int(parameters[key] * rate / 10000 + .5))
                        self.assertEqual(scaled[key], expected)
                    for key in ("passive", "thresholdBp", "durationSec", "intervalSec"):
                        self.assertEqual(scaled[key], parameters[key])
                    self.assertEqual(json.dumps(effect, sort_keys=True), before)
            self.assertEqual(self.host.plain(self.host.call(
                "MonsterSkillCatalogLogic", "Get", identifier).parameters), parameters)


if __name__ == "__main__":
    unittest.main(verbosity=2)
