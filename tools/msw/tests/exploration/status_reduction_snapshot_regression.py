"""Draft focused fixture for the snapshot status-duration total.

Runs actual snapshot -> combat unit -> status application. No Maker or full battle run.
Requires the status-total repair in CharacterDataSupportLogic.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class StatusReductionSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.bp = self.h.call("CombatDefinitionRepositoryLogic", "GetCombatInteger", "BASIS_POINTS")
        self.cap = self.h.call("CombatDefinitionRepositoryLogic", "GetCombatInteger", "STATUS_REDUCTION_CAP_BP")
        self.per_sense = self.h.call("CombatRuntimeCatalogLogic", "GetInteger", "SENSE_STATUS_MULTIPLIER")

    def tearDown(self):
        self.h.verify()

    def snapshot(self, armor=None):
        build = base_build("physical", 10)
        if armor is not None:
            build["equipment"]["armor"] = armor
        return self.h.snapshot(build)

    def battle(self, snapshot):
        published = self.h.plain(self.h.call("AsyncSnapshotLogic", "ProjectPublicCombatant", snapshot, 1))
        restored = json.loads(json.dumps(published))
        encounter = self.h.call("ManualExplorationEncounterDomainLogic", "BuildRivalCombatEncounter", [restored])
        state = self.h.call("HeadlessCombatLogic", "InitializeBattleState", [snapshot], encounter, 77)
        self.assertIsNotNone(state)
        self.assertFalse(state.invalid)
        return state, published

    def assert_status_duration(self, state, expected_bp):
        # Actual initialization performs snapshot -> BuildPartyUnitEntry for both teams.
        for index in (1, 2):
            target = state.units[index]
            source = state.units[3 - index]
            self.assertEqual(target.statusReductionBp, expected_bp)
            self.h.call("CombatStatusLogic", "ApplyStatus", source, target,
                        dict(statusId="STUN", durationTicks=10000, magnitudeBp=0),
                        state.cues, 7, self.bp)
            duration = self.h.call("CombatFormulaLogic", "MulBp", 10000, self.bp - expected_bp)
            self.assertEqual(target.statuses["STUN"].expireTick, 7 + max(1, duration))

    def test_real_inventory_snapshot_and_status_duration_include_sense_and_armor_once(self):
        plain = self.snapshot()
        geared = self.snapshot("ar_recruit_mail")
        self.assertEqual(plain["stats"]["sense"], 10)
        self.assertEqual(geared["equipmentBonuses"]["statusReductionBp"], 587)
        expected_plain = 10 * self.per_sense
        expected_geared = expected_plain + 587
        self.assertEqual(plain["statusReductionBp"], expected_plain)
        self.assertEqual(geared["statusReductionBp"], expected_geared)
        for snapshot, expected in ((plain, expected_plain), (geared, expected_geared)):
            before = copy.deepcopy(snapshot)
            state, published = self.battle(snapshot)
            self.assertEqual(published["statusReductionBp"], expected)
            self.assert_status_duration(state, expected)
            self.assertEqual(snapshot, before)

    def test_existing_explicit_override_and_absent_legacy_field_are_preserved(self):
        original = self.snapshot("ar_recruit_mail")
        for value in (0, 1234, self.cap):
            snapshot = copy.deepcopy(original)
            snapshot["statusReductionBp"] = value
            state, published = self.battle(snapshot)
            self.assertEqual(published["statusReductionBp"], value)
            self.assert_status_duration(state, value)
        legacy = copy.deepcopy(original)
        legacy.pop("statusReductionBp")
        state, published = self.battle(legacy)
        self.assertNotIn("statusReductionBp", published)
        self.assert_status_duration(state, legacy["stats"]["sense"] * self.per_sense + 587)

    def test_real_finalizer_keeps_passive_bonus_and_caps_the_total(self):
        # Controlled legacy passive input exercises the authored passive aggregation;
        # current CharacterDomain normalization need not admit this retired slot ID.
        equipment = self.snapshot("ar_recruit_mail")["equipmentBonuses"]
        skill = self.h.call("CombatSkillCatalogLogic", "LookupSlotSkill", "skill_detox_method")
        self.assertIsNotNone(skill)
        self.assertEqual(skill.kind, "PASSIVE")
        character = dict(level=20, personalityTag="")
        raw = dict(stats=dict.fromkeys(("str", "agi", "int", "vit", "sense", "luck"), 10),
                   equipmentBonuses=equipment, uniqueSkillId="", skillSlots={}, skillMastery={})
        finalized = self.h.plain(self.h.call("CharacterDataSupportLogic", "FinalizeCombatantCombatStats",
                               character, raw, equipment, ["skill_detox_method"], 1000, self.bp, self.bp))
        self.assertIn("skill_detox_method", finalized["appliedPassiveSkillIds"])
        self.assertEqual(finalized["statusReductionBp"], 1500 + 10 * self.per_sense + 587)
        raw["statusReductionBp"] = self.cap
        capped = self.h.plain(self.h.call("CharacterDataSupportLogic", "FinalizeCombatantCombatStats",
                            character, raw, equipment, [], 1000, self.bp, self.bp))
        self.assertEqual(capped["statusReductionBp"], self.cap)


if __name__ == "__main__":
    unittest.main()
