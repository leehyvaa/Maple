"""Operator failure recovery and request ownership through the authored mLua UI."""
import unittest
import operator_workspace_regression as fixture


class OperatorRequestRecoveryTests(unittest.TestCase):
    def setUp(self):
        base = fixture.OperatorWorkspaceTests()
        base.setUp()
        self.h = base.h
        self.h.load_class("OperatorAssetActionUILogic")
        json_ports = self.h.lua.globals()._UIPresentationEventBusLogic
        self.h.load_class("UIPresentationEventBusLogic", {"Publish"})
        # Keep the fixture's native JSON ports while exercising authored event publication.
        bus = self.h.lua.globals()._UIPresentationEventBusLogic
        bus.DecodePresentationEnvelope = json_ports.DecodePresentationEnvelope
        bus.DecodeObject = json_ports.DecodeObject
        self.h.load_class("UIPresentationBridgeSupportLogic", {"Publish"})
        self.h.lua.execute(r'''
            -- Native event construction/delivery ports; both authored publication layers and the subscriber run.
            UIPresentationEvent=function()return {}end
            _UserService.LocalPlayer.SendEvent=function(_,event)workspace:OnWorkspaceResult(event)end
            function fail_ui(action, id, code)
                local ev={Topic="REQUEST_RESULT",Action=action,PayloadJson=_HttpService:JSONEncode({
                    ok=false,code=code,clientActionId=id,payloadJson=""})}
                if action=="GetOperatorPlayerDetail" then ui:OnPlayerDetail(ev)
                elseif action=="ListOperatorAudit" then ui:OnAudit(ev)
                else workspace:OnWorkspaceResult(ev) end
            end
            function deliver_asset(action, id, payload)
                local ev={Topic="REQUEST_RESULT",Action=action,PayloadJson=_HttpService:JSONEncode({
                    ok=true,code="OK",clientActionId=id,payloadJson=_HttpService:JSONEncode(payload)})}
                if action=="CommitOperatorAction" then ui:OnCommit(ev) else workspace:OnWorkspaceResult(ev) end
            end
        ''')

    def test_failed_detail_exits_loading_and_clears_revoked_rows(self):
        self.h.lua.execute(r'''
            install(1,"normal"); workspace:OpenAccount("PROFILE01"); deliver_detail()
            workspace:Refresh(); local id=ui.DetailRequestId
            local loading=controls["PageHost/GridPage/Coverage"].TextGUIRendererComponent.Text
            fail_ui("GetOperatorPlayerDetail",id,"ACCOUNT_READ_FAILED")
            assert(ui.DetailRequestId=="")
            assert(controls["PageHost/GridPage/Coverage"].TextGUIRendererComponent.Text~=loading, "detail failure left loading displayed")
            workspace:Refresh(); fail_ui("GetOperatorPlayerDetail",ui.DetailRequestId,"OPERATOR_FORBIDDEN")
            assert(#workspace.Rows==0,"revoked detail retained privileged account rows")
        ''')

    def test_failed_audit_exits_loading(self):
        self.h.lua.execute(r'''
            install(1,"normal"); workspace:NavigatePage("AUDIT")
            _GameRequestBridgeFeatureLogic.RequestListOperatorAudit=function() end
            workspace:RequestAudit(""); fail_ui("ListOperatorAudit",ui.AuditRequestId,"RATE_LIMITED")
            assert(ui.AuditRequestId=="" and not workspace:GridRequestPending())
            assert(not controls["PageHost/GridPage/Coverage"].TextGUIRendererComponent.Text:find("불러오는 중"),"audit failure left loading displayed")
        ''')

    def test_new_review_for_same_target_gets_new_action_id(self):
        self.h.lua.execute(r'''
            install(1,"normal"); approve_reclaim("PROFILE01"); workspace:CommitDraft()
            local first=sentCommitId
            deliver_asset("CommitOperatorAction",first,{operationId="done-1",effectState="COMMITTED",targetProfileCode="PROFILE01"})
            approve_reclaim("PROFILE01")
            workspace._T.previewId="second-approved-preview"
            workspace:CommitDraft()
            assert(sentCommitId~=first,"new reviewed plan reused the previous receipt binding")
            assert(commitCalls==2)
        ''')

    def test_late_asset_result_keeps_current_page_and_original_target(self):
        self.h.lua.execute(r'''
            install(2,"normal"); approve_reclaim("PROFILE01"); workspace:CommitDraft()
            local id=sentCommitId
            workspace:OpenAccount("PROFILE02"); deliver_detail()
            deliver_asset("CommitOperatorAction",id,{operationId="done-1",effectState="COMMITTED",targetProfileCode="PROFILE01"})
            assert(workspace.PageId=="ACCOUNT_OVERVIEW" and workspace.ProfileCode=="PROFILE02","late result hijacked a different account")
            local intent=_OperatorAssetActionUILogic:GetActiveIntent()
            assert(intent.operationId=="done-1" and intent.targetProfileCode=="PROFILE01")
        ''')

    def test_same_review_keeps_the_same_receipt_binding_after_a_reply(self):
        self.h.lua.execute(r'''
            local a=_OperatorAssetActionUILogic
            local first=a:PrepareActionId("RECLAIM","PROFILE01","review-1")
            a:MarkInFlight(first,'{"previewId":"review-1"}')
            a:RecordResult(first,true,"COMMITTED",{operationId="op-1"})
            assert(a:PrepareActionId("RECLAIM","PROFILE01","review-1")==first,"same reviewed request lost idempotency")
            local second=a:PrepareActionId("RECLAIM","PROFILE01","review-2")
            assert(second~=first)
            a:MarkInFlight(second,'{"previewId":"review-2"}')
            a:RecordResult(second,false,"AUDIT_PENDING",{operationId="op-2",effectState="UNCONFIRMED"})
            assert(a.CurrentState=="UNCONFIRMED" and a.OperationId=="op-2","uncertain receipt was labeled no effect")
        ''')

    def test_previews_timeout_without_mutation_or_late_approval(self):
        self.h.lua.execute(r'''
            install(1,"normal"); open_reclaim("PROFILE01"); workspace:ReviewDraft()
            local id=ui.PreviewRequestId
            _UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8)
            assert(ui.PreviewRequestId=="","lost preview never completed")
            deliver_preview(preview_envelope(id,"PROFILE01","late-approval"))
            assert(workspace._T.previewId=="" and commitCalls==0)
            workspace:ReviewDraft()
            assert(ui.PreviewRequestId~="" and ui.PreviewRequestId~=id)
            workspace.DraftKind="COMPENSATION"; workspace._T.draftTarget="PROFILE01"
            workspace._T.mailRequest="lost-mail-review"
            workspace:TrackRead('mailRequest','PreviewOperatorCompensation',workspace._T.mailRequest)
            _UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8)
            assert(workspace._T.mailRequest=="" and workspace._T.previewId=="")
        ''')

    def test_form_timeout_releases_ui_without_replay_and_tracks_late_result(self):
        self.h.lua.execute(r'''
            install(1,"normal"); local calls=0
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function() calls=calls+1 end
            workspace:SubmitForm("notice",{message="notice one"})
            local first=workspace._T.formRequest
            _UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(8)
            assert(workspace._T.formRequest=="","lost form blocked all subsequent tools forever")
            assert(calls==1,"timeout repeated a mutation")
            workspace:NavigatePage("TOOLS")
            deliver_workspace("ExecuteOperatorForm",first,{operationId="notice-done"})
            assert(workspace.PageId=="TOOLS","late form replaced the current page")
            workspace:SubmitForm("notice",{message="notice two"})
            assert(calls==2 and workspace._T.formRequest~=first)
        ''')

    def test_result_refresh_coalesces_and_checks_response_target(self):
        self.h.lua.execute(r'''
            install(1,"normal"); local calls=0
            _GameRequestBridgeFeatureLogic.RequestGetOperatorOperation=function() calls=calls+1 end
            workspace:ApplyCommit({operationId="op-1",effectState="WAITING_TARGET",targetProfileCode="PROFILE01"},true,"OK")
            workspace:RefreshResult(); local old=workspace._T.statusRequest
            workspace:RefreshResult(); assert(calls==1,"repeat status click issued extra DB reads")
            workspace:ApplyCommit({operationId="op-2",effectState="COMMITTED",targetProfileCode="PROFILE02"},true,"OK")
            local body=controls["PageHost/ResultPage/Body"].TextGUIRendererComponent.Text
            deliver_workspace("GetOperatorOperation",old,{operation={operationId="op-1",effectState="READY",targetProfileCode="PROFILE01"}})
            assert(controls["PageHost/ResultPage/Body"].TextGUIRendererComponent.Text==body,"old status replaced a newer operation")
            assert(workspace._T.resultProfile=="PROFILE02")
        ''')

    def test_export_refresh_coalesces_pending_read(self):
        self.h.lua.execute(r'''
            install(1,"normal"); workspace.ProfileCode="PROFILE01"; local calls=0
            _GameRequestBridgeFeatureLogic.RequestBeginOperatorAccountExport=function() calls=calls+1 end
            workspace:BeginExport(); local id=workspace._T.exportRequest
            workspace:BeginExport()
            assert(calls==1 and workspace._T.exportRequest==id,"export double click repeated the heavy account read")
        ''')

    def test_preview_double_click_and_export_navigation_keep_request_ownership(self):
        self.h.lua.execute(r'''
            install(1,"normal"); open_reclaim("PROFILE01"); workspace:ReviewDraft()
            local id=ui.PreviewRequestId; workspace:ReviewDraft()
            assert(previewCalls==1 and ui.PreviewRequestId==id,"review double click repeated preview reads")
            _GameRequestBridgeFeatureLogic.RequestBeginOperatorAccountExport=function() end
            workspace:BeginExport(); local exported=workspace._T.exportRequest
            assert(exported~="")
            workspace:NavigatePage("TOOLS")
            assert(workspace._T.exportRequest=="","abandoned export blocked a future export")
            workspace.ProfileCode="PROFILE02"; workspace:BeginExport()
            assert(workspace._T.exportRequest~="" and workspace._T.exportRequest~=exported)
            local part=workspace._T.exportPart
            deliver_workspace("BeginOperatorAccountExport",exported,{report={exportId="old",page=1,total=1}})
            assert(workspace._T.exportPart==part,"abandoned account export was shown on another account")
        ''')

    def test_asset_timeout_preserves_identity_and_accepts_late_receipt(self):
        self.h.lua.execute(r'''
            install(1,"normal"); approve_reclaim("PROFILE01"); workspace:CommitDraft()
            local id=sentCommitId; local intent=_OperatorAssetActionUILogic
            _UIScreenStateLogic.CurrentScreen="OPERATIONS_ADMIN"
            _UIRequestWaitLogic:Advance(2)
            assert(intent:HasInFlight() and intent.CurrentState=="UNCONFIRMED" and intent.CurrentActionId==id)
            assert(commitCalls==1 and controls["PageHost/ActionPage/ErrorText"].TextGUIRendererComponent.Text~='')
            intent:ClearTerminalIntent(); assert(intent:HasInFlight(),"unanswered mutation identity was discarded")
            _UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(200);assert(commitCalls==1)
            deliver_asset("CommitOperatorAction",id,{operationId="late-op",targetProfileCode="PROFILE01",effectState="COMMITTED"})
            assert(not intent:HasInFlight() and intent.OperationId=="late-op" and workspace.PageId=="OPERATION_RESULT")
        ''')

    def test_stale_timeout_event_cannot_repaint_current_review_or_confirmed_receipt(self):
        self.h.lua.execute(r'''
            install(1,"normal"); approve_reclaim("PROFILE01"); workspace:CommitDraft()
            local intent=_OperatorAssetActionUILogic; local id=sentCommitId
            _UIScreenStateLogic.CurrentScreen="OPERATIONS_ADMIN"
            intent.TimedOut=true
            local status=controls["StatusText"].TextGUIRendererComponent.Text
            workspace:OnWorkspaceResult({Topic="OPERATOR_ASSET_TIMEOUT",Action="old-request",PayloadJson=""})
            assert(controls["StatusText"].TextGUIRendererComponent.Text==status and intent.CurrentActionId==id)
            deliver_asset("CommitOperatorAction",id,{operationId="op",targetProfileCode="PROFILE01",effectState="COMMITTED"})
            status=controls["StatusText"].TextGUIRendererComponent.Text
            workspace:OnWorkspaceResult({Topic="OPERATOR_ASSET_TIMEOUT",Action=id,PayloadJson=""})
            assert(controls["StatusText"].TextGUIRendererComponent.Text==status and intent.OperationId=="op" and not intent:HasInFlight())
        ''')

    def test_pending_support_link_survives_inconclusive_authorization(self):
        self.h.lua.execute(r'''
            install(1,"normal"); admin.PendingSupportProfile="PROFILE01"; admin.CanInspectAccount=false
            workspace:Enter()
            assert(admin.PendingSupportProfile=="PROFILE01")
            admin.CanInspectAccount=true; workspace:Enter()
            assert(admin.PendingSupportProfile=="" and workspace.ProfileCode=="PROFILE01" and workspace.PageId=="ACCOUNT_OVERVIEW")
        ''')

    def test_restore_input_edit_invalidates_pending_review(self):
        self.h.lua.execute(r'''
            install(1,"normal"); workspace.ProfileCode="PROFILE01"; workspace.PageId="RESTORE_REVIEW"
            workspace.DraftKind="RESTORE"; workspace._T.draftTarget="PROFILE01"
            workspace._T.restoreSource="source-1"; workspace._T.restorePreviewRequest="old-review"
            _OperatorWorkspaceViewSupportLogic:SetInput("PageHost/ActionPage/Reason","different reason")
            workspace:InvalidateAssetReview()
            assert(workspace._T.restorePreviewRequest=="" and workspace._T.previewId=="")
            deliver_workspace("PreviewOperatorRestore","old-review",{previewId="stale",targetProfileCode="PROFILE01",sourceOperationId="source-1"})
            assert(workspace._T.previewId=="")
            workspace:CommitDraft(); assert(commitCalls==0)
        ''')

    def test_form_response_after_navigation_only_updates_its_history(self):
        self.h.lua.execute(r'''
            install(1,"normal")
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function() end
            workspace:SubmitForm("opscase",{verb="create",arg1="INCIDENT",arg3="new case"})
            local id=workspace._T.formRequest
            workspace:NavigatePage("ACCOUNTS")
            deliver_workspace("ExecuteOperatorForm",id,{report={id="case-old",record={id="case-old",title="old"}}})
            assert(workspace.PageId=="ACCOUNTS" and workspace._T.formRequest=="")
            assert(workspace._T.lastLateResult.requestId==id and workspace._T.caseRecord==nil)
        ''')

    def test_missing_delivery_payload_does_not_crash_the_result_page(self):
        self.h.lua.execute(r'''
            install(1,"normal"); workspace:ApplyCommit({deliveryId="delivery-1",targetProfileCode="PROFILE01"},true,"OK")
            workspace._T.deliveryRequest="delivery-status-1"
            workspace:OnWorkspaceResult({Topic="REQUEST_RESULT",Action="GetOperatorCompensationStatus",PayloadJson=_HttpService:JSONEncode({
                ok=true,code="OK",clientActionId="delivery-status-1",payloadJson=""})})
            assert(workspace._T.deliveryRequest=="" and workspace.PageId=="OPERATION_RESULT")
            assert(controls["PageHost/ResultPage/Body"].TextGUIRendererComponent.Text:find("INVALID_RESPONSE",1,true))
        ''')

    def test_authored_row_template_creates_five_rows_once_before_wiring(self):
        self.h.lua.execute(r'''
            local rows, clones = {}, 0
            Vector2=function(x,y) return {x=x,y=y} end -- Native constructor port; positions are authored values.
            local template={Enable=true,Clone=function(_,name)
                clones=clones+1
                local row={Enable=true,UITransformComponent={anchoredPosition={}}}
                rows[name]=row; return row
            end}
            local host={GetChildByName=function(_,name) return name=="RowTemplate" and template or rows[name] end}
            _OperatorWorkspaceViewSupportLogic.Control=function(_,path)
                assert(path=="PageHost/GridPage"); return host
            end
            _OperatorWorkspaceViewSupportLogic:EnsureGridRows(5)
            assert(clones==5 and not template.Enable)
            for index=1,5 do
                local row=rows["Row"..index]
                assert(not row.Enable and row.UITransformComponent.anchoredPosition.y==72-(index-1)*96)
            end
            _OperatorWorkspaceViewSupportLogic:EnsureGridRows(5)
            assert(clones==5,"re-entry leaked another five row entities")
        ''')

    def test_connection_reentry_and_restriction_clicks_coalesce_reads(self):
        self.h.lua.execute(r'''
            install(1,"normal"); local calls=0
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function() calls=calls+1 end
            local connection=_OperatorConnectionUILogic
            connection:Enter(); local id=connection.RequestId
            connection:Enter()
            assert(calls==1 and connection.RequestId==id,"connection reentry discarded the current status request")
            connection:SetVisible(false)
            workspace.PageId="RESTRICT_EDIT"; workspace.ProfileCode="PROFILE01"
            workspace:ReadRestriction(); id=workspace._T.restrictionRequest
            workspace:ReadRestriction()
            assert(calls==2 and workspace._T.restrictionRequest==id,"restriction double click issued extra DB reads")
        ''')

    def test_unconfirmed_effect_is_described_without_claiming_failure_or_success(self):
        self.h.lua.execute(r'''
            local body=_OperatorOperationPresenterLogic:Describe({effectState="UNCONFIRMED",operationId="op-unknown"},false,"OPERATOR_RESULT_UNCONFIRMED")
            assert(body:find("자동으로 다시 실행하지 않습니다",1,true) and body:find("op-unknown",1,true))
            local reason=_OperatorWorkspaceViewSupportLogic:Reason("OPERATOR_RESULT_UNCONFIRMED")
            assert(reason:find("처리 여부를 확인하지 못했습니다",1,true) and not reason:find("시간 초과",1,true))
        ''')


if __name__ == "__main__":
    unittest.main()
