"""Collect natural source battles through the existing account loop, then freeze.

Training never samples its own developing bank. It cannot insert inventory,
promotion, or settlement outcomes. Partial account execution remains partial in
the source reports and is not an accuracy certificate for the collected cells.
"""
from __future__ import annotations

import copy
import time
from pathlib import Path
from typing import Any

from .account_simulator import simulate
from .battle_oracle import BattleProvider
from .catalog_snapshot import CatalogSnapshot, InputError, write_json
from .fast_runtime_adapter import FastRuntimeAdapter
from .report import build_report, tool_hashes, write_report
from .scenario_schema import scenario_hash, validate_scenario


def precompute(snapshot: CatalogSnapshot, scenario: dict[str, Any], output: Path,
               *, max_reference_battles: int = 256,
               max_collected_entries: int = 4096,
               max_collected_bytes: int = 67108864) -> dict[str, Any]:
    requested = validate_scenario(scenario, snapshot)
    if type(max_reference_battles) is not int or not 1 <= max_reference_battles <= 100000:
        raise InputError("Precompute reference budget must be an integer in [1,100000] per account")
    if (requested.get("runtime") or {}).get("kernel_bank"):
        raise InputError("Natural precompute cannot train on existing kernel outcomes; remove runtime.kernel_bank")
    if output.exists() and any(output.iterdir()):
        raise InputError("Precompute output must be absent or empty")
    output.mkdir(parents=True, exist_ok=True)
    source_before = tool_hashes()
    snapshot.verify()
    effective = copy.deepcopy(requested)
    runtime = effective.setdefault("runtime", {})
    runtime.update(mode="HYBRID", quality="VALIDATED", max_reference_battles=max_reference_battles)
    # This collector always returns None from resolve, so all battles run source.
    collector = BattleProvider(source_fingerprint=snapshot.snapshot_id, allow_empirical_kernel=False,
                               capture_purpose="PRECOMPUTE_NATURAL", collection_only=True,
                               max_observed_entries=max_collected_entries,
                               max_observed_bytes=max_collected_bytes)
    started = time.perf_counter()
    adapter = FastRuntimeAdapter(snapshot.root, effective, battle_provider=collector)
    results = simulate(snapshot, effective, adapter_override=adapter)
    source_seconds = time.perf_counter() - started
    snapshot.verify()
    if source_before != tool_hashes():
        raise InputError("Tool changed during precompute; collected samples are not published")
    bank_path, bank_id = collector.freeze_collected(output / "bank")
    stats = collector.statistics()
    source_count = stats["observed_builder"]["exact_entries"]
    report = build_report(results, effective, snapshot)
    report["performance"].update(precompute_source_wall_seconds=source_seconds,
                                 precompute_bank_bytes=bank_path.stat().st_size,
                                 precompute_independent_entries=source_count)
    write_report(report, output / "source_accounts")
    write_json(output / "requested_scenario.json", requested)
    write_json(output / "effective_source_scenario.json", effective)
    write_json(output / "input_manifest.json", snapshot.manifest)
    complete = (report["status"] == "COMPLETE_WITH_DECLARED_ASSUMPTIONS"
                and stats["capture_dropped_count"] == 0 and stats["capture_error_count"] == 0)
    manifest = {"schema_version": 1, "status": "COLLECTED_NOT_VALIDATED" if source_count and complete else
                "PARTIAL_SOURCE_COLLECTION" if source_count else "NO_NATURAL_BATTLES_COLLECTED",
                "snapshot_id": snapshot.snapshot_id, "requested_scenario_hash": scenario_hash(requested),
                "effective_source_scenario_hash": scenario_hash(effective), "tool_source_hashes": source_before,
                "capture_purpose": "PRECOMPUTE_NATURAL", "outcome_method": "EXACT_SOURCE",
                "online_learning": False, "kernel_bank_id": bank_id,
                "kernel_bank": bank_path.relative_to(output).as_posix(),
                "bank_statistics": stats, "source_account_status": report["status"],
                "source_account_count": len(report["accounts"]),
                "logical_expedition_count": sum(a.get("metrics", {}).get("completed_runs", 0) for a in report["accounts"]),
                "max_reference_battles_per_account": max_reference_battles,
                "collection_budget": {"max_entries": max_collected_entries, "max_bytes": max_collected_bytes,
                                      "dropped_count": stats["capture_dropped_count"],
                                      "error_count": stats["capture_error_count"]},
                "accuracy_status": "INSUFFICIENT_VALIDATION",
                "precompute_source_wall_seconds": source_seconds,
                "precompute_total_wall_seconds": time.perf_counter() - started,
                "exact_seed_replay_and_seed_excluded_preview_are_distinct": True}
    write_json(output / "kernel_manifest.json", manifest)
    write_json(output / "performance.json", {**report["performance"],
                                              "precompute_total_wall_seconds": manifest["precompute_total_wall_seconds"]})
    return manifest
