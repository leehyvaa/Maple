"""Focused acknowledged auto archive retention regression."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))

import credit_full_flow_probe as probe


class ConnectedRetentionRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.build_actual_retention_report(strategy='FAST', max_commands=192)

    def test_normal_claim_ack_retains_only_known_reference_until_original_deadline(self):
        ordinary = self.report['ordinaryAccount']
        aged = self.report['agedAcknowledgedArchive']
        self.assertTrue(ordinary['authoredFinished'])
        self.assertEqual('OK', ordinary['claimStatus'])
        self.assertTrue(ordinary['ackJobRemoved'])
        self.assertTrue(ordinary['historyEntryPresent'])
        self.assertTrue(ordinary['retainedArchiveCaptured'])
        self.assertTrue(aged['retainedReferenceCapturedByAck'])
        self.assertTrue(aged['deadlinePreserved'])
        self.assertTrue(aged['preExpiryNormalGetExecuted'])
        self.assertTrue(aged['archiveBodyUnchangedUntilExpiry'])
        self.assertTrue(aged['archiveChunksUnchangedUntilExpiry'])
        self.assertEqual(0, aged['preExpiryDeleteAttempts'])
        self.assertEqual(aged['preExpiryAtUtcMs'] + 1, aged['cleanupAtUtcMs'])

    def test_aged_acknowledged_archive_normal_get_deletes_exact_expired_known_archive(self):
        aged = self.report['agedAcknowledgedArchive']
        self.assertEqual('FacilityJobApplicationLogic.GetAutoExploration', aged['normalAction'])
        self.assertTrue(aged['expiredReferenceRemoved'])
        self.assertTrue(aged['expiredArchiveDeleted'])
        self.assertTrue(aged['expiredArchiveChunksDeleted'])
        self.assertTrue(aged['summaryHistoryUnchanged'])
        self.assertEqual(1, aged['readCountForKnownKey'])
        self.assertEqual(1, aged['deleteCountForKnownKey'])
        if aged['archiveChunkCount']:
            self.assertEqual(1, aged['chunkDeleteCallCount'])
        self.assertGreater(aged['storage']['writes'], 0)

    def test_aged_cleanup_survives_leave_and_cold_bootstrap_with_hooks_separate(self):
        self.assertEqual(13, self.report['initialAccount']['domainCount'])
        self.assertFalse(self.report['initialAccount']['dirtyAfterLogin'])
        self.assertTrue(self.report['leave']['synchronousFlushSucceeded'])
        self.assertFalse(self.report['leave']['dirtyAfterLeave'])
        cold = self.report['fullColdBootstrap']
        self.assertTrue(cold['requestReady'])
        self.assertEqual(13, cold['domainCount'])
        self.assertTrue(cold['preHookAll13Exact'])
        self.assertEqual(4, cold['loginHookCount'])
        self.assertTrue(cold['postHookComparedSeparately'])
        self.assertEqual(13 - len(cold['postHookChangedDomains']), cold['postHookUnchangedDomainCount'])
        self.assertTrue(set(cold['postHookChangedDomains']).issubset(set(cold['postHookStoredChangedDomains'])))
        self.assertTrue(self.report['hostOnly'])
        self.assertFalse(self.report['nativeDataStorageExecuted'])
        self.assertFalse(self.report['operationalPassClaimed'])
        self.assertFalse(self.report['changedInputsDuringRun'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
