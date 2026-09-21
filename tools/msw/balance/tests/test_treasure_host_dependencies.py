"""Focused host coverage for the authored treasure-chest dependency chain.

All method inputs in this module are synthetic and exist only to exercise original
frozen mLua methods through ``RuntimeAdapter._live_dependency_patch``.  They are
``SYNTHETIC_METHOD_INPUT_NOT_NATURAL_PLAY`` and are not natural-gameplay, balance,
or long-horizon payout evidence.
"""
from __future__ import annotations

import contextlib
import unittest
from pathlib import Path

from lupa.lua54 import LuaError

from tools.msw.balance.runtime_adapter import RuntimeAdapter


SNAPSHOT = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"
SCENARIO = {
    "start_utc_ms": 1789830000000,
    "runtime": {"max_commands": 256, "fast_json": True},
}
CLASSIFICATION = "SYNTHETIC_METHOD_INPUT_NOT_NATURAL_PLAY"


@contextlib.contextmanager
def _live_host():
    """Construct one frozen authored host through the production dependency patch."""
    adapter = RuntimeAdapter(SNAPSHOT, SCENARIO)
    with adapter._modules.scope():
        case = adapter._authored.cycle_probe.prepare_cycle([])
        with adapter._live_dependency_patch():
            adapter._authored._restore_authored_scheduler(case)
        yield adapter, case


def _score_max(case) -> int:
    rules = case.lua.globals()._ExplorationRuleCatalogLogic
    return int(rules.GetInteger(rules, "MINIGAME_SCORE_MAX"))


def _activity(case):
    return case.lua.table_from(
        {
            "activityToken": "synthetic-current-token",
            "claimToken": "synthetic-claim-token",
            "nodeId": "NODE_A",
            "miniGameKind": "LOCKPICK",
            "kind": "TREASURE_CHEST",
        },
        recursive=True,
    )


def _payout_state(party, run, resource_ids: tuple[str, ...]) -> dict[str, object]:
    recovered = party["recoveredResources"]
    key = party["treasureKey"]
    node = run["nodeStates"]["NODE_A"]
    return {
        "resourceScore": int(party["resourceScore"] or 0),
        "recoveredResources": {resource_id: int(recovered[resource_id] or 0) for resource_id in resource_ids},
        "rareResourceCount": int(party["rareResourceCount"] or 0),
        "supply": int(party["supply"] or 0),
        "skillStones": int(party["pendingSkillStoneRewards"] or 0),
        "equipmentRolls": int(party["pendingEquipmentRewardRolls"] or 0),
        "clears": int(party["treasureChestClears"] or 0),
        "keyHeld": key["held"] is True,
        "keySpent": key["spent"] is True,
        "keySpentNodeId": str(key["spentNodeId"] or ""),
        "nodeUses": int(node["uses"] or 0),
        "nodeConsumed": node["consumed"] is True,
    }


class TreasureHostDependencyTests(unittest.TestCase):
    def test_live_dependency_patch_installs_original_support_and_reward_catalog(self) -> None:
        """Production host must expose the original globals needed by ResolveMiniGame."""
        with _live_host() as (_adapter, case):
            g = case.lua.globals()
            support = g._TreasureChestUnlockSupportLogic
            self.assertIsNotNone(support)
            self.assertIsNotNone(support.ResolveMiniGame)
            self.assertIsNotNone(support.ParseUnlockArgument)
            self.assertIsNotNone(
                g._TreasureChestRewardCatalogLogic,
                "ResolveUnlock calls _TreasureChestRewardCatalogLogic:GetReward; the live host must load it",
            )

    def test_parse_unlock_argument_exact_boundaries_use_original_method(self) -> None:
        with _live_host() as (_adapter, case):
            logic = case.lua.globals()._TreasureChestUnlockSupportLogic
            self.assertIsNotNone(logic)
            score_max = _score_max(case)
            activity = _activity(case)

            for score in (0, score_max):
                parsed = logic.ParseUnlockArgument(
                    logic, activity, f"synthetic-current-token:LOCKPICK:{score}", score_max
                )
                self.assertTrue(parsed["ok"])
                self.assertEqual(str(parsed["miniGameKind"]), "LOCKPICK")
                self.assertEqual(int(parsed["reportedScore"]), score)

            invalid = logic.ParseUnlockArgument(logic, activity, "malformed", score_max)
            self.assertFalse(invalid["ok"])
            self.assertEqual(str(invalid["code"]), "MINIGAME_RESULT_INVALID")

            for argument in (
                f"previous-token:LOCKPICK:{score_max}",
                f":LOCKPICK:{score_max}",
            ):
                stale = logic.ParseUnlockArgument(logic, activity, argument, score_max)
                self.assertFalse(stale["ok"])
                self.assertEqual(str(stale["code"]), "MINIGAME_ACTIVITY_TOKEN_INVALID")

            for argument in (
                f"synthetic-current-token:WRONG_KIND:{score_max}",
                "synthetic-current-token:LOCKPICK:-1",
                f"synthetic-current-token:LOCKPICK:{score_max + 1}",
            ):
                rejected = logic.ParseUnlockArgument(logic, activity, argument, score_max)
                self.assertFalse(rejected["ok"])
                self.assertEqual(str(rejected["code"]), "MINIGAME_RESULT_INVALID")

    def test_live_dependency_patch_does_not_clobber_existing_original_global(self) -> None:
        adapter = RuntimeAdapter(SNAPSHOT, SCENARIO)
        with adapter._modules.scope():
            case = adapter._authored.cycle_probe.prepare_cycle([])
            existing = case.h.load_class("TreasureChestUnlockSupportLogic")
            existing["hostRegressionSentinel"] = "original-table-preserved"
            case.lua.globals().treasureExistingBeforePatch = existing

            with adapter._live_dependency_patch():
                adapter._authored._restore_authored_scheduler(case)

            current = case.lua.globals()._TreasureChestUnlockSupportLogic
            self.assertEqual(str(current["hostRegressionSentinel"]), "original-table-preserved")
            self.assertTrue(
                case.lua.eval(
                    "rawequal(treasureExistingBeforePatch, _TreasureChestUnlockSupportLogic)"
                )
            )
            self.assertIsNotNone(current.ResolveMiniGame)
            self.assertIsNotNone(current.ParseUnlockArgument)

    def test_original_unlock_pays_once_and_duplicate_token_cannot_pay_again(self) -> None:
        """Synthetic direct-domain call; verifies authored payout and one-shot consumption only."""
        with _live_host() as (_adapter, case):
            g = case.lua.globals()
            logic = g._TreasureChestUnlockSupportLogic
            self.assertIsNotNone(logic)
            self.assertIsNotNone(
                g._TreasureChestRewardCatalogLogic,
                "positive original ResolveMiniGame cannot run without its authored reward catalog",
            )
            score_max = _score_max(case)
            lua = case.lua
            run = lua.table_from(
                {
                    "seed": 11,
                    "turn": 1,
                    "dungeonGrade": "LOWER",
                    "dungeonTheme": "FOREST",
                    "nodeStates": {
                        "NODE_A": {
                            "uses": 0,
                            "consumed": False,
                            "activeClaimPartyId": "SYNTHETIC_PARTY",
                            "activeClaimKind": "TREASURE_CHEST",
                            "activeClaimToken": "synthetic-claim-token",
                            "activeClaimTurn": 1,
                        }
                    },
                },
                recursive=True,
            )
            party = lua.table_from(
                {
                    "partyId": "SYNTHETIC_PARTY",
                    "snapshots": [],
                    "resourceScore": 0,
                    "recoveredResources": {"schemaVersion": 2},
                    "recoveredItems": {"schemaVersion": 1, "rows": []},
                    "supply": 0,
                    "maxSupply": 100,
                    "treasureKey": {
                        "schemaVersion": 1,
                        "held": True,
                        "spent": False,
                        "grantedTurn": 1,
                        "grantedEventId": "SYNTHETIC_EVENT",
                        "spentNodeId": "",
                    },
                    "pendingActivity": {},
                },
                recursive=True,
            )
            activity = _activity(case)
            argument = f"synthetic-current-token:LOCKPICK:{score_max}"
            summary = g._ManualRewardSummaryDomainLogic
            ordered_ids = summary.GetOrderedResourceIds(summary)
            resource_ids = tuple(str(ordered_ids[index]) for index in range(1, len(ordered_ids) + 1))
            catalog_reward = g._TreasureChestRewardCatalogLogic.GetReward(
                g._TreasureChestRewardCatalogLogic, "LOWER"
            )
            self.assertIsNotNone(catalog_reward)
            primary_id = str(catalog_reward["resourceIdPrimary"])
            secondary_id = str(catalog_reward["resourceIdSecondary"])
            self.assertIn(primary_id, resource_ids)
            self.assertIn(secondary_id, resource_ids)
            before = _payout_state(party, run, resource_ids)

            first = logic.ResolveMiniGame(logic, run, party, activity, argument, score_max)
            self.assertTrue(first["ok"], str(first["code"]))
            self.assertEqual(str(first["code"]), "OK")
            after_first = _payout_state(party, run, resource_ids)
            self.assertTrue(after_first["keySpent"])
            self.assertFalse(after_first["keyHeld"])
            self.assertEqual(after_first["keySpentNodeId"], "NODE_A")
            self.assertTrue(after_first["nodeConsumed"])
            self.assertEqual(after_first["nodeUses"], 1)
            self.assertEqual(after_first["clears"], 1)
            reward = party["lastTreasureChestReward"]
            self.assertIsNotNone(reward)
            self.assertEqual(
                after_first["resourceScore"] - before["resourceScore"], int(reward["resourceScore"])
            )
            self.assertNotEqual(primary_id, secondary_id, "authored LOWER reward resource ids must stay distinct")
            self.assertEqual(
                after_first["recoveredResources"][primary_id] - before["recoveredResources"][primary_id],
                int(reward["primaryUnits"]),
            )
            self.assertEqual(
                after_first["recoveredResources"][secondary_id] - before["recoveredResources"][secondary_id],
                int(reward["secondaryUnits"]),
            )
            self.assertEqual(
                after_first["recoveredResources"]["rare_resource"]
                - before["recoveredResources"]["rare_resource"],
                int(reward["rareUnits"]),
            )
            self.assertEqual(
                after_first["rareResourceCount"] - before["rareResourceCount"], int(reward["rareUnits"])
            )
            self.assertEqual(
                after_first["supply"] - before["supply"], int(reward["supplyReward"])
            )
            self.assertEqual(
                after_first["skillStones"] - before["skillStones"],
                1 if reward["skillStoneAwarded"] is True else 0,
            )
            self.assertEqual(
                after_first["equipmentRolls"] - before["equipmentRolls"],
                int(reward["equipmentRolls"]),
            )

            second = logic.ResolveMiniGame(logic, run, party, activity, argument, score_max)
            self.assertFalse(second["ok"])
            self.assertEqual(str(second["code"]), "NODE_CONSUMED")
            self.assertEqual(
                _payout_state(party, run, resource_ids),
                after_first,
                "replaying the same token after consume must not mutate any payout-bearing field",
            )

    def test_removed_dependency_is_an_expected_host_failure(self) -> None:
        """SYNTHETIC_DEPENDENCY_FAULT_ONLY; an absent host global is not an authored rejection."""
        with _live_host() as (_adapter, case):
            g = case.lua.globals()
            self.assertIsNotNone(g._TreasureChestUnlockSupportLogic)
            g.syntheticTreasureActivity = _activity(case)
            g._TreasureChestUnlockSupportLogic = None
            with self.assertRaises(LuaError) as raised:
                case.lua.execute(
                    "return _TreasureChestUnlockSupportLogic:ParseUnlockArgument("
                    "syntheticTreasureActivity, 'synthetic-current-token:LOCKPICK:0', 100)"
                )
            message = str(raised.exception)
            self.assertTrue(
                "TreasureChestUnlockSupportLogic" in message or "nil value" in message,
                message,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)
