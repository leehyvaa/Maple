"""League HOME routing stays covered until native layout has had settled frames."""
from pathlib import Path
import unittest
import transition_presentation_regression as fixture
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue

ROOT = Path(__file__).resolve().parents[4]


class LeagueHomeBlackout(unittest.TestCase):
    def setUp(self):
        fixture.TransitionRegression.setUp(self)
        self.h.load_class('IllustratedLoadingLogic', {
            'BeginCoveredReturn', 'RaiseReturnCover', 'TickCoveredReturn', 'OnUpdate', 'Cancel'})
        self.h.load_class('UITransitionStatusLogic')
        source = (ROOT / 'RootDesk/MyDesk/Shared/UIShell/Screen/IllustratedLoadingLogic.mlua').read_text(encoding='utf-8-sig')
        source = source.replace('handler OnNavigation(', 'method void OnNavigation(')
        body = next(body for name, _, body in method_bodies(source) if name == 'OnNavigation')
        self.h.classes['IllustratedLoadingLogic']['OnNavigation'] = self.lua.eval(
            'function(self,event)\n' + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            cover=_IllustratedLoadingLogic
            cover.Root={Enable=false};cover.Canvas={BlocksRaycasts=false}
            cover.StartupBlackoutCanvas={GroupAlpha=0,BlocksRaycasts=true}
            local layer={UITransformComponent={},Children={ToTable=function()return {1,2} end},
                Parent={Children={ToTable=function()return {1,2,3} end}}}
            cover.StartupBlackout={Enable=false,CanvasGroupComponent=cover.StartupBlackoutCanvas,
                Parent=layer,UITransformComponent={}}
            covers=0;raised=0;routeAlphas={}
            _UIViewportLayoutLogic={CoverScreen=function()covers=covers+1 end,StopLoadingLayout=function()end}
            _UILogic={SetSiblingIndex=function()raised=raised+1 end}
            _BGMStateLogic={SetLoadingMode=function()end}
            _UIScreenStateLogic.CurrentScreen='LEAGUE_STANDINGS_TRANSITION'
            roots.LEAGUE_STANDINGS_TRANSITION={Id='LEAGUE_STANDINGS_TRANSITION',Enable=true,
                CanvasGroupComponent={GroupAlpha=1,Interactable=true}}
            roots.PRODUCT_HOME.Enable=false
            roots.PRODUCT_HOME.CanvasGroupComponent.GroupAlpha=0
            view.RestingFadeAlphas={PRODUCT_HOME=1}
            _UIScreenStateLogic.Navigate=function(_,action,payload)
                table.insert(routeAlphas,cover.StartupBlackoutCanvas.GroupAlpha)
                view:Request(action,payload)
                cover:OnNavigation({Topic='NAVIGATION',Action=action})
            end
            function startReturn()view:Request('OPEN_PRODUCT_HOME','')end
            function tick(dt)cover:OnUpdate(dt)end
            function routeCovered()
                startReturn();tick(0.25);tick(0.016)
                assert(calls.OPEN_PRODUCT_HOME==1 and routeAlphas[1]==1)
            end
        ''')

    def test_full_black_frame_precedes_route_then_two_settle_frames_precede_fade_in(self):
        self.lua.execute('''
            startReturn()
            assert(cover.Mode=='RETURN' and cover.StartupBlackout.Enable)
            assert(cover.StartupBlackoutCanvas.GroupAlpha==0 and calls.OPEN_PRODUCT_HOME==nil)
            assert(not _UITransitionStatusLogic:IsIdle())
            tick(0.125);assert(cover.StartupBlackoutCanvas.GroupAlpha==0.5 and calls.OPEN_PRODUCT_HOME==nil)
            tick(0.125);assert(cover.StartupBlackoutCanvas.GroupAlpha==1 and calls.OPEN_PRODUCT_HOME==nil)
            tick(0.016)
            assert(calls.OPEN_PRODUCT_HOME==1 and routeAlphas[1]==1)
            assert(roots.PRODUCT_HOME.Enable and roots.PRODUCT_HOME.CanvasGroupComponent.GroupAlpha==1)
            tick(0.2);assert(cover._T.returnPhase=='SETTLE' and cover.StartupBlackoutCanvas.GroupAlpha==1)
            tick(0.016);assert(cover._T.returnPhase=='IN' and cover.StartupBlackoutCanvas.GroupAlpha==1)
            tick(0.125);assert(cover.StartupBlackoutCanvas.GroupAlpha==0.5)
            tick(0.125)
            assert(cover.Mode=='' and not cover.StartupBlackout.Enable and _UITransitionStatusLogic:IsIdle())
            assert(calls.OPEN_PRODUCT_HOME==1 and covers==2 and raised==4)
        ''')

    def test_duplicate_confirm_navigation_keeps_one_cover_and_one_route(self):
        self.lua.execute('''
            startReturn();local generation=cover.Generation;tick(0.1)
            startReturn();assert(cover.Generation==generation and cover.FadeElapsed==0.1)
            tick(0.15);assert(calls.OPEN_PRODUCT_HOME==nil)
            tick(0.016);assert(calls.OPEN_PRODUCT_HOME==1)
        ''')

    def test_slow_destination_transition_stays_fully_covered(self):
        self.lua.execute('''
            routeCovered();_UITransitionStatusLogic:SetBusy('STYLE',true)
            tick(1);tick(1)
            assert(cover.StartupBlackoutCanvas.GroupAlpha==1 and cover._T.returnPhase=='SETTLE')
            _UITransitionStatusLogic:SetBusy('STYLE',false)
            tick(0.15);tick(0.016);tick(0.25)
            assert(cover.Mode=='' and _UITransitionStatusLogic:IsIdle() and calls.OPEN_PRODUCT_HOME==1)
        ''')

    def test_unrelated_navigation_cancels_without_replaying_old_home(self):
        self.lua.execute('''
            startReturn();tick(0.1)
            cover:OnNavigation({Topic='NAVIGATION',Action='OPEN_SHOP'})
            tick(1)
            assert(cover.Mode=='' and not cover.StartupBlackout.Enable and _UITransitionStatusLogic:IsIdle())
            assert(calls.OPEN_PRODUCT_HOME==nil)
        ''')

    def test_route_exception_releases_cover_and_input_without_repeating(self):
        self.lua.execute('''
            _UIScreenStateLogic.Navigate=function()error('route unavailable')end
            startReturn();tick(0.25);tick(0.016);tick(1)
            assert(cover.Mode=='' and not cover.StartupBlackout.Enable and _UITransitionStatusLogic:IsIdle())
            assert(calls.OPEN_PRODUCT_HOME==nil)
        ''')

    def test_timeout_cannot_leave_black_screen_or_replay_route(self):
        self.lua.execute('''
            routeCovered();_UITransitionStatusLogic:SetBusy('STYLE',true)
            tick(5);tick(5)
            assert(cover.Mode=='' and not cover.StartupBlackout.Enable)
            assert(not _UITransitionStatusLogic:IsBusy('ILLUSTRATED') and calls.OPEN_PRODUCT_HOME==1)
        ''')

    def test_reduced_motion_still_covers_native_frame_boundary(self):
        self.lua.execute('''
            reduced=true;startReturn();tick(0.016)
            assert(cover.StartupBlackoutCanvas.GroupAlpha==1 and calls.OPEN_PRODUCT_HOME==nil)
            tick(0.016);assert(calls.OPEN_PRODUCT_HOME==1 and routeAlphas[1]==1)
            tick(0.2);assert(cover._T.returnPhase=='SETTLE')
            tick(0.016);tick(0.016)
            assert(cover.Mode=='' and not cover.StartupBlackout.Enable and _UITransitionStatusLogic:IsIdle())
        ''')

    def test_existing_startup_loading_is_not_taken_over_by_home_return(self):
        self.lua.execute('''
            cover.Mode='STARTUP';cover.Generation=7
            assert(not cover:BeginCoveredReturn('OPEN_PRODUCT_HOME',''))
            assert(cover.Mode=='STARTUP' and cover.Generation==7)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
