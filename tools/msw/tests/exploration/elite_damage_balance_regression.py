"""Ordinary elite tuning, invasion isolation and frozen encounter compatibility.

Runs production mLua with dataset/JSON ports; this is not Maker verification.
"""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.dungeon_combat_bench import DungeonBenchHost
from tools.msw.balance.monster_attrition_balance import definition_signature

RULE = "DUNGEON_ELITE_ENTRY_DAMAGE_DONE_BP_JSON"


class EliteDamageBalance(unittest.TestCase):
    def host(self, raw=None):
        overrides = {} if raw is None else {"CombatRuntimeRuleData": {RULE: {"stringValue": raw}}}
        return DungeonBenchHost(ROOT, cell_overrides=overrides)

    def encounter(self, host, dungeon, role="ELITE", eroded=False):
        return host.plain(host.call("DungeonCombatCatalogLogic", "BuildDungeonCombatEncounter",
                                   dungeon["dungeon_id"], role, 3175532,
                                   dungeon["grade_order"], dungeon["theme"], "", eroded))

    def test_published_parameters_match_the_measured_balance_record(self):
        host = self.host()
        row = next(r for r in host.rows("CombatRuntimeRuleData") if r["ruleId"] == RULE)
        record = json.loads((ROOT / "SimulationReports/monster-balance-current/elite_damage_calibration.json")
                            .read_text(encoding="utf-8"))
        self.assertEqual(json.loads(row["stringValue"]),
                         {d["dungeonId"]: d["outgoingDamageBp"] for d in record["dungeons"]})
        self.assertEqual(record["targetMeanHpLoss"], 0.65)
        previous = record["previousCalibration"]["outgoingDamageByDungeon"]
        for dungeon in record["dungeons"]:
            self.assertGreater(dungeon["outgoingDamageBp"], previous[dungeon["dungeonId"]])
        self.assertEqual(record["validation"]["battles"], 20 * 128)
        for dungeon in record["dungeons"]:
            self.assertLessEqual(abs(dungeon["validationMeanHpLoss"] - record["targetMeanHpLoss"]),
                                 record["validationTolerance"])

    def test_all_authored_dungeons_apply_their_own_elite_damage(self):
        host = self.host()
        rows = {r["ruleId"]: r for r in host.rows("CombatRuntimeRuleData")}
        values = json.loads(rows[RULE]["stringValue"])
        self.assertEqual(set(values), {d["dungeon_id"] for d in host.dungeons()})
        for dungeon in host.dungeons():
            with self.subTest(dungeon=dungeon["dungeon_id"]):
                encounter = self.encounter(host, dungeon)
                self.assertEqual(len(encounter["monsters"]), 2)
                for monster in encounter["monsters"]:
                    self.assertEqual(monster["entryDamageDoneBp"], values[dungeon["dungeon_id"]])
                    self.assertEqual(monster["entryDamageTakenBp"], 10000)
                for role in ("NORMAL", "BOSS"):
                    for monster in self.encounter(host, dungeon, role)["monsters"]:
                        self.assertNotIn("entryDamageDoneBp", monster)
                        self.assertNotIn("entryDamageTakenBp", monster)
        host.verify()

    def test_invasion_elites_keep_the_existing_independent_balance(self):
        host = self.host()
        for dungeon in host.dungeons():
            with self.subTest(dungeon=dungeon["dungeon_id"]):
                encounter = self.encounter(host, dungeon, eroded=True)
                self.assertEqual(len(encounter["monsters"]), 2)
                for monster in encounter["monsters"]:
                    self.assertEqual(monster["entryDamageDoneBp"], 5000)
                    self.assertEqual(monster["entryDamageTakenBp"], 15000)
        host.verify()

    def test_published_frozen_encounter_keeps_its_saved_multipliers(self):
        host = self.host()
        fixture = ROOT / "tools/msw/fixtures/elite_damage_frozen_encounter.json"
        encounter = json.loads(fixture.read_text(encoding="utf-8"))["encounter"]
        saved = json.dumps(encounter, sort_keys=True)
        restored = json.loads(saved)
        units = host.plain(host.call("HeadlessCombatUnitTargetLogic", "BuildUnits", [], restored))
        self.assertEqual(len(units), 2)
        for unit in units:
            self.assertEqual(unit["entryDamageDoneBp"], 5000)
            self.assertEqual(unit["entryDamageTakenBp"], 15000)
        self.assertEqual(json.dumps(restored, sort_keys=True), saved)
        # Earlier stored specifications without these optional fields stay neutral.
        earlier = copy.deepcopy(restored)
        for monster in earlier["monsters"]:
            monster.pop("entryDamageDoneBp")
            monster.pop("entryDamageTakenBp")
        units = host.plain(host.call("HeadlessCombatUnitTargetLogic", "BuildUnits", [], earlier))
        for unit in units:
            self.assertEqual(unit["entryDamageDoneBp"], 10000)
            self.assertEqual(unit["entryDamageTakenBp"], 10000)
        # Already-saved ordinary encounters retain the previous 50%-loss calibration.
        record = json.loads((ROOT / "SimulationReports/monster-balance-current/elite_damage_calibration.json")
                            .read_text(encoding="utf-8"))
        for outgoing in set(record["previousCalibration"]["outgoingDamageByDungeon"].values()):
            frozen = copy.deepcopy(restored)
            for monster in frozen["monsters"]:
                monster["entryDamageDoneBp"] = outgoing
                monster["entryDamageTakenBp"] = 10000
            encoded = json.dumps(frozen, sort_keys=True)
            reloaded = json.loads(encoded)
            units = host.plain(host.call("HeadlessCombatUnitTargetLogic", "BuildUnits", [], reloaded))
            for unit in units:
                self.assertEqual(unit["entryDamageDoneBp"], outgoing)
                self.assertEqual(unit["entryDamageTakenBp"], 10000)
            self.assertEqual(json.dumps(reloaded, sort_keys=True), encoded)
        host.verify()

    def test_damage_tuning_changes_no_shared_monster_stats(self):
        baseline = self.host(json.dumps({"DUN_LOW_FOREST": 10000}))
        candidate = self.host(json.dumps({"DUN_LOW_FOREST": 18000}))
        dungeon = next(d for d in baseline.dungeons() if d["dungeon_id"] == "DUN_LOW_FOREST")
        before = self.encounter(baseline, dungeon)
        after = self.encounter(candidate, dungeon)
        for old, new in zip(before["monsters"], after["monsters"]):
            self.assertEqual(old.pop("entryDamageDoneBp"), 10000)
            self.assertEqual(new.pop("entryDamageDoneBp"), 18000)
        self.assertEqual(before, after)
        baseline.verify()
        candidate.verify()

    def test_invalid_tuning_is_rejected_before_catalog_publication(self):
        invalid = ["not json", "{}", "[]", '[10000]', '{"UNKNOWN":10000}']
        invalid += [json.dumps({"DUN_LOW_FOREST": value}) for value in
                    (0, -1, 50001, 10000.5, "10000", None, True)]
        for raw in invalid:
            with self.subTest(raw=raw):
                host = self.host(raw)
                self.assertFalse(host.call("CombatRuntimeCatalogLogic", "EnsureLoaded"))
                catalog = host.load("CombatRuntimeCatalogLogic")
                self.assertFalse(catalog.IsReady)
                self.assertIsNone(catalog.EliteDamageDoneByDungeon)

    def test_elite_tuning_invalidates_the_boss_yardstick_measurement(self):
        host = self.host()
        rows = host.rows("CombatRuntimeRuleData")
        changed = copy.deepcopy(rows)
        row = next(row for row in changed if row["ruleId"] == RULE)
        values = json.loads(row["stringValue"])
        values["DUN_LOW_FOREST"] += 25
        row["stringValue"] = json.dumps(values)
        for stage in ("normal", "boss"):
            before = definition_signature(ROOT, "DUN_LOW_FOREST", stage, rule_rows=rows)
            after = definition_signature(ROOT, "DUN_LOW_FOREST", stage, rule_rows=changed)
            self.assertEqual(before == after, stage == "normal")


if __name__ == "__main__":
    unittest.main()
