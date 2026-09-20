"""Synthetic comparison-contract tests; no simulated progression evidence."""
import copy
import unittest

from tools.msw.balance.catalog_snapshot import InputError
from tools.msw.balance.fidelity import manifest
from tools.msw.balance.reproducibility import paired_input_contract, paired_model_input_contract
from tools.msw.balance.scenario_schema import scenario_hash
from tools.msw.balance.tests.test_reproducibility import report
from tools.msw.balance.tests.test_analysis_core import scenario


def pair():
    left = report()
    left["scenario"] = scenario()
    left["scenario"]["runtime"] = {"mode": "HYBRID", "quality": "PREVIEW", "kernel_bank": "before.json"}
    left["scenario_hash"] = scenario_hash(left["scenario"])
    left["accounts"][0]["fidelity"] = {"kernel_bank_ids": ["bank-a"], "evidence_level": "PREVIEW"}
    left["fidelity_manifest"] = manifest(left["scenario"], left["snapshot_id"],
        left["execution"]["tool_source_hashes"], left["accounts"])
    right = copy.deepcopy(left)
    right["snapshot_id"] = "source-b"
    right["input_provenance"] = {"kind": "OVERLAY", "parent_snapshot_id": "source-a"}
    right["scenario"]["runtime"]["kernel_bank"] = "after.json"
    right["scenario_hash"] = scenario_hash(right["scenario"])
    right["accounts"][0]["initial_state"]["snapshotId"] = "source-b"
    right["accounts"][0]["fidelity"]["kernel_bank_ids"] = ["bank-b"]
    right["fidelity_manifest"] = manifest(right["scenario"], right["snapshot_id"],
        right["execution"]["tool_source_hashes"], right["accounts"])
    return left, right


class ModelComparisonTests(unittest.TestCase):
    def test_separate_bank_paths_require_explicit_contract(self):
        left, right = pair()
        with self.assertRaises(InputError):
            paired_input_contract(left, right)
        contract = paired_model_input_contract(left, right)
        self.assertEqual(contract["status"], "PASS_MODEL_BALANCE_INPUT_CONTRACT")
        self.assertFalse(contract["exact_repeatability_asserted"])
        self.assertNotEqual(contract["baseline_scenario_hash"], contract["candidate_scenario_hash"])

    def test_mode_budget_quality_and_behavior_changes_rejected(self):
        for kind in ("mode", "quality", "budget", "behavior"):
            left, right = pair()
            if kind == "mode": right["scenario"]["runtime"]["mode"] = "BULK_FAST"
            if kind == "quality": right["scenario"]["runtime"]["quality"] = "VALIDATED"
            if kind == "budget": right["scenario"]["runtime"]["max_reference_battles"] = 2
            if kind == "behavior": right["scenario"]["horizon_days"] += 1
            right["scenario_hash"] = scenario_hash(right["scenario"])
            right["fidelity_manifest"] = manifest(right["scenario"], right["snapshot_id"],
                right["execution"]["tool_source_hashes"], right["accounts"])
            with self.subTest(kind=kind), self.assertRaises(InputError):
                paired_model_input_contract(left, right)

    def test_recorded_source_tools_population_and_initial_states_remain_strict(self):
        for kind in ("source", "tools", "initial", "scenario_hash", "fidelity"):
            left, right = pair()
            if kind == "source": right["input_provenance"]["parent_snapshot_id"] = "unrelated"
            if kind == "tools": right["execution"]["tool_source_hashes"] = {}
            if kind == "initial": right["accounts"][0]["initial_state"]["resources"]["crystals"] += 1
            if kind == "scenario_hash": right["scenario_hash"] = "forged"
            if kind == "fidelity": right["fidelity_manifest"]["snapshot_id"] = "unrelated"
            with self.subTest(kind=kind), self.assertRaises(InputError):
                paired_model_input_contract(left, right)


if __name__ == "__main__":
    unittest.main()
