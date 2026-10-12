"""Immediate transition cleanup remains usable when presentation cancellation fails."""
import unittest

import transition_presentation_regression as fixture


class ImmediateCancelRegression(unittest.TestCase):
    def setUp(self):
        # Reuse only the native-port fixture; all UITransitionLogic methods are authored code.
        fixture.TransitionRegression.setUp(self)

    def test_immediate_reward_restores_input_after_cancel_failure(self):
        self.lua.execute("""
            roots.REWARD_SUMMARY.CanvasGroupComponent.GroupAlpha=0
            roots.REWARD_SUMMARY.CanvasGroupComponent.Interactable=false
            _UIPresentationMotionLogic.Cancel=function() error('motion cancel unavailable') end
            local ok=pcall(function() view:Request('OPEN_REWARD_SUMMARY','LOOT') end)
            assert(ok,'immediate cancellation escaped its recovery boundary')
            settled('REWARD_SUMMARY')
            assert(not _UIScreenStateLogic.ImmediatePresentation)
            assert(calls.OPEN_REWARD_SUMMARY==1)
            _UIPresentationMotionLogic.Cancel=function() end
            view:Request('OPEN_A',''); advance(0.3); settled('A')
            assert(calls.OPEN_A==1 and not roots.REWARD_SUMMARY.Enable)
        """)

    def test_direct_registered_route_consumes_resting_alpha_after_cancel_failure(self):
        self.lua.execute("""
            view.Routes.OPEN_B.enabled=false
            view.RestingFadeAlphas={B=0.6}
            roots.B.CanvasGroupComponent.GroupAlpha=0
            roots.B.CanvasGroupComponent.Interactable=false
            _UIPresentationMotionLogic.Cancel=function() error('motion cancel unavailable') end
            local ok=pcall(function() view:Request('OPEN_B','') end)
            assert(ok,'direct registered route skipped owner restoration')
            assert(view.State=='IDLE' and not busy and next(timers)==nil)
            assert(roots.B.Enable and roots.B.CanvasGroupComponent.GroupAlpha==0.6)
            assert(roots.B.CanvasGroupComponent.Interactable)
            assert(view.RestingFadeAlphas.B==nil and calls.OPEN_B==1)
            assert(not _UIScreenStateLogic.ImmediatePresentation)
        """)

    def test_completed_league_returns_reveal_home_without_a_fade_frame(self):
        for origin in ('LEAGUE_MATCH_SETTLEMENT', 'LEAGUE_STANDINGS_TRANSITION'):
            with self.subTest(origin=origin):
                self.lua.globals().origin = origin
                self.lua.execute('''
                    _UIScreenStateLogic.CurrentScreen=origin
                    _UIScreenStateLogic.ProductHomeUnderlay=false
                    roots.PRODUCT_HOME.CanvasGroupComponent.GroupAlpha=0
                    roots.PRODUCT_HOME.CanvasGroupComponent.Interactable=false
                    view.RestingFadeAlphas={PRODUCT_HOME=1}
                    local before=calls.OPEN_PRODUCT_HOME or 0
                    view:Request('OPEN_PRODUCT_HOME','')
                    settled('PRODUCT_HOME')
                    assert(calls.OPEN_PRODUCT_HOME==before+1)
                    assert(not _UIScreenStateLogic.ImmediatePresentation)
                    assert(view.CrossFade==nil and view.RestingFadeAlphas.PRODUCT_HOME==nil)
                ''')

    def test_league_home_return_cancels_earlier_fade_without_stale_replay(self):
        self.lua.execute('''
            view:Request('OPEN_A','');local stale=timers[1]
            advance(0.05)
            _UIScreenStateLogic.CurrentScreen='LEAGUE_STANDINGS_TRANSITION'
            roots.LEAGUE_STANDINGS_TRANSITION={Id='LEAGUE_STANDINGS_TRANSITION',Enable=true,
                CanvasGroupComponent={GroupAlpha=1,Interactable=true}}
            view:Request('OPEN_PRODUCT_HOME','')
            settled('PRODUCT_HOME');stale()
            settled('PRODUCT_HOME');assert(calls.OPEN_PRODUCT_HOME==1 and not roots.A.Enable)
        ''')

    def test_non_league_home_return_keeps_its_existing_transition(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='A';roots.A.Enable=true
            view:Request('OPEN_PRODUCT_HOME','')
            assert(view.State=='CROSS_FADING' and busy and next(timers)~=nil)
            advance(0.3);settled('PRODUCT_HOME')
        ''')

    def test_league_home_cancel_failure_still_restores_ready_owner(self):
        self.lua.execute('''
            _UIScreenStateLogic.CurrentScreen='LEAGUE_STANDINGS_TRANSITION'
            roots.PRODUCT_HOME.CanvasGroupComponent.GroupAlpha=0
            roots.PRODUCT_HOME.CanvasGroupComponent.Interactable=false
            _UIPresentationMotionLogic.Cancel=function() error('motion cancel unavailable') end
            view:Request('OPEN_PRODUCT_HOME','')
            settled('PRODUCT_HOME');assert(calls.OPEN_PRODUCT_HOME==1)
            assert(not _UIScreenStateLogic.ImmediatePresentation)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
