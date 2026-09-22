from __future__ import annotations

import unittest
from pathlib import Path

from tools.msw.balance.fast_runtime_adapter import FastRuntimeAdapter


BALANCE_ROOT = Path(__file__).resolve().parents[1]
CURRENT_SNAPSHOT = BALANCE_ROOT / "runs" / "current_snapshot_20260922_01"
START_UTC_MS = 1789830000000
LOGIN_MS = 32_400_000


class CurrentFastLeagueRegressionTests(unittest.TestCase):
    def test_bulk_fast_league_keeps_source_battle_boundary_and_completes(self) -> None:
        adapter = FastRuntimeAdapter(CURRENT_SNAPSHOT, {
            "start_utc_ms": START_UTC_MS,
            "runtime": {
                "mode": "BULK_FAST",
                "quality": "VALIDATED",
                "max_commands": 256,
                "max_reference_battles": 1024,
            },
        })
        handle = adapter.create_account(11, {
            "id": "free",
            "initial_crystals": 0,
            "monthly_pass": False,
        })
        login = adapter.call_action(handle, "LOGIN", {}, LOGIN_MS)
        self.assertTrue(login["ok"], login)

        result = adapter.execute_league_match(handle, "MONSTER_HUNT", LOGIN_MS)
        self.assertEqual(result["status"], "OK", result)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["source"], "AUTHORED_LEAGUE_AUTO_ROUND")
        self.assertTrue(result["leagueAck"]["ok"], result)
        # League uses its temporary authored squad and therefore stays entirely on
        # source HeadlessCombat. Ordinary expeditions remain accelerated separately.
        acceleration = result["battleAcceleration"]
        for key in ("installations", "requests", "reference_battles", "model_battles",
                    "provider_misses", "restore_fallbacks"):
            self.assertEqual(acceleration[key], 0, (key, acceleration))
        self.assertEqual(result["source"], "AUTHORED_LEAGUE_AUTO_ROUND")
        self.assertTrue(result.get("terminal"))


if __name__ == "__main__":
    unittest.main()
