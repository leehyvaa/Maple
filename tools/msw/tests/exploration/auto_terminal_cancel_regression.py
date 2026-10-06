"""Preserve durable auto settlement recovery evidence on cancellation.
Executes authored mLua with explicit native/transaction ports; no Maker or live storage.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class AutoTerminalCancelRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("PendingJobSupportLogic", {
            "SupportNormalizeAppliedOperations", "SupportIsEphemeralAutoHeader",
        })
        self.pending = self.h.load_class("PendingJobComponent", {
            "CancelAutoExploration", "RestorePayload", "ProjectAutoJobForClient",
            "GetData", "GetAutoJobFromData",
        })
        self.h.lua.execute("""
            _PersistenceRuntimePolicyCatalogLogic = {GetInteger=function() return 100 end}
        """)

    def install_job(self, state="CLAIMABLE", draft="auto-settlement-draft:auto:one:r1"):
        data = {
            "schemaVersion": 1, "dataVersion": 7,
            "jobs": {"AUTO:squad-01": {
                "jobId": "auto:one", "jobType": "AUTO_EXPLORATION",
                "storageModel": "EPHEMERAL_RUN_V1", "liveAuto": True,
                "state": state, "version": 4, "settlementDraftStorageKey": draft,
                "entryEnergyOperationId": "auto-energy:start-one",
                "snapshot": {"squadId": "squad-01", "memberIds": ["c1", "c2", "c3"]},
                "result": {"status": "COMPLETE" if state == "SETTLEMENT" else "PENDING"},
            }},
            "appliedOps": {"schemaVersion": 1, "entries": {"schemaVersion": 1}},
            "appliedOpOrder": ["__ORDER_SENTINEL__"],
        }
        self.pending.RestorePayload(self.pending,
            self.h.lua.globals()._HttpService.JSONEncode(None,
                self.h.lua.table_from(data, recursive=True)))

    def cancel(self, job_id="auto:one", action_id="cancel-one"):
        return self.pending.CancelAutoExploration(
            self.pending, "squad-01", job_id, action_id)

    def test_draft_backed_settlement_survives_cancel_without_runtime(self):
        for state in ("CLAIMABLE", "RUNNING"):
            with self.subTest(state=state):
                self.install_job(state)
                before = self.pending.PayloadJson
                result = self.cancel()
                self.assertFalse(result["ok"])
                self.assertEqual(result["code"], "AUTO_JOB_SETTLED")
                self.assertFalse(result["mutated"])
                self.assertEqual(self.pending.PayloadJson, before)
                self.assertEqual(result["job"]["settlementDraftStorageKey"],
                    "auto-settlement-draft:auto:one:r1")

    def test_active_cancel_discards_job_without_entry_fee_refund(self):
        self.install_job("RUNNING", "")
        result = self.cancel()
        self.assertTrue(result["ok"])
        self.assertTrue(result["mutated"])
        self.assertEqual(result["entryEnergyOperationId"], "")
        data = self.pending.CreateWorkingCopy(self.pending)
        self.assertIsNone(data["jobs"]["AUTO:squad-01"])
        retry = self.cancel()
        self.assertTrue(retry["ok"])
        self.assertTrue(retry["duplicate"])
        self.assertFalse(retry["mutated"])

    def test_wrong_job_cannot_cancel_draft(self):
        self.install_job()
        before = self.pending.PayloadJson
        result = self.cancel("auto:other")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "AUTO_JOB_CHANGED")
        self.assertEqual(self.pending.PayloadJson, before)

    def test_completed_job_remains_ack_owned(self):
        self.install_job("SETTLEMENT", "")
        before = self.pending.PayloadJson
        result = self.cancel()
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "AUTO_JOB_SETTLED")
        self.assertEqual(self.pending.PayloadJson, before)

    def test_old_cancel_receipt_does_not_remove_new_draft(self):
        self.install_job("RUNNING", "")
        self.assertTrue(self.cancel()["ok"])
        data = self.pending.CreateWorkingCopy(self.pending)
        old_receipts = data["appliedOps"]
        old_order = data["appliedOpOrder"]
        self.install_job()
        data = self.pending.CreateWorkingCopy(self.pending)
        data["appliedOps"], data["appliedOpOrder"] = old_receipts, old_order
        self.pending.RestorePayload(self.pending,
            self.h.lua.globals()._HttpService.JSONEncode(None, data))
        before = self.pending.PayloadJson
        result = self.cancel()
        self.assertTrue(result["ok"])
        self.assertTrue(result["duplicate"])
        self.assertFalse(result["mutated"])
        self.assertEqual(self.pending.PayloadJson, before)

    def test_authorized_application_rejection_has_no_save_refund_or_ram_removal(self):
        self.install_job()
        self.h.load_class("PersistencePayloadCacheLogic", {"Resolve"})
        self.h.load_class("FacilityJobApplicationLogic", {"CancelAutoExploration"})
        self.h.lua.globals().fixture_pending = self.pending
        self.h.lua.execute("""
            fixture_saves, fixture_refunds, fixture_removals = 0, 0, 0
            _PersistenceUnitOfWorkLogic = {
                Begin=function() fixture_before=fixture_pending.PayloadJson; return {ok=true} end,
                ChangedEntries=function()
                    return fixture_pending.PayloadJson~=fixture_before and {{}} or {}
                end,
                Commit=function() fixture_saves=fixture_saves+1; return {ok=true} end
            }
            _PendingJobSupportLogic.SupportRemoveEphemeralAutoRuntime=function()
                fixture_removals=fixture_removals+1
            end
            fixture_resources={RefundConsumedEnergy=function()
                fixture_refunds=fixture_refunds+1; return {ok=true} end}
            fixture_owner={GetComponent=function(self, name)
                if name=='script.PendingJobComponent' then return fixture_pending end
                if name=='script.PlayerResourceComponent' then return fixture_resources end
            end}
        """)
        before = self.pending.PayloadJson
        result = self.h.lua.eval(
            "_FacilityJobApplicationLogic:CancelAutoExploration("
            "fixture_owner, 'squad-01', 'auto:one', 'cancel-one')")
        self.assertFalse(result["ok"])
        self.assertEqual(result["code"], "AUTO_JOB_SETTLED")
        self.assertEqual(self.pending.PayloadJson, before)
        for name in ("fixture_saves", "fixture_refunds", "fixture_removals"):
            self.assertEqual(self.h.lua.globals()[name], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)

