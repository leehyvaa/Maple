import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))

from mlua_test_harness import create_harness


class ActiveRunIntegerBoundaryRegression(unittest.TestCase):
    def setUp(self):
        harness = create_harness()
        harness.load_class(
            "PlayerRunStateComponent",
            {"ValidatePayload", "IsNonNegativeInteger", "ValidateRunMemberIds"},
        )
        self.harness = harness
        self.lua = harness.lua
        self.state = harness.classes["PlayerRunStateComponent"]
        self.lua.execute(
            """
            _ExplorationRuleCatalogLogic = {GetInteger=function() return 3 end}
            active_run_boundary_payload = {
                schemaVersion=1,
                dataVersion=9007199254740991,
                ownerProfileCode='OWNER',
                version=9007199254740991,
                state='ACTIVE',
                run={
                    schemaVersion=1,
                    runId='RUN',
                    ownerProfileCode='OWNER',
                    version=9007199254740991,
                    state='ACTIVE',
                    dungeonId='DUNGEON',
                    squadId='SQUAD',
                    memberIds={'a','b','c'},
                    rewardMode='STANDARD',
                    manual={playerPartyId='PLAYER',parties={PLAYER={snapshots={}}}}
                }
            }
            _PlayerRunStateComponent.GetData = function() return active_run_boundary_payload end
            """
        )

    def test_validate_payload_accepts_request_integer_upper_bound(self):
        self.assertTrue(self.state.ValidatePayload(self.state))

    def test_validate_payload_rejects_data_version_above_request_integer_bound(self):
        payload = self.lua.globals().active_run_boundary_payload
        payload["dataVersion"] = 9007199254740992.0
        self.assertFalse(self.state.ValidatePayload(self.state))

    def test_validate_payload_rejects_wrapper_version_above_request_integer_bound(self):
        payload = self.lua.globals().active_run_boundary_payload
        payload["version"] = 9007199254740992.0
        payload["run"]["version"] = 9007199254740992.0
        self.assertFalse(self.state.ValidatePayload(self.state))

    def test_validate_payload_rejects_run_version_above_request_integer_bound(self):
        payload = self.lua.globals().active_run_boundary_payload
        payload["run"]["version"] = 9007199254740992.0
        self.assertFalse(self.state.ValidatePayload(self.state))

    def test_non_negative_integer_matches_rpc_numeric_contract(self):
        self.assertTrue(self.state.IsNonNegativeInteger(self.state, 0))
        self.assertTrue(self.state.IsNonNegativeInteger(self.state, 9007199254740991.0))
        self.assertFalse(self.state.IsNonNegativeInteger(self.state, -1))
        self.assertFalse(self.state.IsNonNegativeInteger(self.state, 9007199254740992.0))
        self.assertFalse(self.state.IsNonNegativeInteger(self.state, float("inf")))
        self.assertFalse(self.state.IsNonNegativeInteger(self.state, float("nan")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
