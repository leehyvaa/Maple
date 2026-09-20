from __future__ import annotations

import copy
import json
import os
import tempfile
import traceback
import unittest
from pathlib import Path

from tools.msw.balance.battle_oracle import BattleProvider
from tools.msw.balance.battle_kernel import cell_key, exact_key
from tools.msw.balance.catalog_snapshot import CatalogSnapshot
from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "runs/baseline_inputs"


class FastRuntimeContractTests(unittest.TestCase):
    def test_runtime_contract_and_callsites_are_explicit(self) -> None:
        adapter = FastRuntimeAdapter(SNAPSHOT, {
            "runtime": {"mode": "HYBRID", "quality": "PREVIEW", "max_reference_battles": 2}
        })
        caps = adapter.capabilities()["acceleration"]
        self.assertEqual(caps["mode"], "HYBRID")
        self.assertEqual(caps["quality"], "PREVIEW")
        self.assertEqual(caps["combatCallsites"]["autoMonster"], "SUPPORTED_HEADLESS_RUNBATTLE")
        self.assertEqual(caps["combatCallsites"]["autoRival"], "SUPPORTED_HEADLESS_RUNBATTLE")
        self.assertEqual(caps["combatCallsites"]["leagueAuto"], "SUPPORTED_VIA_EXECUTE_EXPEDITION")
        self.assertEqual(caps["combatCallsites"]["manualPlayerRun"], "UNSUPPORTED_BY_FAST_RUNTIME_ENTRYPOINT")

    def test_reference_budget_is_strict(self) -> None:
        adapter = FastRuntimeAdapter(SNAPSHOT, {
            "runtime": {"mode": "BULK_FAST", "quality": "PREVIEW", "max_reference_battles": 0}
        })
        handle = adapter.create_account(3, {"segment": "F2P"})
        result = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(result["status"], "BUDGET_EXHAUSTED", result)
        self.assertFalse(result["authoritative"])
        self.assertTrue(result.get("hostStateUnknown"), result)
        self.assertTrue(adapter._handle_state(handle).host_state_unknown, result)
        self.assertEqual(result["battleAcceleration"]["reference_battles"], 0)

    def test_finish_analysis_context_returns_account_stats_and_releases_bucket(self) -> None:
        adapter = FastRuntimeAdapter(SNAPSHOT, {
            "runtime": {"mode": "HYBRID", "quality": "PREVIEW", "max_reference_battles": 2}
        })
        handle = adapter.create_account(5, {"segment": "F2P"})
        key = id(handle)
        self.assertIn(key, adapter._fast_handles)
        stats = adapter.finish_analysis_context(handle)
        self.assertEqual(stats["requests"], 0)
        self.assertEqual(stats["reference_battles"], 0)
        self.assertEqual(stats["model_battles"], 0)
        self.assertEqual(stats["reference_budget"], 2)
        self.assertNotIn(key, adapter._fast_handles)

    def test_debug_empirical_resolution_trace(self) -> None:
        bank_path = ROOT / "runs/acceleration_host_kernel_01/acceleration_host_exact_f22126a29283d9a917640c8b54d42029468d23c8dc68e7e10f73625c95487963.json"
        if not bank_path.is_file():
            self.skipTest("diagnostic frozen bank is unavailable")
        snapshot_id = CatalogSnapshot(SNAPSHOT, verify=True).snapshot_id
        inner = BattleProvider.from_frozen_bank(
            bank_path, source_fingerprint=snapshot_id, allow_empirical_kernel=True)

        class TracingProvider:
            source_fingerprint = inner.source_fingerprint

            def __init__(self) -> None:
                self.failure = None
                self.resolutions = []

            def resolve(self, request):
                try:
                    resolved = inner.resolve(request)
                    self.resolutions.append({
                        "request": copy.deepcopy(request),
                        "resolved": copy.deepcopy(resolved),
                        "exact_key": exact_key(request, source_fingerprint=self.source_fingerprint),
                        "cell_key": cell_key(request, source_fingerprint=self.source_fingerprint),
                    })
                    return resolved
                except Exception as exc:
                    self.failure = {
                        "type": type(exc).__name__,
                        "message": str(exc),
                        "exact_key": exact_key(request, source_fingerprint=self.source_fingerprint),
                        "cell_key": cell_key(request, source_fingerprint=self.source_fingerprint),
                        "seed": request.get("seed"),
                        "traceback": traceback.format_exc(),
                    }
                    raise

            def observe(self, *args, **kwargs):
                return inner.observe(*args, **kwargs)

            def statistics(self):
                return inner.statistics()

        tracing = TracingProvider()
        adapter = FastRuntimeAdapter(SNAPSHOT, {
            "start_utc_ms": 1789830000000,
            "runtime": {"mode": "BULK_FAST", "quality": "PREVIEW",
                        "max_commands": 192, "max_reference_battles": 192},
        }, battle_provider=tracing)
        handle = adapter.create_account(11, {"segment": "F2P"})
        result = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", 0)
        if tracing.failure is not None:
            self.fail(json.dumps(tracing.failure, ensure_ascii=False, indent=2))
        if result["status"] == "ERROR_MODEL_BOUNDARY" and tracing.resolutions:
            last = tracing.resolutions[-1]
            from tools.msw.balance.fast_expedition import validate_resolution
            try:
                validate_resolution(last["resolved"], requested_seed=int(last["request"]["seed"]))
            except Exception as exc:
                self.fail(json.dumps({
                    "type": type(exc).__name__, "message": str(exc),
                    "exact_key": last["exact_key"], "cell_key": last["cell_key"],
                    "requested_seed": last["request"]["seed"],
                    "outcome_method": (last["resolved"] or {}).get("outcome_method"),
                    "selected_source_seed": (last["resolved"] or {}).get("selected_source_seed"),
                    "traceback": traceback.format_exc(),
                }, ensure_ascii=False, indent=2))
        self.assertIn(result["status"], {"OK", "MODELLED"}, result)


class FastRuntimeActualHostTests(unittest.TestCase):
    @staticmethod
    def _semantic_domains(logical: dict[str, str]) -> dict[str, object]:
        return {domain: json.loads(raw) for domain, raw in logical.items()}

    def _scenario(self) -> dict:
        return {
            "start_utc_ms": 1789830000000,
            "runtime": {
                "mode": "HYBRID",
                "quality": "VALIDATED",
                "max_commands": 192,
                "max_reference_battles": 192,
            },
        }

    def test_exact_reference_then_replay_preserves_actual_expedition(self) -> None:
        snapshot_id = CatalogSnapshot(SNAPSHOT, verify=True).snapshot_id
        collector = BattleProvider(
            source_fingerprint=snapshot_id,
            allow_empirical_kernel=False,
            capture_purpose="PRECOMPUTE_NATURAL",
            collection_only=True,
        )
        reference = FastRuntimeAdapter(SNAPSHOT, self._scenario(), battle_provider=collector)
        reference_handle = reference.create_account(11, {"segment": "F2P"})
        initial_logical = copy.deepcopy(reference._handle_state(reference_handle).logical)
        reference_first = reference.execute_expedition(reference_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(reference_first["status"], "OK", reference_first.get("code"))
        reference_first_logical = copy.deepcopy(reference._handle_state(reference_handle).logical)
        second_now = int(reference_first["timing"]["completedAtMs"]) + 1
        reference_second = reference.execute_expedition(
            reference_handle, "DUN_LOW_FOREST", "FAST", second_now)
        self.assertEqual(reference_second["status"], "OK", reference_second.get("code"))
        reference_second_logical = copy.deepcopy(reference._handle_state(reference_handle).logical)
        first_stats = reference_first["battleAcceleration"]
        second_stats = reference_second["battleAcceleration"]
        self.assertGreater(first_stats["reference_battles"] + second_stats["reference_battles"], 0)
        self.assertEqual(first_stats["model_battles"] + second_stats["model_battles"], 0)

        kernel_payload = collector.observed_builder.to_payload()
        entries = list(kernel_payload["exact_entries"].values())
        self.assertGreater(len(entries), 0)
        for entry in entries:
            battle = entry["result"]
            self.assertIn("partyStates", battle)
            self.assertIn("bossHpRemaining", battle)
            self.assertIn("bossDamageDealt", battle)
            self.assertIn("bossMaxHpTotal", battle)
            for member in battle["partyStates"]:
                self.assertTrue(member.get("characterId"))
                self.assertIn("hp", member)
                self.assertIn("maxHp", member)

        configured_kernel_dir = os.environ.get("BALANCE_FAST_HOST_KERNEL_DIR")
        temporary = None
        if configured_kernel_dir:
            kernel_dir = Path(configured_kernel_dir)
        else:
            temporary = tempfile.TemporaryDirectory(prefix="de-fast-kernel-")
            kernel_dir = Path(temporary.name)
        try:
            frozen_path, frozen_id = collector.freeze_observations(
                kernel_dir, prefix="acceleration_host_exact")
            replay_provider = BattleProvider.from_frozen_bank(
                frozen_path,
                source_fingerprint=snapshot_id,
                allow_empirical_kernel=False,
            )
            self.assertEqual(replay_provider.bank_id, frozen_id)
            replay_scenario = self._scenario()
            replay_scenario["runtime"]["mode"] = "BULK_FAST"
            replay = FastRuntimeAdapter(SNAPSHOT, replay_scenario, battle_provider=replay_provider)
            replay_handle = replay.create_account(11, {"segment": "F2P"})
            replay_first = replay.execute_expedition(replay_handle, "DUN_LOW_FOREST", "FAST", 0)
            self.assertEqual(replay_first["status"], "MODELLED", replay_first.get("code"))
            self.assertFalse(replay_first["authoritative"])
            self.assertEqual(replay_first["modelTransition"]["outcome_method"], "EXACT_CACHE")
            self.assertEqual(replay_first["modelTransition"]["evidence_level"], "EXACT_HOST")
            self.assertGreater(
                int((replay_first.get("lightHostEvidence") or {}).get(
                    "omitted_intermediate_main_checkpoint_writes", 0)), 0)
            replay_first_logical = copy.deepcopy(replay._handle_state(replay_handle).logical)
            self.assertEqual(self._semantic_domains(replay_first_logical),
                             self._semantic_domains(reference_first_logical),
                             "first run must preserve all 13 source-owned logical domains")

            replay_second = replay.execute_expedition(
                replay_handle, "DUN_LOW_FOREST", "FAST", int(replay_first["timing"]["completedAtMs"]) + 1)
            self.assertEqual(replay_second["status"], "MODELLED", replay_second.get("code"))
            self.assertGreater(
                int((replay_second.get("lightHostEvidence") or {}).get(
                    "omitted_intermediate_main_checkpoint_writes", 0)), 0)
            replay_second_logical = replay._handle_state(replay_handle).logical
            self.assertEqual(self._semantic_domains(replay_second_logical),
                             self._semantic_domains(reference_second_logical),
                             "second run must preserve growth and all 13 source-owned logical domains")
            replay_stats = [replay_first["battleAcceleration"], replay_second["battleAcceleration"]]
            self.assertEqual(sum(row["reference_battles"] for row in replay_stats), 0)
            self.assertEqual(
                sum(row["model_battles"] for row in replay_stats),
                first_stats["reference_battles"] + second_stats["reference_battles"],
            )
            self.assertEqual(replay_first["terminal"], reference_first["terminal"])
            self.assertEqual(replay_second["terminal"], reference_second["terminal"])
            self.assertEqual(replay_first["timing"]["commandCount"], reference_first["timing"]["commandCount"])
            self.assertEqual(replay_second["timing"]["commandCount"], reference_second["timing"]["commandCount"])

            def exp_by_character(raw: str) -> dict[str, int]:
                rows = json.loads(raw).get("characters", [])
                return {str(row["characterId"]): int(row.get("exp", 0)) for row in rows}

            initial_exp = exp_by_character(initial_logical["Characters"])
            final_exp = exp_by_character(reference_second_logical["Characters"])
            self.assertTrue(any(final_exp[key] > initial_exp[key] for key in initial_exp),
                            "two runs must preserve authored growth")

            reference_account_stats = reference.finish_analysis_context(reference_handle)
            replay_account_stats = replay.finish_analysis_context(replay_handle)
            self.assertNotIn(id(reference_handle), reference._fast_handles)
            self.assertNotIn(id(replay_handle), replay._fast_handles)

            report_path = os.environ.get("BALANCE_FAST_HOST_REPORT")
            if report_path:
                target = Path(report_path)
                target.parent.mkdir(parents=True, exist_ok=True)
                if target.exists():
                    raise FileExistsError(target)
                target.write_text(json.dumps({
                    "status": "PASS_FAST_HOST_FROZEN_EXACT_REPLAY_PARITY",
                    "snapshot_id": replay.snapshot.snapshot_id,
                    "dungeon_id": "DUN_LOW_FOREST",
                    "kernel_bank": {"path": str(frozen_path), "bank_id": frozen_id},
                    "reference": {"runs": [first_stats, second_stats],
                                  "hostTimingMs": [reference_first["hostTimingMs"], reference_second["hostTimingMs"]],
                                  "accountPerformance": reference_account_stats},
                    "replay": {"runs": replay_stats,
                               "hostTimingMs": [replay_first["hostTimingMs"], replay_second["hostTimingMs"]],
                               "modelTransitions": [replay_first["modelTransition"], replay_second["modelTransition"]],
                               "accountPerformance": replay_account_stats},
                    "terminal_equal": (replay_first["terminal"] == reference_first["terminal"]
                                       and replay_second["terminal"] == reference_second["terminal"]),
                    "account_domains_equal": True,
                    "two_run_growth_preserved": True,
                    "timing_is_observation_only": True,
                }, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
        finally:
            if temporary is not None:
                temporary.cleanup()


if __name__ == "__main__":
    unittest.main()
