from __future__ import annotations

import copy
import json
import os
import unittest
from pathlib import Path

from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter
from tools.msw.balance.runtime_adapter import RuntimeAdapter


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "runs/baseline_inputs"


def semantic_domains(logical: dict[str, str]) -> dict[str, object]:
    return {domain: json.loads(raw) for domain, raw in logical.items()}


class LightweightActualHostTests(unittest.TestCase):
    def test_monster_hunt_light_host_matches_exact_growth_xp_energy_and_trace(self) -> None:
        base = {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192, "fast_json": True},
        }
        exact = RuntimeAdapter(SNAPSHOT, copy.deepcopy(base))
        exact_handle = exact.create_account(11, {"segment": "F2P"})
        exact_before = exact.export_state(exact_handle)
        exact_result = exact.execute_expedition(exact_handle, "DUN_LOW_FOREST", "MONSTER_HUNT", 0)
        self.assertEqual(exact_result["status"], "OK", exact_result)

        fast_scenario = copy.deepcopy(base)
        fast_scenario["runtime"].update({
            "mode": "BULK_FAST",
            "quality": "PREVIEW",
            "max_reference_battles": 192,
        })
        light = FastRuntimeAdapter(SNAPSHOT, fast_scenario)
        light_handle = light.create_account(11, {"segment": "F2P"})
        light_before = light.export_state(light_handle)
        light_result = light.execute_expedition(light_handle, "DUN_LOW_FOREST", "MONSTER_HUNT", 0)
        self.assertEqual(light_result["status"], "OK", light_result)

        exact_after = exact.export_state(exact_handle)
        light_after = light.export_state(light_handle)
        self.assertEqual(light_before, exact_before)
        self.assertEqual(light_after, exact_after)
        self.assertEqual(light_result["terminal"], exact_result["terminal"])
        self.assertEqual(light_result["terminal"]["expPerCharacter"], exact_result["terminal"]["expPerCharacter"])
        self.assertEqual(light_result["terminal"]["playerMonsterKills"], exact_result["terminal"]["playerMonsterKills"])
        self.assertEqual(light_result["terminal"]["battleTrace"], exact_result["terminal"]["battleTrace"])
        self.assertEqual(light_result["terminal"]["expeditionProgression"], exact_result["terminal"]["expeditionProgression"])
        self.assertEqual(light_result["timing"]["completedAtMs"], exact_result["timing"]["completedAtMs"])
        self.assertEqual(light_result["timing"]["commandCount"], exact_result["timing"]["commandCount"])
        self.assertEqual(light_result["timing"]["ackCount"], exact_result["timing"]["ackCount"])
        self.assertEqual(light._handle_state(light_handle).engine_context["guidCounter"],
                         exact._handle_state(exact_handle).engine_context["guidCounter"])

    def test_low_forest_light_host_matches_exact_final_state(self) -> None:
        base = {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192, "fast_json": True},
        }
        exact = RuntimeAdapter(SNAPSHOT, copy.deepcopy(base))
        exact_handle = exact.create_account(11, {"segment": "F2P"})
        exact_result = exact.execute_expedition(exact_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(exact_result["status"], "OK", exact_result)

        fast_scenario = copy.deepcopy(base)
        fast_scenario["runtime"].update({
            "mode": "BULK_FAST",
            "quality": "PREVIEW",
            "max_reference_battles": 192,
        })
        light = FastRuntimeAdapter(SNAPSHOT, fast_scenario)
        light_handle = light.create_account(11, {"segment": "F2P"})
        light_result = light.execute_expedition(light_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(light_result["status"], "OK", light_result)

        exact_state = exact._handle_state(exact_handle)
        light_state = light._handle_state(light_handle)
        self.assertEqual(semantic_domains(light_state.logical), semantic_domains(exact_state.logical))
        self.assertEqual(light_result["terminal"], exact_result["terminal"])
        self.assertEqual(light_result["timing"]["commandCount"], exact_result["timing"]["commandCount"])
        self.assertEqual(light_result["timing"]["ackCount"], exact_result["timing"]["ackCount"])
        self.assertEqual(light_state.engine_context["guidCounter"], exact_state.engine_context["guidCounter"])
        evidence = light_result.get("lightHostEvidence") or {}
        self.assertGreater(int(evidence.get("omitted_intermediate_main_checkpoint_writes", 0)), 0)
        self.assertEqual(int(evidence.get("commands", -1)), exact_result["timing"]["commandCount"])
        self.assertEqual(int(evidence.get("acknowledgements", -1)), exact_result["timing"]["ackCount"])
        self.assertEqual(
            light_result["storageCostEvidence"]["scope"],
            "ANALYSIS_BATCHED_HOST_NOT_PRODUCT_DB_BENCHMARK",
        )
        self.assertFalse(light_result["sourceAssertions"]["perStepLiveRequestWrapperExecuted"])
        self.assertTrue(light_result["sourceAssertions"]["originalAdvanceRulesExecuted"])

        report_path = os.environ.get("BALANCE_LIGHT_HOST_REPORT")
        if report_path:
            target = Path(report_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise FileExistsError(target)
            target.write_text(json.dumps({
                "status": "PASS_LIGHT_HOST_FINAL_STATE_PARITY",
                "snapshot_id": light.snapshot.snapshot_id,
                "dungeon_id": "DUN_LOW_FOREST",
                "exact_host_timing_ms": exact_result["hostTimingMs"],
                "light_host_timing_ms": light_result["hostTimingMs"],
                "light_host_evidence": evidence,
                "exact_guid_counter": exact_state.engine_context["guidCounter"],
                "light_guid_counter": light_state.engine_context["guidCounter"],
                "domains_equal": True,
                "terminal_equal": True,
                "timing_is_observation_only": True,
            }, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")

    def test_online_pause_resume_matches_exact_final_state(self) -> None:
        base = {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192, "fast_json": True},
        }
        exact = RuntimeAdapter(SNAPSHOT, copy.deepcopy(base))
        exact_handle = exact.create_account(41, {"segment": "F2P"})
        exact_paused = exact.execute_expedition(
            exact_handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000)
        self.assertEqual(exact_paused["status"], "PAUSED_ONLINE_WINDOW", exact_paused)

        fast_scenario = copy.deepcopy(base)
        fast_scenario["runtime"].update({
            "mode": "BULK_FAST",
            "quality": "PREVIEW",
            "max_reference_battles": 192,
        })
        light = FastRuntimeAdapter(SNAPSHOT, fast_scenario)
        light_handle = light.create_account(41, {"segment": "F2P"})
        light_paused = light.execute_expedition(
            light_handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000)
        self.assertEqual(light_paused["status"], "PAUSED_ONLINE_WINDOW", light_paused)
        self.assertEqual(light_paused["jobId"], exact_paused["jobId"])
        self.assertEqual(
            semantic_domains(light._handle_state(light_handle).logical),
            semantic_domains(exact._handle_state(exact_handle).logical),
        )
        self.assertEqual(
            light._handle_state(light_handle).engine_context["guidCounter"],
            exact._handle_state(exact_handle).engine_context["guidCounter"],
        )

        exact_final = exact.execute_expedition(
            exact_handle, "DUN_LOW_FOREST", "FAST", 2000, online_until_ms=600000)
        light_final = light.execute_expedition(
            light_handle, "DUN_LOW_FOREST", "FAST", 2000, online_until_ms=600000)
        self.assertEqual(exact_final["status"], "OK", exact_final)
        self.assertEqual(light_final["status"], "OK", light_final)
        self.assertEqual(
            semantic_domains(light._handle_state(light_handle).logical),
            semantic_domains(exact._handle_state(exact_handle).logical),
        )
        self.assertEqual(light_final["terminal"], exact_final["terminal"])
        self.assertEqual(light_final["timing"]["commandCount"], exact_final["timing"]["commandCount"])
        self.assertEqual(light_final["timing"]["ackCount"], exact_final["timing"]["ackCount"])
        self.assertEqual(
            light._handle_state(light_handle).engine_context["guidCounter"],
            exact._handle_state(exact_handle).engine_context["guidCounter"],
        )


if __name__ == "__main__":
    unittest.main()
