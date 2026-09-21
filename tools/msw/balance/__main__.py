"""Command-line entry: python -B -m tools.msw.balance --help."""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from . import __version__
from .catalog_snapshot import CatalogSnapshot, InputError, read_json, write_json
from .scenario_schema import validate_scenario


def output_path(path: str | Path) -> Path:
    result = Path(path).resolve()
    project = Path(__file__).resolve().parents[3]
    owned = project / "tools/msw/balance"
    if result.is_relative_to(project) and not result.is_relative_to(owned):
        raise InputError("In-project analysis outputs must stay under tools/msw/balance")
    return result


def new_output(path: str | Path) -> Path:
    result = output_path(path)
    if result.exists() and any(result.iterdir()):
        raise InputError("Output directory is not empty; choose a new run name")
    result.mkdir(parents=True, exist_ok=True)
    return result


def run_once(snapshot: CatalogSnapshot, scenario: dict, output: Path) -> dict:
    from .account_simulator import simulate
    from .data_atlas import build_atlas
    from .report import build_report, write_report, tool_hashes
    scenario = validate_scenario(scenario, snapshot)
    snapshot.verify()
    tool_before = tool_hashes()
    started = time.perf_counter()
    result = simulate(snapshot, scenario)
    snapshot.verify()
    if tool_before != tool_hashes():
        raise InputError("Analysis implementation changed during execution; rerun against stable tool files")
    report = build_report(result, scenario, snapshot)
    report["execution"]["host_elapsed_seconds"] = time.perf_counter() - started
    write_report(report, output)
    write_json(output / "scenario.json", scenario)
    write_json(output / "input_manifest.json", snapshot.manifest)
    atlas = build_atlas(snapshot)
    from .report import write_atlas
    write_atlas(atlas, output / "data")
    return report


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description="DungeonExplorers offline growth/economy design analysis (no game writes)")
    root.add_argument("--version", action="version", version=__version__)
    sub = root.add_subparsers(dest="command", required=True)
    capture = sub.add_parser("capture", help="Capture a stable project-shaped source snapshot")
    capture.add_argument("--source", default=str(Path(__file__).resolve().parents[3]))
    capture.add_argument("--out", required=True)
    atlas = sub.add_parser("atlas", help="Export detailed CSV cells, source references, flows and numeric edit candidates")
    atlas.add_argument("--snapshot", required=True)
    atlas.add_argument("--out", required=True)
    check = sub.add_parser("check", help="Validate scenario inputs without simulating")
    check.add_argument("--scenario", required=True)
    check.add_argument("--snapshot")
    run = sub.add_parser("run", help="Run actual adapter-backed accounts under explicit user time assumptions")
    run.add_argument("--snapshot", required=True)
    run.add_argument("--scenario", required=True)
    run.add_argument("--out", required=True)
    run.add_argument("--allow-partial", action="store_true", help="Return exit 0 for an explicitly incomplete report, never hide its coverage")
    precompute = sub.add_parser("battle-precompute", help="Collect natural original battles and publish a frozen bank; not an accuracy certificate")
    precompute.add_argument("--snapshot", required=True)
    precompute.add_argument("--scenario", required=True)
    precompute.add_argument("--out", required=True)
    precompute.add_argument("--max-reference-battles", type=int, default=256)
    precompute.add_argument("--max-collected-entries", type=int, default=4096)
    precompute.add_argument("--max-collected-bytes", type=int, default=67108864)
    cohort = sub.add_parser("cohort", help="Process-isolated accounts with streamed ledgers and committed-account resume")
    cohort.add_argument("--snapshot", required=True)
    cohort.add_argument("--scenario", required=True)
    cohort.add_argument("--out", required=True)
    cohort.add_argument("--workers", type=int, default=1)
    cohort.add_argument("--resume", action="store_true")
    cohort.add_argument("--max-accounts", type=int)
    cohort.add_argument("--simulation-work-budget", type=int, default=1000000)
    cohort.add_argument("--retained-diagnostic-budget", type=int, default=128)
    cohort.add_argument("--streamed-event-storage-budget", type=int, default=536870912)
    cohort_report = sub.add_parser("cohort-report", help="Rebuild disk-backed cohort summary and detail index")
    cohort_report.add_argument("--out", required=True)
    overlay = sub.add_parser("overlay", help="Create an analysis-only candidate snapshot; never update source catalogs")
    overlay.add_argument("--snapshot", required=True)
    overlay.add_argument("--changes", required=True)
    overlay.add_argument("--out", required=True)
    compare = sub.add_parser("compare", help="Pair matched seeds and compare baseline/candidate reports")
    compare.add_argument("--baseline", required=True)
    compare.add_argument("--candidate", required=True)
    compare.add_argument("--goals")
    compare.add_argument("--contract", choices=("STRICT", "MODEL_BALANCE"), default="STRICT")
    compare.add_argument("--out", required=True)
    pack = sub.add_parser("agent-pack", help="Prepare an auditable handoff for an AI agent and natural-language design intent")
    pack.add_argument("--snapshot", required=True)
    pack.add_argument("--report", required=True)
    pack.add_argument("--intent-file", required=True)
    pack.add_argument("--out", required=True)
    sweep = sub.add_parser("sweep", help="Evaluate a bounded, explicit numeric candidate grid against design goals")
    sweep.add_argument("--snapshot", required=True)
    sweep.add_argument("--scenario", required=True)
    sweep.add_argument("--search-plan", required=True)
    sweep.add_argument("--out", required=True)
    explain = sub.add_parser("explain", help="Read one profile/target and its recorded blockers without dumping raw account state")
    explain.add_argument("--report", required=True)
    explain.add_argument("--profile", required=True)
    explain.add_argument("--target", required=True)
    good = sub.add_parser("good-player", help="Fast expected-value content sizing from real pre-retention hunt samples")
    good.add_argument("--snapshot", required=True)
    good.add_argument("--scenario", required=True)
    good.add_argument("--reference", required=True, help="Completed cohort with current pre-retention expedition evidence")
    good.add_argument("--safe-escape-probability", type=float, default=0.8)
    good.add_argument("--out", required=True)
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        if args.command == "capture":
            output = new_output(args.out)
            snapshot = CatalogSnapshot.capture(args.source, output)
            print(f"snapshot={snapshot.snapshot_id} files={len(snapshot.manifest['files'])} catalogs={len(snapshot.tables())}")
        elif args.command == "atlas":
            from .data_atlas import build_atlas
            from .report import write_atlas
            snapshot = CatalogSnapshot(args.snapshot)
            atlas = build_atlas(snapshot)
            write_atlas(atlas, new_output(args.out))
            print(f"tables={len(atlas['tables'])} knobs={len(atlas['knobs'])} resource_edges={len(atlas['flows'])}")
        elif args.command == "check":
            snapshot = CatalogSnapshot(args.snapshot) if args.snapshot else None
            scenario = validate_scenario(read_json(Path(args.scenario)), snapshot)
            print(f"VALID scenario profiles={len(scenario['profiles'])} accounts_per_profile={scenario['count']}")
        elif args.command == "run":
            snapshot = CatalogSnapshot(args.snapshot)
            output = new_output(args.out)
            try:
                report = run_once(snapshot, read_json(Path(args.scenario)), output)
            except Exception as exc:
                write_json(output / "failure.json", {"status": "FAILED_NO_ESTIMATE", "type": type(exc).__name__,
                                                     "detail": str(exc)[:2000], "snapshot_id": snapshot.snapshot_id})
                raise
            print(f"status={report['status']} accounts={len(report['accounts'])} output={output}")
            if report["status"] != "COMPLETE_WITH_DECLARED_ASSUMPTIONS" and not args.allow_partial:
                return 4
        elif args.command == "battle-precompute":
            from .battle_precompute import precompute
            result = precompute(CatalogSnapshot(args.snapshot), read_json(Path(args.scenario)), new_output(args.out),
                                max_reference_battles=args.max_reference_battles,
                                max_collected_entries=args.max_collected_entries,
                                max_collected_bytes=args.max_collected_bytes)
            print(f"status={result['status']} source_accounts={result['source_account_count']} "
                  f"bank={result['kernel_bank_id']} expeditions={result['logical_expedition_count']}")
            if result["status"] != "COLLECTED_NOT_VALIDATED":
                return 4
        elif args.command == "cohort":
            from .cohort_runner import run_cohort
            from .cohort_report import build_cohort_report
            output = output_path(args.out) if args.resume else new_output(args.out)
            manifest = run_cohort(Path(args.snapshot), read_json(Path(args.scenario)), output,
                workers=args.workers, resume=args.resume, max_accounts=args.max_accounts,
                simulation_work_budget=args.simulation_work_budget,
                retained_diagnostic_budget=args.retained_diagnostic_budget,
                streamed_event_storage_budget=args.streamed_event_storage_budget)
            build_cohort_report(output)
            print(f"status={manifest['status']} accounts={manifest['finished_accounts']}/{manifest['planned_accounts']} "
                  f"expeditions={manifest['logical_expedition_count']} output={output}")
            if manifest["status"] != "COMPLETE_WITH_DECLARED_ASSUMPTIONS":
                return 4
        elif args.command == "cohort-report":
            from .cohort_report import build_cohort_report
            report = build_cohort_report(output_path(args.out))
            print(f"status={report['status']} accounts={report['account_count']}")
        elif args.command == "overlay":
            snapshot = CatalogSnapshot(args.snapshot)
            candidate = snapshot.apply_overlay(read_json(Path(args.changes)), new_output(args.out))
            print(f"candidate={candidate.snapshot_id} changed_cells={len(candidate.manifest['changes'])} source_unchanged=true")
        elif args.command == "compare":
            from .compare import compare_reports, write_comparison
            goals = read_json(Path(args.goals)) if args.goals else None
            result = compare_reports(read_json(Path(args.baseline)), read_json(Path(args.candidate)), goals,
                                     comparison_kind=args.contract)
            write_comparison(result, new_output(args.out))
            print(f"comparison={result['status']} paired_accounts={result['paired_accounts']}")
        elif args.command == "agent-pack":
            from .agent_interface import create_pack
            snapshot = CatalogSnapshot(args.snapshot)
            report = read_json(Path(args.report))
            intent = Path(args.intent_file).read_text(encoding="utf-8-sig")
            pack = create_pack(snapshot, report, intent, new_output(args.out))
            print(f"pack={pack['status']} original_intent_preserved=true automatic_game_edits=false")
        elif args.command == "sweep":
            from .search import run_sweep
            result = run_sweep(CatalogSnapshot(args.snapshot), read_json(Path(args.scenario)),
                               read_json(Path(args.search_plan)), new_output(args.out), run_once)
            print(f"sweep={result['status']} candidates={len(result['candidates'])}")
        elif args.command == "explain":
            import json
            report = read_json(Path(args.report))
            profile = next((p for p in report["summary"]["profiles"] if p["profile_id"] == args.profile), None)
            if profile is None:
                raise InputError("Unknown report profile")
            target = next((t for t in profile["targets"] if t["target_id"] == args.target), None)
            if target is None:
                raise InputError("Unknown report target")
            print(json.dumps({"target": target, "blockers": profile["blockers"], "coverage": report["coverage"]}, ensure_ascii=False, indent=2))
        elif args.command == "good-player":
            from .good_player_model import run_good_player_model
            result = run_good_player_model(CatalogSnapshot(args.snapshot), read_json(Path(args.scenario)),
                                           Path(args.reference), new_output(args.out),
                                           safe_escape_probability=args.safe_escape_probability)
            print(f"status={result['status']} safe_escape={result['safe_escape_probability']:.3f} "
                  f"profiles={len(result['profiles'])} output={output_path(args.out)}")
        return 0
    except (InputError, ValueError, OSError, RuntimeError) as exc:
        print(f"ERROR {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
