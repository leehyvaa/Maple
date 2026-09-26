"""Regression coverage for the same-account mature connected lifecycle trace."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_capacity_scenario as capacity
import credit_mature_account_probe as probe


class MaturePhysicalAccountRegression(unittest.TestCase):
    def test_healing_loader_executes_current_free_clinic_and_natural_completion(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        case = account['_case']
        probe.authored._restore_authored_scheduler(case)
        probe.authored._prepare_account_components(case,
            probe.authored._validate_pre_dispatch_account(account['_preDispatchAccount']))
        g = case.lua.globals()
        context = {'utcMs': int(g.DateTime.UtcNow.Elapsed),
                   'elapsedSeconds': float(g._UtilLogic.ElapsedSeconds),
                   'guidNamespace': 'd738413b-2a90-5a0d-a8e2-cd700f420f56', 'guidCounter': 100}
        probe.authored._install_connected_engine_context(case, context)
        # Valid authoritative pre-action injury input, not a replacement of the
        # clinic/reward/normalization logic or a mutation of a real Maker account.
        case.lua.execute('''
            local characters=owner:GetComponent('script.CharacterDataComponent')
            local data=characters:CreateWorkingCopy()
            data.characters[1].injury={severity='HEAVY',healCompleteAtUtcMs=0}
            characters:ReplaceData(data)
            local resources=owner:GetComponent('script.PlayerResourceComponent')
            local resourceData=resources:CreateWorkingCopy()
            resourceData.energy.current=0
            resourceData.energy.nextRechargeAtUtcMs=DateTime.UtcNow.Elapsed+1
            resources:ReplaceData(resourceData)
            local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
            coordinator:MarkDomainDirty('Characters')
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveDirtyAndWait('MATURE_CLINIC_INPUT'))
        ''')
        resources = g.owner.GetComponent(g.owner, 'script.PlayerResourceComponent')
        before = json.loads(str(resources.PayloadJson))
        result = probe._normal_heal_if_needed(case, context, 2)
        self.assertTrue(result['executed'])
        self.assertTrue(result['naturalCompletion'])
        self.assertTrue(result['clinicLoaderInstalled'])
        self.assertEqual('NONE', result['injuryAfter'])
        after = json.loads(str(resources.PayloadJson))
        self.assertEqual(before['gold'], after['gold'])
        self.assertEqual(before['wallet'], after['wallet'])
        coordinator = g.owner.GetComponent(g.owner, 'script.PlayerSaveCoordinatorComponent')
        self.assertFalse(coordinator.IsDirty(coordinator))
        raw_before_projection = str(resources.PayloadJson)
        projector = g._PlayerClientSnapshotProjectorLogic
        for snapshot in (projector.BuildJson(projector, g.owner, False),
                         projector.BuildScreenDataJson(projector, g.owner, 'RESOURCE_HUD')):
            projected = json.loads(str(snapshot))
            self.assertGreater(projected['energy']['current'], after['energy']['current'])
            self.assertEqual(raw_before_projection, str(resources.PayloadJson))
            self.assertFalse(coordinator.IsDirty(coordinator))
        durable = probe._state_from_case(case, context, account['_stores'])
        self.assertEqual(after, json.loads(durable['logical']['Resources']))

    def test_actual_bundle_members_preserve_all_domains_and_reject_missing_roots(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        physical = dict(account['_preDispatchAccount']['stored'])
        before = dict(physical)
        codec = probe.full_flow.CodecMeter()
        members = probe._stored_domains(physical, codec)
        self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(members))
        self.assertEqual(bootstrap._expand_profile_store(account['_case'], physical), members)
        decoded = {key: codec.decode(key, raw) for key, raw in members.items()}
        probe.full_flow._assert_all_domain_values(account['_preDispatchAccount']['logical'], decoded,
                                                  'mature physical regression')
        self.assertEqual(before, physical)
        self.assertEqual({key: len(raw.encode('utf-8')) for key, raw in members.items()},
                         probe._stored_bytes_by_domain(physical))
        # Archive/checkpoint keys are retained for reconnect but are not account
        # members. Missing account roots must still fail instead of defaulting.
        with_archive = dict(physical, **{'auto-snapshot:fixture': 'retained-archive'})
        self.assertEqual(members, probe._stored_domains(with_archive, codec))
        for root in ('League', 'PlayerCore'):
            with self.subTest(root=root):
                missing = dict(physical)
                missing.pop(root)
                with self.assertRaises(AssertionError):
                    probe._stored_domains(missing, codec)


class MatureConnectedAccountRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.report = probe.build_report(strategy="FAST")

    def test_same_account_continues_through_second_real_run(self) -> None:
        self.assertTrue(self.report["sameAccountContinuity"])
        self.assertTrue(self.report["sameGuidNamespace"])
        self.assertTrue(self.report["secondRunPositive"])
        self.assertGreaterEqual(len(self.report["continuation"]), 1)
        second = self.report["continuation"][0]
        self.assertEqual(2, second["runNumber"])
        self.assertEqual("OK", second["claimStatus"])
        self.assertTrue(second["ackJobRemoved"])
        self.assertTrue(second["requestActionIdsUniquePerRun"])
        self.assertGreater(second["commandCount"], 0)

    def test_history_reaches_current_csv_cap_plus_one_and_evicts_oldest(self) -> None:
        history = self.report["historyPolicy"]
        current_limit = probe._history_limit_from_current_csv()
        self.assertEqual(current_limit, history["currentCsvMaxEntries"])
        self.assertEqual(current_limit + 1, history["targetRuns"])
        self.assertEqual(1, history["baseCount"])
        self.assertEqual(current_limit, history["finalCount"])
        self.assertGreaterEqual(history["finalNextSequence"], current_limit + 1)
        self.assertTrue(history["oldestBaseEntryEvictedAtCapPlusOne"])
        self.assertTrue(self.report["historyCapPlusOneComplete"])

    def test_coverage_is_limited_to_history_cap_continuation(self) -> None:
        self.assertEqual("HISTORY_CAP_CONTINUATION", self.report["maturityCoverage"])
        self.assertTrue(self.report["notCoveredAdvancedInventoryRoster"])
        self.assertNotIn("HIGHLY_MATURE", json.dumps(probe.public(self.report), sort_keys=True))

    def test_actual_source_account_shape_is_non_identifying_and_final_bytes_cover_all_domains(self) -> None:
        shape = self.report["sourceAccountShape"]
        required = {
            "characterCount", "accountLevel", "characterLevelSum", "equipmentEntryCount",
            "generalSkillSlotPossessionCount", "uniqueSkillPossessionCount", "skillPossessionCount",
            "historyEntryCount", "retainedDetailReferenceCount",
        }
        for side in ("before", "after"):
            self.assertEqual(required, set(shape[side]))
            self.assertTrue(all(isinstance(value, int) for value in shape[side].values()))
            self.assertTrue(all(value >= 0 for value in shape[side].values()))
        final_bytes = shape["finalStoredBytesByDomain"]
        self.assertEqual(set(probe.ACCOUNT_DOMAINS), set(final_bytes))
        self.assertEqual(13, len(final_bytes))
        self.assertTrue(all(isinstance(value, int) and value > 0 for value in final_bytes.values()))

    def test_observed_activity_reports_zero_values_without_maturity_inference(self) -> None:
        activity = self.report["observedActivity"]
        self.assertEqual(self.report["historyPolicy"]["targetRuns"], activity["actualRunCount"])
        self.assertIsInstance(activity["battleReplayCount"], int)
        self.assertIsInstance(activity["battleReplayAckCount"], int)
        self.assertIsInstance(activity["settlementAckCount"], int)
        for group in ("rewardChange", "growthChange"):
            self.assertTrue(all(isinstance(value, int) for value in activity[group].values()))

    def test_energy_wait_uses_source_refresh_before_each_later_dispatch(self) -> None:
        current_cost = probe._resource_number_from_current_csv("ENERGY_COST_PER_EXPEDITION")
        for row in self.report["continuation"]:
            self.assertGreaterEqual(row["waitedMs"], 3600 * 1000)
            self.assertEqual(current_cost, row["currentCatalogEntryEnergyCost"])
            self.assertGreaterEqual(row["energy"]["beforeDispatch"]["current"], current_cost)
            refresh = row["energyRefresh"]
            self.assertTrue(refresh["executedInsideActualDispatch"])
            self.assertEqual("FacilityJobApplicationLogic.StartAutoExploration", refresh["persistenceBoundary"])

    def test_any_observed_injury_is_healed_through_natural_source_action(self) -> None:
        self.assertTrue(all(row["healing"].get("clinicLoaderInstalled")
                            for row in self.report["continuation"]))
        executed = [row["healing"] for row in self.report["continuation"]
                    if row["healing"].get("executed")]
        for healing in executed:
            self.assertTrue(healing["naturalCompletion"])
            self.assertEqual("NONE", healing["injuryAfter"])
            self.assertEqual(64, len(healing["characterIdSha256"]))

    def test_final_leave_and_fresh_cold_bootstrap_preserve_all_domains(self) -> None:
        boundary = self.report["finalLeaveAndCold"]
        self.assertTrue(boundary["actualUserLeaveHandlerExecuted"])
        self.assertTrue(boundary["synchronousFlushSucceeded"])
        self.assertFalse(boundary["dirtyAfterLeave"])
        self.assertTrue(boundary["durableAll13DecodeEqualBeforeCold"])
        self.assertTrue(boundary["freshColdRequestReady"])
        self.assertTrue(boundary["freshColdPreHookAll13Equal"])

    def test_ack_retention_reference_expires_via_later_normal_dispatch(self) -> None:
        retention = self.report["retention"]
        self.assertTrue(retention["baseAckReferencePresent"])
        self.assertTrue(retention["cleanupTriggeredByNormalDispatch"])
        self.assertTrue(retention["baseArchiveDeletedAfterOriginalDeadline"])
        self.assertTrue(retention["baseReferenceRemovedAfterOriginalDeadline"])

    def test_host_trace_does_not_claim_native_billing_or_operational_acceptance(self) -> None:
        self.assertTrue(self.report["hostOnly"])
        self.assertFalse(self.report["nativeDataStorageExecuted"])
        self.assertFalse(self.report["operationalPassClaimed"])
        self.assertFalse(self.report["fullFlowComplete"])
        self.assertFalse(self.report["creditModel"]["nativeBillingClaimed"])
        for group in ("Get", "Set", "Delete", "ListSorted"):
            self.assertGreaterEqual(self.report["observedContinuationCosts"][group], 0)

    def test_public_report_contains_no_private_account_or_raw_payloads(self) -> None:
        public = probe.public(self.report)
        serialized = json.dumps(public, sort_keys=True)
        for forbidden in ("_state", "_base", "_rows", "payloadJson", "logicalJson"):
            self.assertNotIn(forbidden, serialized)
        for raw_identity_field in ('"oldestId"', '"newestId"', '"jobId"', '"profileCode"'):
            self.assertNotIn(raw_identity_field, serialized)
        self.assertEqual(64, len(public["sameProfileSha256"]))
        self.assertTrue(capacity.source_status(serialized)["currentSourceVerified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
