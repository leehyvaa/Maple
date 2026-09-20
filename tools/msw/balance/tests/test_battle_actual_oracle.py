from __future__ import annotations

import contextlib
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest
from typing import Any, Iterator

from tools.msw.balance.battle_oracle import BattleProvider
from tools.msw.balance.runtime_adapter import RuntimeAdapter


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "runs/baseline_inputs"


class OracleRuntimeAdapter(RuntimeAdapter):
    """Test-only hook: product runtime stays untouched; only RunBattle is intercepted."""

    def __init__(self, snapshot_root: Path, scenario: dict[str, Any], provider: BattleProvider) -> None:
        self.oracle_provider = provider
        self.oracle_installations = []
        super().__init__(snapshot_root, scenario)

    @contextlib.contextmanager
    def _live_dependency_patch(self, squad_id: str | None = None) -> Iterator[None]:
        with super()._live_dependency_patch(squad_id):
            base_prepare = self._authored._prepare_account_components
            scoped = []

            def prepare(case: Any, staged_account: dict[str, Any]) -> dict[str, Any]:
                bridged = base_prepare(case, staged_account)
                counter = {"value": 0}

                def event_context(_snapshots: Any, _encounter: Any, _seed: int) -> dict[str, Any]:
                    draw_index = counter["value"]
                    counter["value"] = draw_index + 1
                    return {
                        "root_seed": 11,
                        "replica": 0,
                        "domain": "actual_oracle_parity",
                        "logical_event": "DUN_LOW_FOREST:FAST",
                        "draw_index": draw_index,
                    }

                installation = self.oracle_provider.install(case, event_context)
                scoped.append(installation)
                self.oracle_installations.append(installation)
                return bridged

            self._authored._prepare_account_components = prepare
            try:
                yield
            finally:
                self._authored._prepare_account_components = base_prepare
                for installation in reversed(scoped):
                    installation.restore()


class ActualRunBattleOracleParityTests(unittest.TestCase):
    def test_fixed_source_natural_battles_freeze_then_exact_replay_account_parity(self) -> None:
        scenario = {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192, "fast_json": True},
        }
        source_fingerprint = RuntimeAdapter(SNAPSHOT, scenario).snapshot.snapshot_id
        collector = BattleProvider(
            source_fingerprint=source_fingerprint,
            allow_empirical_kernel=False,
            capture_purpose="PRECOMPUTE_NATURAL",
            collection_only=True,
        )
        reference = OracleRuntimeAdapter(SNAPSHOT, scenario, collector)
        reference_handle = reference.create_account(11, {"segment": "F2P"})
        reference_result = reference.execute_expedition(reference_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(reference_result["status"], "OK", reference_result.get("code"))
        reference_state = reference.export_state(reference_handle)
        source_records = [row for install in reference.oracle_installations for row in install.records]
        observed = collector.statistics()["observed_builder"]
        collected_payload = collector.collected_bank().to_payload()
        collected_results = [
            entry["result"] for entry in collected_payload["exact_entries"].values()
        ]
        party_states = [
            state
            for result in collected_results
            for state in result["partyStates"]
        ]
        self.assertTrue(party_states)
        self.assertTrue(all(type(state["hp"]) is int and type(state["maxHp"]) is int
                            for state in party_states))
        self.assertTrue(all(0 <= state["hp"] <= state["maxHp"] and state["maxHp"] >= 1
                            for state in party_states))
        self.assertTrue(all(type(result["budgetOk"]) is bool for result in collected_results))
        self.assertGreater(observed["exact_entries"], 0, {
            "records": source_records,
            "timing": reference_result.get("hostTimingMs"),
            "terminal": reference_result.get("terminal"),
        })
        self.assertEqual(observed["exact_entries"], observed["independent_source_seeds"])
        self.assertTrue(reference.oracle_installations)
        self.assertTrue(source_records)
        self.assertTrue(all(row["outcome_method"] == "EXACT_SOURCE" for row in source_records))
        self.assertTrue(all(row["external_rng_draws"] == 0 for row in source_records))
        self.assertTrue(all(row["external_rng_reseeds"] == 0 for row in source_records))

        with tempfile.TemporaryDirectory(prefix="acceleration_kernel_parity_", dir=ROOT / "runs") as temporary:
            bank_path, bank_id = collector.freeze_observations(temporary)
            bank_bytes = bank_path.stat().st_size
            runtime_provider = BattleProvider.from_frozen_bank(
                bank_path,
                source_fingerprint=source_fingerprint,
                allow_empirical_kernel=False,
            )
            replay = OracleRuntimeAdapter(SNAPSHOT, scenario, runtime_provider)
            replay_handle = replay.create_account(11, {"segment": "F2P"})
            replay_result = replay.execute_expedition(replay_handle, "DUN_LOW_FOREST", "FAST", 0)
            self.assertEqual(replay_result["status"], "OK", replay_result.get("code"))
            replay_state = replay.export_state(replay_handle)

            replay_records = [row for install in replay.oracle_installations for row in install.records]
            self.assertEqual(len(replay_records), len(source_records))
            self.assertTrue(
                all(row["outcome_method"] == "EXACT_CACHE" for row in replay_records),
                replay_records,
            )
            self.assertEqual(replay_state, reference_state)
            self.assertEqual(replay_result["terminal"], reference_result["terminal"])
            self.assertEqual(replay_result["outcome"], reference_result["outcome"])
            self.assertEqual(replay_result["timing"]["commandCount"], reference_result["timing"]["commandCount"])

            report_path = os.environ.get("BALANCE_BATTLE_ORACLE_REPORT")
            if report_path:
                collector_stats = collector.statistics()
                replay_provider_stats = runtime_provider.statistics()
                target = Path(report_path)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(json.dumps({
                    "schema_version": 1,
                    "status": "PASS_ACTUAL_RUNBATTLE_EXACT_REPLAY_PARITY",
                    "snapshot_id": source_fingerprint,
                    "dungeon_id": "DUN_LOW_FOREST",
                    "source_battle_count": len(source_records),
                    "replay_battle_count": len(replay_records),
                    "source_exact_entries": collector_stats["observed_builder"]["exact_entries"],
                    "source_kernel_cells": collector_stats["observed_builder"]["kernel_cells"],
                    "capture_dropped_count": collector_stats["capture_dropped_count"],
                    "capture_error_count": collector_stats["capture_error_count"],
                    "observed_party_hp_type": "integer",
                    "observed_party_hp_min": min(state["hp"] for state in party_states),
                    "observed_party_hp_max": max(state["hp"] for state in party_states),
                    "observed_party_max_hp_min": min(state["maxHp"] for state in party_states),
                    "observed_party_max_hp_max": max(state["maxHp"] for state in party_states),
                    "observed_budget_ok_values": sorted(set(
                        result["budgetOk"] for result in collected_results)),
                    "replay_frozen_exact_entries": replay_provider_stats["exact_entries"],
                    "reference_status": reference_result["status"],
                    "reference_code": reference_result["code"],
                    "replay_status": replay_result["status"],
                    "replay_code": replay_result["code"],
                    "reference_terminal_outcome_code": reference_result["terminal"]["outcomeCode"],
                    "replay_terminal_outcome_code": replay_result["terminal"]["outcomeCode"],
                    "frozen_bank_id": bank_id,
                    "frozen_bank_bytes": bank_bytes,
                    "account_state_equal": replay_state == reference_state,
                    "terminal_equal": replay_result["terminal"] == reference_result["terminal"],
                    "outcome_equal": replay_result["outcome"] == reference_result["outcome"],
                    "external_rng_draws": sum(row["external_rng_draws"] for row in source_records),
                    "external_rng_reseeds": sum(row["external_rng_reseeds"] for row in source_records),
                    "reference_host_timing_ms": copy.deepcopy(reference_result["hostTimingMs"]),
                    "replay_host_timing_ms": copy.deepcopy(replay_result["hostTimingMs"]),
                }, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
