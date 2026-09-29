"""Run the authored activity XP and settlement methods against current CSV data."""
import csv
import json
import unittest
import tempfile
from types import SimpleNamespace
from pathlib import Path

from tools.msw.mlua_test_harness import create_harness
from tools.msw.balance.good_player_model import estimate_safe_xp
from tools.msw.balance.good_player_model import build_reference_rows
from tools.msw.balance.catalog_snapshot import InputError

ROOT = Path(__file__).resolve().parents[4]


class ActivityExperienceTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.xp = self.h.load_class("DungeonExperienceLogic")
        self.settlement = self.h.load_class("SettlementLogic", {"ComputeCargoExperience"})
        self.rules = self.h.load_class("DungeonExplorationRulesLogic", {"HashDeterministic"})
        self.h.load_class("DeterministicRandomLogic")
        self.support = self.h.load_class("ResourceEconomyCatalogSupportLogic")
        self.economy = self.h.load_class("ResourceEconomyCatalogLogic", {"ResolveSettlementContributionRateBp"})
        rows = self.rows("SettlementProgressionGradeData")
        ds = self.lua.table_from({"GetCell": lambda _, row, key: rows[int(row)-1].get(key, ""),
                                  "GetRowCount": lambda _: len(rows)})
        self.lua.globals()._HttpService = self.lua.table_from({"JSONDecode": lambda _, s: self.t(json.loads(s))})
        parsed = self.support.SupportLoadSettlementGrades(self.support, ds)
        self.assertTrue(parsed["ok"])
        self.grades, self.aliases = parsed["grades"], parsed["aliases"]
        self.economy.NormalizeSettlementGrade = lambda _, grade: self.aliases[grade.upper()] or "LOW"
        self.economy.GetSettlementGrade = lambda _, grade: self.grades[self.aliases[grade.upper()] or "LOW"]
        rules = {r["ruleId"]: json.loads(r["jsonValue"]) for r in self.rows("SettlementRuleData") if r["jsonValue"]}
        self.economy.GetSettlementJson = lambda _, key: self.t(rules[key])
        self.monsters = {r["monsterId"]: {"monsterKind": r["monsterKind"], "experienceByGrade": {
            g: int(r["experience"+g]) for g in ("LOW", "MID", "HIGH", "TOP")}} for r in self.rows("MonsterFullData")}
        self.lua.globals()._DungeonContentRepositoryLogic = self.t({"GetMonsterDefinition":
            lambda _, key: self.t(self.monsters[key])})
        self.run = self.t({"seed": 11, "dungeonGrade": "LOWER", "environment": {}})
        self.party = self.t({"partyId": "P01"})

    def t(self, value):
        return self.lua.table_from(value, recursive=True)

    def rows(self, name):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / (name+".csv")).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def test_monster_species_grade_partial_defeat_and_replay(self):
        battle = self.t({"winner": "MONSTER", "defeatedMonsterIds": ["mon_slime", "mon_orange_mushroom", "mon_slime", "boss_mix_golem"]})
        pending = self.t({"battleKey": "real-battle-1"})
        expected = 2*self.monsters["mon_slime"]["experienceByGrade"]["LOW"] + self.monsters["mon_orange_mushroom"]["experienceByGrade"]["LOW"]
        self.assertEqual(self.xp.RecordMonsterBattle(self.xp, self.run, self.party, battle, pending), expected)
        self.assertEqual(self.xp.RecordMonsterBattle(self.xp, self.run, self.party, battle, pending), 0)
        self.run["dungeonGrade"] = "HIGHEST"
        pending["battleKey"] = "real-battle-2"
        self.assertGreater(self.xp.RecordMonsterBattle(self.xp, self.run, self.party, battle, pending), expected)

    def test_mining_score_cap_and_grade_distribution_and_no_chest_xp(self):
        activity = self.t({"siteKind": "ORE", "nodeId": "N03", "stage": 1})
        low = self.xp.RecordMining(self.xp, self.run, self.party, activity, 0)
        perfect = self.xp.RecordMining(self.xp, self.run, self.t({}), activity, 100000)
        self.assertGreaterEqual(low, 30)
        self.assertLessEqual(low, 50)
        self.assertEqual(perfect, low*12000//10000)
        self.assertEqual(self.xp.RecordMining(self.xp, self.run, self.party, activity, 100), 0)
        self.run["dungeonGrade"] = "TOP"
        high = self.xp.RecordMining(self.xp, self.run, self.t({}), activity, 0)
        self.assertGreaterEqual(high, 800)
        activity["siteKind"] = "SEALED_CHEST"
        self.assertEqual(self.xp.RecordMining(self.xp, self.run, self.t({}), activity, 100), 0)

    def test_all_bosses_accumulate_once_with_contribution(self):
        normal = self.xp.RecordBoss(self.xp, self.run, self.party, "STANDARD", 10000)
        self.assertEqual(normal, 180)
        self.assertEqual(self.xp.RecordBoss(self.xp, self.run, self.party, "EMPOWERED", 10000), 0)
        hidden = self.xp.RecordBoss(self.xp, self.run, self.party, "HIDDEN", 10000)
        dimensional = self.xp.RecordBoss(self.xp, self.run, self.party, "DIMENSIONAL", 10000)
        self.assertEqual(self.party["dungeonExperience"]["total"], 180+420+1200)
        partial = self.xp.RecordBoss(self.xp, self.run, self.t({}), "STANDARD", 1000)
        self.assertEqual(partial, 108)
        self.assertEqual(self.xp.RecordBoss(self.xp, self.run, self.t({}), "STANDARD", 999), 0)

    def test_retention_applied_once_and_loot_never_changes_experience(self):
        self.xp.Accumulate(self.xp, self.run, self.party, "monster", "test", 101)
        for bp, expected in ((10000,101),(5000,50),(3000,30),(0,0)):
            cargo = self.t({"retainedBp": bp, "walletRewards": {"low_mana_stone": 999999},
                            "items": [{"kind":"EQUIPMENT","experienceValue":999999}]})
            self.assertEqual(self.settlement.ComputeCargoExperience(self.settlement,self.run,cargo,self.party),expected)
        self.party["exitCause"] = "ABANDON_RUN"
        self.assertEqual(self.xp.BuildSettlementReceipt(self.xp,self.party,10000)["granted"],0)

    def test_missing_legacy_ledger_does_not_reconstruct_loot_experience(self):
        self.party["recoveredResources"] = self.t({"low_mana_stone": 123})
        self.assertEqual(self.xp.BuildSettlementReceipt(self.xp,self.party,10000)["granted"],0)

    def test_ledger_working_copy_preserves_receipts_and_prevents_replay(self):
        self.xp.Accumulate(self.xp,self.run,self.party,"mining","mining:N03:1",123)
        # A copied UoW must keep both the accumulated amount and the duplicate fence.
        cloned = self.lua.eval('function(p) return copy(p) end')(self.party)
        self.assertEqual(cloned["dungeonExperience"]["total"],123)
        self.assertEqual(self.xp.Accumulate(self.xp,self.run,cloned,"mining","mining:N03:1",123),0)

    def test_analyzer_uses_receipt_and_ignores_arbitrary_loot(self):
        terminal = {"expPerCharacter":30,"xpCargoSources":{"experienceSettlement":{
            "ruleVersion":"dungeon-activity-xp-v1","accumulated":101,"granted":30,"retainedBp":3000,
            "monster":51,"mining":30,"boss":20},"items":[{"experienceValue":99999}]}}
        result=estimate_safe_xp(terminal,resource_weights={},equipment_exp=[],grade_exp={})
        self.assertEqual(result["safe_exit_xp"],101)

    def test_reference_from_different_rules_cannot_drive_new_projection(self):
        snapshot = SimpleNamespace(snapshot_id="new-rules", rows=self.rows)
        with tempfile.TemporaryDirectory(prefix="xp-reference-") as folder:
            path = Path(folder)
            (path / "cohort_manifest.json").write_text(json.dumps({"contract": {"snapshot_id": "old-rules"}}))
            with self.assertRaises(InputError):
                build_reference_rows(snapshot, path, .8)

    def test_catalog_rejects_inverted_range_and_more_than_twenty_percent_bonus(self):
        for field, value in (("miningExpMin", "51"), ("miningExpMaxBonusBp", "2001")):
            rows = self.rows("SettlementProgressionGradeData")
            rows[0][field] = value
            ds = self.lua.table_from({"GetCell": lambda _, row, key: rows[int(row)-1].get(key, ""),
                                      "GetRowCount": lambda _: len(rows)})
            result = self.support.SupportLoadSettlementGrades(self.support, ds)
            self.assertFalse(result["ok"])


if __name__ == "__main__":
    unittest.main()
