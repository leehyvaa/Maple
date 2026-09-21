"""Structural checks for the hash-linked full-flow credit probe."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_full_flow_probe as probe


class CreditFullFlowRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.build_report(probe.DEFAULT_REPLAY)

    def test_partial_trace_never_claims_native_or_full_flow(self):
        report = self.report
        self.assertTrue(report["hostOnly"])
        self.assertFalse(report["makerExecuted"])
        self.assertFalse(report["nativeDataStorageExecuted"])
        self.assertFalse(report["composite"]["fullFlowComplete"])
        self.assertFalse(report["composite"]["accountContinuityProven"])
        self.assertTrue(report["composite"]["unknownOrExcludedCosts"])
        self.assertFalse(report["persistenceOwnershipCoverage"]["publishedAcquireReleasePriced"])
        self.assertFalse(report["persistenceOwnershipCoverage"]["migrationBackupGraphPriced"])

    def test_credit_model_and_overlap_replacement_are_preserved(self):
        report = self.report
        self.assertEqual(2, report["creditModel"]["TransactSetAndWaitSetMultiplier"])
        self.assertTrue(report["creditModel"]["groupsIndependent"])
        cycle = report["composite"]["replayCycleTotals"]
        overlap = report["composite"]["overlapRemoved"]
        additions = report["composite"]["measuredAdditions"]
        total = report["composite"]["compositeMeasuredTotals"]
        for group in probe.GROUPS:
            expected = (cycle[group] - overlap["dispatchSyntheticPhases"].get(group, 0)
                        - overlap["terminalOwnerRemovalPort"].get(group, 0)
                        + additions[group])
            self.assertEqual(expected, total[group], group)

    def test_checkpoint_receipts_and_duplicate_guards_are_measured(self):
        dispatch = self.report["dispatch"]["success"]
        checkpoint = dispatch["storage"]["initialCheckpoint"]
        self.assertGreaterEqual(checkpoint["chunkCount"], 1)
        self.assertLessEqual(checkpoint["chunkCount"], checkpoint["maxChunks"])
        self.assertTrue(dispatch["duplicatePrevented"])
        self.assertEqual(dispatch["duplicateStorageCountsBefore"],
                         dispatch["duplicateStorageCountsAfter"])
        self.assertTrue(self.report["settlement"]["duplicateAckPrevented"])
        self.assertTrue(self.report["settlement"]["terminalJobRemoved"])
        self.assertGreaterEqual(
            self.report["settlement"]["receipts"]["lastSettledAutoRunIdsCount"], 1)
        receipts = self.report["settlement"]["receipts"]
        self.assertTrue(receipts["loginAttendanceReceiptSurvived"])
        self.assertTrue(receipts["dispatchPendingOperationReceiptSurvived"])
        self.assertTrue(receipts["dispatchEnergyReceiptSurvived"])
        self.assertTrue(receipts["settlementRunReceiptPresent"])
        self.assertTrue(self.report["settlement"]["finalState"]["resourcesUnchangedFromDispatch"])

    def test_connected_domain_handoffs_use_exact_prior_outputs(self):
        handoffs = self.report["connectedHandoffs"]
        self.assertTrue(handoffs)
        self.assertTrue(all(row["exact"] for row in handoffs.values()))
        self.assertTrue(self.report["composite"]["connectedDomainHandoffsProven"])
        dispatch = self.report["dispatch"]["success"]
        settlement = self.report["settlement"]
        self.assertEqual(dispatch["finalPayloadSha256"]["PendingJobs"],
                         settlement["handoffInputs"]["PendingJobs"]["sha256"])
        self.assertEqual(dispatch["finalPayloadSha256"]["Resources"],
                         settlement["handoffInputs"]["Resources"]["sha256"])
        self.assertEqual(dispatch["finalPayloadSha256"]["carriedGameplayFactOutbox"],
                         settlement["handoffInputs"]["GameplayFactOutbox"]["sha256"])
        self.assertEqual(settlement["finalState"]["GameplayFactOutboxSha256"],
                         self.report["leave"]["input"]["logicalSha256"])

    def test_connected_pipeline_preserves_dispatch_job_and_storage_values(self):
        connected = self.report["connectedPipeline"]
        summary = connected["summary"]
        dispatch = connected["dispatch"]
        cycle = connected["cycle"]
        settlement = connected["settlement"]
        self.assertFalse(summary["fullFlowComplete"])
        self.assertFalse(summary["accountContinuityProven"])
        self.assertTrue(summary["sameJobIdProven"])
        self.assertTrue(summary["sameStoredValueHandoffsProven"])
        self.assertEqual(dispatch["jobId"], cycle["jobId"])
        self.assertEqual(cycle["jobId"], settlement["handoffInputs"]["jobId"])
        self.assertEqual(dispatch["handoff"]["PendingJobsSha256"],
                         cycle["handoffInputs"]["PendingJobs"]["sha256"])
        self.assertEqual(dispatch["handoff"]["ResourcesSha256"],
                         cycle["handoffInputs"]["Resources"]["sha256"])
        self.assertEqual(dispatch["handoff"]["checkpointLogicalSha256"],
                         cycle["handoffInputs"]["checkpointLogical"]["sha256"])
        self.assertEqual(cycle["final"]["PendingJobsSha256"],
                         settlement["handoffInputs"]["PendingJobs"]["sha256"])
        self.assertEqual(cycle["final"]["ResourcesSha256"],
                         settlement["handoffInputs"]["Resources"]["sha256"])
        self.assertEqual(cycle["final"]["sessionSha256"],
                         settlement["handoffInputs"]["session"]["sha256"])
        self.assertEqual(settlement["final"]["GameplayFactOutboxSha256"],
                         connected["leave"]["input"]["logicalSha256"])

    def test_connected_cycle_exercises_move_battle_ack_and_cold_reconnect(self):
        cycle = self.report["connectedPipeline"]["cycle"]
        commands = cycle["commands"]
        self.assertEqual(2, commands["moveVersion"])
        self.assertTrue(commands["battlePendingBattleId"].startswith(cycle["jobId"] + ":"))
        self.assertEqual("", commands["ackPendingBattleId"])
        self.assertEqual(4, commands["reconnectVersion"])
        self.assertEqual(2, cycle["final"]["sessionSteps"])
        self.assertEqual(1, cycle["final"]["acknowledgedBattles"])
        self.assertTrue(cycle["final"]["reconnectReloadedSameVersion"])
        bootstrap = cycle["bootstrapSubsetRead"]
        self.assertTrue(bootstrap["sameSnapshotValuesVerified"])
        self.assertTrue(bootstrap["hostPortOnly"])
        self.assertEqual(["PendingJobs", "Resources", "GameplayFactOutbox"], bootstrap["keys"])
        self.assertGreaterEqual(bootstrap["cost"]["Get"], 3)
        self.assertGreater(cycle["storage"]["byPhase"]["CONNECTED_RECONNECT"]["Get"], 0)

    def test_connected_settlement_keeps_missing_completion_paths_explicit(self):
        settlement = self.report["connectedPipeline"]["settlement"]
        boundary = settlement["portedCompletionBoundary"]
        self.assertFalse(boundary["rewardGenerationExecuted"])
        self.assertFalse(boundary["runHistoryExecuted"])
        self.assertTrue(settlement["receipts"]["settlementRunReceiptPresent"])
        self.assertTrue(settlement["receipts"]["loginAttendanceReceiptSurvived"])
        self.assertTrue(settlement["receipts"]["dispatchEnergyReceiptSurvived"])
        self.assertTrue(settlement["terminalJobRemoved"])
        self.assertTrue(settlement["duplicateAckPrevented"])
        self.assertTrue(settlement["checkpointCleanupRequestedForSameJob"])
        self.assertFalse(settlement["checkpointCleanupNativeIoExecuted"])
        self.assertFalse(settlement["characterMeta"]["connectedRosterMatchedFixtureCharacters"])

    def test_source_contract_hashes_cover_current_connected_writer_dependencies(self):
        required = {
            "accountLoginHooks", "gameplayFactOutbox", "liveAutoApplication",
            "autoSimulation", "headlessCombat", "cycleProbe", "frozenSessionFixture",
            "pendingJobComponent", "saveCoordinator", "dbManager", "unitOfWork",
            "domainRegistry", "payloadCodec", "sessionOwnership", "persistenceRecovery",
            "facilityJobApplication",
            "pendingJobSupport", "settlementApplication", "characterMeta",
            "checkpointStorage", "sharedStorage",
        }
        self.assertTrue(required.issubset(self.report["sourceContracts"]))
        for key in required:
            self.assertEqual(64, len(self.report["sourceContracts"][key]["sha256"]))

    def test_original_failure_and_leave_fallback_remain_fail_closed(self):
        login = self.report["login"]["originalFailure"]
        self.assertEqual("ATOMIC_COMMIT_UNCERTAIN", login["terminalReason"])
        self.assertFalse(login["requestReady"])
        self.assertTrue(login["dirtyForRetry"])
        dispatch = self.report["dispatch"]["originalFailure"]
        self.assertEqual("SAVE_FAILED", dispatch["code"])
        self.assertTrue(dispatch["rollbackPreservedPendingJobs"])
        self.assertTrue(dispatch["rollbackPreservedResources"])
        leave = self.report["leave"]
        self.assertEqual(0, leave["cleanCommittedPath"]["storageCalls"])
        self.assertEqual(1, leave["dirtyFallbackPath"]["storageCalls"])
        self.assertTrue(leave["cleanCommittedPath"]["closing"])
        self.assertFalse(leave["cleanCommittedPath"]["requestReadyAfterLeave"])
        self.assertFalse(leave["cleanCommittedPath"]["loadCompleteAfterLeave"])
        self.assertFalse(leave["cleanCommittedPath"]["loadSucceededAfterLeave"])
        self.assertTrue(leave["dirtyFallbackPath"]["payloadExact"])
        self.assertFalse(leave["dirtyFallbackPath"]["dirtyAfterLeave"])
        self.assertTrue(leave["dirtyFallbackPath"]["closing"])
        self.assertFalse(leave["dirtyFallbackPath"]["requestReadyAfterLeave"])
        self.assertFalse(leave["dirtyFallbackPath"]["loadCompleteAfterLeave"])
        self.assertFalse(leave["dirtyFallbackPath"]["loadSucceededAfterLeave"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
