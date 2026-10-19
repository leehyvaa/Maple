"""Run inbox dismissal through the real visit stack and restoration adapter."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools/msw'))
from mlua_test_harness import create_harness


class InboxReturnTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SupportInquiryUILogic', {'Act'})
        self.h.load_class('UIScreenHistoryLogic')
        self.h.load_class('UIScreenHistoryStateLogic')
        self.h.load_class('UIScreenHistoryHubAdaptersLogic')
        self.lua = self.h.lua
        self.lua.execute('''
            _UITransitionStatusLogic={IsIdle=function() return true end,IsSwapSettled=function() return true end}
            _UIScreenStateLogic={CurrentScreen='SUPPORT_INBOX',Navigate=function(_,action)
                lastAction=action
                if action=='RESTORE_L_HISTORY' then
                    -- Same plan execution as UIScreenCoordinatorLogic's RESTORE_L_HISTORY handler.
                    local plan=_UIScreenHistoryLogic:BeginRestoreRoute()
                    if plan~=nil then
                        local ok=pcall(function()
                            if plan.action~=nil then _UIScreenCoordinatorLogic:RouteImmediate(plan.action,plan.payload or '') end
                            if plan.after~=nil then plan.after() end
                        end)
                        _UIScreenHistoryLogic:EndRestoreRoute(ok)
                    end
                end
            end}
            _UIScreenCoordinatorLogic={RouteImmediate=function(_,action)
                assert(action=='OPEN_OPERATIONS_ADMIN')
                _UIScreenStateLogic.CurrentScreen='OPERATIONS_ADMIN'
                _OperationsAdminUILogic.AuthorizationRequestId='pending-auth'
            end}
            _OperationsAdminUILogic={AuthorizationRequestId='',ScreenRoot={Enable=false}}
            _OperatorWorkspaceUILogic={RestorePageState=function(_,state) restored=state end}
            _UIScreenHistoryHubAdaptersLogic:Register()
            _SupportInquiryUILogic.ScreenRoot={Enable=true}
            _SupportInquiryUILogic.InboxMode=true
            _UIScreenHistoryLogic:Reset()
            table.insert(_UIScreenHistoryLogic.Visits,{screen='OPERATIONS_ADMIN',
                location='OPERATIONS_ADMIN:EVENTS::summary',state={pageId='EVENTS',rowKey='WELCOME_2026'}})
            _UIScreenHistoryLogic.Location='OPERATIONS_ADMIN:EVENTS::summary'
        ''')

    def test_inbox_returns_to_admin_after_authorization_without_popping_its_visit(self):
        self.lua.execute('''
            _SupportInquiryUILogic:Act('CLOSE')
            assert(lastAction=='RESTORE_L_HISTORY')
            assert(_UIScreenStateLogic.CurrentScreen=='OPERATIONS_ADMIN')
            _UIScreenHistoryLogic:Observe(0.1)
            assert(restored==nil and _UIScreenHistoryLogic:IsRestoring())
            _OperationsAdminUILogic.AuthorizationRequestId=''
            _UIScreenHistoryLogic:Observe(0.1)
            assert(restored==nil, 'hidden workspace must not restore')
            _OperationsAdminUILogic.ScreenRoot.Enable=true
            _UIScreenHistoryLogic:Observe(0.1)
            assert(restored.pageId=='EVENTS' and restored.rowKey=='WELCOME_2026')
            assert(not _UIScreenHistoryLogic:IsRestoring())
            assert(_UIScreenHistoryLogic:Depth()==1)
        ''')

    def test_regular_inquiry_keeps_home_close(self):
        self.lua.execute('''
            _SupportInquiryUILogic.InboxMode=false
            _SupportInquiryUILogic:Act('CLOSE')
            assert(lastAction=='OPEN_PRODUCT_HOME')
            assert(not _UIScreenHistoryLogic:IsRestoring())
        ''')

    def test_hidden_inbox_cannot_navigate(self):
        self.lua.execute('''
            _SupportInquiryUILogic.ScreenRoot.Enable=false
            _SupportInquiryUILogic:Act('CLOSE')
            assert(lastAction==nil)
        ''')

    def test_same_screen_admin_history_does_not_reopen_authorization(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='OPERATIONS_ADMIN'
            local pending={visit=_UIScreenHistoryLogic.Visits[2]}
            _UIScreenHistoryStateLogic:PlanVisitOpen(pending)
            assert(pending.sameScreen and _OperationsAdminUILogic.AuthorizationRequestId=='')
        ''')


if __name__ == '__main__':
    unittest.main()
