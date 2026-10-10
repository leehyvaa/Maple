import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class EquipmentReservationRuntimeRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class("ExplorationEquipmentReservationDomainLogic")
        self.support = self.h.load_class("PendingJobSupportLogic", {
            "SupportCaptureEquipmentReservation", "SupportCopyEquipmentReservation",
            "SupportPrepareEphemeralAutoRuntime", "SupportPublishEphemeralAutoRuntime",
            "SupportGetEphemeralAutoRuntime", "SupportRemoveEphemeralAutoRuntime",
        })
        self.run_state = self.h.load_class("PlayerRunStateComponent", {
            "PrepareEphemeralRuntime", "PublishEphemeralRuntime",
            "AttachEphemeralEquipmentReservation", "CheckExplorationEquipmentReservation",
            "FinalizeEphemeralSettlement", "FinalizeEphemeralAbandon",
        })
        self.pending = self.lua.table()
        self.pending["_T"] = self.lua.table()
        self.inventory_data = self.lua.table_from({
            "items": {
                "X": {"kind": "EQUIPMENT", "slot": "WEAPON", "boundCharacterId": "A1",
                      "bonuses": {"attack": 2}},
                "Q": {"kind": "EQUIPMENT", "slot": "ARMOR", "boundCharacterId": "someone-else",
                      "bonuses": {"defense": 2}},
            },
            "equippedByCharacter": {
                "A1": {"weapon": "X", "armor": "Q", "accessory": ""},
                "A2": {"weapon": "", "armor": "", "accessory": ""},
                "A3": {"weapon": "", "armor": "", "accessory": ""},
            },
        }, recursive=True)
        self.inventory = self.lua.table()
        self.inventory["GetData"] = lambda _: self.inventory_data
        components = {
            "script.PlayerInventoryComponent": self.inventory,
            "script.PendingJobComponent": self.pending,
            "script.PlayerRunStateComponent": self.run_state,
        }
        self.owner = self.lua.table_from({"Id": "reservation-owner"})
        self.owner["GetComponent"] = lambda _, name: components.get(name)
        self.run_state["Entity"] = self.owner
        self.pending["Entity"] = self.owner
        self.run_state.EnsureEphemeralRuntimeState(self.run_state)

    def members(self):
        return self.lua.table_from(["A1", "A2", "A3"])

    def capture(self):
        return self.support.SupportCaptureEquipmentReservation(
            self.support, self.owner, self.inventory, self.members(), "squad-A")

    def auto_job(self, job_id="auto:A"):
        return self.lua.table_from({
            "schemaVersion": 1, "jobId": job_id, "jobType": "AUTO_EXPLORATION",
            "state": "RUNNING", "version": 1, "startedAtUtcMs": 10,
            "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest",
            "dungeonGrade": "LOWER", "dungeonTheme": "FOREST", "nodeMapId": "MAP",
            "snapshot": {"schemaVersion": 1, "squadId": "squad-A",
                         "memberIds": ["A1", "A2", "A3"]},
            "result": {"status": "PENDING"},
        }, recursive=True)

    def prepare_auto(self, reservation, job_id="auto:A"):
        return self.support.SupportPrepareEphemeralAutoRuntime(
            self.support, self.pending, self.auto_job(job_id),
            self.lua.table_from({"jobId": job_id, "run": {"turn": 1}}, recursive=True),
            self.lua.table_from({"schemaVersion": 1}, recursive=True), reservation)

    def manual_data(self, run_id="manual:A"):
        return self.lua.table_from({
            "schemaVersion": 1, "dataVersion": 1, "ownerProfileCode": "profile",
            "version": 1, "state": "ACTIVE_WAITING_INPUT",
            "run": {"schemaVersion": 1, "runId": run_id, "ownerProfileCode": "profile",
                    "state": "ACTIVE_WAITING_INPUT", "version": 1,
                    "squadId": "squad-A", "memberIds": ["A1", "A2", "A3"],
                    "dungeonId": "DUN_LOW_FOREST", "dungeonName": "Forest",
                    "dungeonGrade": "LOWER", "dungeonTheme": "FOREST",
                    "manual": {"turn": 1}, "combat": {"status": "PENDING"}},
        }, recursive=True)

    def check(self, item_id, target):
        return self.run_state.CheckExplorationEquipmentReservation(self.run_state, item_id, target)

    def test_capture_uses_only_valid_frozen_bindings_and_auto_draft_is_invisible(self):
        captured = self.capture()
        self.assertTrue(captured["ok"])
        reservation = captured["reservation"]
        self.assertEqual(reservation["itemIdsByMember"]["A1"][1], "X")
        self.assertIsNone(reservation["itemIdsByMember"]["A1"][2])
        self.assertEqual(self.check("", "B1")["code"], "RESERVATION_QUERY_INVALID")
        prepared = self.prepare_auto(reservation)
        self.assertTrue(prepared["ok"])
        self.assertIsNone(prepared["header"]["equipmentReservation"])
        self.assertIsNone(prepared["header"]["snapshot"]["itemIdsByMember"])
        self.assertTrue(self.check("X", "B1")["ok"])
        self.assertTrue(self.support.SupportPublishEphemeralAutoRuntime(
            self.support, self.pending, "auto:A", prepared["token"]))
        self.assertEqual(self.check("X", "B1")["code"], "EQUIPMENT_RESERVED_FOR_EXPLORATION")
        self.assertTrue(self.check("X", "A2")["ok"])
        self.assertTrue(self.check("Q", "B1")["ok"])
        runtime = self.support.SupportGetEphemeralAutoRuntime(self.support, self.pending, "auto:A")
        self.assertIsNone(runtime["job"]["equipmentReservation"])
        self.assertIsNone(runtime["frozen"]["equipmentReservation"])
        runtime["job"]["state"] = "CLAIMABLE"
        self.assertFalse(self.check("X", "B1")["ok"])
        self.inventory_data["items"]["X"]["boundCharacterId"] = "B1"
        self.inventory_data["equippedByCharacter"]["A1"]["weapon"] = ""
        self.inventory_data["equippedByCharacter"]["B1"] = self.lua.table_from({"weapon": "X"})
        blocked_dispatch = self.support.SupportCaptureEquipmentReservation(
            self.support, self.owner, self.inventory,
            self.lua.table_from(["B1", "B2", "B3"]), "squad-B")
        self.assertEqual(blocked_dispatch["code"], "EQUIPMENT_RESERVED_FOR_EXPLORATION")
        self.support.SupportRemoveEphemeralAutoRuntime(self.support, self.pending, "auto:A")
        self.assertTrue(self.check("X", "B1")["ok"])

    def test_manual_terminal_and_settlement_cleanup(self):
        prepared = self.run_state.PrepareEphemeralRuntime(
            self.run_state, self.manual_data(), "MANUAL", "MANUAL", "", 1)
        self.assertTrue(prepared["ok"])
        self.assertIsNone(prepared["header"]["equipmentReservation"])
        self.assertTrue(self.check("X", "B1")["ok"])
        self.assertTrue(self.run_state.PublishEphemeralRuntime(
            self.run_state, "manual:A", prepared["token"]))
        self.assertFalse(self.check("X", "B1")["ok"])
        record = self.run_state["_T"]["ephemeralRuns"]["manual:A"]
        record["data"]["state"] = "FINISHED_UNCLAIMED"
        record["data"]["run"]["pendingBattle"] = self.lua.table_from({"battleId": "final"})
        self.assertFalse(self.check("X", "B1")["ok"])
        record["data"]["run"]["pendingBattle"] = None
        self.assertFalse(self.check("X", "B1")["ok"])
        claimed = self.manual_data()
        claimed["state"] = "CLAIMED"
        claimed["run"]["state"] = "CLAIMED"
        draft = self.lua.table()
        draft["data"] = claimed
        draft["mode"] = "MANUAL"
        draft["originMode"] = "MANUAL"
        self.run_state["_T"]["ephemeralSettlementDrafts"]["manual:A"] = draft
        self.run_state.FinalizeEphemeralSettlement(self.run_state, "manual:A")
        self.assertIsNone(self.run_state["_T"]["ephemeralRuns"]["manual:A"]["equipmentReservation"])
        self.assertTrue(self.check("X", "B1")["ok"])

    def test_takeover_copies_original_auto_reservation_and_rejects_wrong_token(self):
        reservation = self.capture()["reservation"]
        auto = self.prepare_auto(reservation)
        self.assertTrue(self.support.SupportPublishEphemeralAutoRuntime(
            self.support, self.pending, "auto:A", auto["token"]))
        original = self.support.SupportGetEphemeralAutoRuntime(self.support, self.pending, "auto:A")
        self.inventory_data["equippedByCharacter"]["A1"]["weapon"] = ""
        manual = self.run_state.PrepareEphemeralRuntime(
            self.run_state, self.manual_data("auto:A"), "MANUAL", "LIVE_AUTO", "take-1", 2)
        self.assertTrue(manual["ok"])
        self.assertFalse(self.run_state.AttachEphemeralEquipmentReservation(
            self.run_state, "auto:A", self.lua.table(), original["equipmentReservation"]))
        wrong_members = self.lua.table_from({
            "squadId": "squad-A", "memberIds": ["A1", "A3", "A2"],
            "itemIdsByMember": {"A1": ["X"], "A2": [], "A3": []},
        }, recursive=True)
        self.assertFalse(self.run_state.AttachEphemeralEquipmentReservation(
            self.run_state, "auto:A", manual["token"], wrong_members))
        self.assertIsNone(self.run_state["_T"]["ephemeralDrafts"]["auto:A"]["equipmentReservation"])
        self.assertTrue(self.run_state.AttachEphemeralEquipmentReservation(
            self.run_state, "auto:A", manual["token"], original["equipmentReservation"]))
        draft_reservation = self.run_state["_T"]["ephemeralDrafts"]["auto:A"]["equipmentReservation"]
        original["equipmentReservation"]["itemIdsByMember"]["A1"][1] = "changed-auto-copy"
        self.assertEqual(draft_reservation["itemIdsByMember"]["A1"][1], "X")
        self.assertTrue(self.run_state.PublishEphemeralRuntime(
            self.run_state, "auto:A", manual["token"]))
        self.support.SupportRemoveEphemeralAutoRuntime(self.support, self.pending, "auto:A")
        self.assertEqual(self.check("X", "B1")["code"], "EQUIPMENT_RESERVED_FOR_EXPLORATION")
        self.run_state.FinalizeEphemeralAbandon(self.run_state, "auto:A")
        self.assertTrue(self.check("X", "B1")["ok"])

    def test_legacy_runtime_without_sidecar_is_not_guessed_from_current_inventory(self):
        legacy = self.lua.table_from({
            "job": {"jobId": "auto:old", "state": "RUNNING"},
            "session": {"jobId": "auto:old"},
        }, recursive=True)
        self.pending["_T"]["ephemeralAutoRuns"] = self.lua.table_from({"auto:old": legacy})
        self.assertTrue(self.check("X", "B1")["ok"])
        self.owner["GetComponent"] = lambda _, name: None
        self.assertEqual(self.check("X", "B1")["code"], "DOMAIN_MISSING")

    def test_every_active_reservation_must_allow_the_destination(self):
        prepared = self.prepare_auto(self.capture()["reservation"])
        self.assertTrue(self.support.SupportPublishEphemeralAutoRuntime(
            self.support, self.pending, "auto:A", prepared["token"]))
        second = self.lua.table_from({
            "job": {"jobId": "auto:C", "state": "RUNNING"},
            "equipmentReservation": {
                "squadId": "squad-C", "memberIds": ["C1", "C2", "C3"],
                "itemIdsByMember": {"C1": ["X"], "C2": [], "C3": []},
            },
        }, recursive=True)
        self.pending["_T"]["ephemeralAutoRuns"]["auto:C"] = second
        self.assertEqual(self.check("X", "A2")["code"], "EQUIPMENT_RESERVED_FOR_EXPLORATION")
        self.assertEqual(self.check("X", "C1")["code"], "EQUIPMENT_RESERVED_FOR_EXPLORATION")


if __name__ == "__main__":
    unittest.main()
