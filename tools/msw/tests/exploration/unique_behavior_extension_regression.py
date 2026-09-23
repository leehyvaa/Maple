"""Existing 10x5 unique combat stays deterministic, and a new family can reuse it."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import combat_evolution_deadline_regression as evolution

FAMILIES = ["vitality", "bulwark", "flurry", "ignition", "frost", "lightning", "venom", "shadow", "gravity", "resonance"]
IDENTITY_CUE_KEYS = {"skillId", "familyId", "visualSkillId", "rootActionId"}
BASELINE = json.loads((Path(__file__).resolve().parents[2] / "fixtures/unique_behavior_14a6978f.json").read_text(encoding="utf-8"))


def behavior_view(observation):
    units = []
    for unit in observation["units"]:
        units.append({key: unit[key] for key in (
            "hp", "maxHp", "mp", "maxMp", "haste", "stealth", "weaken", "healReduction", "slow", "pressure")})
    cues = []
    for cue in observation["cues"]:
        cues.append({key: value for key, value in cue.items() if key not in IDENTITY_CUE_KEYS})
    return {"units": units, "cues": cues, "rngDrawIndex": observation["rngDrawIndex"]}


class UniqueBehaviorExtension(unittest.TestCase):
    def setUp(self):
        self.host = evolution.CombatEvolutionDeadlineRegression("test_vitality_delivers_all_five_regeneration_pulses_on_time")
        self.host.setUp()
        self.lua = self.host.lua
        self.run_checkpoint = self.host.run_checkpoint

    def test_all_fifty_shipped_stages_repeat_the_same_combat_result(self):
        modes = {"vitality": "cast", "bulwark": "cast", "flurry": "hit",
                 "ignition": "hit", "frost": "hit", "lightning": "hit",
                 "venom": "hit", "shadow": "mark", "gravity": "cast", "resonance": "hit"}
        for family in FAMILIES:
            for stage in range(1, 6):
                with self.subTest(family=family, stage=stage):
                    mode = "cast" if family == "shadow" and stage < 4 else modes[family]
                    first = self.run_checkpoint(family, stage, mode, 2, True)
                    second = self.run_checkpoint(family, stage, mode, 2, True)
                    self.assertEqual(behavior_view(first), behavior_view(second))
                    self.assertEqual(first["units"][0]["hp"], second["units"][0]["hp"])
                    self.assertEqual(first["rngDrawIndex"], second["rngDrawIndex"])
                    canonical = json.dumps(behavior_view(first), sort_keys=True, separators=(",", ":"))
                    self.assertEqual(hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                                     BASELINE["digests"][family][stage - 1])

    def test_reused_behavior_matches_vitality_and_keeps_a_separate_state(self):
        original = self.run_checkpoint("vitality", 1, "cast", 2, True)
        self.lua.execute("""
            local source = _UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality', 1)
            local rule = _HttpService:JSONDecode(_HttpService:JSONEncode(source))
            rule.family = 'fixturevitality'
            rule.id = 'fixturevitality'
            rule.stageSkillId = 'unique_v2_fixturevitality_s1'
            setupDuel('PARTY', 1000)
            visitedTicks = {}
            first.hp = 400
            second.hp, second.maxHp = 10000, 10000
            third = makeUnit('THIRD', 'MONSTER', 28, 3, 10000)
            table.insert(units, third)
            second.controlImmune, third.controlImmune = true, true
            first.evolutions = {}
            first.evolutionCastCursor = 1
            _UniqueSkillEvolutionCombatLogic:AddState(first, rule)
            first.evolution = first.evolutions[1]
            first.uniqueCombatRule = rule
            first.uniquePassive = rule.activationMode == 'PASSIVE'
            first.maxMp = 3
            first.mp = 0
            first.rangeCells = 3
            _UniqueSkillEvolutionCombatLogic:Cast(evolutionContext(0), second)
            _HeadlessCombatLogic.NormalMaxTicks = 2
            for _, unit in ipairs(units) do
                unit.state = 'STUNNED'
                unit.statuses.STUN = {id='STUN',expireTick=3,tickInterval=0,nextTick=3,amount=0,sourceId='checkpoint'}
            end
        """)
        self.lua.globals().advanceEvolution(2, True)
        reused = json.loads(self.lua.globals().evolutionObservation())
        self.assertEqual(behavior_view(original), behavior_view(reused))
        family_ids = [cue.get("familyId") for cue in reused["cues"] if cue.get("familyId")]
        self.assertIn("fixturevitality", family_ids)
        self.assertNotIn("vitality", family_ids)
        isolated = self.lua.eval("""function()
            local native = _UniqueSkillEvolutionCatalogLogic:Get('unique_v2_vitality', 1)
            local copy = _HttpService:JSONDecode(_HttpService:JSONEncode(native))
            copy.family = 'fixturevitality'
            copy.stageSkillId = 'unique_v2_fixturevitality_s1'
            setupDuel('PARTY', 1000)
            first.evolutions = {}
            _UniqueSkillEvolutionCombatLogic:AddState(first, native)
            _UniqueSkillEvolutionCombatLogic:AddState(first, copy)
            first.evolutions[1].cooldown = 40
            first.evolutions[1].owned[second.id] = {stacks = 2}
            local other = first.evolutions[2]
            return {first.evolutions[1].key, other.key, other.cooldown, other.owned[second.id] == nil,
                first.evolutions[1].rule.family, other.rule.behaviorKey}
        end""")()
        values = list(isolated.values())
        self.assertEqual(values[0], "unique_v2_vitality_s1")
        self.assertEqual(values[1], "unique_v2_fixturevitality_s1")
        self.assertEqual(values[2], 0)
        self.assertEqual(values[3], True)
        self.assertEqual(values[4], "vitality")
        self.assertEqual(values[5], "vitality")


if __name__ == "__main__":
    unittest.main(verbosity=2)
