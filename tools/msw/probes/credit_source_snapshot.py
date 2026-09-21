"""Create a byte-exact frozen host-input root with honest Git provenance.

The source set is the current Git tracked working tree plus non-ignored untracked
files.  This preserves dirty/untracked host inputs used by broad catalog guards
without copying ignored run artifacts.  The generated root gets an isolated Git
index/HEAD and read-only object alternates so existing Git-based recorders keep
observing the captured state rather than the parent working tree.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import datetime as dt
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Any


ROOT = Path(__file__).resolve().parents[3]
SNAPSHOT_BASE = ROOT / ".builder-work/db-credit-resume5"
DEFAULT_NAME = "frozen_host01"
MANIFEST_REL = Path(".snapshot/capture_manifest.json")
MAX_FILES = 60000
MAX_BYTES = 8 * 1024 * 1024 * 1024
IO_WORKERS = 4
RECORDER_EXPLICIT_INPUTS = (
    "AGENTS.md",
    "Docs/Architecture_Guide.md",
    "Docs/GameDesignDocument.md",
    "Docs/StateMachine_Matrix.md",
    "tools/msw/tests/README.md",
    "Docs/Operations/MSW_Responsibility_Boundary.md",
)


def _git(root: Path, *args: str, text: bool = False) -> bytes | str:
    command = ["git", "-c", "core.quotepath=false", *args]
    return subprocess.check_output(command, cwd=root, text=text)


def _utc() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _decode_paths(raw: bytes) -> list[str]:
    return [part.decode("utf-8") for part in raw.split(b"\0") if part]


def source_paths(root: Path = ROOT) -> tuple[list[str], list[str], list[str]]:
    tracked = sorted(set(_decode_paths(_git(root, "ls-files", "--cached", "-z"))))
    untracked = sorted(set(_decode_paths(_git(root, "ls-files", "--others", "--exclude-standard", "-z"))))
    if any(name.startswith(".builder-work/db-credit-resume5/") for name in tracked + untracked):
        raise AssertionError("snapshot output unexpectedly entered the source input set")
    # credit_capacity_scenario.producer_hashes intentionally ignores Git ignore
    # rules and fingerprints every game .mlua/.csv and every tools/msw .py.  Add
    # that exact namespace even when old balance run copies are ignored, otherwise
    # the frozen root would silently narrow the guard.
    producer_paths = set((root / "RootDesk").rglob("*.mlua"))
    producer_paths.update((root / "RootDesk").rglob("*.csv"))
    producer_paths.update((root / "tools/msw").rglob("*.py"))
    producer_names = {path.relative_to(root).as_posix() for path in producer_paths if path.is_file()}
    recorder_explicit = {name for name in RECORDER_EXPLICIT_INPUTS if (root / name).is_file()}
    existing: list[str] = []
    missing_tracked: list[str] = []
    for name in sorted(set(tracked) | set(untracked) | producer_names | recorder_explicit):
        parts = Path(name).parts
        if "__pycache__" in parts or name.endswith(".pyc"):
            continue
        path = root / name
        if path.is_file():
            if path.is_symlink():
                raise ValueError("snapshot input symlink requires explicit handling: " + name)
            existing.append(name)
        elif name in tracked:
            missing_tracked.append(name)
    if len(existing) > MAX_FILES:
        raise ValueError("snapshot source file count exceeds bounded capture limit")
    total = sum((root / name).stat().st_size for name in existing)
    if total > MAX_BYTES:
        raise ValueError("snapshot source bytes exceed bounded capture limit")
    return existing, tracked, missing_tracked


def _status(root: Path) -> bytes:
    return _git(root, "status", "--porcelain=v1", "-z", "-uall")


def _index_path(root: Path) -> Path:
    value = str(_git(root, "rev-parse", "--git-path", "index", text=True)).strip()
    path = Path(value)
    return path if path.is_absolute() else (root / path).resolve()


def _git_dir(root: Path) -> Path:
    return Path(str(_git(root, "rev-parse", "--absolute-git-dir", text=True)).strip()).resolve()


def _git_state(root: Path) -> dict[str, Any]:
    index = _index_path(root)
    status = _status(root)
    branch = str(_git(root, "branch", "--show-current", text=True)).strip()
    return {
        "capturedAtUtc": _utc(),
        "head": str(_git(root, "rev-parse", "HEAD", text=True)).strip(),
        "branch": branch,
        "indexSha256": _sha_file(index),
        "indexBytes": index.stat().st_size,
        "writeTree": str(_git(root, "write-tree", text=True)).strip(),
        "statusSha256": _sha_bytes(status),
        "statusBytes": len(status),
        "statusEntries": _decode_paths(status),
    }


def _copy_one(source: Path, target: Path) -> tuple[str, int]:
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    size = 0
    with source.open("rb") as src, target.open("xb") as dst:
        while True:
            chunk = src.read(1024 * 1024)
            if not chunk:
                break
            dst.write(chunk)
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _copy_selected(source_root: Path, target_root: Path,
                   names: list[str]) -> dict[str, dict[str, Any]]:
    """Copy exact selected bytes with bounded host I/O parallelism."""
    def copy(name: str) -> tuple[str, dict[str, Any]]:
        sha, size = _copy_one(source_root / name, target_root / name)
        return name, {"sha256": sha, "bytes": size}

    with ThreadPoolExecutor(max_workers=IO_WORKERS, thread_name_prefix="credit-snapshot-copy") as executor:
        return {name: row for name, row in executor.map(copy, names)}


def _capture_runtime_dependencies(snapshot: Path) -> dict[str, Any]:
    """Vendor the exact Lupa package used by this host into the frozen root.

    Host regressions load native Lua through Lupa.  Keeping its Python package and
    extension modules under ``.snapshot/python_deps`` lets captured-root runs put
    that directory first on PYTHONPATH instead of silently depending on a later
    site-packages update.  The Python executable itself is recorded by exact hash.
    """
    import lupa

    package = Path(lupa.__file__).resolve().parent
    if not package.is_dir():
        raise AssertionError("loaded Lupa package directory is unavailable")
    destination = snapshot / ".snapshot/python_deps/lupa"
    rows: dict[str, dict[str, Any]] = {}
    for source in sorted(path for path in package.rglob("*") if path.is_file()):
        relative = source.relative_to(package).as_posix()
        target = destination / relative
        sha, size = _copy_one(source, target)
        if _sha_file(target) != sha:
            raise AssertionError("vendored Lupa dependency hash mismatch: " + relative)
        rows[relative] = {"sha256": sha, "bytes": size}
    executable = Path(sys.executable).resolve()
    report = {
        "pythonExecutable": executable.as_posix(),
        "pythonExecutableSha256": _sha_file(executable),
        "pythonVersion": sys.version,
        "lupaSourcePackage": package.as_posix(),
        "vendoredPackageRelativePath": ".snapshot/python_deps/lupa",
        "fileCount": len(rows),
        "bytes": sum(row["bytes"] for row in rows.values()),
        "files": rows,
        "runContract": "prepend <snapshot>/.snapshot/python_deps to PYTHONPATH for captured-root host execution",
    }
    _write_manifest(snapshot / ".snapshot/runtime_dependencies.json", report)
    return report


def _install_git_metadata(source: Path, snapshot: Path, state: dict[str, Any]) -> dict[str, Any]:
    subprocess.check_call(["git", "init", "-q", str(snapshot)])
    source_git = _git_dir(source)
    target_git = snapshot / ".git"
    alternates = target_git / "objects/info/alternates"
    alternates.parent.mkdir(parents=True, exist_ok=True)
    object_store = (source_git / "objects").resolve()
    alternates.write_bytes(str(object_store).encode("utf-8"))
    subprocess.check_call(["git", "-C", str(snapshot), "config", "core.filemode", "false"])
    subprocess.check_call(["git", "-C", str(snapshot), "config", "core.symlinks", "false"])
    subprocess.check_call(["git", "-C", str(snapshot), "config", "core.ignorecase", "true"])
    shutil.copyfile(_index_path(source), target_git / "index")
    head = state["head"]
    branch = state["branch"]
    if branch:
        ref = "refs/heads/" + branch
        ref_path = target_git / ref
        ref_path.parent.mkdir(parents=True, exist_ok=True)
        ref_path.write_text(head + "\n", encoding="ascii")
        (target_git / "HEAD").write_text("ref: " + ref + "\n", encoding="ascii")
    else:
        (target_git / "HEAD").write_text(head + "\n", encoding="ascii")
    info_exclude = target_git / "info/exclude"
    with info_exclude.open("a", encoding="utf-8") as stream:
        stream.write("/.snapshot/\n")
    return {
        "mode": "isolated-index-head-with-read-only-object-alternates",
        "sourceGitDir": source_git.as_posix(),
        "objectAlternates": object_store.as_posix(),
        "snapshotIndexSha256": _sha_file(target_git / "index"),
    }


def _load_producer_hashes(root: Path) -> dict[str, str]:
    source = root / "tools/msw/probes/credit_capacity_scenario.py"
    spec = importlib.util.spec_from_file_location("_snapshot_capacity_" + hashlib.sha1(str(root).encode()).hexdigest(), source)
    if spec is None or spec.loader is None:
        raise ImportError("cannot load captured producer hash implementation")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module.producer_hashes()


def _hash_selected(root: Path, names: list[str]) -> dict[str, str | None]:
    def hash_one(name: str) -> tuple[str, str | None]:
        path = root / name
        return name, _sha_file(path) if path.is_file() else None

    with ThreadPoolExecutor(max_workers=IO_WORKERS, thread_name_prefix="credit-snapshot-hash") as executor:
        return {name: sha for name, sha in executor.map(hash_one, names)}


def _write_manifest(path: Path, report: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(report, stream, ensure_ascii=True, indent=2, sort_keys=True)
        stream.write("\n")


def capture(name: str = DEFAULT_NAME, *, root: Path = ROOT, base: Path = SNAPSHOT_BASE,
            allow_source_drift: bool = False) -> dict[str, Any]:
    if name != DEFAULT_NAME and not name.startswith("frozen_host"):
        raise ValueError("snapshot name must use the frozen_host prefix")
    root = root.resolve()
    base = base.resolve()
    destination = base / name
    staging = base / ("." + name + ".capture")
    if destination.exists() or staging.exists():
        raise FileExistsError("snapshot destination/staging already exists; capture never overwrites")
    base.mkdir(parents=True, exist_ok=True)

    start_state = _git_state(root)
    start_names, tracked_names, missing_tracked = source_paths(root)
    untracked_names = sorted(set(_decode_paths(
        _git(root, "ls-files", "--others", "--exclude-standard", "-z"))))
    guard_only_names = sorted(set(start_names) - set(tracked_names) - set(untracked_names))
    capture_start = _utc()
    staging.mkdir()
    copied = _copy_selected(root, staging, start_names)

    git_meta = _install_git_metadata(root, staging, start_state)
    runtime_dependencies = _capture_runtime_dependencies(staging)
    end_names, tracked_end, missing_tracked_end = source_paths(root)
    end_state = _git_state(root)
    source_end_hashes = _hash_selected(root, sorted(set(start_names) | set(end_names)))
    snapshot_hashes = _hash_selected(staging, start_names)
    copy_mismatches = sorted(name_in for name_in in start_names
                             if copied[name_in]["sha256"] != snapshot_hashes.get(name_in))
    source_changes = sorted(name_in for name_in in set(start_names) | set(end_names)
                            if copied.get(name_in, {}).get("sha256") != source_end_hashes.get(name_in))
    path_set_changes = {
        "added": sorted(set(end_names) - set(start_names)),
        "removed": sorted(set(start_names) - set(end_names)),
        "trackedSetChanged": tracked_names != tracked_end,
        "missingTrackedStart": missing_tracked,
        "missingTrackedEnd": missing_tracked_end,
    }
    source_git_changed = any(start_state[key] != end_state[key]
                             for key in ("head", "branch", "indexSha256", "writeTree", "statusSha256"))
    target_status = _status(staging)
    status_equal = target_status == _status(root)
    target_status_equals_start = _sha_bytes(target_status) == start_state["statusSha256"]
    target_head = str(_git(staging, "rev-parse", "HEAD", text=True)).strip()
    producer_original = _load_producer_hashes(root)
    producer_snapshot = _load_producer_hashes(staging)
    producer_snapshot_repeat = _load_producer_hashes(staging)
    producer_internal_stable = producer_snapshot == producer_snapshot_repeat
    producer_equal = producer_original == producer_snapshot
    guard_contains_snapshot = any(key.startswith(".builder-work/") for key in producer_original)

    snapshot_integrity = (not copy_mismatches and target_status_equals_start
                          and target_head == start_state["head"]
                          and producer_internal_stable and not guard_contains_snapshot)
    current_equal = (not source_changes and not source_git_changed
                     and not path_set_changes["added"] and not path_set_changes["removed"]
                     and not path_set_changes["trackedSetChanged"] and status_equal and producer_equal)
    accepted = snapshot_integrity and (current_equal or allow_source_drift)
    report: dict[str, Any] = {
        "schemaVersion": 2,
        "status": ("CAPTURED_EXACT_WORKTREE_INPUTS" if accepted and current_equal
                   else "CAPTURED_FROZEN_INPUTS_WITH_ORIGINAL_DRIFT" if accepted
                   else "CAPTURE_REJECTED_SOURCE_DRIFT"),
        "captureStartUtc": capture_start,
        "captureEndUtc": _utc(),
        "sourceRoot": root.as_posix(),
        "snapshotRelativePath": destination.relative_to(root).as_posix() if destination.is_relative_to(root) else destination.as_posix(),
        "selection": {
            "trackedWorkingTree": True,
            "nonIgnoredUntracked": True,
            "ignoredProducerGuardNamespace": True,
            "otherIgnoredFilesCopied": False,
            "reasonIgnoredFilesExcluded": "Git-ignored files are excluded except exact RootDesk .mlua/.csv and tools/msw .py paths required by producer_hashes().",
        },
        "sourceFileCount": len(start_names),
        "sourceBytes": sum(row["bytes"] for row in copied.values()),
        "trackedPathCount": len(tracked_names),
        "nonIgnoredUntrackedPathCount": len(set(start_names) & set(untracked_names)),
        "ignoredProducerGuardOnlyPathCount": len(guard_only_names),
        "gitAtCaptureStart": start_state,
        "gitAtCaptureEnd": end_state,
        "snapshotGit": git_meta,
        "runtimeDependencies": {
            "pythonExecutableSha256": runtime_dependencies["pythonExecutableSha256"],
            "lupaFileCount": runtime_dependencies["fileCount"],
            "lupaBytes": runtime_dependencies["bytes"],
            "vendoredPackageRelativePath": runtime_dependencies["vendoredPackageRelativePath"],
            "runContract": runtime_dependencies["runContract"],
        },
        "snapshotGitStatusEqualsOriginalAtCaptureEnd": status_equal,
        "snapshotGitStatusEqualsOriginalAtCaptureStart": target_status_equals_start,
        "snapshotHeadEqualsOriginalStart": target_head == start_state["head"],
        "snapshotIntegrityAccepted": snapshot_integrity,
        "currentSourceClaimedEqual": bool(current_equal),
        "allowSourceDriftRequested": bool(allow_source_drift),
        "pathSetChangesDuringCapture": path_set_changes,
        "originalChangedPathsDuringCapture": source_changes,
        "copyHashMismatches": copy_mismatches,
        "allCopiedBytesHashEqual": not copy_mismatches,
        "producerNamespace": {
            "kind": "ROOTDESK_MLUA_CSV_MSW_PY_V1",
            "fileCount": len(producer_snapshot),
            "snapshotEqualsOriginalAtCaptureEnd": producer_equal,
            "snapshotInternallyStable": producer_internal_stable,
            "originalGuardContainsSnapshotRoot": guard_contains_snapshot,
            "broadGuardNarrowed": False,
        },
        "files": copied,
        "nativeExecuted": False,
        "operationalPassClaimed": False,
    }
    _write_manifest(staging / MANIFEST_REL, report)
    if not accepted:
        raise RuntimeError("snapshot capture rejected because original inputs changed during capture")
    staging.rename(destination)
    return report


def compare(snapshot: Path, *, root: Path = ROOT) -> dict[str, Any]:
    snapshot = snapshot.resolve()
    manifest_path = snapshot / MANIFEST_REL
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    captured = manifest["files"]
    snapshot_now = _hash_selected(snapshot, sorted(captured))
    source_now_names, _, _ = source_paths(root.resolve())
    source_now = _hash_selected(root.resolve(), sorted(set(captured) | set(source_now_names)))
    snapshot_changed = sorted(name for name, row in captured.items()
                              if snapshot_now.get(name) != row["sha256"])
    original_changed = sorted(name for name in set(captured) | set(source_now_names)
                              if source_now.get(name) != captured.get(name, {}).get("sha256"))
    return {
        "schemaVersion": 1,
        "comparedAtUtc": _utc(),
        "snapshotPath": snapshot.as_posix(),
        "snapshotChangedPaths": snapshot_changed,
        "originalChangedPathsSinceCapture": original_changed,
        "snapshotUnchanged": not snapshot_changed,
        "originalCurrentEqualsCapture": not original_changed,
    }


def augment_recorder_inputs(snapshot: Path, *, root: Path = ROOT) -> dict[str, Any]:
    """Add only missing recorder-explicit ignored inputs without replacing captured bytes."""
    snapshot = snapshot.resolve()
    root = root.resolve()
    manifest_path = snapshot / MANIFEST_REL
    if not manifest_path.is_file():
        raise ValueError("snapshot capture manifest is required before augmentation")
    augmentation_path = snapshot / ".snapshot/augmentation_manifest.json"
    if augmentation_path.exists():
        raise FileExistsError("snapshot augmentation manifest already exists")
    capture_sha = _sha_file(manifest_path)
    before_compare = compare(snapshot, root=root)
    if before_compare["snapshotChangedPaths"]:
        raise RuntimeError("snapshot changed before recorder-input augmentation")
    producer_before = _load_producer_hashes(snapshot)
    status_before = _status(snapshot)
    added: dict[str, dict[str, Any]] = {}
    preserved: dict[str, dict[str, Any]] = {}
    for relative in RECORDER_EXPLICIT_INPUTS:
        source = root / relative
        if not source.is_file():
            raise FileNotFoundError("recorder explicit input missing in original: " + relative)
        source_sha = _sha_file(source)
        target = snapshot / relative
        if target.exists():
            preserved[relative] = {"sha256": _sha_file(target), "bytes": target.stat().st_size,
                                   "currentOriginalSha256": source_sha, "overwritten": False}
            continue
        sha, size = _copy_one(source, target)
        if sha != source_sha or _sha_file(target) != source_sha:
            raise AssertionError("augmented recorder input did not preserve exact source bytes: " + relative)
        added[relative] = {"sha256": sha, "bytes": size, "overwritten": False}
    producer_after = _load_producer_hashes(snapshot)
    if producer_before != producer_after:
        raise AssertionError("recorder-input augmentation changed product producer namespace")
    status_after = _status(snapshot)
    if status_before != status_after:
        raise AssertionError("snapshot Git status was not stable during augmentation")
    report = {
        "schemaVersion": 1,
        "status": "AUGMENTED_RECORDER_EXPLICIT_INPUTS",
        "augmentedAtUtc": _utc(),
        "snapshotPath": snapshot.as_posix(),
        "captureManifestSha256": capture_sha,
        "addedFiles": added,
        "preservedExistingFiles": preserved,
        "existingCapturedFilesOverwritten": False,
        "originalChangedPathsSinceCaptureBeforeAugmentation": before_compare["originalChangedPathsSinceCapture"],
        "snapshotChangedPathsBeforeAugmentation": before_compare["snapshotChangedPaths"],
        "producerNamespaceUnchangedByAugmentation": True,
        "producerNamespaceFileCount": len(producer_after),
        "snapshotGitStatusUnchangedByAugmentation": True,
        "recorderExplicitInputs": list(RECORDER_EXPLICIT_INPUTS),
    }
    _write_manifest(augmentation_path, report)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--inspect", action="store_true")
    mode.add_argument("--capture", default=None)
    mode.add_argument("--compare", type=Path)
    mode.add_argument("--augment-recorder-inputs", type=Path)
    parser.add_argument("--allow-source-drift", action="store_true")
    args = parser.parse_args()
    if args.inspect:
        names, tracked, missing = source_paths()
        print(json.dumps({"sourceFiles": len(names), "trackedPaths": len(tracked),
                          "missingTracked": missing,
                          "sourceBytes": sum((ROOT / name).stat().st_size for name in names)},
                         sort_keys=True))
    elif args.capture is not None:
        report = capture(args.capture, allow_source_drift=args.allow_source_drift)
        print(json.dumps({key: report[key] for key in ("status", "snapshotRelativePath",
                                                        "sourceFileCount", "sourceBytes")}, sort_keys=True))
    elif args.augment_recorder_inputs is not None:
        print(json.dumps(augment_recorder_inputs(args.augment_recorder_inputs), ensure_ascii=True, sort_keys=True))
    else:
        print(json.dumps(compare(args.compare), ensure_ascii=True, sort_keys=True))


if __name__ == "__main__":
    main()
