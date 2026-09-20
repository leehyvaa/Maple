"""Same-native-Lua oracle plus actual source engraving replay, not MSW parity."""
from __future__ import annotations

import unittest
import tempfile
from pathlib import Path

from lupa import LuaRuntime
from tools.msw.balance.native_random import NativeRandomStream
from tools.msw.balance.catalog_snapshot import CatalogSnapshot, read_json
from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.report import sanitized
from tools.msw.balance.reproducibility import semantic_value

ROOT = Path(__file__).resolve().parents[1]


class NativeRandomOracleTests(unittest.TestCase):
    def test_mixed_native_call_sequence_and_explicit_reseed_are_exact(self):
        original = LuaRuntime(unpack_returned_tuples=True)
        native = NativeRandomStream(original, 11)
        original.eval("math.randomseed")(11, 0)
        draw = original.eval("math.random")
        for args in [(), (100,), (-10, 20), (0,)] * 50:
            self.assertEqual(native.random(*args), draw(*args), args)
        self.assertEqual(native.randomseed(7, 19), original.eval("math.randomseed")(7, 19))
        for _ in range(20):
            self.assertEqual(native.random(1, 10000), draw(1, 10000))
        self.assertEqual(native.evidence()["draw_count"], 220)
        self.assertEqual(native.evidence()["source_reseed_count"], 1)

    def test_host_recreation_and_interleaved_accounts_do_not_reset_or_share_streams(self):
        host = LuaRuntime(unpack_returned_tuples=True)
        stream = NativeRandomStream(host, 29)
        other = NativeRandomStream(host, 11)
        oracle = LuaRuntime(unpack_returned_tuples=True)
        oracle.eval("math.randomseed")(29, 0)
        for _ in range(3):
            case = LuaRuntime(unpack_returned_tuples=True)
            stream.bind(case)
            for _ in range(10):
                other.random(1, 9)
                self.assertEqual(case.eval("math.random(1, 10000)"), oracle.eval("math.random(1, 10000)"))
        self.assertEqual(stream.evidence()["draw_count"], 30)

    def test_unseeded_source_reseed_is_flagged_not_silently_fixed(self):
        stream = NativeRandomStream(LuaRuntime(unpack_returned_tuples=True), 11)
        stream.randomseed()
        self.assertTrue(stream.evidence()["nondeterministic_source_reseed"])


class ActualEngravingReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Derive the test overlay from the preserved baseline, not a prior run.
        cls.temporary = tempfile.TemporaryDirectory(prefix="native_rng_inputs_", dir=ROOT / "runs")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.baseline = CatalogSnapshot(ROOT / "runs/baseline_inputs")
        cls.candidate = cls.baseline.apply_overlay(read_json(ROOT / "scenarios/continuation_energy_overlay.json"),
                                                  Path(cls.temporary.name) / "candidate")

    def test_same_seed_original_input_and_energy_overlay_have_same_initial_rolls(self):
        records = []
        for snapshot in (self.baseline.root, self.baseline.root, self.candidate.root):
            adapter = RuntimeAdapter(snapshot, {
                "start_utc_ms": 1789830000000, "runtime": {"fast_json": True}})
            handle = adapter.create_account(11, {"initial_crystals": 200, "monthly_pass": True})
            initial = semantic_value(sanitized(adapter.export_state(handle)), ignore_snapshot_identity=True)
            self.assertTrue(adapter.call_action(handle, "PURCHASE_SHOP", {
                "product_id": "CASH_ENGRAVING_CHAOS", "quantity": 3,
                "operation_id": "native-rng-buy"}, 0)["ok"])
            rolls = []
            for index in range(3):
                prepared = adapter.call_action(handle, "PREPARE_CHAOS_ENGRAVING", {
                    "item_instance_id": "starter-guardian-weapon", "socket_index": 1,
                    "operation_id": f"native-rng-prepare-{index}"}, 0)
                self.assertTrue(prepared["ok"], prepared)
                choice = prepared["pendingChoice"]
                rolls.append(choice["candidateSocket"])
                resolved = adapter.call_action(handle, "RESOLVE_CHAOS_ENGRAVING", {
                    "token": choice["token"], "choice": "APPLY_CANDIDATE",
                    "operation_id": f"native-rng-resolve-{index}"}, 0)
                self.assertTrue(resolved["ok"], resolved)
                item = adapter.export_state(handle)["inventory"]["items"]["starter-guardian-weapon"]
                self.assertIn(choice["candidateSocket"], item["engravingSockets"])
            final = adapter.export_state(handle)
            self.assertEqual(final["nativeRandom"]["draw_count"], initial["nativeRandom"]["draw_count"] + 6)
            records.append((initial, rolls, final["nativeRandom"]))
        self.assertEqual(records[0], records[1], "Same baseline input must replay exactly")
        self.assertEqual(records[0], records[2], "Energy cost cannot alter an engraving roll before entry")


if __name__ == "__main__":
    unittest.main()
