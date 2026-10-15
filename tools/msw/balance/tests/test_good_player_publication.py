"""Real projection/publication with temporary synthetic reference evidence, not gameplay."""
from __future__ import annotations

import csv
import gzip
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools.msw.balance import good_player_model as model
from tools.msw.balance.catalog_snapshot import CatalogSnapshot, InputError
from tools.msw.balance.cohort_runner import file_hash


ROOT = Path(__file__).resolve().parents[4]
CATALOGS = Path("RootDesk/MyDesk/Data/Catalogs")
TABLES = (
    "SettlementProgressionGradeData", "MonsterFullData", "DungeonMonsterPoolData",
    "DungeonCatalogData", "SettlementRuleData", "LevelGrowthData", "PlayerResourceRuleData",
    "ExplorationNumericRuleData", "EquipmentCatalogData", "MonsterDropData",
    "PromotionProgressionData", "LifecycleJobData", "SkillPowerScoreData", "SkillSlotUnlockData",
    "SkillGradeRollData", "PotentialGrowthData", "SettlementRewardData",
)
REPORT_FILES = {
    "good_player_report.json", "reference_runs.csv", "profile_summary.csv", "progression_timeline.csv",
}


class GoodPlayerPublicationTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="good-player-publication-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        source = self.root / "source"
        (source / CATALOGS).mkdir(parents=True)
        for name in TABLES:
            shutil.copyfile(ROOT / CATALOGS / f"{name}.csv", source / CATALOGS / f"{name}.csv")
        self.snapshot = CatalogSnapshot.capture(source, self.root / "snapshot")
        self.reference = self.root / "reference"
        account = self.reference / "account"
        account.mkdir(parents=True)
        (self.reference / "cohort_manifest.json").write_text(json.dumps({
            "status": "COMPLETE_WITH_DECLARED_ASSUMPTIONS",
            "contract": {"snapshot_id": self.snapshot.snapshot_id},
            "jobs": [{"job_id": "fixture", "profile_id": "fixture", "replica": 0}],
            "committed": {},
        }), encoding="utf-8")
        # This synthetic reference exists only to exercise the publication boundary.
        (account / "account.json").write_text(json.dumps({"initial_state": {
            "characters": {"characters": [
                {"characterId": f"fixture-{i}", "stats": {"str": 10}, "ability": 20, "potential": 70}
                for i in range(3)]}, "inventory": {},
        }}), encoding="utf-8")
        with gzip.open(account / "events.jsonl.gz", "wt", encoding="utf-8") as stream:
            stream.write(json.dumps({"sequence": 0, "event": {
                "kind": "EXPEDITION", "delta": 1, "resource_id": "DUN_LOW_FOREST",
                "details": {"terminal": {"outcomeCode": "FAILED", "expPerCharacter": 30,
                    "xpCargoSources": {"experienceSettlement": {
                        "ruleVersion": "dungeon-activity-xp-v1", "accumulated": 100,
                        "granted": 30, "retainedBp": 3000, "mining": 100, "monster": 0, "boss": 0,
                    }}}},
            }}) + "\n")
        self.seal_reference()
        self.scenario = {
            "schema_version": 1, "horizon_days": 1, "start_utc_ms": 0,
            "timing": {"assumed_run_minutes": 5, "evidence": "SYNTHETIC_PUBLICATION_TEST_NOT_GAMEPLAY"},
            "profiles": [{"id": "fixture", "target_dungeon_id": "DUN_LOW_FOREST",
                          "login_windows": [{"start_minute": 540, "duration_minutes": 1}]}],
            "targets": [],
        }
        self.output = self.root / "published"

    def run_model(self):
        return model.run_good_player_model(self.snapshot, self.scenario, self.reference, self.output)

    def seal_reference(self) -> None:
        manifest_path = self.reference / "cohort_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        account = self.reference / "account"
        manifest["committed"]["fixture"] = {
            "job_id": "fixture", "profile_id": "fixture", "replica": 0,
            "status": "COMPLETE", "directory": "account", "event_count": 1,
            "files": {
                "account.json": file_hash(account / "account.json"),
                "events.jsonl.gz": file_hash(account / "events.jsonl.gz"),
            },
        }
        manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")

    def mutate_event(self, *, sequence: int = 0, accumulated: int = 1000, granted: int = 300) -> None:
        path = self.reference / "account/events.jsonl.gz"
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            event = json.loads(stream.readline())["event"]
        receipt = event["details"]["terminal"]["xpCargoSources"]["experienceSettlement"]
        receipt["accumulated"] = accumulated
        receipt["granted"] = granted
        event["details"]["terminal"]["expPerCharacter"] = granted
        with gzip.open(path, "wt", encoding="utf-8") as stream:
            stream.write(json.dumps({"sequence": sequence, "event": event}, sort_keys=True) + "\n")

    def mutate_account(self) -> None:
        path = self.reference / "account/account.json"
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["initial_state"]["characters"]["characters"][0]["ability"] = 999
        path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")

    def tamper_cost(self) -> None:
        path = self.snapshot.root / CATALOGS / "PlayerResourceRuleData.csv"
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            fields, rows = reader.fieldnames, list(reader)
        self.assertIsNotNone(fields)
        for row in rows:
            if row["ruleId"] == "ENERGY_COST_PER_EXPEDITION":
                row["numberValue"] = str(int(row["numberValue"]) * 10)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def reject_mutation_during_read(self) -> None:
        original_rows = self.snapshot.rows
        mutated = False

        def rows(name):
            nonlocal mutated
            if name == "PlayerResourceRuleData" and not mutated:
                self.tamper_cost()
                mutated = True
            return original_rows(name)

        with patch.object(self.snapshot, "rows", side_effect=rows):
            with self.assertRaisesRegex(InputError, "Snapshot input modified"):
                self.run_model()
        self.assertTrue(mutated)

    def test_normal_projection_publishes_verified_snapshot(self) -> None:
        report = self.run_model()
        self.snapshot.verify()
        self.assertEqual(report["snapshot_id"], self.snapshot.snapshot_id)
        self.assertGreater(report["profiles"][0]["projected_runs"], 0)
        self.assertEqual({path.name for path in self.output.iterdir()}, REPORT_FILES)
        published = json.loads((self.output / "good_player_report.json").read_text(encoding="utf-8"))
        self.assertEqual(published, report)

    def test_mutation_during_projection_does_not_create_output(self) -> None:
        self.reject_mutation_during_read()
        self.assertFalse(self.output.exists())

    def test_levelups_do_not_project_removed_random_monster_skill_power(self) -> None:
        self.mutate_event(accumulated=10000, granted=3000)
        self.seal_reference()
        report = self.run_model()
        profile = report["profiles"][0]
        self.assertGreater(profile["career_levelups_per_character"], 0)
        self.assertEqual(profile["final_expected_slot_skill_power_party"], 0)

    def test_rejected_projection_preserves_existing_report_bytes(self) -> None:
        self.run_model()
        before = {path.name: path.read_bytes() for path in self.output.iterdir()}
        # Reopen, as a later CLI run would, so inputs have not already been cached.
        self.snapshot = CatalogSnapshot(self.snapshot.root)
        self.reject_mutation_during_read()
        self.assertEqual({path.name: path.read_bytes() for path in self.output.iterdir()}, before)

    def test_mutation_after_profile_computation_is_rejected_before_publication(self) -> None:
        original_project = model.project_profile

        def project(*args, **kwargs):
            result = original_project(*args, **kwargs)
            self.tamper_cost()
            return result

        with patch.object(model, "project_profile", side_effect=project):
            with self.assertRaisesRegex(InputError, "Snapshot input modified"):
                self.run_model()
        self.assertFalse(self.output.exists())

    def test_preexisting_input_modification_is_rejected(self) -> None:
        self.tamper_cost()
        with self.assertRaisesRegex(InputError, "Snapshot input modified"):
            self.run_model()
        self.assertFalse(self.output.exists())

    def test_tampered_reference_event_and_account_are_rejected(self) -> None:
        self.mutate_event()
        with self.assertRaisesRegex(InputError, "reference|Reference|Committed cohort"):
            self.run_model()
        self.assertFalse(self.output.exists())

        self.setUp()
        self.mutate_account()
        with self.assertRaisesRegex(InputError, "reference|Reference|Committed cohort"):
            self.run_model()
        self.assertFalse(self.output.exists())

    def test_reference_descriptor_requires_committed_hash_contract(self) -> None:
        manifest_path = self.reference / "cohort_manifest.json"
        valid = json.loads(manifest_path.read_text(encoding="utf-8"))
        invalid_descriptors = [
            None,
            {"directory": "", "event_count": 1, "files": valid["committed"]["fixture"]["files"]},
            {"directory": "account", "event_count": 1, "files": {}},
            {"directory": "account", "event_count": True, "files": valid["committed"]["fixture"]["files"]},
        ]
        for invalid in invalid_descriptors:
            with self.subTest(descriptor=invalid):
                manifest = json.loads(json.dumps(valid))
                manifest["committed"] = {} if invalid is None else {"fixture": invalid}
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaisesRegex(InputError, "Reference cohort"):
                    self.run_model()
                self.assertFalse(self.output.exists())

    def test_reference_event_sequence_and_count_are_verified(self) -> None:
        self.mutate_event(sequence=1, accumulated=100, granted=30)
        self.seal_reference()
        with self.assertRaisesRegex(InputError, "sequence"):
            self.run_model()
        self.assertFalse(self.output.exists())

        self.setUp()
        manifest_path = self.reference / "cohort_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["committed"]["fixture"]["event_count"] = 2
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(InputError, "count"):
            self.run_model()
        self.assertFalse(self.output.exists())

    def test_reference_mutation_during_projection_is_rejected_before_publication(self) -> None:
        original_project = model.project_profile

        def project(*args, **kwargs):
            result = original_project(*args, **kwargs)
            self.mutate_event()
            return result

        with patch.object(model, "project_profile", side_effect=project):
            with self.assertRaisesRegex(InputError, "reference|Reference|Committed cohort"):
                self.run_model()
        self.assertFalse(self.output.exists())

    def test_reference_manifest_mutation_preserves_existing_report_bytes(self) -> None:
        self.run_model()
        before = {path.name: path.read_bytes() for path in self.output.iterdir()}
        original_project = model.project_profile

        def project(*args, **kwargs):
            result = original_project(*args, **kwargs)
            manifest_path = self.reference / "cohort_manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["persistent_mutation"] = True
            manifest_path.write_text(json.dumps(manifest, sort_keys=True), encoding="utf-8")
            return result

        with patch.object(model, "project_profile", side_effect=project):
            with self.assertRaisesRegex(InputError, "reference|Reference"):
                self.run_model()
        self.assertEqual({path.name: path.read_bytes() for path in self.output.iterdir()}, before)


if __name__ == "__main__":
    unittest.main()
