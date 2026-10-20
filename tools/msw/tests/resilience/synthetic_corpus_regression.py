"""B2 synthetic input generation and actual 13-domain B3 bootstrap/save/reload.

No private account files, network, native billing, Maker or old-reader claim.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
import resilience_corpus as corpus


class SyntheticCorpusRegression(unittest.TestCase):
    def fixture(self):
        return corpus.validate_fixture(json.loads(corpus.FIXTURE.read_text(encoding="utf-8")))

    def test_new_account_full_bootstrap_save_and_cold_reload(self):
        result = corpus.exercise_new_account()
        self.assertEqual(result["domains"], 13)
        self.assertTrue(result["newAccountCreated"] and result["normalSaveExecuted"] and result["coldReloadExact"])
        self.assertEqual(result["kickCount"], 0)
        self.assertEqual(result["isolatedDomains"], 0)

    def test_returning_thirteen_domain_account_with_missing_league_is_never_recreated(self):
        fixture = self.fixture()
        entry = corpus.clone(next(row for row in fixture["cases"] if row["id"] == "STARTER_SPLIT_V1"))
        namespace = "USER:" + corpus.PROFILE
        entry["stores"][namespace].pop("League")
        stores = entry["stores"]
        for attempt in range(2):
            with self.subTest(login=attempt):
                case = corpus.deterministic_case(stores)
                result = corpus.bootstrap.load_once(case)
                g = case.lua.globals()
                self.assertEqual(g.manager._T.bootstrapAccountKind, "RETURNING")
                self.assertTrue(result["requestReady"] and result["loadSucceeded"])
                self.assertEqual(result["kickCount"], 0)
                self.assertNotIn("League", result["_stored"])
                self.assertTrue(g._PersistenceDomainRegistryLogic.IsLoadIsolated(
                    g._PersistenceDomainRegistryLogic, g.owner, "League"))
                blocked = corpus.bootstrap.plain(case, g.coordinator.GetBlockedDomains(g.coordinator))
                self.assertIn("League", blocked)
                # Actual bootstrap and hooks may migrate unaffected physical
                # codecs, but they must not seed a missing economic domain or
                # change any of the twelve existing logical values/receipts.
                for domain, expected in entry["expectedLogical"].items():
                    if domain != "League":
                        self.assertEqual(json.loads(result["_preHookLogical"][domain]), expected, domain)
                for event in result["_events"]:
                    if event["store"] == namespace and "Set" in event["method"]:
                        self.assertNotIn("League", event["keys"])
                stores = result["_stores"]

    def test_normal_corpus_load_supplement_save_reload_preserves_all_domains(self):
        fixture = self.fixture()
        observed = os.environ.get("DE_RESILIENCE_SHAPE_EXPORT")
        if observed:
            # The B3 runner forwards the environment. Unsupported captured shapes
            # fail this required case before any normal starter can mask the gap.
            corpus.materialize_shapes(corpus.load_shape_request(observed), fixture)
        for entry in fixture["cases"]:
            with self.subTest(recipe=entry["id"]):
                result = corpus.exercise_case(entry)
                self.assertTrue(result["normalSaveExecuted"] and result["coldReloadExact"])
                self.assertEqual(result["domains"], 13)
                self.assertEqual(result["kickCount"], 0)
                self.assertEqual(result["isolatedDomains"], 0)

    def test_authored_generation_is_deterministic_and_has_77_fault_inputs(self):
        first = corpus.generate_fixture()
        second = corpus.generate_fixture()
        self.assertEqual(first, second)
        corpus.validate_fixture(first)
        self.assertEqual([row["row"] for row in first["faultCases"]], list(range(1, 78)))
        self.assertTrue(all(row["test"]["file"] and row["selection"] in
                            ("NAMED_METHOD", "WHOLE_REGISTERED_SUITE") for row in first["faultCases"]))
        # One migration adds both missing presentation fields and increments only
        # Resources.dataVersion. Cold reload is exercised by the normal test.
        baseline = first["cases"][0]["expectedLogical"]
        optional = first["cases"][2]["expectedLogical"]
        expected = corpus.clone(baseline)
        expected["Resources"]["dataVersion"] += 1
        self.assertEqual(optional, expected)

    def test_known_shapes_materialize_only_registered_complete_seed_recipes(self):
        fixture = self.fixture()
        originals = {row["id"]: row for row in fixture["cases"]}
        for absent in (False, True):
            request = {"schemaVersion": 1, "shapes": [
                {"shapeHash": row["shapeHash"], "shape": row["shape"]} for row in fixture["shapeSupport"]
                if (row["shape"]["codec"] == "ABSENT") == absent]}
            result = corpus.materialize_shapes(request, fixture)
            self.assertTrue(result["syntheticOnly"])
            self.assertEqual(set(result["assignments"]), {row["shapeHash"] for row in request["shapes"]})
            for entry in result["cases"]:
                self.assertEqual(entry, originals[entry["id"]])
            self.assertEqual(result, corpus.materialize_shapes(corpus.clone(request), fixture))

    def test_only_exact_all_thirteen_absent_shapes_select_the_empty_store_recipe(self):
        fixture = self.fixture()
        absent = [{"shapeHash": row["shapeHash"], "shape": row["shape"]}
                  for row in fixture["shapeSupport"] if row["shape"]["codec"] == "ABSENT"]
        normal = next(row for row in fixture["shapeSupport"] if row["shape"]["codec"] != "ABSENT")
        self.assertEqual(len(absent), 13)
        result = corpus.materialize_shapes({"schemaVersion": 1, "shapes": absent}, fixture)
        self.assertEqual([row["id"] for row in result["cases"]], [corpus.EMPTY_RECIPE])
        self.assertEqual(result["cases"][0]["stores"], {})
        for bad in (absent[:1], absent[:12], absent[:12] + [absent[0]],
                    absent + [{"shapeHash": normal["shapeHash"], "shape": normal["shape"]}]):
            with self.subTest(count=len(bad)), self.assertRaisesRegex(
                    ValueError, "CORPUS_PARTIAL_OR_MIXED_ABSENCE_UNSUPPORTED"):
                corpus.materialize_shapes({"schemaVersion": 1, "shapes": bad}, fixture)

    def test_support_index_matches_actual_pre_migration_codec_and_bundle_inputs(self):
        fixture = self.fixture()
        case = corpus.bootstrap.account_case()
        supported, incomplete = corpus.shape_support(fixture["cases"], case)
        self.assertEqual(supported, fixture["shapeSupport"])
        self.assertEqual(incomplete, fixture["unsupportedGeneratedShapes"])
        self.assertEqual(incomplete, [], "The supported starter corpus must not omit a known domain")
        self.assertEqual({row["shape"]["domain"] for row in supported}, set(fixture["cases"][0]["expectedLogical"]))

    def test_unknown_incomplete_or_new_schema_shape_cannot_fall_back_to_default_account(self):
        fixture = self.fixture()
        known = next(row for row in fixture["shapeSupport"] if row["shape"]["codec"] != "ABSENT")
        for change, expected in (("new_schema", "CORPUS_SHAPE_UNSUPPORTED|STORAGE_SHAPE_INVALID"),
                                 ("incomplete", "CORPUS_SHAPE_INCOMPLETE"),
                                 ("wrong_hash", "CORPUS_SHAPE_HASH_MISMATCH")):
            with self.subTest(change=change):
                shape = corpus.clone(known["shape"])
                if change == "new_schema":
                    shape["schemaVersion"] += 1
                elif change == "incomplete":
                    shape["incomplete"] = True
                with self.assertRaisesRegex(ValueError, expected):
                    digest = "0" * 64 if change == "wrong_hash" else corpus.shape_hash(shape)
                    corpus.materialize_shapes({"schemaVersion": 1, "shapes": [
                        {"shapeHash": digest, "shape": shape}]}, fixture)

    def test_raw_identifiers_or_payload_extra_fields_are_not_accepted_as_shapes(self):
        fixture = self.fixture()
        known = next(row for row in fixture["shapeSupport"] if row["shape"]["codec"] != "ABSENT")
        row = {"shapeHash": known["shapeHash"], "shape": corpus.clone(known["shape"])}
        for location in ("request", "row", "shape", "field"):
            request = {"schemaVersion": 1, "shapes": [corpus.clone(row)]}
            target = (request if location == "request" else request["shapes"][0] if location == "row"
                      else request["shapes"][0]["shape"] if location == "shape"
                      else request["shapes"][0]["shape"]["fields"][0])
            target["accountId"] = "synthetic-forbidden-identity"
            with self.subTest(location=location), self.assertRaises(ValueError):
                corpus.materialize_shapes(request, fixture)

    def test_collector_array_cli_rejects_unsupported_shape_without_output(self):
        fixture = self.fixture()
        shape = corpus.clone(next(row["shape"] for row in fixture["shapeSupport"]
                                  if row["shape"]["codec"] != "ABSENT"))
        shape["codec"] = "ACTIVE_RUN_TEXT_KEYS_5"  # Known wire label, unsupported by these seed recipes.
        request = [{"shapeHash": corpus.shape_hash(shape), "shape": shape}]
        # No project scratch file is created. The rejected output parent does not
        # exist; a mistaken fallback would fail with a different error and fail this test.
        output = ROOT / "tools/msw/fixtures/resilience/__unsupported_output__/case.json"
        self.assertFalse(output.parent.exists())
        with tempfile.TemporaryDirectory(prefix="de-corpus-shape-") as temp:
            source = Path(temp) / "value-free-shapes.json"
            source.write_text(corpus.canonical(request), encoding="utf-8")
            result = subprocess.run([sys.executable, "-X", "utf8",
                str(ROOT / "tools/msw/probes/resilience_corpus.py"),
                "--shapes", str(source), "--output", str(output)],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
            gate_case = subprocess.run([sys.executable, "-X", "utf8", __file__,
                "SyntheticCorpusRegression.test_normal_corpus_load_supplement_save_reload_preserves_all_domains"],
                cwd=ROOT, env=dict(os.environ, DE_RESILIENCE_SHAPE_EXPORT=str(source)),
                capture_output=True, text=True, encoding="utf-8")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CORPUS_SHAPE_UNSUPPORTED", result.stderr)
        self.assertNotEqual(gate_case.returncode, 0)
        self.assertIn("CORPUS_SHAPE_UNSUPPORTED", gate_case.stderr)
        self.assertFalse(output.exists())

    def test_missing_fault_row_or_recipe_cannot_report_a_complete_corpus(self):
        fixture = self.fixture()
        for field in ("faultCases", "cases", "shapeSupport"):
            broken = corpus.clone(fixture)
            broken[field] = []
            with self.subTest(field=field), self.assertRaises(ValueError):
                corpus.validate_fixture(broken)


if __name__ == "__main__":
    unittest.main(verbosity=2)
