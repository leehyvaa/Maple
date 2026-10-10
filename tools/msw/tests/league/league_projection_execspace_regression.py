"""Keep League score normalization on its server-owned settlement boundary.

Static execution-space contract only; the companion scoring/recovery tests
execute actual mLua bodies. Neither proves Maker behavior.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]


class LeagueExecSpaceIntegration4(unittest.TestCase):
    def test_scoring_projection_keeps_server_only_helper_contract(self):
        source = (ROOT / "RootDesk/MyDesk/League/LeagueProjectionSupportLogic.mlua").read_text(encoding="utf-8-sig")
        for name in ("ReadNumber", "BuildRunSummary", "BuildOwnedRunSummary", "BuildAutoRunSummary"):
            with self.subTest(method=name):
                self.assertRegex(source, re.compile(
                    r'@ExecSpace\("ServerOnly"\)\s+method\s+\w+\s+' + name + r'\('),
                    name + " must run on the server with its server-only dependencies")


if __name__ == "__main__":
    unittest.main(verbosity=2)
