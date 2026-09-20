"""Focused actual auto-to-manual takeover regression."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))

import credit_full_flow_probe as probe


class ConnectedTakeoverRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.build_actual_takeover_report(strategy='BOSS', max_commands=192)

    def test_current_csv_generates_battle_and_actual_takeover_crosses_uow(self):
        row = self.report['takeover']
        self.assertTrue(row['generatedBattleObserved'])
        self.assertTrue(row['takeoverRequestedWhileBattlePending'])
        self.assertTrue(row['transferredFromAuto'])
        self.assertTrue(row['sameRunIdentity'])
        self.assertFalse(row['manualAutoMode'])
        self.assertFalse(row['manualLiveAuto'])
        self.assertTrue(row['autoJobRemoved'])
        self.assertTrue(row['allMemberLocksBoundToSameRun'])
        self.assertGreater(row['memberCount'], 0)
        self.assertEqual(13, row['domainCount'])
        self.assertIn('ActiveRun', row['changedDomains'])
        self.assertIn('Characters', row['changedDomains'])
        self.assertIn('PendingJobs', row['changedDomains'])
        self.assertGreater(row['storage']['totals']['Set'], 0)

    def test_takeover_survives_actual_leave_and_full_cold_bootstrap(self):
        self.assertTrue(self.report['leave']['actualUserLeaveHandlerExecuted'])
        self.assertTrue(self.report['leave']['synchronousFlushSucceeded'])
        self.assertFalse(self.report['leave']['dirtyAfterLeave'])
        cold = self.report['fullColdBootstrap']
        self.assertTrue(cold['requestReady'])
        self.assertEqual(13, cold['domainCount'])
        self.assertTrue(cold['all13BeforeAndAfterHooksEqual'])
        self.assertTrue(cold['storedDomainBytesUnchanged'])
        self.assertTrue(self.report['sameActiveRunOnColdBootstrap'])

    def test_takeover_trace_keeps_host_boundary_explicit(self):
        self.assertTrue(self.report['hostOnly'])
        self.assertFalse(self.report['nativeDataStorageExecuted'])
        self.assertFalse(self.report['operationalPassClaimed'])
        self.assertFalse(self.report['fullFlowComplete'])
        self.assertFalse(self.report['changedInputsDuringRun'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
