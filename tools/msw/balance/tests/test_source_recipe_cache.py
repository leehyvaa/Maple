from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import types
import unittest

from tools.msw.balance import source_recipe_cache as MODULE
from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter

HERE = Path(__file__).resolve().parent
BALANCE_ROOT = HERE.parent
SNAPSHOT = BALANCE_ROOT / "runs/baseline_inputs"


def assignment(match):
    lhs, op, rhs = match.groups()
    expression, sep, comment = rhs.partition('--')
    ending = ''
    if expression.rstrip().endswith(' end'):
        expression = expression.rstrip()[:-4]
        ending = ' end'
    return lhs + ' = ' + lhs + ' ' + op + ' (' + expression.rstrip() + ')' + ending + (' --' + comment if sep else '')


class SourceRecipeCachePureTests(unittest.TestCase):
    def setUp(self) -> None:
        self.cache = MODULE.SourceRecipeCache("snapshot-abc", max_entries=8, max_bytes=64 * 1024)
        self.cache.register_expected_assignment_code(assignment.__code__)

    def test_method_findall_is_exact_and_preserves_order_for_full_and_only_filtering(self) -> None:
        text = (
            "@Logic\nscript Example extends Logic\n"
            "\tmethod table First(integer value)\n\t\treturn { value = value }\n\tend\n"
            "\tmethod void Second()\n\t\tlocal x = 1\n\tend\n"
        )
        expected = re.findall(MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
        first = self.cache.method_findall(re, MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
        second = self.cache.method_findall(re, MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
        self.assertEqual(first, expected)
        self.assertEqual(second, expected)
        self.assertIsNot(first, second)
        self.assertEqual([row[0] for row in second], ["First", "Second"])
        only = {"Second"}
        self.assertEqual([row[0] for row in second if row[0] in only], ["Second"])
        stats = self.cache.statistics()
        self.assertEqual(stats["method_findall_calls"], 2)
        self.assertEqual(stats["method_findall_hits"], 1)
        self.assertEqual(stats["method_findall_misses"], 1)

    def test_compound_sub_matches_original_and_recreated_same_code_callback_hits(self) -> None:
        body = "\tvalue += 3\n\trow.count -= 1 --keep\n"
        expected = re.sub(MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment, body)
        first = self.cache.compound_sub(re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment, body)

        # load_class creates a new function object for every method but the nested
        # function uses the exact same code object within the frozen harness module.
        assignment_again = types.FunctionType(assignment.__code__, {})
        second = self.cache.compound_sub(re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment_again, body)
        self.assertEqual(first, expected)
        self.assertEqual(second, expected)
        stats = self.cache.statistics()
        self.assertEqual(stats["compound_sub_calls"], 2)
        self.assertEqual(stats["compound_sub_hits"], 1)
        self.assertEqual(stats["compound_sub_misses"], 1)
        self.assertEqual(stats["code_fingerprint_misses"], 1)
        self.assertGreaterEqual(stats["code_fingerprint_hits"], 2)

    def test_structurally_similar_but_different_code_object_is_not_cached(self) -> None:
        def assignment_again(match):
            lhs, op, rhs = match.groups()
            expression, sep, comment = rhs.partition('--')
            ending = ''
            if expression.rstrip().endswith(' end'):
                expression = expression.rstrip()[:-4]
                ending = ' end'
            return lhs + ' = ' + lhs + ' ' + op + ' (' + expression.rstrip() + ')' + ending + (' --' + comment if sep else '')

        body = "value += 1"
        expected = re.sub(MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment_again, body)
        actual = self.cache.compound_sub(
            re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment_again, body)
        self.assertEqual(actual, expected)
        stats = self.cache.statistics()
        self.assertEqual(stats["bypass_unregistered_callback"], 1)
        self.assertEqual(stats["compound_sub_hits"], 0)
        self.assertEqual(stats["compound_sub_misses"], 0)

    def test_source_change_cannot_reuse_stale_recipe(self) -> None:
        original = "\tmethod void A()\n\t\treturn\n\tend\n"
        changed = "\tmethod void B()\n\t\treturn\n\tend\n"
        a = self.cache.method_findall(re, MODULE.METHOD_PATTERN, original, MODULE.METHOD_FLAGS)
        b = self.cache.method_findall(re, MODULE.METHOD_PATTERN, changed, MODULE.METHOD_FLAGS)
        self.assertEqual([row[0] for row in a], ["A"])
        self.assertEqual([row[0] for row in b], ["B"])
        stats = self.cache.statistics()
        self.assertEqual(stats["method_findall_hits"], 0)
        self.assertEqual(stats["method_findall_misses"], 2)

    def test_impure_callback_falls_back_without_caching(self) -> None:
        suffix = "!"

        def impure(match):
            return match.group(0) + suffix

        body = "value += 1"
        expected = re.sub(MODULE.COMPOUND_ASSIGNMENT_PATTERN, impure, body)
        actual = self.cache.compound_sub(re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, impure, body)
        self.assertEqual(actual, expected)
        stats = self.cache.statistics()
        self.assertEqual(stats["bypass_unsafe_callback"], 1)
        self.assertEqual(stats["entries"], 0)

    def test_disable_flag_delegates_and_records_no_entries(self) -> None:
        cache = MODULE.SourceRecipeCache("snapshot-abc", enabled=False)
        body = "value += 1"
        self.assertEqual(
            cache.compound_sub(re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment, body),
            re.sub(MODULE.COMPOUND_ASSIGNMENT_PATTERN, assignment, body),
        )
        self.assertEqual(cache.statistics()["entries"], 0)
        self.assertEqual(cache.statistics()["bypass_disabled"], 1)

    def test_bounds_evict_without_changing_transform_results(self) -> None:
        cache = MODULE.SourceRecipeCache("snapshot-abc", max_entries=1, max_bytes=4096)
        first = "\tmethod void A()\n\t\treturn\n\tend\n"
        second = "\tmethod void B()\n\t\treturn\n\tend\n"
        self.assertEqual(
            cache.method_findall(re, MODULE.METHOD_PATTERN, first, MODULE.METHOD_FLAGS),
            re.findall(MODULE.METHOD_PATTERN, first, MODULE.METHOD_FLAGS),
        )
        self.assertEqual(
            cache.method_findall(re, MODULE.METHOD_PATTERN, second, MODULE.METHOD_FLAGS),
            re.findall(MODULE.METHOD_PATTERN, second, MODULE.METHOD_FLAGS),
        )
        stats = cache.statistics()
        self.assertEqual(stats["entries"], 1)
        self.assertGreaterEqual(stats["evictions"], 1)

    def test_code_fingerprint_cache_is_identity_keyed_and_bounded(self) -> None:
        cache = MODULE.SourceRecipeCache(
            "snapshot-code-lru", max_entries=8, max_bytes=4096,
            max_code_fingerprints=2)
        code_a = compile("lambda value: value + 1", "<a>", "eval").co_consts[0]
        code_b = compile("lambda value: value + 2", "<b>", "eval").co_consts[0]
        code_c = compile("lambda value: value + 3", "<c>", "eval").co_consts[0]
        self.assertIsNotNone(cache._code_fingerprint(code_a))
        self.assertIsNotNone(cache._code_fingerprint(code_a))
        self.assertIsNotNone(cache._code_fingerprint(code_b))
        self.assertIsNotNone(cache._code_fingerprint(code_c))
        stats = cache.statistics()
        self.assertEqual(stats["code_fingerprint_entries"], 2)
        self.assertEqual(stats["code_fingerprint_hits"], 1)
        self.assertEqual(stats["code_fingerprint_misses"], 3)
        self.assertEqual(stats["code_fingerprint_evictions"], 1)

    def test_snapshot_module_patch_is_local_reversible_and_source_guarded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "mlua_test_harness.py"
            source.write_text("# frozen harness witness\n", encoding="utf-8")
            import hashlib
            source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            module = types.ModuleType("snapshot_mlua_test_harness")
            module.__file__ = str(source)
            module.re = re
            def fake_create_harness():
                def load_class():
                    def assignment(match):
                        lhs, op, rhs = match.groups()
                        expression, sep, comment = rhs.partition('--')
                        ending = ''
                        if expression.rstrip().endswith(' end'):
                            expression = expression.rstrip()[:-4]
                            ending = ' end'
                        return lhs + ' = ' + lhs + ' ' + op + ' (' + expression.rstrip() + ')' + ending + (' --' + comment if sep else '')
                    return assignment
                return load_class
            module.create_harness = fake_create_harness
            patch_cache = MODULE.SourceRecipeCache("snapshot-patch", max_entries=8, max_bytes=64 * 1024)
            patch = MODULE.SnapshotHarnessRegexPatch(
                module, patch_cache, expected_harness_source_sha256=source_hash)
            self.assertTrue(patch.install())
            self.assertIsNot(module.re, re)
            self.assertIs(sys.modules.get("re"), re)
            patch.restore()
            self.assertIs(module.re, re)

            source.write_text("# changed harness witness\n", encoding="utf-8")
            rejected = MODULE.SnapshotHarnessRegexPatch(
                module, MODULE.SourceRecipeCache("snapshot-reject"),
                expected_harness_source_sha256=source_hash)
            self.assertFalse(rejected.install())
            self.assertEqual(rejected.reason, "HARNESS_SOURCE_CHANGED")
            self.assertIs(module.re, re)


class FrozenSourceParityTests(unittest.TestCase):
    @staticmethod
    def _actual_assignment_code():
        harness_path = SNAPSHOT / "tools/msw/mlua_test_harness.py"
        spec = importlib.util.spec_from_file_location("acceleration_actual_frozen_harness", harness_path)
        harness = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        sys.modules[spec.name] = harness
        spec.loader.exec_module(harness)
        code = MODULE._harness_assignment_code(harness)
        if code is None:
            raise AssertionError("frozen harness exact assignment code was not found")
        return code

    def test_all_frozen_mlua_regex_transforms_match_original_on_miss_and_hit(self) -> None:
        source_root = SNAPSHOT / "RootDesk/MyDesk"
        paths = sorted(source_root.rglob("*.mlua"))
        self.assertEqual(len(paths), 582, "fixed snapshot mLua source count changed")
        assignment_code = self._actual_assignment_code()
        callback = types.FunctionType(assignment_code, {})
        cache = MODULE.SourceRecipeCache(
            "snapshot-fixed-all-source", max_entries=4096, max_bytes=64 * 1024 * 1024)
        cache.register_expected_assignment_code(assignment_code)

        method_count = 0
        body_count = 0
        for path in paths:
            text = path.read_text(encoding="utf-8-sig")
            expected_methods = re.findall(MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
            first_methods = cache.method_findall(
                re, MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
            hit_methods = cache.method_findall(
                re, MODULE.METHOD_PATTERN, text, MODULE.METHOD_FLAGS)
            self.assertEqual(first_methods, expected_methods, path)
            self.assertEqual(hit_methods, expected_methods, path)
            self.assertIsNot(first_methods, hit_methods, path)
            method_count += 1
            for method, params, body in expected_methods:
                del method, params
                expected_body = re.sub(MODULE.COMPOUND_ASSIGNMENT_PATTERN, callback, body)
                first_body = cache.compound_sub(
                    re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, callback, body)
                hit_body = cache.compound_sub(
                    re, MODULE.COMPOUND_ASSIGNMENT_PATTERN, callback, body)
                self.assertEqual(first_body, expected_body, path)
                self.assertEqual(hit_body, expected_body, path)
                body_count += 1

        stats = cache.statistics()
        self.assertEqual(stats["method_findall_calls"], method_count * 2)
        self.assertEqual(
            stats["method_findall_hits"] + stats["method_findall_misses"],
            stats["method_findall_calls"],
        )
        self.assertGreaterEqual(stats["method_findall_hits"], method_count)
        self.assertLessEqual(stats["method_findall_misses"], method_count)
        self.assertEqual(stats["compound_sub_calls"], body_count * 2)
        self.assertEqual(
            stats["compound_sub_hits"] + stats["compound_sub_misses"],
            stats["compound_sub_calls"],
        )
        self.assertGreaterEqual(stats["compound_sub_hits"], body_count)
        self.assertLessEqual(stats["compound_sub_misses"], body_count)
        self.assertEqual(stats["bypass_unregistered_callback"], 0)
        self.assertEqual(stats["bypass_unsafe_callback"], 0)
        self.assertEqual(stats["code_fingerprint_misses"], 1)
        self.assertEqual(stats["code_fingerprint_hits"], body_count * 2)
        print(
            "FROZEN_SOURCE_RECIPE_PARITY",
            f"mlua_files={len(paths)}",
            f"methods={body_count}",
            f"compound_calls={stats['compound_sub_calls']}",
            f"compound_hits={stats['compound_sub_hits']}",
            f"compound_misses={stats['compound_sub_misses']}",
            f"evictions={stats['evictions']}",
            f"fingerprint_hits={stats['code_fingerprint_hits']}",
            f"fingerprint_misses={stats['code_fingerprint_misses']}",
        )


class FastRuntimeSourceRecipeIntegrationTests(unittest.TestCase):
    @staticmethod
    def _scenario(enabled: bool) -> dict:
        kernel = BALANCE_ROOT / (
            "runs/acceleration_host_kernel_01/"
            "acceleration_host_exact_f22126a29283d9a917640c8b54d42029468d23c8dc68e7e10f73625c95487963.json")
        if not kernel.is_file():
            raise AssertionError("fixed frozen exact bank is unavailable")
        return {
            "start_utc_ms": 1789830000000,
            "runtime": {
                "mode": "BULK_FAST",
                "quality": "VALIDATED",
                "max_commands": 192,
                "max_reference_battles": 192,
                "kernel_bank": str(kernel),
                "source_recipe_cache": enabled,
            },
        }

    @staticmethod
    def _semantic_domains(adapter: FastRuntimeAdapter, handle: object) -> dict[str, object]:
        logical = adapter._handle_state(handle).logical
        return {key: json.loads(raw) for key, raw in logical.items()}

    @staticmethod
    def _sha(value: object) -> str:
        raw = json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _recipe_delta(after: dict[str, object], before: dict[str, object]) -> dict[str, int]:
        keys = (
            "method_findall_calls", "method_findall_hits", "method_findall_misses",
            "compound_sub_calls", "compound_sub_hits", "compound_sub_misses",
            "delegate_findall_calls", "delegate_sub_calls",
        )
        return {key: int(after.get(key, 0)) - int(before.get(key, 0)) for key in keys}

    def _assert_round_parity(
            self,
            enabled: FastRuntimeAdapter,
            enabled_handle: object,
            enabled_result: dict[str, object],
            disabled: FastRuntimeAdapter,
            disabled_handle: object,
            disabled_result: dict[str, object]) -> None:
        enabled_domains = self._semantic_domains(enabled, enabled_handle)
        disabled_domains = self._semantic_domains(disabled, disabled_handle)
        self.assertEqual(len(enabled_domains), 13)
        self.assertEqual(set(enabled_domains), set(disabled_domains))
        self.assertEqual(enabled_domains, disabled_domains)
        self.assertEqual(
            copy.deepcopy(enabled._handle_state(enabled_handle).engine_context),
            copy.deepcopy(disabled._handle_state(disabled_handle).engine_context),
        )
        self.assertEqual(
            enabled.export_state(enabled_handle)["nativeRandom"],
            disabled.export_state(disabled_handle)["nativeRandom"],
        )
        self.assertEqual(enabled_result["terminal"], disabled_result["terminal"])
        self.assertEqual(enabled_result["outcome"], disabled_result["outcome"])

    def test_actual_bulk_fast_cache_off_on_preserves_account_guid_rng_and_terminal(self) -> None:
        disabled = FastRuntimeAdapter(SNAPSHOT, self._scenario(False))
        disabled_handle = disabled.create_account(11, {"segment": "F2P"})
        disabled_recipe_before_first = disabled.source_recipe_cache_statistics()
        disabled_result = disabled.execute_expedition(
            disabled_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(disabled_result["status"], "MODELLED", disabled_result)
        disabled_recipe_after_first = disabled.source_recipe_cache_statistics()

        enabled = FastRuntimeAdapter(SNAPSHOT, self._scenario(True))
        enabled_handle = enabled.create_account(11, {"segment": "F2P"})
        enabled_recipe_before_first = enabled.source_recipe_cache_statistics()
        enabled_result = enabled.execute_expedition(
            enabled_handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(enabled_result["status"], "MODELLED", enabled_result)
        enabled_recipe_after_first = enabled.source_recipe_cache_statistics()

        self.assertEqual(
            self._semantic_domains(enabled, enabled_handle),
            self._semantic_domains(disabled, disabled_handle),
        )
        self.assertEqual(
            copy.deepcopy(enabled._handle_state(enabled_handle).engine_context),
            copy.deepcopy(disabled._handle_state(disabled_handle).engine_context),
        )
        self.assertEqual(
            enabled.export_state(enabled_handle)["nativeRandom"],
            disabled.export_state(disabled_handle)["nativeRandom"],
        )
        self.assertEqual(enabled_result["terminal"], disabled_result["terminal"])
        self.assertEqual(enabled_result["outcome"], disabled_result["outcome"])
        self._assert_round_parity(
            enabled, enabled_handle, enabled_result,
            disabled, disabled_handle, disabled_result,
        )

        first_enabled_state_hash = self._sha(enabled.export_state(enabled_handle))
        first_disabled_state_hash = self._sha(disabled.export_state(disabled_handle))
        self.assertEqual(first_enabled_state_hash, first_disabled_state_hash)

        self.assertEqual(
            enabled_result["timing"]["completedAtMs"],
            disabled_result["timing"]["completedAtMs"],
        )
        second_now = int(enabled_result["timing"]["completedAtMs"]) + 1
        disabled_second = disabled.execute_expedition(
            disabled_handle, "DUN_LOW_FOREST", "FAST", second_now)
        self.assertEqual(disabled_second["status"], "MODELLED", disabled_second)
        disabled_recipe_after_second = disabled.source_recipe_cache_statistics()
        enabled_second = enabled.execute_expedition(
            enabled_handle, "DUN_LOW_FOREST", "FAST", second_now)
        self.assertEqual(enabled_second["status"], "MODELLED", enabled_second)
        enabled_recipe_after_second = enabled.source_recipe_cache_statistics()

        self._assert_round_parity(
            enabled, enabled_handle, enabled_second,
            disabled, disabled_handle, disabled_second,
        )
        second_enabled_state_hash = self._sha(enabled.export_state(enabled_handle))
        second_disabled_state_hash = self._sha(disabled.export_state(disabled_handle))
        self.assertEqual(second_enabled_state_hash, second_disabled_state_hash)

        disabled_stats = disabled.source_recipe_cache_statistics()
        enabled_stats = enabled.source_recipe_cache_statistics()
        self.assertFalse(disabled_stats["installed"])
        self.assertEqual(disabled_stats["install_reason"], "CACHE_DISABLED")
        self.assertEqual(disabled_stats["compound_sub_calls"], 0)
        self.assertTrue(enabled_stats["installed"])
        self.assertEqual(enabled_stats["install_reason"], "INSTALLED")
        self.assertGreater(enabled_stats["method_findall_hits"], 0)
        self.assertGreater(enabled_stats["compound_sub_hits"], 0)
        self.assertGreater(enabled_stats["compound_sub_calls"], enabled_stats["delegate_sub_calls"])
        self.assertEqual(enabled_stats["code_fingerprint_misses"], 1)
        self.assertGreater(enabled_stats["code_fingerprint_hits"], 0)

        first_enabled_recipe = self._recipe_delta(
            enabled_recipe_after_first, enabled_recipe_before_first)
        second_enabled_recipe = self._recipe_delta(
            enabled_recipe_after_second, enabled_recipe_after_first)
        first_disabled_recipe = self._recipe_delta(
            disabled_recipe_after_first, disabled_recipe_before_first)
        second_disabled_recipe = self._recipe_delta(
            disabled_recipe_after_second, disabled_recipe_after_first)
        self.assertGreater(first_enabled_recipe["method_findall_hits"], 0)
        self.assertGreater(first_enabled_recipe["compound_sub_hits"], 0)
        self.assertGreater(second_enabled_recipe["method_findall_hits"], 0)
        self.assertGreater(second_enabled_recipe["compound_sub_hits"], 0)
        self.assertLess(
            second_enabled_recipe["delegate_findall_calls"],
            second_enabled_recipe["method_findall_calls"],
        )
        self.assertLess(
            second_enabled_recipe["delegate_sub_calls"],
            second_enabled_recipe["compound_sub_calls"],
        )
        self.assertEqual(first_disabled_recipe["method_findall_calls"], 0)
        self.assertEqual(first_disabled_recipe["compound_sub_calls"], 0)
        self.assertEqual(second_disabled_recipe["method_findall_calls"], 0)
        self.assertEqual(second_disabled_recipe["compound_sub_calls"], 0)

        enabled_battle_counts = [
            enabled_result["battleAcceleration"], enabled_second["battleAcceleration"]]
        disabled_battle_counts = [
            disabled_result["battleAcceleration"], disabled_second["battleAcceleration"]]
        self.assertEqual(int(enabled.battle_statistics()["provider"]["exact_entries"]), 19)
        self.assertEqual(int(disabled.battle_statistics()["provider"]["exact_entries"]), 19)
        self.assertEqual(sum(int(row["reference_battles"]) for row in enabled_battle_counts), 0)
        self.assertEqual(sum(int(row["reference_battles"]) for row in disabled_battle_counts), 0)
        self.assertEqual(sum(int(row["model_battles"]) for row in enabled_battle_counts), 19)
        self.assertEqual(sum(int(row["model_battles"]) for row in disabled_battle_counts), 19)
        self.assertEqual(sum(int(row["requests"]) for row in enabled_battle_counts), 19)
        self.assertEqual(sum(int(row["requests"]) for row in disabled_battle_counts), 19)

        disabled_perf = disabled.finish_analysis_context(disabled_handle)["source_recipe_cache"]
        enabled_perf = enabled.finish_analysis_context(enabled_handle)["source_recipe_cache"]
        self.assertFalse(disabled_perf["installed"])
        self.assertTrue(enabled_perf["installed"])
        self.assertGreater(enabled_perf["delta"]["compound_sub_hits"], 0)
        self.assertGreater(
            enabled_perf["delta"]["compound_sub_calls"],
            enabled_perf["delta"]["delegate_sub_calls"],
        )

        report_path = os.environ.get("BALANCE_SOURCE_RECIPE_REPORT")
        if report_path:
            target = Path(report_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise FileExistsError(target)
            target.write_text(json.dumps({
                "schema_version": 1,
                "full_state_hashes": {
                    "round1": {
                        "cache_off": first_disabled_state_hash,
                        "cache_on": first_enabled_state_hash,
                    },
                    "round2": {
                        "cache_off": second_disabled_state_hash,
                        "cache_on": second_enabled_state_hash,
                    },
                },
                "counts": {
                    "fixed_bank_exact_entries": 19,
                    "cache_off": {
                        "reference_battles": sum(int(row["reference_battles"]) for row in disabled_battle_counts),
                        "model_battles": sum(int(row["model_battles"]) for row in disabled_battle_counts),
                        "requests": sum(int(row["requests"]) for row in disabled_battle_counts),
                    },
                    "cache_on": {
                        "reference_battles": sum(int(row["reference_battles"]) for row in enabled_battle_counts),
                        "model_battles": sum(int(row["model_battles"]) for row in enabled_battle_counts),
                        "requests": sum(int(row["requests"]) for row in enabled_battle_counts),
                    },
                    "recipe_cache_round1": first_enabled_recipe,
                    "recipe_cache_round2": second_enabled_recipe,
                },
            }, ensure_ascii=False, sort_keys=True, indent=2), encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
