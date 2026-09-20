"""Regression for the exact authored CLAIMABLE -> actual ClaimAuto adapter.

Only the connected settlement probe is exercised here.  Native storage, Maker and
full-account bootstrap are not claimed; those remain external gates.
"""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_connected_settlement_probe as probe


class ConnectedSettlementRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.run_probe()

    def test_actual_claim_boundary_completes_without_synthetic_settlement(self):
        report = self.report
        self.assertEqual("OK", report["status"], report)
        self.assertFalse(report["nativeDataStorageExecuted"])
        self.assertFalse(report["operationalPassClaimed"])
        self.assertFalse(report["fullAccountCycleClaimed"])
        self.assertIn("actual ClaimAuto", report["scope"])
        self.assertTrue(report["receipts"]["settlementIdShapeValid"])
        self.assertEqual(64, len(report["receipts"]["settlementIdSha256"]))
        self.assertTrue(report["receipts"]["historyEntryPresent"])
        # The exact current 13-domain account is carried from the same finished live case.
        self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(report["before"]))
        self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(report["afterClaim"]))
        self.assertEqual(13, report["accountSource"]["completion"]["domainCount"])
        self.assertTrue(report["accountSource"]["completion"]["worker1FinishedSevenMatched"])
        for key in probe.ACCOUNT_DOMAINS:
            before, after = report["before"][key], report["afterClaim"][key]
            self.assertGreater(before["logicalBytes"], 0, key)
            self.assertGreater(before["storedBytes"], 0, key)
            self.assertGreater(after["logicalBytes"], 0, key)
            self.assertGreater(after["storedBytes"], 0, key)
            self.assertTrue(before["codecLogicalEqual"], key)
            self.assertTrue(after["codecLogicalEqual"], key)
            self.assertNotIn("logicalJson", before)
            self.assertNotIn("logicalJson", after)
        self.assertTrue(all(row["codecLogicalEqual"] for row in report["before"].values()))
        self.assertTrue(all(row["codecLogicalEqual"] for row in report["afterClaim"].values()))
        actual = report["_actualDomainPayloads"]
        for phase in ("before", "afterClaim", "retryAfter", "afterAck"):
            self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(actual[phase]), phase)
        for key in probe.ACCOUNT_DOMAINS:
            self.assertEqual(probe.sha(actual["before"][key]), report["before"][key]["logicalSha256"])
            self.assertEqual(probe.sha(actual["afterClaim"][key]), report["afterClaim"][key]["logicalSha256"])
        self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(report["storage"]["finalAccountStoredBytesByKey"]))
        self.assertTrue(report["storage"]["uniqueFinalKeyAggregation"])
        self.assertTrue(report["storage"]["hostSingleKeyPortExecuted"])
        self.assertTrue(report["sharedEndgameStorage"]["currentLoadExecuted"])
        self.assertTrue(report["sharedEndgameStorage"]["currentSaveExecuted"])
        self.assertTrue(report["operationalFlags"]["currentLogicExecuted"])
        self.assertGreater(report["operationalFlags"]["sharedStorageReads"], 0)
        self.assertTrue(report["operationalFlags"]["allReadsNativeShaped"])
        self.assertEqual("empty", report["operationalFlags"]["sharedStoreInputSource"])
        self.assertEqual(0, report["operationalFlags"]["sharedStorageWrites"])
        self.assertTrue(report["operationalFlags"]["allWritesNativeShaped"])
        self.assertEqual({}, report["_sharedStores"])
        self.assertFalse(report["archive"]["rawBodiesExposed"])
        self.assertTrue(report["factDrainExecuted"])
        durable = report["storage"]["durableInput"]
        self.assertEqual(13, durable["existingCount"] + durable["filledCount"])
        self.assertEqual(13, durable["existingCount"])
        self.assertEqual(0, durable["filledCount"])
        self.assertTrue(durable["all13LogicalVerified"])
        self.assertTrue(durable["existingRawPreserved"])
        self.assertTrue(durable["filledRawEqualsInitialStored"])
        self.assertEqual(set(probe.ACCOUNT_DOMAINS),
                         set(durable["existingPreserved"]) | set(durable["missingFilledFromInitialStored"]))
        for private_key in ("_dispatch", "_live", "_case", "_afterAckRecords", "_initialCorpus",
                            "_retainedArchive", "_retainedArchiveKey", "_sharedStores", "_successResponse"):
            self.assertIn(private_key, report)

        retained = report["_retainedArchive"]
        success_job = json.loads(actual["afterClaim"]["PendingJobs"])["jobs"][
            f"AUTO:{report['_live']['squadId']}"]
        self.assertEqual(report["_retainedArchiveKey"], success_job["snapshotStorageKey"])
        self.assertEqual(report["_retainedArchiveKey"], retained["storageKey"])
        self.assertEqual(success_job["jobId"], retained["explorationId"])
        self.assertEqual(success_job["result"]["report"], retained["report"])
        live_session = json.loads(report["_live"]["_session"])
        self.assertEqual(
            len(live_session.get("run", {}).get("autoBattleReplays", [])),
            len(retained.get("replay", {}).get("battleReplays", [])))

        public = probe.public(report)
        encoded = json.dumps(public, sort_keys=True)
        self.assertNotIn("_actualDomainPayloads", public)
        self.assertNotIn("_retainedArchive", public)
        self.assertNotIn("_retainedArchiveKey", public)
        self.assertNotIn("_sharedStores", public)
        self.assertNotIn("_successResponse", public)
        self.assertEqual(probe.sha(report["_successResponse"]["payloadJson"]), report["response"]["payloadSha256"])
        self.assertEqual(
            len(report["_successResponse"]["payloadJson"].encode("utf-8")), report["response"]["payloadBytes"])
        self.assertNotIn('"logicalJson"', encoded)
        self.assertNotIn('"payloadJson"', encoded)
        self.assertNotIn('"settlementId"', encoded)
        self.assertNotIn(str(report["_live"]["jobId"]), encoded)
        self.assertNotIn(str(report["_live"]["squadId"]), encoded)
        private_job = report["_live"]["_job"]
        self.assertNotIn(str(private_job.get("dispatchStorageKey", "__missing__")), encoded)
        self.assertNotIn(str(private_job.get("snapshotStorageKey", "__missing__")), encoded)

    def test_duplicate_claim_and_ack_are_idempotent(self):
        duplicate = self.report["duplicateClaim"]
        self.assertTrue(duplicate["executed"])
        self.assertTrue(duplicate["duplicate"])
        self.assertFalse(duplicate["mutated"])
        self.assertTrue(duplicate["rpcEnvelopeOmitsInternalDuplicate"])
        self.assertTrue(duplicate["payloadsUnchanged"])
        # A duplicate response may re-read the detached archive to project replay data,
        # but it must never create another durable write or payout.
        self.assertEqual(0, duplicate["storageWritesAdded"])
        ack = self.report["ack"]
        self.assertTrue(ack["ok"])
        self.assertTrue(ack["internalMutated"])
        self.assertTrue(ack["jobRemoved"])
        self.assertTrue(ack["duplicateOk"])
        self.assertFalse(ack["duplicateMutated"])
        self.assertTrue(ack["duplicatePayloadsUnchanged"])
        self.assertEqual(0, ack["duplicateStorageWritesAdded"])
        self.assertTrue(ack["duplicate"]["executed"])
        self.assertTrue(ack["duplicate"]["ok"])
        self.assertFalse(ack["duplicate"]["mutated"])

    def test_failed_owner_commit_reloads_exact_inputs_and_retry_matches_success(self):
        retry = self.report["failureRetry"]
        self.assertTrue(self.report["diagnosticsIncluded"])
        self.assertTrue(retry["executed"])
        self.assertFalse(retry["firstCode"] in ("", "OK"), retry)
        self.assertTrue(retry["firstPayloadsRestored"])
        self.assertTrue(retry["coldReloadAll13Exact"])
        self.assertTrue(retry["retryOk"])
        self.assertTrue(retry["retryResourcesEqualSuccess"])
        self.assertTrue(retry["retryInventoryEqualSuccess"])
        self.assertTrue(retry["retryResultEqualSuccess"])
        self.assertTrue(retry["retryAll13LogicalEqualSuccess"])
        self.assertEqual([], retry["logicalDifferenceDomains"])
        self.assertEqual([], retry["currentEpochOrPrivateArchiveLogicalDifferences"])
        self.assertTrue(retry["sameClientActionIdForSuccessFailureRetry"])
        self.assertEqual(0, retry["coldReadNativeGetCalls"])
        self.assertIn("excluded", retry["coldReadCostScope"])
        self.assertEqual(13, retry["completionDomainCount"])
        self.assertGreater(retry["failureStorage"]["calls"], 0)
        self.assertGreater(retry["failureStorage"]["writes"], 0)
        self.assertGreater(retry["coldRetryStorage"]["calls"], 0)
        self.assertGreater(retry["coldRetryStorage"]["writes"], 0)
        self.assertNotEqual(retry["failureStorage"]["events"], self.report["storage"]["events"])

    def test_supplied_finished_front_is_consumed_without_regeneration(self):
        corpus = self.report["_initialCorpus"]
        dispatch, live, case, produced = probe._capture_authored_finished(corpus=corpus)
        self.assertIs(produced, corpus)
        report = probe.measure_connected_settlement(
            corpus, supplied_front=(dispatch, live, case))
        self.assertEqual("OK", report["status"], report)
        self.assertEqual("supplied", report["frontSource"])
        self.assertIs(report["_dispatch"], dispatch)
        self.assertIs(report["_live"], live)
        self.assertIs(report["_case"], case)
        self.assertTrue(report["failureRetry"]["sameClientActionIdForSuccessFailureRetry"])
        self.assertTrue(report["failureRetry"]["retryAll13LogicalEqualSuccess"])

    def test_supplied_front_without_diagnostics_returns_normal_claim_ack_state(self):
        corpus = self.report["_initialCorpus"]
        dispatch, live, case, _ = probe._capture_authored_finished(corpus=corpus)
        report = probe.measure_connected_settlement(
            corpus, supplied_front=(dispatch, live, case), include_diagnostics=False)
        self.assertEqual("OK", report["status"], report)
        self.assertEqual("supplied", report["frontSource"])
        self.assertFalse(report["diagnosticsIncluded"])
        self.assertEqual({"executed": False}, report["failureRetry"])
        self.assertEqual({"executed": False}, report["duplicateClaim"])
        self.assertEqual({"executed": False}, report["ack"]["duplicate"])
        for fake_field in ("duplicateOk", "duplicateMutated", "duplicatePayloadsUnchanged",
                           "duplicateStorageCallsAdded", "duplicateStorageWritesAdded", "duplicateEvents"):
            self.assertNotIn(fake_field, report["ack"])
        self.assertIsNone(report["_actualDomainPayloads"]["retryAfter"])
        retained = report["_retainedArchive"]
        success_job = json.loads(report["_actualDomainPayloads"]["afterClaim"]["PendingJobs"])["jobs"][
            f"AUTO:{live['squadId']}"]
        self.assertEqual(success_job["snapshotStorageKey"], report["_retainedArchiveKey"])
        self.assertEqual(success_job["jobId"], retained["explorationId"])
        self.assertEqual(success_job["result"]["report"], retained["report"])
        self.assertIn(report["_retainedArchiveKey"], report["_afterAckRecords"])
        self.assertTrue(report["ack"]["jobRemoved"])
        self.assertEqual(
            report["_afterAckRecords"],
            {str(key): str(value) for key, value in case.lua.globals().cycleRecords.items()})
        normal = report["normalStorage"]
        self.assertEqual(normal["claimCalls"] + normal["ackCalls"], normal["calls"])
        self.assertEqual(["CONNECTED_SETTLEMENT_ACK", "CONNECTED_SETTLEMENT_CLAIM"], normal["phases"])
        self.assertEqual(normal["calls"], len(normal["events"]))
        self.assertEqual(
            {"CONNECTED_SETTLEMENT_ACK", "CONNECTED_SETTLEMENT_CLAIM"},
            {row.get("phase", "") for row in normal["events"]})
        phases = {row.get("phase", "") for row in probe._storage_events(case.lua.globals())}
        self.assertNotIn("CONNECTED_SETTLEMENT_DUPLICATE", phases)
        self.assertNotIn("CONNECTED_SETTLEMENT_ACK_DUPLICATE", phases)
        self.assertNotIn("CONNECTED_SETTLEMENT_FAILURE", phases)
        self.assertNotIn("CONNECTED_SETTLEMENT_COLD_RETRY", phases)

    def test_supplied_front_rejects_mismatched_account_before_claim(self):
        dispatch, live, case = self.report["_dispatch"], self.report["_live"], self.report["_case"]
        corpus = self.report["_initialCorpus"]
        other = {"_logical": dict(corpus["_logical"]), "_stored": dict(corpus["_stored"])}
        other["_logical"]["PlayerCore"] = other["_logical"]["PlayerCore"] + " "
        with self.assertRaisesRegex(ValueError, "differs from supplied_front pre-dispatch account"):
            probe.measure_connected_settlement(other, supplied_front=(dispatch, live, case))

    def test_probe_source_does_not_reuse_the_old_fake_settlement_fixture(self):
        source = (ROOT / "tools/msw/probes/credit_connected_settlement_probe.py").read_text(encoding="utf-8")
        self.assertNotIn("completeAtUtcMs=1234", source)
        self.assertNotIn("retainedBp=9000", source)
        self.assertNotIn("measure_connected_settlement(codec", source)
        self.assertNotIn("_apply_pre_dispatch_account_bridge", source)
        self.assertNotIn("_measure_account_bridged_dispatch", source)
        self.assertNotIn("authored.full_flow.measure_connected_dispatch =", source)
        self.assertIn("authored._measure_connected_dispatch", source)
        self.assertIn('"SharedEndgameStorageLogic": {"SaveUserJson", "LoadUserJson", "DeleteUserJson",', source)
        self.assertIn('"BuildSnapshotQueryPort", "QuerySnapshots"}', source)
        self.assertIn('"SharedEndgameStorageSupportLogic": {"SupportQuerySnapshots", "SupportQueryMakerSnapshots",', source)
        self.assertIn('"OperationalFlagLogic": None', source)
        self.assertIn("settlementGlobalStorage:GetAndWait", source)
        self.assertIn("local settlementActualArchive=_AutoSnapshotRetentionLogic.Archive", source)
        self.assertIn('row.get("phase") == "CONNECTED_SETTLEMENT_CLAIM"', source)
        self.assertIn("ClaimAuto", source)
        self.assertIn("PRE_DISPATCH_ACCOUNT_NOT_APPLIED", source)

    def test_malformed_or_partial_account_corpus_is_rejected_before_dispatch(self):
        with self.assertRaisesRegex(ValueError, "exact current 13 registered domains"):
            probe.measure_connected_settlement({
                "_logical": {"PendingJobs": "{}"},
                "_stored": {"PendingJobs": "{}"},
            })

    def test_missing_only_durable_fill_preserves_existing_bytes(self):
        case = self.report["_case"]
        g = case.lua.globals()
        original_records = {str(key): str(value) for key, value in g.cycleRecords.items()}
        before = self.report["_actualDomainPayloads"]["before"]
        initial_stored = self.report["_initialCorpus"]["_stored"]
        codec = probe.full_flow.CodecMeter()
        existing_domains = {"PendingJobs", "Resources"}
        existing = {domain: codec.encode(domain, before[domain]) for domain in existing_domains}
        g.cycleRecords = case.lua.table_from(existing)
        try:
            durable = probe._prepare_initial_durable(case, before, initial_stored, codec)
            self.assertEqual(existing_domains, set(durable["existingPreserved"]))
            self.assertEqual(set(probe.ACCOUNT_DOMAINS) - existing_domains,
                             set(durable["missingFilledFromInitialStored"]))
            self.assertEqual(2, durable["existingCount"])
            self.assertEqual(11, durable["filledCount"])
            for domain in existing_domains:
                self.assertEqual(existing[domain], str(g.cycleRecords[domain]))
            for domain in set(probe.ACCOUNT_DOMAINS) - existing_domains:
                self.assertEqual(initial_stored[domain], str(g.cycleRecords[domain]))
        finally:
            g.cycleRecords = case.lua.table_from(original_records)


if __name__ == "__main__":
    unittest.main(verbosity=2)
