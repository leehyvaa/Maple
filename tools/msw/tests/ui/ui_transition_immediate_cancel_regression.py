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


if __name__ == '__main__':
    unittest.main(verbosity=2)
