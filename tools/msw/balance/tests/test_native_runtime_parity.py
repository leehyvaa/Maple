"""Actual complete expedition parity between original and fast native JSON ports."""
from __future__ import annotations
import json
import os
import unittest
from pathlib import Path
from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance.catalog_snapshot import canonical, digest, write_json

ROOT = Path(__file__).resolve().parents[1]


class NativeRuntimeParityTests(unittest.TestCase):
    def test_actual_expedition_all_native_encodes_match_oracle(self):
        results = []
        for mode, options in (("original", {}), ("oracle", {"fast_json": True, "verify_json": True}),
                              ("fast", {"fast_json": True, "verify_json": False})):
            adapter = RuntimeAdapter(ROOT / "runs/baseline_inputs", {
                "start_utc_ms": 1789830000000, "runtime": {"max_commands": 192, **options}})
            handle = adapter.create_account(11, {"initial_crystals": 0, "monthly_pass": False})
            result = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", 0)
            self.assertTrue(result.get("ok"), result.get("code"))
            logical = {name: json.loads(raw) for name, raw in adapter._handle_state(handle).logical.items()}
            results.append({"mode": mode, "logical": logical, "terminal": result["terminal"],
                            "time": result["hostTimingMs"], "native": result.get("nativeJson", result.get("hostDiagnostics", {}).get("nativeJson")),
                            "commands": result["timing"]["commandCount"]})
        for result in results[1:]:
            self.assertEqual(result["logical"], results[0]["logical"], "All 13 source-owned logical domains must remain exact")
            self.assertEqual(result["terminal"], results[0]["terminal"])
            self.assertEqual(result["commands"], results[0]["commands"])
        self.assertTrue(results[1]["native"], "Runtime did not actually install the fast port")
        self.assertGreater(results[1]["native"].get("checked", 0), 4)
        # Preserve earlier evidence instead of silently overwriting a prior run.
        target = ROOT / "runs" / os.environ.get("BALANCE_PARITY_REPORT", "continuation_native_runtime_parity.json")
        if target.exists():
            index = 2
            while target.with_name(target.stem + f"_{index}" + target.suffix).exists():
                index += 1
            target = target.with_name(target.stem + f"_{index}" + target.suffix)
        write_json(target, {"status": "PASS_ACTUAL_HOST_NATIVE_PORT_PARITY",
            "all_13_domains_equal": True, "outcomes_equal": True, "command_counts_equal": True,
            "modes": [{key: value for key, value in result.items() if key not in {"logical", "terminal"}} for result in results],
            "logical_digest": digest(canonical(results[0]["logical"]).encode("utf-8")),
            "published_msw_test": False})


if __name__ == "__main__":
    unittest.main()
