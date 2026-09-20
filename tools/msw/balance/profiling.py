"""Small profiling entry point for the long-horizon runtime host.

This intentionally runs one account/expedition at a time so profiling evidence can
be collected without launching the full balance workflow or overwriting old runs.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from .fast_runtime_adapter import FastRuntimeAdapter
except ImportError:
    from fast_runtime_adapter import FastRuntimeAdapter


def profile_once(snapshot_root: Path, *, seed: int, dungeon_id: str, policy: str,
                 start_utc_ms: int = 1789830000000, mode: str = "BULK_FAST",
                 quality: str = "PREVIEW", kernel_bank: Path | None = None) -> dict:
    runtime = {
        "mode": mode,
        "quality": quality,
        "max_commands": 192,
        "max_reference_battles": 192,
    }
    if kernel_bank is not None:
        runtime["kernel_bank"] = str(kernel_bank)
    adapter = FastRuntimeAdapter(snapshot_root, {
        "start_utc_ms": start_utc_ms,
        "runtime": runtime,
    })
    handle = adapter.create_account(seed, {"segment": "F2P"})
    result = adapter.execute_expedition(handle, dungeon_id, policy, 0)
    account_performance = adapter.finish_analysis_context(handle)
    return {
        "schema_version": 1,
        "status": result.get("status"),
        "code": result.get("code"),
        "snapshot_id": adapter.snapshot.snapshot_id,
        "dungeon_id": dungeon_id,
        "policy": policy,
        "host_timing_ms": result.get("hostTimingMs"),
        "battle_acceleration": result.get("battleAcceleration"),
        "light_host_evidence": result.get("lightHostEvidence"),
        "account_performance": account_performance,
        "storage_cost_evidence": result.get("storageCostEvidence"),
        "native_json": result.get("nativeJson"),
        "command_count": (result.get("timing") or {}).get("commandCount"),
        "battle_replay_count": (result.get("timing") or {}).get("battleReplayCount"),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=11)
    parser.add_argument("--dungeon", default="DUN_LOW_FOREST")
    parser.add_argument("--policy", default="FAST")
    parser.add_argument("--mode", choices=("HYBRID", "BULK_FAST"), default="BULK_FAST")
    parser.add_argument("--quality", choices=("PREVIEW", "VALIDATED"), default="PREVIEW")
    parser.add_argument("--kernel-bank", type=Path)
    args = parser.parse_args()
    report = profile_once(
        args.snapshot, seed=args.seed, dungeon_id=args.dungeon, policy=args.policy,
        mode=args.mode, quality=args.quality, kernel_bank=args.kernel_bank)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists():
        raise FileExistsError(f"refusing to overwrite profiling artifact: {args.out}")
    args.out.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0 if report.get("status") in {"OK", "MODELLED"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
