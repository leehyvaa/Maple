"""Regression coverage for collector source preservation during package export."""
import hashlib
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import analytics_export as exports
from analytics_contracts import ContractError, canonical


SECRET = "synthetic-source-protection-secret-32chars"


def make_collector(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    document = {
        "kind": "DE_ACCOUNT_JOURNAL",
        "schemaVersion": 1,
        "eventId": "source-protection-journal",
        "worldId": "w",
        "environment": "MAKER",
        "profileCode": "synthetic-user",
        "atUtcMs": 10,
        "changes": [{"path": "gold", "before": 1, "after": 2, "delta": 1}],
    }
    db = sqlite3.connect(path)
    try:
        db.execute("CREATE TABLE documents(id INTEGER PRIMARY KEY, scope TEXT NOT NULL, received INTEGER NOT NULL, body TEXT NOT NULL)")
        db.execute(
            "INSERT INTO documents(scope,received,body) VALUES(?,?,?)",
            (canonical(["w", "MAKER"]), 1, json.dumps(document)),
        )
        db.commit()
    finally:
        db.close()
    return path


def collector_rows(path):
    db = sqlite3.connect(path)
    try:
        return db.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    finally:
        db.close()


def create_sidecars(source):
    sidecars = []
    for suffix, payload in (
        ("-wal", b"synthetic-wal"),
        ("-shm", b"synthetic-shm"),
        ("-journal", b"synthetic-journal"),
    ):
        path = Path(str(source) + suffix)
        path.write_bytes(payload)
        sidecars.append((path, payload))
    return sidecars


class ExportSourceProtectionRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def assert_preserved(self, source, before, sidecars=()):
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), before)
        # These companions are inert path sentinels, not valid WAL recovery
        # fixtures. Check their bytes before SQLite gets a chance to inspect them.
        for path, payload in sidecars:
            self.assertEqual(path.read_bytes(), payload)
        self.assertEqual(collector_rows(source), 1)

    def test_source_and_output_same_path_or_alias_is_rejected_before_publication(self):
        for alias in (False, True):
            with self.subTest(alias=alias):
                case = self.root / ("alias" if alias else "exact")
                case.mkdir()
                source = make_collector(case / "archive.sqlite")
                before = hashlib.sha256(source.read_bytes()).hexdigest()
                if alias:
                    bridge = case / "bridge"
                    bridge.mkdir()
                    output = bridge / ".." / source.name
                else:
                    output = source
                with self.assertRaisesRegex(ContractError, "EXPORT_SOURCE_COLLISION"):
                    exports.build_package(source, output, "ANALYTICS", SECRET, "w", "MAKER")
                self.assert_preserved(source, before)

    def test_output_cannot_replace_an_existing_sqlite_sidecar(self):
        source = make_collector(self.root / "sidecar" / "archive.sqlite")
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        sidecars = create_sidecars(source)
        output = sidecars[0][0]
        with self.assertRaisesRegex(ContractError, "EXPORT_SOURCE_COLLISION"):
            exports.build_package(source, output, "ANALYTICS", SECRET, "w", "MAKER")
        self.assert_preserved(source, before, sidecars)

    def test_partial_and_work_source_layouts_are_rejected_without_touching_sidecars(self):
        layouts = []

        partial_output = self.root / "partial" / "analytics.zip"
        partial_source = partial_output.with_suffix(partial_output.suffix + ".partial")
        layouts.append(("partial", partial_source, partial_output))

        work_output = self.root / "work" / "analytics.zip"
        work_root = work_output.with_suffix(".work")
        nested = work_root / "nested"
        nested.mkdir(parents=True)
        work_source = nested / "collector.sqlite"
        layouts.append(("work", nested / ".." / "nested" / work_source.name, work_output))

        for name, source_arg, output in layouts:
            with self.subTest(layout=name):
                source = make_collector(source_arg.resolve())
                before = hashlib.sha256(source.read_bytes()).hexdigest()
                sidecars = create_sidecars(source)
                with self.assertRaisesRegex(ContractError, "EXPORT_SOURCE_COLLISION"):
                    exports.build_package(source_arg, output, "ANALYTICS", SECRET, "w", "MAKER")
                self.assert_preserved(source, before, sidecars)

    def test_separate_output_stays_valid_and_can_replace_a_previous_valid_zip(self):
        source = make_collector(self.root / "source.sqlite")
        before = hashlib.sha256(source.read_bytes()).hexdigest()
        output = self.root / "analytics.zip"

        first = exports.build_package(source, output, "ANALYTICS", SECRET, "w", "MAKER")
        self.assertTrue(first["ok"])
        self.assertEqual(exports.verify_package(output)["completion_state"], "FINALIZED")

        second = exports.build_package(source, output, "ANALYTICS", SECRET, "w", "MAKER")
        self.assertTrue(second["ok"])
        self.assertEqual(exports.verify_package(output)["completion_state"], "FINALIZED")
        self.assert_preserved(source, before)


if __name__ == "__main__":
    unittest.main()
