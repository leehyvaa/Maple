"""Back after a release must never reopen the released member's detail (2026-10-10)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools/msw'))
from mlua_test_harness import create_harness


class ReleaseHistoryReturnTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIScreenHistoryLogic')
        self.lua = self.h.lua
        # The real visit stack; Capture mirrors UIScreenHistoryStateLogic (one location per screen here).
        self.lua.execute('''
            _UITransitionStatusLogic={IsIdle=function() return true end}
            routes={}
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME',Navigate=function(_,action)
                table.insert(routes,action)
                if action~='RESTORE_L_HISTORY' then _UIScreenHistoryLogic:BeforeRoute(action) end
            end}
            _UIScreenHistoryStateLogic={Capture=function()
                local screen=_UIScreenStateLogic.CurrentScreen
                if screen=='PRODUCT_HOME' then return {screen=screen,location='PRODUCT_HOME:HOME'} end
                return {screen=screen,location=screen..':page'}
            end}
            function visit(screen)
                _UIScreenStateLogic.CurrentScreen=screen
                _UIScreenHistoryLogic:Observe(0.1)
            end
            function screens()
                local out={}
                for _,v in ipairs(_UIScreenHistoryLogic.Visits) do table.insert(out,v.screen) end
                return table.concat(out,'>')
            end
            _UIScreenHistoryLogic:Reset()
        ''')

    def test_gallery_entry_back_after_release_goes_home(self):
        self.lua.execute('''
            visit('MANAGEMENT'); visit('MEMBER_DETAIL')
            assert(screens()=='PRODUCT_HOME>MANAGEMENT>MEMBER_DETAIL', screens())
            _UIScreenHistoryLogic:ForgetCurrent()
            _UIScreenHistoryLogic:Observe(0.1)
            assert(screens()=='PRODUCT_HOME>MANAGEMENT', 'the released detail stays out while on screen: '..screens())
            -- The release return route then opens the gallery; the detail is not recorded on the way out.
            _UIScreenStateLogic:Navigate('OPEN_MANAGEMENT','')
            visit('MANAGEMENT')
            assert(screens()=='PRODUCT_HOME>MANAGEMENT', screens())
            _UIScreenHistoryLogic:Back()
            assert(_UIScreenHistoryLogic.Pending.visit.screen=='PRODUCT_HOME', 'Back from the gallery goes home')
        ''')

    def test_history_back_route_restores_the_gallery_not_the_detail(self):
        self.lua.execute('''
            visit('MANAGEMENT'); visit('MEMBER_DETAIL')
            _UIScreenHistoryLogic:ForgetCurrent()
            _UIScreenHistoryLogic:Back()
            assert(_UIScreenHistoryLogic.Pending.visit.screen=='MANAGEMENT', 'release Back lands on the gallery')
        ''')

    def test_forgetting_ends_once_another_page_is_recorded(self):
        self.lua.execute('''
            visit('MANAGEMENT'); visit('MEMBER_DETAIL')
            _UIScreenHistoryLogic:ForgetCurrent()
            visit('MANAGEMENT'); visit('MEMBER_DETAIL')
            assert(screens()=='PRODUCT_HOME>MANAGEMENT>MEMBER_DETAIL', 'a later detail visit is recorded: '..screens())
        ''')

    def test_home_is_never_forgotten(self):
        self.lua.execute('''
            _UIScreenHistoryLogic:ForgetCurrent()
            assert(screens()=='PRODUCT_HOME' and _UIScreenHistoryLogic.ForgottenLocation=='')
        ''')


if __name__ == '__main__':
    unittest.main()
