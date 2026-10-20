"""Lost operator reads release their UI correlation; mutations never repeat.

Runs authored mLua UI and response handlers with native transport/UI ports.
This does not prove Maker rendering, live storage, or multi-account behavior.
"""
import unittest
import operator_workspace_regression as workspace_fixture


class OperatorReadTimeoutTests(unittest.TestCase):
    def setUp(self):
        fixture = workspace_fixture.OperatorWorkspaceTests()
        fixture.setUp()
        self.h = fixture.h
        self.h.lua.execute('''
            waiters=_UIRequestWaitLogic;waiters:OnEndPlay()
            function advance(seconds)waiters:Advance(seconds);ui:OnUpdate(seconds);workspace:OnUpdate(seconds)end
        ''')

    def test_lost_account_list_releases_paging_and_discards_late_reply(self):
        self.h.lua.execute(r'''
            install(8, "normal"); workspace:RequestAccounts(""); finish_scan()
            local rows = workspace.Rows
            ui:RequestDirectory(workspace.SearchMode, workspace.SearchText, workspace.Cursor, workspace.Filters,
                workspace.SortField, workspace.SortDirection, workspace.VisitId)
            local dropped = ui.ListRequestId
            local calls = listCalls
            local old = lastEnvelope
            advance(2)
            assert(ui.ListRequestId == dropped and workspace:GridRequestPending())
            advance(8)
            assert(ui.ListRequestId == "" and not workspace:GridRequestPending())
            assert(listCalls == calls and workspace.Rows == rows, "timeout repeated a read or erased the last page")
            assert(controls["PageHost/GridPage/Coverage"].TextGUIRendererComponent.Text:find("다시 조회"))
            old.payloadJson = _HttpService:JSONEncode({rows={{profileCode="stale"}}})
            ui:OnPlayerList({Topic="REQUEST_RESULT",Action="ListOperatorPlayers",PayloadJson=_HttpService:JSONEncode(old)})
            assert(workspace.Rows == rows)
            workspace:Refresh()
            assert(ui.ListRequestId ~= "" and ui.ListRequestId ~= dropped and listCalls == calls + 1)
        ''')

    def test_lost_detail_and_audit_preserve_selection_and_allow_refresh(self):
        self.h.lua.execute(r'''
            install(2, "normal"); workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:SelectSection(2)
            local dropped = ui.DetailRequestId
            local calls = detailCalls
            advance(10)
            assert(ui.DetailRequestId == "" and workspace.ProfileCode == "PROFILE01")
            assert(not workspace:GridRequestPending() and detailCalls == calls)
            workspace:Refresh()
            assert(ui.DetailRequestId ~= "" and ui.DetailRequestId ~= dropped)
            deliver_detail()
            workspace:NavigatePage("AUDIT")
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit = function() end
            workspace:RequestAudit("")
            local auditId = ui.AuditRequestId
            advance(10)
            assert(auditId ~= "" and ui.AuditRequestId == "" and not workspace:GridRequestPending())
            assert(controls["PageHost/GridPage/Coverage"].TextGUIRendererComponent.Text:find("다시 조회"))
        ''')

    def test_replacement_read_gets_its_own_deadline(self):
        self.h.lua.execute(r'''
            install(2, "normal"); workspace:RequestAccounts("")
            advance(2)
            -- Frontend clicks coalesce the pending read; replace it through the actual request adapter.
            ui:RequestDirectory(workspace.SearchMode, workspace.SearchText, workspace.Cursor, workspace.Filters,
                workspace.SortField, workspace.SortDirection, workspace.VisitId)
            local fresh = ui.ListRequestId
            advance(8)
            assert(ui.ListRequestId == fresh)
            advance(2)
            assert(ui.ListRequestId == "")
        ''')

    def test_workspace_reads_expire_without_repeating_or_clearing_mutations(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local reads={"caseListRequest","caseReadRequest","bulkListRequest","auditDetailRequest","restrictionRequest","statusRequest","deliveryRequest"}
            local writes={"formRequest","restoreActionId","mailActionId","resumeRequest","cancelRequest"}
            for _, key in ipairs(reads) do workspace._T[key]="lost-"..key;workspace:TrackRead(key,"ExecuteOperatorForm",workspace._T[key]) end
            for _, key in ipairs(writes) do workspace._T[key]="keep-"..key end
            ui.PreviewRequestId="keep-preview"; ui.CommitRequestId="keep-commit"
            workspace._T.nextGridPage={rows={{profileCode="pending"}}}
            advance(10)
            for _, key in ipairs(reads) do assert(workspace._T[key]=="") end
            for _, key in ipairs(writes) do assert(workspace._T[key]=="keep-"..key) end
            assert(workspace._T.nextGridPage==nil and commitCalls==0 and previewCalls==0)
            assert(ui.PreviewRequestId=="keep-preview" and ui.CommitRequestId=="keep-commit")
            workspace.PageId="CASE_LIST"
            deliver_workspace("ExecuteOperatorForm","lost-caseListRequest",{report={rows={{id="stale"}}}})
            assert(#workspace.Rows==0)
        ''')

    def test_expired_case_list_can_be_requested_again(self):
        self.h.lua.execute(r'''
            install(1,"normal")
            local calls=0
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function() calls=calls+1 end
            workspace:NavigatePage("CASE_LIST"); workspace:RequestCases("")
            local dropped=workspace._T.caseListRequest
            advance(10)
            assert(not workspace:GridRequestPending() and calls==1)
            workspace:Refresh()
            assert(calls==2 and workspace._T.caseListRequest~="" and workspace._T.caseListRequest~=dropped)
        ''')

    def test_abandoned_audit_reply_cannot_open_restore_review(self):
        self.h.lua.execute(r'''
            install(1,"normal")
            _GameRequestBridgeFeatureLogic.RequestGetOperatorAuditDetail=function() end
            workspace:NavigatePage("AUDIT"); workspace:OpenAudit("old-op")
            local abandoned=workspace._T.auditDetailRequest
            workspace:NavigatePage("TOOLS"); workspace:NavigatePage("AUDIT")
            deliver_workspace("GetOperatorAuditDetail",abandoned,{operationId="old-op",
                intent={action="RECLAIM_ASSETS",target={profileCode="PROFILE01"}},result={effectState="COMMITTED"}})
            assert(workspace.PageId=="AUDIT" and workspace.DraftKind=="")
            assert(workspace._T.auditDetailRequest=="")
        ''')


if __name__ == "__main__":
    unittest.main()
