"""Shared UI shell and RPC queue catches report through the existing resilience path (2026-10-22)."""
from pathlib import Path
import re
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

DESK = ROOT / 'RootDesk/MyDesk'
SHELL_RULES = {
    'UI.SHELL.PREPARE': ('Shared/UIShell/Screen/UITransitionLogic.mlua', 'RequestPopup'),
    'UI.SHELL.IMMEDIATE': ('Shared/UIShell/Screen/UITransitionLogic.mlua', 'Request'),
    'UI.SHELL.TICK': ('Shared/UIShell/Screen/UITransitionLogic.mlua', 'Tick'),
    'UI.SHELL.ROUTE': ('Shared/UIShell/Screen/UITransitionLogic.mlua', 'DispatchPendingRoute'),
    'UI.NOTICE.CALLBACK': ('Shared/UIShell/Screen/NoticePopupLogic.mlua', 'FinishCurrentAndAdvance'),
    'UI.REWARD_FX.BUILD': ('Shared/UIShell/Motion/RewardAcquireOverlayLogic.mlua', 'ShowDelayed'),
    'UI.REWARD_FX.FRAME': ('Shared/UIShell/Motion/RewardAcquireOverlayLogic.mlua', 'OnUpdate'),
    'UI.REWARD_FX.INPUT': ('Shared/UIShell/Motion/RewardAcquireOverlayLogic.mlua', 'OnDimClicked'),
}


def method_body(relative, name):
    text = (DESK / relative).read_text(encoding='utf-8-sig')
    match = re.search(r'\n\tmethod [^\n]*\b' + re.escape(name) + r'\(.*?\n\tend\n', text, re.S)
    assert match, (relative, name)
    return match.group(0)


class UIShellExceptionReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('UIRequestWaitLogic')
        cls.h.load_class('ResilienceClientMetricBridgeLogic')
        cls.h.load_class('ResilienceSourceLocationLogic')
        cls.h.load_class('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'})
        cls.h.load_class('UITransitionLogic', {'RequestPopup', 'Tick', 'DispatchPendingRoute'})
        cls.h.load_class('RewardAcquireOverlayLogic', {'ShowDelayed', 'OnUpdate', 'OnDimClicked'})

    def setUp(self):
        self.lua.execute('''
          waiters=_UIRequestWaitLogic; waiters:OnEndPlay()
          _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
          recovered={}
        ''')

    def test_every_shell_rule_is_registered_and_resolves_to_its_catching_method(self):
        rules = self.lua.globals()._ResilienceClientMetricBridgeLogic.RecoveryRules
        resolver = self.lua.globals()._ResilienceSourceLocationLogic
        for rule, (relative, method) in SHELL_RULES.items():
            entry = rules[rule]
            self.assertIsNotNone(entry, rule)
            self.assertEqual(entry.location, f'{relative}:{method}')
            location = resolver.Resolve(resolver, entry.location, rule)
            self.assertRegex(location, '^' + re.escape(relative) + r':\d+$')
            # The catch inside that method records exactly this rule.
            self.assertIn(f'RecordRecovery("{rule}")', method_body(relative, method), rule)

    def test_transition_failures_are_counted_and_still_recover(self):
        self.lua.execute('''
          local t=_UITransitionLogic
          t.Recover=function(_,reason)table.insert(recovered,reason)end
          t.PreparePopup=function()error('prepare')end
          t:RequestPopup('OPEN_SHOP','')
          t.Generation,t.State,t.PendingAction=1,'FADING','OPEN_SHOP'
          t.TickFrame=function()error('tick')end
          t:Tick()
          t.RouteDispatched=false
          t.DispatchRoute=function()error('route')end
          t:DispatchPendingRoute()
          assert(waiters.RecoveryCounters['UI.SHELL.PREPARE']==1)
          assert(waiters.RecoveryCounters['UI.SHELL.TICK']==1)
          assert(waiters.RecoveryCounters['UI.SHELL.ROUTE']==1)
          assert(table.concat(recovered,',')=='PREPARATION_ERROR,TICK_ERROR,ROUTE_ERROR')
        ''')

    def test_reward_overlay_failures_are_counted_and_release_the_overlay(self):
        self.lua.execute('''
          local o=_RewardAcquireOverlayLogic
          local aborted={}
          o.AbortPresentation=function(_,phase)table.insert(aborted,phase)end
          _RewardAcquireCardPresenterLogic={BuildCards=function()error('cards')end}
          assert(o:ShowDelayed({},'TEST',0)==false)
          o.Active={};o.AdvancePresentation=function()error('frame')end
          o:OnUpdate(0.1)
          o.ApplyDimClick=function()error('input')end
          o:OnDimClicked()
          assert(waiters.RecoveryCounters['UI.REWARD_FX.BUILD']==1)
          assert(waiters.RecoveryCounters['UI.REWARD_FX.FRAME']==1)
          assert(waiters.RecoveryCounters['UI.REWARD_FX.INPUT']==1)
          assert(#aborted==2 and aborted[2]=='INPUT')
        ''')

    def test_a_failing_report_port_never_blocks_recovery(self):
        self.lua.execute('''
          waiters.ReportPort={allowRecovery=function()error('port')end}
          local t=_UITransitionLogic
          t.Recover=function(_,reason)table.insert(recovered,reason)end
          t.PreparePopup=function()error('prepare')end
          t:RequestPopup('OPEN_SHOP','')
          assert(recovered[1]=='PREPARATION_ERROR' and next(waiters.RecoveryCounters)==nil)
        ''')

    def test_rpc_queue_exception_records_a_server_event_with_its_location(self):
        body = method_body('Shared/Networking/GameRequestBridgeSupportLogic.mlua', 'RunQueuedRequest')
        catch = body[body.index('if not executed then'):]
        self.assertIn('ruleId = "RPC.APPLICATION.EXCEPTION"', catch)
        self.assertIn('failureLocation = "Shared/Networking/GameRequestBridgeSupportLogic.mlua:RunQueuedRequest"', catch)
        # Reporting is isolated and cannot skip the save barrier or queue cleanup that surround it.
        self.assertIn('port.exception({ eventType = "REQUEST_EXCEPTION",', catch)
        self.assertNotIn('_ResilienceReportLogic', catch)
        self.assertLess(catch.index('BlockUnsafeSaves'), catch.index('port.exception('))
        resolver = self.lua.globals()._ResilienceSourceLocationLogic
        self.assertRegex(resolver.Resolve(resolver, '', 'RPC.APPLICATION.EXCEPTION'),
                         r'^Shared/Networking/GameRequestBridgeSupportLogic\.mlua:\d+$')


if __name__ == '__main__':
    unittest.main()
