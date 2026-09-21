from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


BALANCE_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = Path(__file__).resolve().parents[4]
FIXED_SNAPSHOT = BALANCE_DIR / "runs/baseline_inputs"
sys.path.insert(0, str(BALANCE_DIR))

from catalog_snapshot import CatalogSnapshot
from outcome_cache import OutcomeCache
from runtime_adapter import RuntimeAdapter


class OutcomeCacheTests(unittest.TestCase):
    def test_decode_is_detached_and_bounded(self) -> None:
        cache = OutcomeCache(2)
        first = cache.decode_json('{"value":[1,2]}')
        first["value"].append(3)
        self.assertEqual(cache.decode_json('{"value":[1,2]}'), {"value": [1, 2]})
        cache.decode_json('{"other":1}')
        cache.decode_json('{"third":1}')
        self.assertLessEqual(cache.stats()["entries"], 2)
        self.assertGreaterEqual(cache.stats()["hits"], 1)


class RuntimeAdapterConnectedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot = CatalogSnapshot(FIXED_SNAPSHOT)

    def test_bootstrap_export_is_json_safe_and_actions_are_explicit(self) -> None:
        adapter = RuntimeAdapter(self.snapshot.root, {"runtime": {"max_commands": 192}})
        handle = adapter.create_account(7, {"segment": "F2P"})
        state = adapter.export_state(handle)
        json.dumps(state, allow_nan=False)
        self.assertEqual(state["seed"], 7)
        self.assertEqual(state["profileApplication"], "METADATA_ONLY")
        for key in ("resources", "characters", "inventory", "core", "league", "pending"):
            self.assertIn(key, state)
        action = adapter.call_action(handle, "NOT_A_REAL_ACTION", {}, 0)
        self.assertEqual(action["status"], "UNSUPPORTED")
        self.assertFalse(action["ok"])
        self.assertFalse(action["supported"])
        self.assertTrue(action["statePreserved"])

    def test_terminal_monster_replay_kills_exclude_rival_replays(self) -> None:
        result = {
            "report": {"summary": {"outcomeCode": "FAILED", "exitCode": "SUPPLY_EXHAUSTION",
                                   "turns": 2, "combatCount": 2, "eventCount": 0,
                                   "rivalEncounterCount": 1, "hiddenBossDefeated": False}},
            "settlement": {"status": "COMPLETE", "cargo": {"expPerCharacter": 7},
                           "expeditionProgression": {"gainedXp": 10}},
        }
        pending = {"jobs": {"AUTO:S1": {"result": result}}}
        live = {
            "final": {"state": "CLAIMABLE", "runState": "ACTIVE"},
            "_logicalSession": {"run": {
                "playerPartyId": "P1",
                "environment": {"bossDefeated": False},
                "parties": {"P1": {"monsterKills": 5, "rewardEligibleMonsterKills": 5,
                                      "repeatMonsterKills": 0}},
                "decisionTrace": [
                    {"turn": 1, "partyId": "P1", "command": "AUTO_MONSTER_BATTLE",
                     "argument": "MONSTER", "stop": "PARTY", "reason": "ticks=4"},
                    {"turn": 2, "partyId": "P1", "command": "AUTO_RIVAL_BATTLE",
                     "argument": "P2", "stop": "PARTY", "reason": "ticks=6"},
                ],
                "autoBattleReplays": [
                    {"turn": 1, "partyId": "P1", "encounterKind": "MONSTER",
                     "replay": {"monsterDefeated": 3, "defeatedMonsterIds": ["M1", "M2", "M3"], "endTick": 4}},
                    {"turn": 2, "partyId": "P1", "encounterKind": "RIVAL",
                     "replay": {"monsterDefeated": 2, "defeatedMonsterIds": ["R1", "R2"], "endTick": 6}},
                    {"turn": 3, "partyId": "P1", "encounterKind": "MONSTER",
                     "replay": {"winner": "PARTY", "monsterDefeated": 2,
                                "defeatedMonsterIds": ["M4", "M5"], "endTick": 5}},
                ],
            }},
        }
        terminal = RuntimeAdapter._terminal_outcome(
            live, {"_actualDomainPayloads": {"afterClaim": {"PendingJobs": json.dumps(pending)}}}, "S1")
        self.assertEqual(terminal["playerDecisionTraceMonsterBattleCount"], 1)
        self.assertEqual(terminal["playerMonsterBattleCount"], 2)
        self.assertEqual(terminal["playerMonsterKills"], 5)
        self.assertEqual(terminal["playerReplayMonsterKills"], 5)
        self.assertEqual(len(terminal["battleTrace"]), 2)
        self.assertEqual(terminal["battleTrace"][0]["monsterDefeated"], 3)
        self.assertEqual(terminal["battleTrace"][1]["monsterDefeated"], 2)
        self.assertEqual(terminal["battleTrace"][1]["evidence"], "PLAYER_AUTO_BATTLE_REPLAY_TRACE_CAP_FALLBACK")

    def test_fixed_baseline_low_forest_actual_once(self) -> None:
        adapter = RuntimeAdapter(self.snapshot.root, {"runtime": {"max_commands": 192}})
        handle = adapter.create_account(5, {"segment": "F2P"})
        before = adapter.export_state(handle)
        result = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertTrue(result["supported"], result)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["dungeonId"], "DUN_LOW_FOREST")
        self.assertGreater(result["hostTimingMs"]["total"], 0)
        self.assertNotEqual(before["resources"], result["state"]["resources"])
        self.assertIn(result["terminal"]["outcomeCode"], {"SUCCESS", "FAILED"})
        self.assertIn("cleared", result)
        self.assertTrue(result["sourceAssertions"]["preDispatchAllDomainsExact"])
        self.assertTrue(all(result["sourceAssertions"]["frozenInputDomainsExact"].values()))
        self.assertEqual(result["sourcePlayerTime"]["status"], "UNKNOWN")
        self.assertGreaterEqual(result["storageCostEvidence"]["settlementCallCount"], 1)
        self.assertGreaterEqual(result["terminal"]["playerMonsterBattleCount"], 0)
        self.assertGreaterEqual(result["terminal"]["playerMonsterKills"], 0)
        self.assertGreaterEqual(result["terminal"]["playerRewardEligibleMonsterKills"], 0)
        self.assertGreaterEqual(result["terminal"]["playerRepeatMonsterKills"], 0)
        self.assertEqual(result["terminal"]["playerMonsterKills"], result["terminal"]["playerReplayMonsterKills"])
        self.assertTrue(result["terminal"]["battleTrace"])
        player_battles = [row for row in result["terminal"]["battleTrace"] if row["isPlayerParty"]]
        self.assertEqual(sum(row["monsterDefeated"] or 0 for row in player_battles), result["terminal"]["playerMonsterKills"])
        self.assertGreaterEqual(result["terminal"]["expPerCharacter"], 0)
        self.assertIn("walletRewards", result["terminal"]["xpCargoSources"])
        self.assertIn("items", result["terminal"]["xpCargoSources"])
        self.assertEqual(result["terminal"]["expeditionProgression"].get("gainedXp"), 10)
        capabilities = adapter.capabilities()
        self.assertEqual(capabilities["expeditions"]["verifiedDungeonIds"], ["DUN_LOW_FOREST"])
        self.assertFalse(capabilities["expeditions"]["allCatalogDungeonsVerified"])

    def test_initial_profile_mutates_bootstrap_account_through_action_bridge(self) -> None:
        adapter = RuntimeAdapter(self.snapshot.root, {"runtime": {"max_commands": 192}})
        baseline = adapter.create_account(17, {"segment": "F2P"})
        baseline_crystals = int(adapter.export_state(baseline)["wallet"].get("dimension_crystal", 0) or 0)
        endowed = adapter.create_account(17, {"segment": "F2P", "initial_crystals": 123})
        state = adapter.export_state(endowed)
        self.assertEqual(state["profileApplication"], "SCENARIO_INITIAL_PROFILE_APPLIED")
        self.assertEqual(int(state["wallet"].get("dimension_crystal", 0) or 0), baseline_crystals + 123)

    def _resolve_all_pending_growth(self, adapter, handle, now_ms: int) -> None:
        for _ in range(32):
            state = adapter.export_state(handle)
            characters = state["characters"].get("characters", [])
            action = None
            for character in characters:
                pending = character.get("pendingLevelUps") or {}
                offers = pending.get("offersById") or {}
                unresolved = [offer for key, offer in offers.items()
                              if key != "schemaVersion" and isinstance(offer, dict)
                              and offer.get("state") != "RESOLVED"]
                unresolved.sort(key=lambda offer: (int(offer.get("level", 0) or 0),
                                                    str(offer.get("offerId", ""))))
                if not unresolved:
                    continue
                offer = unresolved[0]
                character_id = str(character.get("characterId", ""))
                offer_id = str(offer.get("offerId", ""))
                if offer.get("state") == "SKILL_CHOICE":
                    result = offer.get("result") or {}
                    candidates = result.get("generalSkillCandidates") or []
                    skill_id = ""
                    if candidates and isinstance(candidates[0], dict):
                        skill_id = str(candidates[0].get("skillId", ""))
                    if not skill_id:
                        skill_id = str(result.get("inheritedSkillId", ""))
                    self.assertTrue(skill_id, "authored skill choice had no selectable candidate")
                    action = adapter.call_action(handle, "RESOLVE_SKILL_CHOICE", {
                        "character_id": character_id,
                        "offer_id": offer_id,
                        "skill_id": skill_id,
                        "replace_slot": "slot1",
                        "fragment_other": False,
                    }, now_ms)
                else:
                    action = adapter.call_action(handle, "RESOLVE_LEVEL_UP", {
                        "character_id": character_id,
                        "offer_id": offer_id,
                        "policy": "BALANCED",
                    }, now_ms)
                break
            if action is None:
                return
            self.assertTrue(action["supported"], action.get("code"))
            self.assertTrue(action["ok"], action.get("code"))
        self.fail("pending growth did not drain within 32 authored actions")

    def test_two_expeditions_keep_the_same_committed_account(self) -> None:
        adapter = RuntimeAdapter(self.snapshot.root, {"runtime": {"max_commands": 192}})
        handle = adapter.create_account(11, {"segment": "F2P"})
        before = adapter.export_state(handle)
        first = adapter.execute_expedition(handle, "DUN_LOW_FOREST", "FAST", 0)
        self.assertEqual(first["status"], "OK", first.get("code"))
        self.assertTrue(first["ok"])
        self.assertTrue(first["supported"])
        after_first = adapter.export_state(handle)
        self.assertEqual(after_first["expeditionIndex"], 1)
        self.assertNotEqual(before["resources"], after_first["resources"])
        second_now = first["timing"]["completedAtMs"] + 1
        self._resolve_all_pending_growth(adapter, handle, second_now)
        second = adapter.execute_expedition(handle, "DUN_LOW_RUINS", "BOSS", second_now)
        self.assertEqual(second["status"], "OK", second.get("code"))
        after_second = adapter.export_state(handle)
        self.assertEqual(after_second["expeditionIndex"], 2)
        self.assertNotEqual(after_first["resources"], after_second["resources"])
        self.assertGreaterEqual(second["timing"]["commandCount"], 1)
        self.assertIn("characters", second["state"])

    def test_league_auto_round_uses_actual_pending_match_and_ack(self) -> None:
        adapter = RuntimeAdapter(self.snapshot.root, {"runtime": {"max_commands": 192}})
        handle = adapter.create_account(29, {"segment": "F2P"})
        result = adapter.execute_league_match(handle, "FAST", 0)
        self.assertTrue(result["supported"], result)
        self.assertTrue(result["ok"], result)
        self.assertEqual(result["source"], "AUTHORED_LEAGUE_AUTO_ROUND")
        self.assertTrue(result["dungeonId"])
        self.assertTrue(result["squadId"])
        begin = result["leagueBegin"]
        settled = result["leagueSettlement"]
        self.assertEqual(settled["settlementPhase"], begin["phase"])
        self.assertEqual(settled["settlementRoundIndex"], begin["roundIndex"])
        self.assertTrue(settled["settlementId"])
        self.assertNotEqual(
            (settled["seasonPhaseAfterSettle"], settled["seasonRoundAfterSettle"]),
            (str(begin["phase"]), int(begin["roundIndex"])),
        )
        self.assertTrue(result["leagueAck"]["ok"])
        league = adapter.export_state(handle)["league"]
        self.assertFalse((league.get("pendingSettlement") or {}).get("active") is True)
        self.assertEqual(str(league.get("lastAcknowledgedSettlementId", "")), settled["settlementId"])


if __name__ == "__main__":
    unittest.main()
