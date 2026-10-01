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
            workspace:OnAction("PageHost/ToolsPage/Events")
            assert(workspace.PageId == "FLAGS", "feature-settings button opened the wrong page")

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

            workspace:NavigatePage("TOOLS")
            workspace:OnAction("PageHost/ToolsPage/Tests")
            assert(consoleDrafts[#consoleDrafts] == "accounts archive 1000",
                "full-account export did not prepare the documented archive command")

            workspace:NavigatePage("ACCOUNTS")
            workspace:OnAction("NavEvents")
            assert(workspace.PageId == "EVENTS", "event navigation changed while fixing Tools routing")
            workspace:NavigatePage("ACCOUNTS")
            workspace:OnAction("NavMail")
            assert(workspace.PageId == "GLOBAL_MAIL", "mail navigation changed while fixing Tools routing")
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
            workspace:OnAction("PageHost/ToolsPage/NoticeNow")
            assert(workspace.PageId=="TOOLS", "live entered Maker tools via its button handler")
            workspace:OnAction("CATEGORY3")
            assert(workspace.PageId=="TOOLS", "live entered Maker tools via category")
            workspace:Show("TEST_TOOLS")
            assert(workspace.PageId=="TOOLS", "restored history exposed Maker tools")
        ''')


if __name__ == "__main__":
    unittest.main()
