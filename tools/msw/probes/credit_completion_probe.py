"""Read source/evidence and measure the actual diagnostic helper; no native DB calls.

The microbenchmark uses a synthetic single value ONLY to measure host helper
overhead, never to claim game payload savings, platform latency or capacity.
An optional evidence output must be a new file in the approved evidence folder.
--verify runs only the explicit affected host regressions, not a full project run.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
import statistics
import subprocess
import sys
import time
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "Docs/Operations/ReviewEvidence/2026-09-19"
EVIDENCE_ROOT = ROOT / "Docs/Operations/ReviewEvidence"
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, _LUA_WORDS


def sha256(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None


def baseline_review() -> dict:
    log = EVIDENCE / "db_credit_resume_all3.log"
    text = log.read_text(encoding="utf-16").replace("\r\n", "\n")
    position = text.rfind('\n{\n  "ok":')
    if position < 0:
        raise ValueError("Full-host log has no terminal JSON summary")
    summary = json.loads(text[position + 1:])
    assert summary["total"] == len(summary["suites"])
    assert summary["passed"] == sum(row["ok"] for row in summary["suites"])
    baseline = json.loads((EVIDENCE / "db_credit_resume_all3_inputs.json").read_text(encoding="utf-8-sig"))
    changes = []
    for row in baseline["sourceInputs"]:
        path = Path(row["Path"]).resolve()
        if not path.is_relative_to(ROOT):
            raise ValueError("Baseline path is outside this workspace")
        current = sha256(path)
        if current != row["Hash"].lower():
            changes.append({"file": path.relative_to(ROOT).as_posix(), "before": row["Hash"].lower(), "now": current})
    catalog = json.loads((ROOT / "tools/msw/tests/test_catalog.json").read_text(encoding="utf-8-sig"))
    core = {row["file"] for row in catalog["tests"] if row["priority"] == "core"}
    previous = {row["file"]: row for row in summary["suites"]}
    return {"log": log.relative_to(ROOT).as_posix(), "logSha256": sha256(log),
            "summary": summary, "sourceBaselineCount": len(baseline["sourceInputs"]),
            "changedInputs": changes,
            "previousCoreSubsetPassed": sum(row["ok"] for name, row in previous.items() if name in core),
            "previousCoreSubsetTotal": len(core.intersection(previous)),
            "newRegisteredFiles": [row["file"] for row in catalog["tests"]
                                   if row["priority"] != "maker" and row["file"] not in previous],
            "reuseScope": "Per-file source evidence only; changed or new inputs require targeted verification. Native engine is not covered."}


def io_map() -> list[dict]:
    calls = re.compile(r":(BatchGetAndWait|GetAndWait|BatchSetAndWait|SetAndWait|SetByInfoAndWait|"
                       r"TransactSetAndWait|UpdateAndWait|BatchDeleteAndWait|DeleteAndWait|"
                       r"GetSortedAndWait|GetPagesAndWait|LoadNextPageAndWait|IncreaseAndWait)\s*\(")
    result = []
    for path in sorted((ROOT / "RootDesk/MyDesk").rglob("*.mlua")):
        text = path.read_text(encoding="utf-8-sig")
        masked = _LUA_WORDS.sub(lambda match: " " * len(match.group())
                                if match.group("string") or match.group("comment") else match.group(), text)
        for match in calls.finditer(masked):
            before = text[max(0, match.start() - 550):match.start()]
            after = text[match.end():match.end() + 500]
            begin = "BeginStoragePageObservation" if match.group(1) == "LoadNextPageAndWait" else "BeginStorageObservation"
            result.append({"file": path.relative_to(ROOT).as_posix(), "line": text.count("\n", 0, match.start()) + 1,
                           "method": match.group(1), "failOpenObservationNearby":
                           begin in before and "FinishStorageObservation" in after and "pcall(function()" in before})
    return result


def watched_source_hashes() -> dict[str, str]:
    """Fingerprint visible project inputs, including new files, not generated evidence.

    Broad coverage is intentional for the whole catalog. The comparison is evidence
    of input stability, not a proof that every file was consumed by every test.
    """
    names = subprocess.check_output(
        ['git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z'], cwd=ROOT
    ).decode('utf-8').split('\0')
    skipped = ('Docs/Operations/ReviewEvidence/', 'Docs/Operations/Reviews/',
               '.ai-bridge/', 'Archive/', '.git/')
    result = {}
    for name in sorted(set(names)):
        if not name or name.startswith(skipped) or '/__pycache__/' in name or name.endswith('.pyc'):
            continue
        source = (ROOT / name).resolve()
        if not source.is_relative_to(ROOT):
            raise ValueError('Source manifest escapes the project')
        if source.is_file():
            result[name] = sha256(source)
    return result


def changed_sources(before: dict, after: dict) -> list[str]:
    return sorted(name for name in before.keys() | after.keys() if before.get(name) != after.get(name))


def parse_catalog_summary(text: str, *, requested_suite: str | None = None,
                          expected_files: list[str] | None = None,
                          expected_maker_files: list[str] | None = None) -> dict:
    """Accept only the runner's terminal summary, never infer PASS from earlier logs."""
    matches = list(re.finditer(r'(?m)^\{\r?\n\s*"ok":', text))
    if not matches:
        raise ValueError('Catalog runner did not emit its terminal JSON summary')
    result = json.loads(text[matches[-1].start():])
    rows = result.get('suites')
    if not isinstance(rows, list) or not rows:
        raise ValueError('Catalog result has no executed host tests')
    if (type(result.get('ok')) is not bool or type(result.get('passed')) is not int
            or type(result.get('total')) is not int
            or any(not isinstance(row, dict) or type(row.get('ok')) is not bool for row in rows)
            or result['total'] != len(rows)
            or result['passed'] != sum(row['ok'] for row in rows)
            or result['ok'] != all(row['ok'] for row in rows)):
        raise ValueError('Catalog summary counters disagree with the actual suite records')
    names = [row.get('file') for row in rows]
    if any(not isinstance(name, str) or not name for name in names) or len(names) != len(set(names)):
        raise ValueError('Catalog result has invalid or duplicated test identities')
    if result.get('scope') != 'host-only; Maker verification is separate':
        raise ValueError('Unexpected catalog execution scope')
    if any(row['ok'] and (type(row.get('exitCode')) is not int or row['exitCode'] != 0) for row in rows):
        raise ValueError('Passing suite must have a successful actual process exit')
    if requested_suite is not None and result.get('suite') != requested_suite:
        raise ValueError('Terminal suite differs from the requested catalog scope')
    if expected_files is not None and (len(expected_files) != len(set(expected_files))
                                      or set(names) != set(expected_files)):
        raise ValueError('Executed host files do not exactly match the requested catalog')
    if expected_maker_files is not None:
        not_run = result.get('makerNotRun')
        if (not isinstance(not_run, list) or any(not isinstance(name, str) for name in not_run)
                or len(not_run) != len(set(not_run)) or set(not_run) != set(expected_maker_files)):
            raise ValueError('Native not-run list differs from the requested catalog')
    return result


def verify_catalog(output: Path, suite: str) -> dict:
    """Wrap the existing catalog runner; no test selection/assertion is replaced."""
    log = output.with_name(output.stem + '.log')
    inputs = output.with_name(output.stem + '_inputs.json')
    if output.exists() or log.exists() or inputs.exists():
        raise ValueError('Choose a fresh output name; existing evidence is immutable')
    before = watched_source_hashes()
    catalog = json.loads((ROOT / 'tools/msw/tests/test_catalog.json').read_text(encoding='utf-8-sig'))
    expected = [row for row in catalog['tests'] if suite == 'all'
                or (row['priority'] == 'core' if suite == 'core' else row['group'] == suite)]
    expected_files = [row['file'] for row in expected if row['priority'] != 'maker']
    expected_maker = [row['file'] for row in expected if row['priority'] == 'maker']
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    branch = subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip()
    index_sha = hashlib.sha256(subprocess.check_output(['git', 'diff', '--cached', '--binary'], cwd=ROOT)).hexdigest()
    started = datetime.datetime.now(datetime.timezone.utc).isoformat()
    manifest = {'startedAtUtc': started, 'head': head, 'branch': branch,
                'indexDiffSha256': index_sha, 'sourceHashes': before,
                'scope': 'Visible tracked/untracked project inputs, excluding evidence, historical archives and pycache'}
    with inputs.open('x', encoding='utf-8') as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2)
    command = ['node', 'tools/msw/tests/run_architecture_review.cjs', '--suite', suite]
    env = dict(os.environ, PYTHONUTF8='1', PYTHONDONTWRITEBYTECODE='1', PYTHON=sys.executable)
    print('CATALOG_START', suite, 'inputs=' + str(len(before)), flush=True)
    start = time.perf_counter()
    with log.open('xb') as stream:
        # Each child is still bounded by the real runner's existing 180-second limit.
        with subprocess.Popen(command, cwd=ROOT, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT) as process:
            for line in process.stdout:
                stream.write(line)
                stream.flush()
                if line.startswith(b'=== '):
                    print(line.decode('utf-8', errors='replace').strip(), flush=True)
            code = process.wait()
    after = watched_source_hashes()
    error, summary = None, None
    try:
        summary = parse_catalog_summary(log.read_text(encoding='utf-8'), requested_suite=suite,
                                        expected_files=expected_files, expected_maker_files=expected_maker)
    except (ValueError, UnicodeError) as exc:
        error = str(exc)
    changed = changed_sources(before, after)
    head_preserved = head == subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    branch_preserved = branch == subprocess.check_output(['git', 'branch', '--show-current'], cwd=ROOT, text=True).strip()
    index_preserved = index_sha == hashlib.sha256(subprocess.check_output(['git', 'diff', '--cached', '--binary'], cwd=ROOT)).hexdigest()
    result = {'command': command, 'exitCode': code, 'startedAtUtc': started,
              'finishedAtUtc': datetime.datetime.now(datetime.timezone.utc).isoformat(),
              'elapsedSeconds': time.perf_counter() - start, 'summary': summary,
              'summaryError': error, 'sourceInputCount': len(before),
              'changedInputsDuringRun': changed,
              'inputManifest': inputs.relative_to(ROOT).as_posix(), 'inputManifestSha256': sha256(inputs),
              'log': log.relative_to(ROOT).as_posix(), 'logSha256': sha256(log),
              'headPreserved': head_preserved, 'branchPreserved': branch_preserved, 'indexPreserved': index_preserved,
              'expectedHostFiles': expected_files, 'expectedMakerNotRun': expected_maker,
              'unchangedInputHostPass': code == 0 and error is None and summary is not None and summary['ok'] and not changed
                  and head_preserved and branch_preserved and index_preserved,
              'scope': 'Existing host catalog only; no Maker, native DataStorage, payments or deployment.'}
    with output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(json.dumps({key: result[key] for key in ('exitCode', 'sourceInputCount', 'changedInputsDuringRun',
                       'summaryError', 'unchangedInputHostPass', 'logSha256')}, ensure_ascii=True), flush=True)
    if summary is not None:
        print('CATALOG_RESULT', str(summary['passed']) + '/' + str(summary['total']), flush=True)
    return result


def helper_overhead() -> dict:
    harness = create_harness()
    lua = harness.lua
    harness.load_class("DiagnosticLogLogic")
    lua.execute("""
        _UtilLogic.ElapsedSeconds=100
        function benchmarkStorageHelper(enabled, count)
            _DiagnosticLogLogic:ConfigureStorageMetrics(enabled)
            local values={value=string.rep('x',4001)}
            for index=1,count do
                local io,activity=nil,nil
                pcall(function() io=_DiagnosticLogLogic:BeginStorageObservation('SHARED_SET','SetAndWait',values,1,'',1) end)
                pcall(function() _DiagnosticLogLogic:FinishStorageObservation(io,0,'') end)
                pcall(function() activity=_DiagnosticLogLogic:BeginStorageObservation('ACCOUNT_OPERATION','Activity',nil,0,'AUTO_STEP',1) end)
                pcall(function() _DiagnosticLogLogic:FinishStorageObservation(activity,0,'') end)
            end
        end
    """)
    count = 10000
    samples = {"disabled": [], "enabled": []}
    for repetition in range(5):
        for enabled in ([False, True] if repetition % 2 == 0 else [True, False]):
            lua.execute("collectgarbage('collect')")
            start = time.perf_counter()
            lua.globals().benchmarkStorageHelper(enabled, count)
            samples["enabled" if enabled else "disabled"].append((time.perf_counter() - start) * 1000)
    lua.execute("""
        _DiagnosticLogLogic:ConfigureStorageMetrics(true)
        collectgarbage('collect'); emptyHeapKiB=collectgarbage('count')
        for site in pairs(_DiagnosticLogLogic.StorageMetricSites) do
            for reason in pairs(_DiagnosticLogLogic.StorageMetricReasons) do
                local token=_DiagnosticLogLogic:BeginStorageObservation(site,'Activity',nil,0,reason,1)
                _DiagnosticLogLogic:FinishStorageObservation(token,0,'')
            end
        end
        collectgarbage('collect'); observedHeapKiB=collectgarbage('count')
        observedBucketCount=#_DiagnosticLogLogic._T.storageMetricState.order
        assert(observedBucketCount<=128)
        _DiagnosticLogLogic:OnEndPlay()
        collectgarbage('collect'); releasedHeapKiB=collectgarbage('count')
        assert(_DiagnosticLogLogic._T.storageMetricState==nil)
    """)
    medians = {key: statistics.median(values) for key, values in samples.items()}
    return {"iterationsPerSample": count, "samplesMs": samples, "medianMs": medians,
            "addedMicrosecondsPerIoAndActivityPair": (medians["enabled"] - medians["disabled"]) * 1000 / count,
            "boundedBucketCount": lua.globals().observedBucketCount,
            "emptyHeapKiB": lua.globals().emptyHeapKiB, "observedHeapKiB": lua.globals().observedHeapKiB,
            "releasedHeapKiB": lua.globals().releasedHeapKiB,
            "scope": "Host Lua 5.4 counter/helper microbenchmark including caller pcall; synthetic value, no DB/codec/gameplay. Not native latency or total peak heap."}


def verify_affected(output: Path) -> dict:
    targets = [
        "tools/msw/tests/storage/storage_credit_observation_regression.py",
        "tools/msw/tests/storage/bootstrap_load_retry_regression.py",
        "tools/msw/tests/storage/login_hook_failure_regression.py",
        "tools/msw/tests/storage/review2_request_lifecycle_regression.py",
        "tools/msw/tests/exploration/live_auto_checkpoint_regression.py",
        "tools/msw/tests/storage/storage_credit_exhaustion_regression.py",
        "tools/msw/tests/storage/active_run_codec_credit_regression.py",
        "tools/msw/tests/storage/checkpoint_decode_failure_regression.py",
        "tools/msw/tests/economy/market_outbox_credit_regression.py",
        "tools/msw/optimization_regression.py",
        "tools/msw/security_hardening_regression.py",
        "tools/msw/architecture_contract_regression.cjs",
        "tools/msw/tests/tooling/storage_credit_report.test.cjs",
    ]
    logs = [output.with_name(output.stem + f"_{i:02}.log") for i in range(1, len(targets) + 1)]
    if any(path.exists() for path in logs):
        raise ValueError("A verification log already exists; select a new output name")
    watched = set(ROOT / file for file in targets)
    for directory, suffixes in [(ROOT / "RootDesk", {".mlua", ".csv"}),
                                (ROOT / "Environment", {".mlua"}),
                                (ROOT / "tools/msw", {".py", ".json"})]:
        watched.update(path for path in directory.rglob("*") if path.is_file() and path.suffix in suffixes)
    watched.add(ROOT / "tools/msw/storage_credit_report.cjs")
    before = {path.relative_to(ROOT).as_posix(): sha256(path) for path in sorted(watched)}
    results = []
    env = dict(os.environ, PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for file, log in zip(targets, logs):
        command = ([sys.executable, "-B", file] if file.endswith(".py") else
                   ["node", "--test", file] if file.endswith(".test.cjs") else ["node", file])
        print("VERIFY", file, flush=True)
        start = time.perf_counter()
        error = None
        with log.open("xb") as stream:
            try:
                completed = subprocess.run(command, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=180)
                code = completed.returncode
            except (subprocess.TimeoutExpired, OSError) as exc:
                code, error = None, str(exc)
                stream.write(("\nVERIFICATION ERROR: " + error + "\n").encode("utf-8"))
        rows = log.read_text(encoding="utf-8", errors="replace")
        counts = re.findall(r"Ran (\d+) tests? in", rows)
        results.append({"file": file, "command": command, "exitCode": code, "ok": code == 0 and error is None,
                        "elapsedSeconds": time.perf_counter() - start, "error": error,
                        "reportedUnittestCounts": [int(value) for value in counts],
                        "log": log.relative_to(ROOT).as_posix(), "logSha256": sha256(log)})
        print("PASS" if results[-1]["ok"] else "FAIL", file, flush=True)
        if not results[-1]["ok"]:
            print(rows[-2400:], flush=True)
    changed = [file for file, digest in before.items() if sha256(ROOT / file) != digest]
    return {"scope": "affected host regressions only; excludes unrelated changing UI assets/builders and native Maker tests",
            "passed": sum(row["ok"] for row in results), "total": len(results), "results": results,
            "inputHashes": before, "changedInputsDuringRun": changed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--verify", action="store_true", help="Run affected host checks with new individual logs beside --output")
    parser.add_argument('--catalog-suite', choices=('all', 'core', 'storage', 'economy', 'lifecycle',
                                                  'league', 'exploration', 'ui', 'tooling'),
                        help='Run the existing catalog with before/after source hashes and a preserved terminal result')
    args = parser.parse_args()
    output = args.output.resolve() if args.output else None
    if output is not None and (not output.is_relative_to(EVIDENCE_ROOT) or output.exists()):
        raise ValueError("Output must be a new file inside " + str(EVIDENCE_ROOT))
    if args.catalog_suite:
        if args.verify or output is None:
            parser.error('--catalog-suite requires --output and cannot be combined with --verify')
        result = verify_catalog(output, args.catalog_suite)
        if not result['unchangedInputHostPass']:
            raise SystemExit(1)
        return
    if args.verify and output is None:
        raise ValueError("--verify requires --output to preserve every result")
    locations = io_map()
    report = {"recordedAtUtc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
              "head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
              "indexDiffSha256": hashlib.sha256(subprocess.check_output(["git", "diff", "--cached", "--binary"], cwd=ROOT)).hexdigest(),
              "fullHostEvidence": baseline_review(), "sourceCallSiteCount": len(locations),
              "allCallSitesHaveNearbyObservation": all(row["failOpenObservationNearby"] for row in locations),
              "sourceCallSites": locations, "helperOverhead": None if args.verify else helper_overhead(),
              "sourceHashes": {name: sha256(ROOT / name) for name in [
                  "tools/msw/mlua_test_harness.py", "tools/msw/storage_credit_report.cjs",
                  "RootDesk/MyDesk/Shared/Common/DiagnosticLogLogic.mlua",
                  "Docs/Operations/Continuous_Review_Control.md", "Docs/Operations/Continuous_Review_Contract.md"]},
              "scope": "Read-only host evidence and source map, not runtime reachability, complete game lifecycle cost or operational PASS."}
    if args.verify:
        report["verification"] = verify_affected(output)
        report["finishedAtUtc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    text = json.dumps(report, ensure_ascii=True, indent=2)
    if output is None:
        print(text)
    else:
        with output.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
        print(json.dumps({"output": output.relative_to(ROOT).as_posix(),
                          "sourceCallSites": len(locations), "unobserved": sum(not row["failOpenObservationNearby"] for row in locations),
                          "changedInputs": [row["file"] for row in report["fullHostEvidence"]["changedInputs"]],
                          "helperOverhead": report["helperOverhead"]}, indent=2))
    if args.verify:
        verification = report["verification"]
        print(json.dumps({"passed": verification["passed"], "total": verification["total"],
                          "changedInputsDuringRun": verification["changedInputsDuringRun"]}))
        if verification["passed"] != verification["total"] or verification["changedInputsDuringRun"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
