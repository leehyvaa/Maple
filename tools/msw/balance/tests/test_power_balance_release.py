"""Publication/partition contracts; fabricated rows here are NOT battle evidence."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.power_balance_publish import verify_publication_evidence, publish, csv_encode
from tools.msw.balance.power_balance_measure import PROTOCOL
from tools.msw.balance.power_balance_refine import DEV_SEEDS, FINAL_SEEDS, FINAL_AUX_SEEDS
from tools.msw.balance.power_balance import TRAIN_SEEDS, VALIDATION_SEEDS, AUXILIARY_SEEDS


class IndependentReleaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="de-balance-release-test-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        (self.work / "validation-results").mkdir()
        self.fit = {"target": {"id": "unit_test_item", "slot": "WEAPON"},
                    "row": {"attack": "8"}, "protocol": "fixture-only", "measurement_identity": "fixture",
                    "selected": "solo", "combat_target": 3., "development_seeds": list(DEV_SEEDS)}
        self.measured = {**copy.deepcopy(self.fit), "stage": "INDEPENDENT_HOST_VALIDATION",
                         "score": 3., "score_ci95": [2., 4.], "provisional": False,
                         "packages": {"solo": {"pairs": [{"context": context,
                            "treatment": {"seeds": list(FINAL_SEEDS)},
                            "control": {"seeds": list(FINAL_SEEDS)}}
                            for context in ("physical-10", "physical-20", "physical-30")]}}}

    def write(self):
        path = self.work / "validation-results/unit_test_item.json"
        path.write_text(json.dumps(self.measured), encoding="utf-8")

    def test_missing_or_stale_effect_cannot_publish(self):
        with self.assertRaisesRegex(ValueError, "Missing independent"):
            verify_publication_evidence(self.work, [self.fit])
        self.measured["row"]["attack"] = "9"
        self.write()
        with self.assertRaisesRegex(ValueError, "Stale independent"):
            verify_publication_evidence(self.work, [self.fit])

    def test_refinement_does_not_reuse_development_as_final(self):
        old = set(TRAIN_SEEDS + VALIDATION_SEEDS + AUXILIARY_SEEDS)
        self.assertTrue(set(VALIDATION_SEEDS[:12]).issubset(DEV_SEEDS))
        self.assertFalse(old.intersection(FINAL_SEEDS + FINAL_AUX_SEEDS))
        self.assertFalse(set(FINAL_SEEDS).intersection(FINAL_AUX_SEEDS))
        self.measured["packages"]["solo"]["pairs"][0]["treatment"]["seeds"][0] = DEV_SEEDS[-1]
        self.write()
        with self.assertRaisesRegex(ValueError, "Invalid independent"):
            verify_publication_evidence(self.work, [self.fit])

    def test_numerical_round_identity_must_match_even_with_same_effect_cells(self):
        self.fit["round_identity"] = "frozen-round-one"
        self.measured["round_identity"] = "different-round"
        self.write()
        with self.assertRaisesRegex(ValueError, "Stale independent"):
            verify_publication_evidence(self.work, [self.fit])
        self.measured["round_identity"] = self.fit["round_identity"]
        self.write()
        self.assertEqual(len(verify_publication_evidence(self.work, [self.fit])), 1)

    def test_missing_context_cannot_publish(self):
        self.measured["packages"]["solo"]["pairs"].pop()
        self.write()
        with self.assertRaisesRegex(ValueError, "validation contexts"):
            verify_publication_evidence(self.work, [self.fit])

    def test_verified_numeric_edit_keeps_provisional_and_maker_limits(self):
        self.measured["provisional"] = True
        self.write()
        receipt = verify_publication_evidence(self.work, [self.fit])
        self.assertEqual(receipt[0]["seed_blocks"], 24)
        self.assertTrue(receipt[0]["provisional"])
        self.assertFalse(receipt[0]["maker_verified"])

    def test_repeated_publication_does_not_erase_first_delta_or_backup(self):
        root = self.work / "fixture-project"
        path = root / "RootDesk/MyDesk/Data/Catalogs/EquipmentCatalogData.csv"
        path.parent.mkdir(parents=True)
        before = {"templateId": "unit_test_item", "attack": "8", "rangeBonusCells": "0",
                  "physicalReduction": "", "magicReduction": "",
                  "elementResistJson": "{}", "optionsJson": "[]"}
        after = {**before, "attack": "9"}
        raw = csv_encode(list(before), [before], b"")
        path.write_bytes(raw)
        self.fit.update(protocol=PROTOCOL, row=after)
        self.fit["target"].update(kind="equipment", row=before)
        self.measured.update(protocol=PROTOCOL, row=copy.deepcopy(after), target=copy.deepcopy(self.fit["target"]))
        self.write()
        fits = self.work / "fit-results"
        fits.mkdir()
        (fits / "unit_test_item.json").write_text(json.dumps(self.fit), encoding="utf-8")
        receipt = publish(root, self.work, True, ["unit_test_item"])
        self.assertEqual(receipt["files"][0]["changes"], [
            {"id": "unit_test_item", "field": "attack", "before": "8", "after": "9"}])
        first = next(self.work.glob("publication-partial-*/receipt.json"))
        first_bytes = first.read_bytes()
        backup = next(first.parent.glob("*.before"))
        self.assertEqual(backup.read_bytes(), raw)
        current_bytes = path.read_bytes()
        publish(root, self.work, True, ["unit_test_item"])
        publish(root, self.work, True, ["unit_test_item"])
        self.assertEqual(first.read_bytes(), first_bytes)
        self.assertEqual(backup.read_bytes(), raw)
        self.assertEqual(path.read_bytes(), current_bytes)
        self.assertEqual(len(list(self.work.glob("publication-partial-*/receipt.json"))), 2)


if __name__ == "__main__":
    unittest.main()
