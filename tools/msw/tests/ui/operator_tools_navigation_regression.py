"""Regression coverage for the operator Tools-page button routing.

Uses the existing Lua-host operator workspace fixture. This verifies the
visible Tools labels map to their authored operator flows without Maker or a
live account.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/ui"))
import operator_workspace_regression as workspace_regression  # noqa: E402


class OperatorToolsNavigationTests(unittest.TestCase):
    def setUp(self):
        fixture = workspace_regression.OperatorWorkspaceTests()
        fixture.setUp()
        self.h = fixture.h
        self.h.load_class('FeatureClientLogic')
        self.h.lua.execute('Environment.IsMakerPlay=function()return true end')
        self.h.lua.execute('_FeatureClientLogic:ApplySnapshot({},true,true)')

    def test_connection_target_switch_clears_secret_and_retains_pending_owner(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local view=_OperatorConnectionUILogic
            local requests={}
            view.Request=function(_,verb)table.insert(requests,{verb=verb,target=view.Target})end
            workspace:NavigatePage("OPS_CONNECTION")
            local token=controls["PageHost/ConnectionPage/Token"].TextGUIRendererInputComponent
            token.Text='collector-private'
            view:SelectTarget('DISCORD')
            assert(view.Target=='DISCORD' and token.Text=='' and not view.Authorized)
            assert(requests[#requests].verb=='STATUS' and requests[#requests].target=='DISCORD')
            -- The DISCORD switch's pending STATUS read (1bbd42c3d: navigation drops reads, keeps saves).
            view.RequestId='pending-discord';view.RequestVerb='STATUS';token.Text='webhook-private'
            view:SelectTarget('COLLECTOR')
            assert(view.Target=='DISCORD' and view.RequestId=='pending-discord')
            workspace:NavigatePage('TOOLS')
            assert(token.Text=='' and view.RequestId=='')
            view:ResetSession()
            assert(view.Target=='COLLECTOR')
        ''')

    def test_quick_connection_tab_status_retries_once_without_repeating_a_save(self):
        workspace_regression.read_contract.bind_handlers(self.h, 'OperatorConnectionUILogic')
        self.h.lua.execute(r'''
            install(1, "normal")
            local view=_OperatorConnectionUILogic
            local sent={}
            _GameRequestBridgeFeatureLogic.RequestExecuteOperatorForm=function(_,b,raw,id) table.insert(sent,id) end
            -- 1bbd42c3d: only a result owned by this visit/target/actor may schedule the retry,
            -- so each request goes through the authored Request path instead of a hand-set id.
            workspace:NavigatePage("OPS_CONNECTION")
            assert(view.RequestVerb=='STATUS' and view.RequestId~='' and sent[#sent]==view.RequestId)
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function()
                return {clientActionId=view.RequestId,ok=false,code='RATE_LIMITED'}
            end
            local event={Topic='REQUEST_RESULT',Action='ExecuteOperatorForm',PayloadJson='{}'}
            view:OnConnectionResult(event)
            assert(view.StatusRetryAfter>2 and view.StatusRetryCount==1 and view.RequestId=='')
            local requests={}
            local request=view.Request
            view.Request=function(_,verb)table.insert(requests,verb)end
            view:OnUpdate(2.2)
            assert(#requests==1 and requests[1]=='STATUS' and view.StatusRetryAfter==0)
            view.Request=request
            view:Request('STATUS')
            assert(view.RequestVerb=='STATUS' and view.RequestId~='')
            view:OnConnectionResult(event)
            assert(view.StatusRetryAfter==0 and view.StatusRetryCount==1 and view.RequestId=='')
            view.StatusRetryCount=0
            view.Authorized=true;view._T.authorizationActor=_UserService.LocalPlayer
            local before=#sent
            view:Request('SAVE')
            assert(view.RequestVerb=='SAVE' and view.RequestId~='' and #sent==before+1)
            view:OnConnectionResult(event)
            assert(view.StatusRetryAfter==0 and view.StatusRetryCount==0 and #requests==1 and #sent==before+1)
        ''')

    def test_tools_buttons_match_their_visible_actions_and_primary_navigation_stays_intact(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            local consoleDrafts = {}
            local caseRequests = 0
            _OperationsAdminUILogic.OpenCommandConsole = function(_, draft)
                table.insert(consoleDrafts, draft)
            end
            _OperationsAdminUILogic.RefreshSnapshot = function() end
            _OperationsAdminUILogic.SelectTab = function() end
            workspace.RequestCases = function(_, cursor)
                caseRequests = caseRequests + 1
            end

            workspace:NavigatePage("TOOLS")
            for i=1,5 do assert(not controls["CategoryBar/Item"..tostring(i)].Enable,
                "Tools home must not duplicate its primary buttons in the category bar") end
            assert(controls["CategoryBar/OwnRole"].Enable)
            workspace:OnAction("PageHost/ToolsPage/Events")
            assert(workspace.PageId == "FLAGS", "feature-settings button opened the wrong page")
            assert(controls["CategoryBar/Item1"].Enable, "subpages must retain their navigation")
            _OperatorWorkspaceViewSupportLogic:ApplyHeaders("AUDIT")
            assert(not controls["PageHost/GridPage/HeadGold"].Enable)
            _OperatorWorkspaceViewSupportLogic:ApplyHeaders("CASE_LIST")
            assert(not controls["PageHost/GridPage/HeadState"].Enable, "empty case column must not look like an unlabeled button")
            _OperatorWorkspaceViewSupportLogic:ApplyHeaders("ACCOUNTS")
            assert(controls["PageHost/GridPage/HeadGold"].Enable and controls["PageHost/GridPage/HeadState"].Enable)

            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/Notices")
            assert(workspace.PageId == "ROLE_EDIT" and workspace.DraftKind == "ROLE",
                "operator-role button opened the wrong editor")

            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/NoticeNow")
            assert(workspace.PageId == "TEST_TOOLS", "test-tools button opened the wrong page")

            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/Flags")
            assert(consoleDrafts[#consoleDrafts] == "", "advanced-console button did not open a blank console")

            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/GlobalMail")
            assert(workspace.PageId == "CASE_LIST" and caseRequests == 1,
                "case-management button did not open the case list")

            -- 2026-10-10: full-account export uses the form path so it works in live, not a Maker-only console draft.
            local forms = {}
            local submit = workspace.SubmitForm
            workspace.SubmitForm = function(_, actionId, fields) table.insert(forms, { actionId = actionId, verb = fields.verb }) end
            local drafts = #consoleDrafts
            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/Tests")
            workspace.SubmitForm = submit
            assert(#forms == 1 and forms[1].actionId == "accountarchive" and forms[1].verb == "start",
                "full-account export did not start the archive form")
            assert(#consoleDrafts == drafts, "full-account export still opened the console")

            workspace:NavigatePage("ACCOUNTS")
            workspace:OnAction("NavEvents")
            assert(workspace.PageId == "EVENTS", "event navigation changed while fixing Tools routing")
            workspace:NavigatePage("ACCOUNTS")
            workspace:OnAction("NavMail")
            assert(workspace.PageId == "GLOBAL_MAIL", "mail navigation changed while fixing Tools routing")
            _OperatorConnectionUILogic.Request=function() end
            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/Console")
            assert(workspace.PageId == "OPS_CONNECTION", "connection setting opened the advanced console")
            assert(controls["PageHost/ConnectionPage"].Enable)
            local tokenControl=controls["PageHost/ConnectionPage/Token"]
            assert(tokenControl.Enable and tokenControl.TextGUIRendererInputComponent.Enable==false,
                "denied credential input must remain visible but non-editable")
            _OperatorConnectionUILogic.Authorized=true
            _OperatorConnectionUILogic:RenderButtons()
            assert(tokenControl.Enable and tokenControl.TextGUIRendererInputComponent.Enable,
                "authorized operator cannot enter a token")
            controls["PageHost/ConnectionPage/Token"].TextGUIRendererInputComponent.Text='private-test-value'
            workspace:NavigatePage("TOOLS")
            assert(controls["PageHost/ConnectionPage/Token"].TextGUIRendererInputComponent.Text=='')
        ''')

    def test_result_page_reopening_itself_records_one_history_visit(self):
        # Status/continue/retry reopen OPERATION_RESULT; Back must return to the page that started the job.
        self.h.lua.execute(r'''
            install(1, "normal")
            local captures = {}
            _UIScreenStateLogic.CurrentScreen = "OPERATIONS_ADMIN"
            _UIScreenHistoryLogic.CaptureCurrent = function() table.insert(captures, workspace.PageId) end
            workspace:NavigatePage("TOOLS")
            captures = {}
            workspace:NavigatePage("OPERATION_RESULT")
            workspace:NavigatePage("OPERATION_RESULT")
            workspace:NavigatePage("OPERATION_RESULT")
            assert(#captures == 1 and captures[1] == "TOOLS", "a repeated result page was recorded as another visit")
            workspace:NavigatePage("ACCOUNTS")
            assert(#captures == 2 and captures[2] == "OPERATION_RESULT", "leaving the result page must still record it")
        ''')

    def test_live_hides_maker_tools_but_retains_operating_settings(self):
        self.h.lua.execute(r'''
            install(1, "normal")
            Environment.IsMakerPlay=function()return false end
            _FeatureClientLogic={IsEnabled=function()return false end}
            workspace:NavigatePage("TOOLS")
            assert(controls["PageHost/ToolsPage/Events"].Enable, "live feature settings were hidden")
            assert(not controls["PageHost/ToolsPage/NoticeNow"].Enable, "Maker tools button leaked into live")
            assert(not controls["CategoryBar/Item3"].Enable, "Maker tools category leaked into live")
            assert(not controls["CategoryBar/Item4"].Enable)
            assert(controls["PageHost/ToolsPage/Console"].Enable, "connection settings depend on advanced console flag")
            assert(controls["PageHost/ToolsPage/Tests"].Enable, "live full-account export depends on the console flag")
            assert(not controls["PageHost/ToolsPage/Flags"].Enable, "advanced console button stayed enabled with its flag off")
            workspace:OnAction("PageHost/ToolsPage/NoticeNow")
            assert(workspace.PageId=="TOOLS", "live entered Maker tools via its button handler")
            workspace:OnAction("CATEGORY3")
            assert(workspace.PageId=="TOOLS", "live entered Maker tools via category")
            workspace:Show("TEST_TOOLS")
            assert(workspace.PageId=="TOOLS", "restored history exposed Maker tools")
        ''')


if __name__ == "__main__":
    unittest.main()
