"""Regression coverage for byte-exact source snapshot capture and Git provenance."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_source_snapshot as snapshot


class CreditSourceSnapshotRegression(unittest.TestCase):
    def test_runtime_dependency_vendor_preserves_loaded_lupa_bytes(self) -> None:
        import lupa
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report = snapshot._capture_runtime_dependencies(root)
            package = Path(lupa.__file__).resolve().parent
            copied = root / report["vendoredPackageRelativePath"]
            self.assertGreater(report["fileCount"], 0)
            for relative, row in report["files"].items():
                source = package / relative
                target = copied / relative
                self.assertEqual(row["sha256"], snapshot._sha_file(source))
                self.assertEqual(row["sha256"], snapshot._sha_file(target))

    def test_capture_preserves_dirty_untracked_bytes_and_git_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            subprocess.check_call(["git", "init", "-q", str(root)])
            subprocess.check_call(["git", "-C", str(root), "config", "user.email", "snapshot@example.invalid"])
            subprocess.check_call(["git", "-C", str(root), "config", "user.name", "Snapshot Test"])
            (root / "RootDesk").mkdir()
            (root / "tools/msw/probes").mkdir(parents=True)
            (root / "RootDesk/a.mlua").write_bytes(b"tracked-original\n")
            (root / "AGENTS.md").write_bytes(b"snapshot instructions\n")
            capacity = root / "tools/msw/probes/credit_capacity_scenario.py"
            capacity.write_text(
                "from pathlib import Path\nimport hashlib\nROOT=Path(__file__).resolve().parents[3]\n"
                "def producer_hashes():\n"
                " p=set((ROOT/'RootDesk').rglob('*.mlua')); p.update((ROOT/'RootDesk').rglob('*.csv')); p.update((ROOT/'tools/msw').rglob('*.py')); "
                "return {x.relative_to(ROOT).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(p)}\n",
                encoding="utf-8")
            (root / ".gitignore").write_text("AGENTS.md\nignored.bin\n.builder-work/\n", encoding="utf-8")
            subprocess.check_call(["git", "-C", str(root), "add", "."])
            subprocess.check_call(["git", "-C", str(root), "commit", "-qm", "base"])
            (root / "RootDesk/a.mlua").write_bytes(b"dirty-current\n")
            (root / "tools/msw/untracked.py").write_bytes(b"VALUE=1\n")
            (root / "ignored.bin").write_bytes(b"not-an-input")
            before_status = snapshot._status(root)
            base = root / ".builder-work/db-credit-resume5"
            report = snapshot.capture("frozen_host01", root=root, base=base)
            frozen = base / "frozen_host01"
            self.assertEqual("CAPTURED_EXACT_WORKTREE_INPUTS", report["status"])
            self.assertEqual(b"dirty-current\n", (frozen / "RootDesk/a.mlua").read_bytes())
            self.assertEqual(b"VALUE=1\n", (frozen / "tools/msw/untracked.py").read_bytes())
            self.assertEqual(b"snapshot instructions\n", (frozen / "AGENTS.md").read_bytes())
            self.assertFalse((frozen / "ignored.bin").exists())
            self.assertEqual(before_status, snapshot._status(frozen))
            self.assertTrue(report["producerNamespace"]["snapshotEqualsOriginalAtCaptureEnd"])
            self.assertFalse(report["producerNamespace"]["originalGuardContainsSnapshotRoot"])
            self.assertEqual([], report["originalChangedPathsDuringCapture"])
            manifest = json.loads((frozen / snapshot.MANIFEST_REL).read_text(encoding="utf-8"))
            self.assertTrue(manifest["allCopiedBytesHashEqual"])

    def test_compare_reports_original_drift_without_mutating_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "source"
            root.mkdir()
            subprocess.check_call(["git", "init", "-q", str(root)])
            subprocess.check_call(["git", "-C", str(root), "config", "user.email", "snapshot@example.invalid"])
            subprocess.check_call(["git", "-C", str(root), "config", "user.name", "Snapshot Test"])
            (root / "RootDesk").mkdir()
            (root / "tools/msw/probes").mkdir(parents=True)
            (root / "RootDesk/a.mlua").write_text("one\n", encoding="utf-8")
            (root / "tools/msw/probes/credit_capacity_scenario.py").write_text(
                "from pathlib import Path\nimport hashlib\nROOT=Path(__file__).resolve().parents[3]\n"
                "def producer_hashes():\n"
                " p=set((ROOT/'RootDesk').rglob('*.mlua')); p.update((ROOT/'RootDesk').rglob('*.csv')); p.update((ROOT/'tools/msw').rglob('*.py')); "
                "return {x.relative_to(ROOT).as_posix():hashlib.sha256(x.read_bytes()).hexdigest() for x in sorted(p)}\n",
                encoding="utf-8")
            (root / ".gitignore").write_text(".builder-work/\n", encoding="utf-8")
            subprocess.check_call(["git", "-C", str(root), "add", "."])
            subprocess.check_call(["git", "-C", str(root), "commit", "-qm", "base"])
            base = root / ".builder-work/db-credit-resume5"
            snapshot.capture("frozen_host01", root=root, base=base)
            frozen = base / "frozen_host01"
            (root / "RootDesk/a.mlua").write_text("two\n", encoding="utf-8")
            comparison = snapshot.compare(frozen, root=root)
            self.assertTrue(comparison["snapshotUnchanged"])
            self.assertFalse(comparison["originalCurrentEqualsCapture"])
            self.assertEqual(["RootDesk/a.mlua"], comparison["originalChangedPathsSinceCapture"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
