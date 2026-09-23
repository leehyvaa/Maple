"""Isolated-process cohorts with streamed events and atomic account commits.

Resume retains committed accounts and deterministically reruns only an interrupted
account from its original seed.  It is not native Lua object deserialization or
mid-account constant-time resume; the manifest explicitly records that boundary.
"""
from __future__ import annotations

import concurrent.futures
import copy
import faulthandler
import gzip
import hashlib
import json
import multiprocessing
import os
import platform
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

from .catalog_snapshot import CatalogSnapshot, InputError, canonical, read_json, write_json
from .event_journal import EventJournal
from .report import sanitized, tool_hashes, _private_event
from .scenario_schema import scenario_hash, validate_scenario

_WORKER: dict[str, Any] = {}


def file_hash(path: Path) -> str:
    checksum = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1048576), b""):
            checksum.update(chunk)
    return checksum.hexdigest()


def atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=path.name + ".", suffix=".partial", delete=False) as stream:
        json.dump(value, stream, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
        temporary = Path(stream.name)
    os.replace(temporary, path)


def peak_worker_memory() -> dict[str, Any]:
    try:
        if os.name == "nt":
            import ctypes
            from ctypes import wintypes
            class Counters(ctypes.Structure):
                _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                    (name, ctypes.c_size_t) for name in ("PeakWorkingSetSize", "WorkingSetSize",
                    "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
                    "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]
            counters = Counters(); counters.cb = ctypes.sizeof(counters)
            kernel = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel.GetCurrentProcess.restype = wintypes.HANDLE
            psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
            psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
            if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb):
                raise OSError(ctypes.get_last_error())
            amount = int(counters.PeakWorkingSetSize)
        else:
            import resource
            amount = int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
            if platform.system() != "Darwin":
                amount *= 1024
        return {"peak_working_set_bytes": amount, "scope": "WORKER_PROCESS_LIFETIME_INCLUDING_LUA"}
    except (OSError, ImportError, AttributeError):
        return {"peak_working_set_bytes": None, "scope": "UNAVAILABLE_NOT_ZERO"}


def jobs_for(scenario: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"job_id": f"p{index:03d}-r{replica:06d}", "profile_index": index,
             "profile_id": profile["id"], "replica": replica}
            for index, profile in enumerate(scenario["profiles"])
            for replica in range(scenario["count"])]


def _bank_files(snapshot_root: Path, scenario: dict[str, Any]) -> dict[str, str]:
    supplied = (scenario.get("runtime") or {}).get("kernel_bank")
    if not supplied:
        return {}
    path = Path(supplied)
    if not path.is_absolute():
        path = Path.cwd() / path
    if not path.exists():
        raise InputError("The explicitly requested frozen kernel bank does not exist")
    if path.is_file():
        return {path.name: file_hash(path)}
    return {p.relative_to(path).as_posix(): file_hash(p) for p in sorted(path.rglob("*")) if p.is_file()}


def _worker_initialize(snapshot_root: str, scenario: dict[str, Any], output: str,
                       options: dict[str, Any]) -> None:
    from .account_simulator import _runtime_adapter, _Coverage
    snapshot = CatalogSnapshot(Path(snapshot_root))
    adapter = _runtime_adapter(snapshot, scenario)
    capability = adapter.capabilities()
    supported = (capability.get("actions") or {}).get("supported", [])
    coverage = [
        _Coverage("catalog", "SUPPORTED", "CatalogSnapshot", "Verified immutable source input"),
        _Coverage("expedition", "AVAILABLE", "RuntimeAdapter.execute_expedition", "Completion must be observed"),
        _Coverage("account_state", "MEASURED", "RuntimeAdapter.export_state", "Source state deltas; no reward replay"),
        _Coverage("domain_actions", "AVAILABLE" if supported else "UNSUPPORTED", "RuntimeAdapter.call_action"),
        _Coverage("play_time", "ASSUMPTION", "scenario.timing", "Declared online windows and user time"),
    ]
    _WORKER.clear()
    _WORKER.update(snapshot=snapshot, adapter=adapter, scenario=scenario, output=Path(output),
                   options=options, coverage=coverage,
                   contract_hash=read_json(Path(output) / "cohort_manifest.json")["contract_hash"])


def _publish_account(job: dict[str, Any], account: dict[str, Any], attempt: Path,
                     elapsed: float, statistics: dict[str, Any]) -> dict[str, Any]:
    from .resource_ledger import account_ledger, iter_account_flows
    from .reproducibility import semantic_value
    events = account["events"]
    if isinstance(events, EventJournal):
        events.finish()
    ledger = account_ledger(account, include_flows=False)
    if ledger["status"] == "FAIL_OBSERVATION_CONSERVATION":
        account["status"] = "INCOMPLETE"
        account["milestone_status"] = {key: value if value == "REACHED" else "UNKNOWN"
                                       for key, value in account.get("milestone_status", {}).items()}
    account["resource_ledger"] = ledger
    public = sanitized({key: value for key, value in account.items() if key != "events"})
    event_path = attempt / "events.jsonl.gz"
    event_count = 0
    semantic_digest = hashlib.sha256()
    semantic_digest.update(canonical(semantic_value(public)).encode("utf-8"))
    with event_path.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            for event in events:
                if _private_event(event):
                    continue
                value = sanitized(event)
                compressed.write((canonical({"sequence": event_count, "event": value}) + "\n").encode("utf-8"))
                semantic_digest.update(b"\n" + canonical(semantic_value(value)).encode("utf-8"))
                event_count += 1
        raw.flush(); os.fsync(raw.fileno())
    flow_path = attempt / "resource_flows.jsonl.gz"
    with flow_path.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            for flow in iter_account_flows(account):
                compressed.write((canonical(flow) + "\n").encode("utf-8"))
        raw.flush(); os.fsync(raw.fileno())
    public["event_stream"] = {"path": event_path.name, "event_count": event_count,
                               "format": "SEQUENCED_JSONL_GZIP", "sha256": file_hash(event_path)}
    public["resource_ledger"]["flows_file"] = {"path": flow_path.name, "sha256": file_hash(flow_path)}
    public["resource_ledger"].pop("flows", None)
    atomic_json(attempt / "account.json", public)
    artifact_names = ["account.json", "events.jsonl.gz", "resource_flows.jsonl.gz"]
    if (attempt / "ATTEMPT_STARTED.json").is_file():
        artifact_names.append("ATTEMPT_STARTED.json")
    descriptor = {**job, "status": account["status"], "contract_hash": _WORKER["contract_hash"],
                  "directory": str(attempt.relative_to(_WORKER["output"]).as_posix()),
                  "files": {name: file_hash(attempt / name) for name in artifact_names},
                  "semantic_sha256": semantic_digest.hexdigest(), "event_count": event_count,
                  "completed_runs": account.get("metrics", {}).get("completed_runs", 0),
                  "league_matches_completed": account.get("metrics", {}).get("league_matches_completed", 0),
                  "performance": {"account_wall_seconds": elapsed, "battle_statistics": statistics,
                                  **peak_worker_memory()},
                  "observation_days": len(account.get("daily", []))}
    atomic_json(attempt / "COMMITTED.json", descriptor)
    return descriptor


def _run_job(job: dict[str, Any]) -> dict[str, Any]:
    from .account_simulator import _simulate_account
    ctx = _WORKER
    job_root = ctx["output"] / "accounts" / job["job_id"]
    job_root.mkdir(parents=True, exist_ok=True)
    attempt = Path(tempfile.mkdtemp(prefix="attempt-", dir=job_root))
    profile = ctx["scenario"]["profiles"][job["profile_index"]]
    atomic_json(attempt / "ATTEMPT_STARTED.json", {
        "schema_version": 1,
        "status": "STARTED_NOT_COMMITTED",
        "diagnostic_scope": "UNCOMMITTED_DIAGNOSTIC_NOT_POPULATION_RESULT",
        "job": copy.deepcopy(job),
        "profile": {"id": profile["id"], "index": job["profile_index"]},
        "contract_hash": ctx["contract_hash"],
        "worker_pid": os.getpid(),
        "python_version": platform.python_version(),
        "faulthandler_enabled": faulthandler.is_enabled(),
        "host_wall_time_unix_ms": time.time_ns() // 1_000_000,
    })
    options = ctx["options"]
    started = time.perf_counter()
    journals = []
    def sink(control):
        journal = EventJournal(attempt / "events.partial.jsonl", control,
            max_bytes=options["streamed_event_storage_budget"],
            retained_diagnostics=options["retained_diagnostic_budget"])
        journals.append(journal)
        return journal
    try:
        account = _simulate_account(ctx["snapshot"], ctx["adapter"], ctx["scenario"],
            ctx["scenario"]["profiles"][job["profile_index"]], job["profile_index"], job["replica"],
            ctx["coverage"], [], event_sink_factory=sink,
            simulation_work_budget=options["simulation_work_budget"])
        stats = (account.get("hostTimingMs") or {}).get("battle_statistics", {})
        return _publish_account(job, account, attempt, time.perf_counter() - started, stats)
    except Exception as exc:
        atomic_json(attempt / "failure.json", {"status": "ERROR_WORKER_ATTEMPT_NOT_COMMITTED",
            "type": type(exc).__name__, "detail": str(exc)[:2000],
            "traceback": traceback.format_exc(limit=20), "job_id": job["job_id"],
            "population_outcome": "UNKNOWN_NOT_CENSORED"})
        raise
    finally:
        for journal in journals:
            journal.finish()


def verify_commit(output: Path, descriptor: dict[str, Any]) -> None:
    directory = (output / descriptor["directory"]).resolve()
    if not directory.is_relative_to(output.resolve()):
        raise InputError("Cohort commit path escapes its output directory")
    for name, expected in descriptor["files"].items():
        path = (directory / name).resolve()
        if not path.is_relative_to(directory) or file_hash(path) != expected:
            raise InputError("Committed cohort artifact hash mismatch")


def iter_account_events(output: Path, descriptor: dict[str, Any]):
    verify_commit(output, descriptor)
    path = output / descriptor["directory"] / "events.jsonl.gz"
    count = 0
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        for line in stream:
            row = json.loads(line)
            if type(row.get("sequence")) is not int or row["sequence"] != count:
                raise InputError("Committed cohort event sequence mismatch")
            yield row["event"]
            count += 1
    if count != descriptor["event_count"]:
        raise InputError("Committed cohort event count mismatch")


def run_cohort(snapshot_root: Path, scenario: dict[str, Any], output: Path, *, workers: int = 1,
               resume: bool = False, max_accounts: int | None = None,
               simulation_work_budget: int = 1000000, retained_diagnostic_budget: int = 128,
               streamed_event_storage_budget: int = 536870912) -> dict[str, Any]:
    snapshot = CatalogSnapshot(snapshot_root)
    scenario = validate_scenario(scenario, snapshot)
    if type(workers) is not int or not 1 <= workers <= 64:
        raise InputError("workers must be an integer in [1,64]")
    if max_accounts is not None and (type(max_accounts) is not int or max_accounts < 1):
        raise InputError("max_accounts must be a positive integer")
    if type(simulation_work_budget) is not int or simulation_work_budget < 1:
        raise InputError("simulation_work_budget must be positive")
    if type(retained_diagnostic_budget) is not int or retained_diagnostic_budget < 0:
        raise InputError("retained_diagnostic_budget must be nonnegative")
    if type(streamed_event_storage_budget) is not int or streamed_event_storage_budget < 4096:
        raise InputError("streamed_event_storage_budget must be >=4096")
    options = {"simulation_work_budget": simulation_work_budget,
               "retained_diagnostic_budget": retained_diagnostic_budget,
               "streamed_event_storage_budget": streamed_event_storage_budget}
    output = Path(output).resolve()
    contract = {"schema_version": 1, "snapshot_id": snapshot.snapshot_id,
                "scenario_hash": scenario_hash(scenario), "tool_source_hashes": tool_hashes(),
                "frozen_bank_files": _bank_files(snapshot.root, scenario), "options": options}
    contract_hash = hashlib.sha256(canonical(contract).encode("utf-8")).hexdigest()
    manifest_path = output / "cohort_manifest.json"
    if resume:
        manifest = read_json(manifest_path)
        if manifest.get("status") == "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION":
            raise InputError("Resume rejected: prior cohort was invalidated by input changes; rerun into a fresh output directory")
        if manifest.get("contract_hash") != contract_hash or manifest.get("contract") != contract:
            raise InputError("Resume rejected: source/scenario/tool/bank/budget contract changed")
        for descriptor in manifest["committed"].values():
            if descriptor.get("directory"):
                verify_commit(output, descriptor)
    else:
        if output.exists() and any(output.iterdir()):
            raise InputError("New cohort output must be absent or empty")
        output.mkdir(parents=True, exist_ok=True)
        manifest = {"schema_version": 1, "contract": contract, "contract_hash": contract_hash,
                    "scenario": scenario, "jobs": jobs_for(scenario), "committed": {}, "invocations": [],
                    "status": "RUNNING", "resume_scope": "COMMITTED_ACCOUNTS_INTERRUPTED_ACCOUNT_RESTARTS_FROM_SEED",
                    "mid_account_native_state_restore": False,
                    "uncommitted_attempts_are_not_population_results": True}
        atomic_json(output / "scenario.json", scenario)
    # Recover the narrow crash window between shard commit and parent manifest.
    planned = {job["job_id"]: job for job in manifest["jobs"]}
    for marker in sorted((output / "accounts").glob("*/attempt-*/COMMITTED.json")):
        descriptor = read_json(marker)
        key = descriptor.get("job_id")
        if key not in planned:
            raise InputError("Unexpected account commit outside frozen job plan")
        if descriptor.get("contract_hash") != contract_hash or any(
                descriptor.get(field) != value for field, value in planned[key].items()):
            raise InputError("Recovered account commit has a different frozen input contract")
        verify_commit(output, descriptor)
        previous = manifest["committed"].get(key)
        if previous and previous.get("directory") and previous.get("semantic_sha256") != descriptor.get("semantic_sha256"):
            raise InputError("Conflicting committed attempts for the same logical account")
        if not previous or not previous.get("directory"):
            manifest["committed"][key] = descriptor
    # Worker errors are diagnostic placeholders, not committed account shards.
    # Recover a verified shard first; otherwise retry from the original seed.
    pending = [job for job in manifest["jobs"]
               if not manifest["committed"].get(job["job_id"], {}).get("directory")]
    selected = pending if max_accounts is None else pending[:max_accounts]
    manifest["status"] = "RUNNING"
    atomic_json(manifest_path, manifest)
    started = time.perf_counter()
    def commit(job, result=None, error=None):
        descriptor = result if result is not None else {**job, "status": "ERROR_WORKER",
            "error_type": type(error).__name__, "population_outcome": "UNKNOWN_NOT_CENSORED"}
        manifest["committed"][job["job_id"]] = descriptor
        atomic_json(manifest_path, manifest)
    if selected and workers == 1:
        _worker_initialize(str(snapshot.root), scenario, str(output), options)
        for job in selected:
            try:
                commit(job, _run_job(job))
            except Exception as exc:
                commit(job, error=exc)
    elif selected:
        with concurrent.futures.ProcessPoolExecutor(max_workers=workers,
                mp_context=multiprocessing.get_context("spawn"), initializer=_worker_initialize,
                initargs=(str(snapshot.root), scenario, str(output), options)) as pool:
            iterator = iter(selected)
            futures = {}
            def fill():
                while len(futures) < 2 * workers:
                    job = next(iterator, None)
                    if job is None:
                        break
                    futures[pool.submit(_run_job, job)] = job
            fill()
            while futures:
                done, _ = concurrent.futures.wait(futures, return_when=concurrent.futures.FIRST_COMPLETED)
                for future in done:
                    job = futures.pop(future)
                    try:
                        commit(job, future.result())
                    except Exception as exc:
                        commit(job, error=exc)
                fill()
    elapsed = time.perf_counter() - started
    manifest["invocations"].append({"workers": workers, "requested_jobs": len(selected),
                                    "wall_seconds": elapsed, "resume": resume})
    complete = len(manifest["committed"]) == len(manifest["jobs"])
    errors = sum(row["status"] != "COMPLETE" for row in manifest["committed"].values())
    manifest["status"] = ("PARTIAL_EXECUTION_ERRORS" if complete and errors else
                          "COMPLETE_WITH_DECLARED_ASSUMPTIONS" if complete else "PAUSED_COHORT_WORK_BUDGET")
    try:
        snapshot.verify()
    except InputError:
        manifest["status"] = "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION"
        atomic_json(manifest_path, manifest)
        raise
    if tool_hashes() != contract["tool_source_hashes"] or _bank_files(snapshot.root, scenario) != contract["frozen_bank_files"]:
        manifest["status"] = "INVALIDATED_INPUT_CHANGED_DURING_EXECUTION"
    manifest["planned_accounts"] = len(manifest["jobs"])
    manifest["finished_accounts"] = len(manifest["committed"])
    manifest["error_accounts"] = errors
    manifest["logical_expedition_count"] = sum(row.get("completed_runs", 0) for row in manifest["committed"].values())
    manifest["logical_league_match_count"] = sum(row.get("league_matches_completed", 0) for row in manifest["committed"].values())
    atomic_json(manifest_path, manifest)
    statistics = [row.get("performance", {}).get("battle_statistics", {}) for row in manifest["committed"].values()]
    requests = sum(row.get("requests", 0) for row in statistics)
    references = sum(row.get("reference_battles", 0) for row in statistics)
    reused = sum(row.get("model_battles", 0) for row in statistics)
    instrumented_battles = (scenario.get("runtime") or {}).get("mode", "EXACT") != "EXACT"
    recipe_rows = [row["source_recipe_cache"] for row in statistics if isinstance(row.get("source_recipe_cache"), dict)]
    recipe_deltas = [row.get("delta") or {} for row in recipe_rows]
    memory = [row.get("performance", {}).get("peak_working_set_bytes") for row in manifest["committed"].values()]
    memory = [value for value in memory if value is not None]
    atomic_json(output / "performance.json", {
        "schema_version": 1, "status": manifest["status"],
        "invocation_wall_seconds": elapsed,
        "recorded_invocation_wall_seconds_total": sum(row["wall_seconds"] for row in manifest["invocations"]),
        "logical_battle_count": requests if instrumented_battles else None,
        "reference_battle_calls": references if instrumented_battles else None,
        "battle_counter_status": ("OBSERVED_FAST_PROVIDER_BOUNDARY" if not errors else "PARTIAL_FAST_PROVIDER_OBSERVATIONS")
                                 if instrumented_battles else "NOT_INSTRUMENTED_EXACT_NOT_ZERO_BATTLES",
        "kernel_reuses": reused, "kernel_hit_rate": reused / requests if instrumented_battles and requests else None,
        "source_recipe_cache": {
            "observed_accounts": len(recipe_rows),
            "installed_accounts": sum(row.get("installed") is True for row in recipe_rows),
            "compound_transform_requests": sum(row.get("compound_sub_calls", 0) for row in recipe_deltas),
            "compound_transform_hits": sum(row.get("compound_sub_hits", 0) for row in recipe_deltas),
            "delegated_sub_calls": sum(row.get("delegate_sub_calls", 0) for row in recipe_deltas),
            "largest_observed_retained_text_bytes_estimate": max((row.get("bytes_estimate", 0) for row in recipe_rows), default=None),
            "memory_scope": "TEXT_CACHE_ESTIMATE_NOT_PROCESS_RSS_OR_CLUSTER_TOTAL",
        },
        "logical_expedition_count": manifest["logical_expedition_count"],
        "logical_league_match_count": manifest["logical_league_match_count"],
        "completed_accounts": len(manifest["committed"]) - errors, "error_accounts": errors,
        "planned_accounts": len(manifest["jobs"]),
        "largest_observed_worker_peak_bytes": max(memory) if memory else None,
        "total_concurrent_peak_memory": None,
        "total_concurrent_peak_memory_status": "NOT_MEASURED_DO_NOT_SUM_LIFETIME_PEAKS",
        "precompute_seconds": None, "precompute_cost_status": "EXTERNAL_BANK_MANIFEST_OR_NOT_PRECOMPUTED",
        "cold_warm_classification": "CALLER_MUST_DECLARE_SAME_WORKLOAD_NOT_INFERRED_FROM_HITS",
        "speedup_acceptance": "NOT_EVALUATED"})
    atomic_json(output / "accuracy_report.json", {"schema_version": 1,
        "status": "INSUFFICIENT_VALIDATION", "independent_validation_performed": False,
        "accounting_match_is_not_outcome_accuracy": True})
    return manifest
