import copy
import csv
import io
import json
import unittest
from pathlib import Path

from tools.msw.balance.power_balance_publish import csv_encode, csv_decode, describe_monster, merge_csv, merge_master


ROOT = Path(__file__).resolve().parents[4]


class NumericalMergeTests(unittest.TestCase):
    def test_all_authored_monster_parameter_descriptions_render(self):
        rows = json.loads((ROOT / "master/monster_skills.json").read_text(encoding="utf-8"))
        for row in rows:
            with self.subTest(skill=row["skillId"]):
                text = describe_monster(row["parameters"], row["kind"])
                self.assertTrue(text)
                self.assertNotIn("None", text)

    def test_unique_visual_edits_survive_numeric_merge_and_conflict_is_rejected(self):
        path = ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv"
        raw = path.read_bytes()
        headers, rows = csv_decode(raw)
        original = copy.deepcopy(rows[0])
        parameters = json.loads(original["parametersJson"])
        parameters["healHpBp"] += 1
        candidate = {**original, "parametersJson": json.dumps(parameters)}
        fit = {"target": {"id": original["stageSkillId"], "kind": "unique", "row": original}, "row": candidate}
        rows[0]["iconRuid"] = "f" * 32
        changed = csv_encode(headers, rows, raw)
        output, changes = merge_csv(changed, [fit], "unique")
        merged = csv_decode(output)[1][0]
        self.assertEqual(merged["iconRuid"], "f" * 32)
        self.assertEqual(json.loads(merged["parametersJson"]), parameters)
        self.assertEqual(len(changes), 1)
        parameters["healHpBp"] += 1
        rows[0]["parametersJson"] = json.dumps(parameters)
        with self.assertRaises(ValueError):
            merge_csv(csv_encode(headers, rows, raw), [fit], "unique")

    def test_monster_visual_fields_and_ids_survive(self):
        rows = json.loads((ROOT / "master/monster_skills.json").read_text(encoding="utf-8"))
        original = copy.deepcopy(rows[0])
        parameters = copy.deepcopy(original["parameters"])
        parameters["coefficientBp"] += 1
        fit = {"target": {"id": original["skillId"], "kind": "slot", "row": {
                 "parametersJson": json.dumps(original["parameters"]), "description": original["description"]}},
               "row": {"parametersJson": json.dumps(parameters)}}
        rows[0]["iconRuid"] = "e" * 32
        output, changes = merge_master(json.dumps(rows).encode(), [fit])
        merged = json.loads(output)
        self.assertEqual(merged[0]["iconRuid"], "e" * 32)
        self.assertEqual(merged[0]["parameters"], parameters)
        self.assertEqual([r["skillId"] for r in rows], [r["skillId"] for r in merged])
        self.assertEqual(rows[1:], merged[1:])
        self.assertEqual({change["field"] for change in changes}, {"parameters", "description"})
        self.assertEqual(merged[0]["description"], describe_monster(parameters, original["kind"]))
        rows[0]["description"] = "Concurrent authored description must survive unless explicitly reconciled."
        with self.assertRaisesRegex(ValueError, "Concurrent description conflict"):
            merge_master(json.dumps(rows).encode(), [fit])


if __name__ == "__main__":
    unittest.main()
