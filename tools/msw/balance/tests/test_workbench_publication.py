from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tools.msw.balance.catalog_snapshot import CatalogSnapshot, InputError
from tools.msw.balance.workbench import TABLES, publish


def _write_csv(path: Path, headers: list[str], row: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(",".join(headers) + "\n" + ",".join(row) + "\n", encoding="utf-8")


def _captured_snapshot(root: Path) -> CatalogSnapshot:
    source = root / "source"
    catalogs = source / "RootDesk/MyDesk/Data/Catalogs"
    _write_csv(catalogs / "PlayerResourceRuleData.csv", ["ruleId", "numberValue"],
               ["ENERGY_COST_PER_EXPEDITION", "10"])
    for table in TABLES:
        if table == "SettlementProgressionGradeData":
            _write_csv(catalogs / f"{table}.csv", ["grade", "miningExpMin"], ["LOW", "1"])
        elif table == "MonsterFullData":
            _write_csv(catalogs / f"{table}.csv", ["monsterId", "value"], ["M1", "1"])
        else:
            _write_csv(catalogs / f"{table}.csv", ["id", "value"], ["ROW1", "1"])
    return CatalogSnapshot.capture(source, root / "snapshot")


def _mutate_monster(snapshot: CatalogSnapshot) -> None:
    (snapshot.root / "RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv").write_text(
        "monsterId,value\nM1,999\n", encoding="utf-8"
    )


class WorkbenchPublicationTests(unittest.TestCase):
    def test_normal_publication_uses_verified_snapshot_id(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            snapshot = _captured_snapshot(root)
            output = root / "published"
            publish(snapshot, output)
            snapshot.verify()
            metadata = json.loads((output / "입력자료.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["snapshot_id"], snapshot.snapshot_id)
            self.assertIn("window.BALANCE_DATA", (output / "data.js").read_text(encoding="utf-8"))

    def test_post_constructor_tamper_rejected_before_existing_output_changes(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            snapshot = _captured_snapshot(root)
            output = root / "published"
            output.mkdir()
            old_data = b"existing-data-js\n"
            old_metadata = b"existing-input-metadata\n"
            (output / "data.js").write_bytes(old_data)
            (output / "입력자료.json").write_bytes(old_metadata)
            _mutate_monster(snapshot)

            with self.assertRaisesRegex(InputError, "Snapshot input modified"):
                publish(snapshot, output)

            self.assertEqual((output / "data.js").read_bytes(), old_data)
            self.assertEqual((output / "입력자료.json").read_bytes(), old_metadata)

    def test_tamper_while_tables_are_read_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            snapshot = _captured_snapshot(root)
            original_rows = snapshot.rows
            mutated = False

            def rows(table: str):
                nonlocal mutated
                result = original_rows(table)
                if not mutated:
                    mutated = True
                    _mutate_monster(snapshot)
                return result

            snapshot.rows = rows  # type: ignore[method-assign]
            with self.assertRaisesRegex(InputError, "Snapshot input modified"):
                publish(snapshot, root / "published")

    def test_rejected_snapshot_does_not_create_new_output(self) -> None:
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            snapshot = _captured_snapshot(root)
            output = root / "published"
            _mutate_monster(snapshot)

            with self.assertRaisesRegex(InputError, "Snapshot input modified"):
                publish(snapshot, output)

            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
