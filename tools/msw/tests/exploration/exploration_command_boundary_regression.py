"""Exercise exploration command boundaries and payload limits across Bridge, Manual, and Auto."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
import manual_command_response_regression as base


class ExplorationCommandBoundaryRegression(unittest.TestCase):
    # Reuse the manual-response fixture without re-running its tests; that file runs them itself.
    @classmethod
    def setUpClass(cls):
        base.ManualCommandResponseRegression.setUpClass.__func__(cls)
        cls.h.load_class("CoreSchemaLogic")
        cls.h.load_class("RequestPayloadCodecLogic")
        cls.h.load_class("LiveAutoExplorationApplicationLogic")

    def setUp(self):
        base.ManualCommandResponseRegression.setUp(self)

    def test_validate_exploration_command_limits(self):
        # 1. Direct validation helper tests
        valid = self.lua.eval("_RequestPayloadCodecLogic:ValidateExplorationCommand('AUTO_STEP', '{\"squadId\":\"S01\"}')")
        self.assertTrue(valid.ok)

        # 40 chars command is OK
        long_40_cmd = "A" * 40
        valid_40 = self.lua.eval(f"_RequestPayloadCodecLogic:ValidateExplorationCommand('{long_40_cmd}', '{{}}')")
        self.assertTrue(valid_40.ok)

        # 41 chars command fails
        long_41_cmd = "A" * 41
        invalid_cmd = self.lua.eval(f"_RequestPayloadCodecLogic:ValidateExplorationCommand('{long_41_cmd}', '{{}}')")
        self.assertFalse(invalid_cmd.ok)
        self.assertEqual(invalid_cmd.code, "INVALID_PAYLOAD")

        # 0 chars command fails
        invalid_empty = self.lua.eval("_RequestPayloadCodecLogic:ValidateExplorationCommand('', '{}')")
        self.assertFalse(invalid_empty.ok)
        self.assertEqual(invalid_empty.code, "INVALID_PAYLOAD")

        # 160 chars argument is OK
        long_160_arg = "B" * 160
        valid_160 = self.lua.eval(f"_RequestPayloadCodecLogic:ValidateExplorationCommand('STEP', '{long_160_arg}')")
        self.assertTrue(valid_160.ok)

        # 161 chars argument fails
        long_161_arg = "B" * 161
        invalid_161 = self.lua.eval(f"_RequestPayloadCodecLogic:ValidateExplorationCommand('STEP', '{long_161_arg}')")
        self.assertFalse(invalid_161.ok)
        self.assertEqual(invalid_161.code, "INVALID_PAYLOAD")

    def test_manual_command_application_rejects_overlimit_input(self):
        long_41_cmd = "A" * 41
        res_cmd = self.lua.eval(f"_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', '{long_41_cmd}', '{{}}', 5, 'act-1')")
        self.assertFalse(res_cmd.ok)
        self.assertEqual(res_cmd.code, "INVALID_PAYLOAD")

        long_161_arg = "B" * 161
        res_arg = self.lua.eval(f"_ManualExplorationApplicationLogic:ManualCommand(owner, 'run-1', 'STEP', '{long_161_arg}', 5, 'act-2')")
        self.assertFalse(res_arg.ok)
        self.assertEqual(res_arg.code, "INVALID_PAYLOAD")

    def test_live_auto_application_rejects_overlimit_input_before_decode(self):
        # 236-byte JSON that previously bypassed length limits in AUTO route
        json_236 = '{"squadId":"S01","padding":"' + ('X' * 200) + '"}'
        res_auto = self.lua.eval(f"_LiveAutoExplorationApplicationLogic:Execute(owner, 'run-1', 'AUTO_LOAD', '{json_236}', 5, 'act-3')")
        self.assertFalse(res_auto.ok)
        self.assertEqual(res_auto.code, "INVALID_PAYLOAD")

        long_41_cmd = "AUTO_" + ("X" * 36)
        res_cmd = self.lua.eval(f"_LiveAutoExplorationApplicationLogic:Execute(owner, 'run-1', '{long_41_cmd}', '{{\"squadId\":\"S01\"}}', 5, 'act-4')")
        self.assertFalse(res_cmd.ok)
        self.assertEqual(res_cmd.code, "INVALID_PAYLOAD")


if __name__ == "__main__":
    unittest.main(verbosity=2)
