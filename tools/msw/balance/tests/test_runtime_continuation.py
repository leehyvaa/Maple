from __future__ import annotations

import copy
import unittest
from pathlib import Path

from tools.msw.balance.runtime_adapter import RuntimeAdapter
from tools.msw.balance import runtime_continuation_probe as continuation


SNAPSHOT = Path(__file__).resolve().parents[1] / "runs/baseline_inputs"


class RuntimeContinuationTests(unittest.TestCase):
    @staticmethod
    def _new_account(seed: int) -> tuple[RuntimeAdapter, object]:
        adapter = RuntimeAdapter(SNAPSHOT, {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192},
        })
        return adapter, adapter.create_account(seed, {"segment": "F2P"})

    def test_online_window_pauses_before_crossing_and_resumes_same_job(self) -> None:
        adapter = RuntimeAdapter(SNAPSHOT, {
            "start_utc_ms": 1789830000000,
            "runtime": {"max_commands": 192},
        })
        handle = adapter.create_account(41, {"segment": "F2P"})
        paused = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000)
        self.assertEqual(paused["status"], "PAUSED_ONLINE_WINDOW", paused)
        self.assertTrue(paused["resumable"])
        self.assertLessEqual(paused["timing"]["pausedAtMs"], 2000)
        self.assertGreater(paused["timing"]["nextCommandAtMs"], 2000)
        state = adapter.export_state(handle)
        self.assertTrue(state["expeditionContinuationActive"])
        self.assertFalse(state["hostStateUnknown"])
        active = adapter._handle_state(handle).active_expedition
        job_id = active["dispatch"]["jobId"]
        resumed = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 2000, online_until_ms=600000)
        self.assertEqual(resumed["status"], "OK", resumed)
        self.assertEqual(resumed["jobId"], job_id)
        self.assertFalse(adapter.export_state(handle)["expeditionContinuationActive"])

    def test_capabilities_and_clock_export_current_runtime_contract(self) -> None:
        adapter = RuntimeAdapter(SNAPSHOT, {"start_utc_ms": 1789830000000})
        handle = adapter.create_account(43, {"segment": "F2P"})
        state = adapter.export_state(handle)
        self.assertEqual(state["runtimeClockElapsedMs"], 0)
        self.assertEqual(state["clock"]["elapsed_ms"], 0)
        self.assertEqual(state["clock"]["origin_utc_ms"], 1789830000000)
        self.assertFalse(state["hostStateUnknown"])
        supported = set(adapter.capabilities()["actions"]["supported"])
        for action in ("START_PROMOTION", "GET_LIFECYCLE", "USE_SKILL_STONE",
                       "EXCHANGE_SKILL_FRAGMENTS", "INHERIT_ENGRAVING", "GET_LEAGUE"):
            self.assertIn(action, supported)

    def test_promotion_24h_refreshes_ready_then_claims_through_authored_application(self) -> None:
        adapter, handle = self._new_account(47)
        state = adapter.export_state(handle)
        characters = copy.deepcopy(state["characters"])
        resources = copy.deepcopy(state["resources"])
        inventory = copy.deepcopy(state["inventory"])
        character = next(row for row in characters["characters"] if row["characterId"] == "char-guardian")
        character["level"] = 10
        character["promotion"] = 1
        character["exp"] = 0
        character["overflowExp"] = 0
        resources["gold"] = 100000
        for item_id in ("MAT_FOREST_ESSENCE", "MAT_RUINS_ESSENCE", "MAT_SNOW_ESSENCE",
                        "MAT_LAVA_ESSENCE", "MAT_UNDERWATER_ESSENCE"):
            inventory["stackables"][item_id] = 10
        evidence = continuation.seed_synthetic_validation_domains(
            adapter, handle, {"Characters": characters, "Resources": resources, "Inventory": inventory})
        self.assertEqual(evidence["classification"], "SYNTHETIC_VALIDATION_INPUT_ONLY")

        started = adapter.call_action(handle, "START_PROMOTION", {
            "character_id": "char-guardian", "operation_id": "validation-promotion-start"}, 0)
        self.assertTrue(started.get("ok"), started)
        lifecycle = adapter.export_state(handle)["pending"]["lifecycle"]
        jobs = [row for key, row in lifecycle["jobs"].items()
                if key != "schemaVersion" and isinstance(row, dict)]
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job["kind"], "PROMOTE")
        self.assertEqual(job["completeAtUtcMs"] - job["startedAtUtcMs"], 86400000)

        early = adapter.call_action(handle, "GET_LIFECYCLE", {}, 86399999)
        self.assertTrue(early.get("ok"), early)
        early_job = adapter.export_state(handle)["pending"]["lifecycle"]["jobs"][job["jobId"]]
        self.assertEqual(early_job["state"], "RUNNING")
        ready = adapter.call_action(handle, "GET_LIFECYCLE", {}, 86400000)
        self.assertTrue(ready.get("ok"), ready)
        ready_job = adapter.export_state(handle)["pending"]["lifecycle"]["jobs"][job["jobId"]]
        self.assertEqual(ready_job["state"], "READY")
        claimed = adapter.call_action(handle, "CLAIM_LIFECYCLE_JOB", {
            "job_id": job["jobId"], "operation_id": "validation-promotion-claim"}, 86400000)
        self.assertTrue(claimed.get("ok"), claimed)
        final_character = next(row for row in adapter.export_state(handle)["characters"]["characters"]
                               if row["characterId"] == "char-guardian")
        self.assertEqual(final_character["promotion"], 2)

    def test_skill_stone_and_fragment_exchange_use_actual_application_paths(self) -> None:
        adapter, handle = self._new_account(53)
        state = adapter.export_state(handle)
        inventory = copy.deepcopy(state["inventory"])
        inventory["stackables"]["skill_stone.skill_power_strike"] = 0
        inventory["stackables"]["skill_fragment_low"] = 6
        continuation.seed_synthetic_validation_domains(adapter, handle, {"Inventory": inventory})

        exchanged = adapter.call_action(handle, "EXCHANGE_SKILL_FRAGMENTS", {
            "character_id": "char-guardian", "grade": "COMMON", "skill_id": "skill_power_strike",
            "operation_id": "validation-fragment-exchange"}, 0)
        self.assertTrue(exchanged.get("ok"), exchanged)
        after_exchange = adapter.export_state(handle)["inventory"]["stackables"]
        self.assertEqual(after_exchange["skill_fragment_low"], 0)
        self.assertEqual(after_exchange["skill_stone.skill_power_strike"], 1)

        used = adapter.call_action(handle, "USE_SKILL_STONE", {
            "character_id": "char-guardian", "skill_id": "skill_power_strike",
            "operation_id": "validation-skill-stone"}, 0)
        self.assertTrue(used.get("ok"), used)
        final_state = adapter.export_state(handle)
        char = next(row for row in final_state["characters"]["characters"]
                    if row["characterId"] == "char-guardian")
        self.assertIn("skill_power_strike", char["skillSlots"].values())
        self.assertEqual(final_state["inventory"]["stackables"]["skill_stone.skill_power_strike"], 0)

    def test_engraving_inheritance_consumes_source_and_gold_via_actual_transfer(self) -> None:
        adapter, handle = self._new_account(59)
        state = adapter.export_state(handle)
        inventory = copy.deepcopy(state["inventory"])
        resources = copy.deepcopy(state["resources"])
        option_row = next(row for row in adapter.snapshot.rows("EngravingOptionPoolData")
                          if row.get("slot") == "WEAPON" and row.get("optionType") == "STAT_STR"
                          and row.get("enabled", "").lower() == "true")
        tier_row = next(row for row in adapter.snapshot.rows("EngravingRuleData")
                        if row.get("tier") == "T3" and row.get("enabled", "").lower() == "true")
        template = copy.deepcopy(inventory["items"]["starter-guardian-weapon"])
        source = copy.deepcopy(template)
        destination = copy.deepcopy(template)
        for item, item_id in ((source, "validation-inherit-source"),
                              (destination, "validation-inherit-destination")):
            item["itemInstanceId"] = item_id
            item["boundCharacterId"] = ""
            item["accountBound"] = False
            item["decomposable"] = True
            item["locked"] = False
            item["equipmentLevel"] = 1
        source["engravingSockets"][0] = {
            "socketIndex": 1, "occupied": True, "optionType": option_row["optionType"],
            "tier": tier_row["tier"], "value": int(tier_row["statFlat"])}
        source_sockets = copy.deepcopy(source["engravingSockets"])
        inventory["items"][source["itemInstanceId"]] = source
        inventory["items"][destination["itemInstanceId"]] = destination
        resources["gold"] = 20000
        continuation.seed_synthetic_validation_domains(
            adapter, handle, {"Inventory": inventory, "Resources": resources})

        inherited = adapter.call_action(handle, "INHERIT_ENGRAVING", {
            "source_id": source["itemInstanceId"],
            "destination_id": destination["itemInstanceId"],
            "operation_id": "validation-inherit"}, 0)
        self.assertTrue(inherited.get("ok"), inherited)
        after = adapter.export_state(handle)
        self.assertNotIn(source["itemInstanceId"], after["inventory"]["items"])
        self.assertEqual(after["inventory"]["items"][destination["itemInstanceId"]]["engravingSockets"],
                         source_sockets)
        self.assertEqual(after["resources"]["gold"], 10000)

        dismantle_old_source = adapter.call_action(handle, "DISMANTLE_EQUIPMENT", {
            "item_instance_id": source["itemInstanceId"],
            "operation_id": "validation-inherit-source-dismantle"}, 0)
        self.assertFalse(dismantle_old_source.get("ok"), dismantle_old_source)
        reuse_old_source = adapter.call_action(handle, "INHERIT_ENGRAVING", {
            "source_id": source["itemInstanceId"],
            "destination_id": destination["itemInstanceId"],
            "operation_id": "validation-inherit-reuse"}, 0)
        self.assertFalse(reuse_old_source.get("ok"), reuse_old_source)
        self.assertEqual(reuse_old_source.get("code"), "INHERIT_ITEM_INVALID")

    def test_normal_pause_login_day_refresh_then_resume_preserves_same_job(self) -> None:
        adapter, handle = self._new_account(61)
        paused = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 0, online_until_ms=2000)
        self.assertEqual(paused["status"], "PAUSED_ONLINE_WINDOW", paused)
        self.assertFalse(paused["completed"])
        job_id = paused["jobId"]
        paused_state = adapter.export_state(handle)
        self.assertEqual(paused_state["activeExpedition"]["jobId"], job_id)

        login = adapter.call_action(handle, "LOGIN", {"operation_id": "validation-midrun-login"}, 2000)
        self.assertTrue(login.get("ok"), login)
        refreshed = adapter.call_action(handle, "REFRESH_ENERGY", {
            "operation_id": "validation-day-energy-refresh"}, 86400000)
        self.assertTrue(refreshed.get("ok"), refreshed)
        middle = adapter.export_state(handle)
        self.assertTrue(middle["expeditionContinuationActive"])
        self.assertEqual(middle["activeExpedition"]["jobId"], job_id)
        active_job = middle["pending"]["jobs"]["AUTO:" + middle["activeExpedition"]["squadId"]]
        self.assertEqual(active_job["jobId"], job_id)
        self.assertEqual(middle["runtimeClockElapsedMs"], 86400000)

        resumed = adapter.execute_expedition(
            handle, "DUN_LOW_FOREST", "FAST", 86400000, online_until_ms=87000000)
        self.assertEqual(resumed["status"], "OK", resumed)
        self.assertTrue(resumed["completed"])
        self.assertEqual(resumed["jobId"], job_id)
        final = adapter.export_state(handle)
        self.assertFalse(final["expeditionContinuationActive"])
        self.assertFalse(final["hostStateUnknown"])

    def test_league_pause_resume_reuses_begin_and_acks_one_settlement(self) -> None:
        adapter, handle = self._new_account(67)
        paused = adapter.execute_league_match(handle, "FAST", 0, online_until_ms=2000)
        self.assertEqual(paused["status"], "PAUSED_ONLINE_WINDOW", paused)
        self.assertFalse(paused["completed"])
        paused_state = adapter.export_state(handle)
        self.assertIsNotNone(paused_state["activeLeague"])
        pending = paused_state["league"]["pendingMatch"]
        self.assertTrue(pending["active"])
        self.assertEqual(pending["progressMode"], "AUTO")
        ticket_after_begin = paused_state["league"]["ticket"]["balance"]
        job_id = paused_state["activeExpedition"]["jobId"]

        resumed = adapter.execute_league_match(handle, "FAST", 2000, online_until_ms=600000)
        self.assertEqual(resumed["status"], "OK", resumed)
        self.assertTrue(resumed["completed"])
        self.assertEqual(resumed["jobId"], job_id)
        self.assertTrue(resumed["leagueAck"]["ok"])
        final = adapter.export_state(handle)
        self.assertIsNone(final["activeLeague"])
        self.assertFalse(final["expeditionContinuationActive"])
        self.assertEqual(final["league"]["ticket"]["balance"], ticket_after_begin)
        self.assertFalse((final["league"].get("pendingSettlement") or {}).get("active") is True)
        self.assertTrue(final["league"].get("lastAcknowledgedSettlementId"))


if __name__ == "__main__":
    unittest.main()
