"""Exercise operator action intent lifetime and state ownership across screen navigation."""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
sys.path.insert(0, str(ROOT / "tools/msw/tests/ui"))
import operator_player_read_contract_regression as read_contract
import operator_workspace_regression as workspace_base


class OperatorStateOwnershipRegression(workspace_base.OperatorWorkspaceTests):
    def setUp(self):
        super().setUp()
        self.h.load_class("OperatorAssetActionUILogic")
        self.h.lua.execute(r'''
            function deliver_commit(id, payload, ok)
                ui:OnCommit({
                    Topic = "REQUEST_RESULT",
                    Action = "CommitOperatorAction",
                    PayloadJson = _HttpService:JSONEncode({
                        ok = ok ~= false,
                        code = ok == false and "OPERATION_FAILED" or "OK",
                        clientActionId = id,
                        payloadJson = _HttpService:JSONEncode(payload or {})
                    })
                })
            end
        ''')

    def test_reclaim_in_flight_intent_preserved_across_navigation_and_late_response(self):
        # U-01 & U-02: Submit reclaim, navigate to ACCOUNTS, receive late response, verify intent is preserved without re-issuing ID
        self.h.lua.execute(r'''
            install(1, "normal"); approve_reclaim("PROFILE01")
            workspace:CommitDraft()
            local origActionId = sentCommitId
            assert(commitCalls == 1, "commit should be called once")
            assert(origActionId ~= nil and origActionId ~= "", "commitActionId must be present")

            -- Operator navigates away to ACCOUNTS (which calls ResetDraft)
            workspace:NavigatePage("ACCOUNTS")

            -- Late response arrives
            deliver_commit(origActionId, {
                operationId = "op-reclaim-999",
                effectState = "COMMITTED",
                targetProfileCode = "PROFILE01",
            })

            -- Verify intent state in OperatorAssetActionUILogic
            local intent = _OperatorAssetActionUILogic:GetActiveIntent()
            assert(intent ~= nil, "Intent must be preserved after late response")
            assert(intent.clientActionId == origActionId, "ActionId must match original intent")
            assert(intent.operationId == "op-reclaim-999", "OperationId must be recorded")
            assert(intent.state == "ACKNOWLEDGED", "Intent state must be ACKNOWLEDGED")

            -- Verify that navigating back does NOT auto-generate a new action ID or submit again
            workspace:OpenAccount("PROFILE01")
            assert(commitCalls == 1, "No duplicate mutation must be sent")
        ''')

    def test_restore_in_flight_preserved_across_navigation(self):
        # U-09: Restore intent preserved across navigation
        self.h.lua.execute(r'''
            restoreCommits = 0
            _GameRequestBridgeFeatureLogic.RequestPreviewOperatorRestore = function(_, b, raw, id)
                restorePreviewId = id; restorePreview = _HttpService:JSONDecode(raw)
            end
            _GameRequestBridgeFeatureLogic.RequestCommitOperatorRestore = function(_, b, raw, id)
                restoreCommits = restoreCommits + 1; restoreCommitId = id
                restoreCommit = _HttpService:JSONDecode(raw)
            end
            install(2, "normal")
            workspace:OpenAccount("PROFILE02"); deliver_detail()
            workspace._T.auditDetailRequest = "audit-detail"
            deliver_workspace("GetOperatorAuditDetail", "audit-detail", {
                operationId = "reclaim-src-1", intent = { action = "RECLAIM_ASSETS", target = { profileCode = "PROFILE02" } },
                result = { effectState = "COMMITTED" } })
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason", "investigation")
            workspace:ReviewDraft()
            deliver_workspace("PreviewOperatorRestore", restorePreviewId, {
                previewId = "restore-appr-1", targetProfileCode = "PROFILE02", sourceOperationId = "reclaim-src-1",
                changes = { { id = "gold", before = 0, after = 5 } }, notRestored = ""
            })
            workspace:CommitDraft()
            local origRestoreId = restoreCommitId
            assert(restoreCommits == 1, "Restore should be submitted")

            -- Navigate away
            workspace:NavigatePage("AUDIT")

            -- Late response arrives
            deliver_workspace("CommitOperatorRestore", origRestoreId, {
                operationId = "op-restore-888",
                effectState = "COMMITTED",
                targetProfileCode = "PROFILE02",
            })

            local intent = _OperatorAssetActionUILogic:GetActiveIntent()
            assert(intent ~= nil, "Restore intent must be preserved")
            assert(intent.clientActionId == origRestoreId, "Restore actionId must match")
            assert(intent.operationId == "op-restore-888", "Restore operationId must be recorded")
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
