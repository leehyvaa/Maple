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


def assert_public_field_boundary(value):
    """Inspect JSON members, not substrings in legitimate producer file paths."""
    forbidden = {"payloadJson", "logicalJson", "oldestId", "newestId", "jobId", "profileCode"}
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).startswith("_") or key in forbidden:
                raise AssertionError("public report contains a private/raw field: " + str(key))
            assert_public_field_boundary(child)
    elif isinstance(value, list):
        for child in value:
            assert_public_field_boundary(child)


class MaturePublicBoundaryRegression(unittest.TestCase):
    def test_member_guard_preserves_source_paths_and_rejects_nested_raw_fields(self):
        raw = {"_state": {"private": "value"}, "rows": [{"_base": {}, "count": 1}],
               "sourceHashes": {"tools/msw/tests/ui/operator_state_ownership_regression.py": "a" * 64}}
        public = probe.public(raw)
        assert_public_field_boundary(public)
        self.assertIn("_state", json.dumps(public))  # producer filename is not an account member
        self.assertIn("_state", raw)  # public() must not mutate the private report
        self.assertEqual([{"count": 1}], public["rows"])
        for key in ("_state", "_base", "_rows", "_anything", "payloadJson", "logicalJson",
                    "oldestId", "newestId", "jobId", "profileCode"):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                assert_public_field_boundary({"nested": [{key: "must-not-leak"}]})


class MatureCommandBudgetRegression(unittest.TestCase):
    def test_current_step_budget_adds_only_generated_replay_ack_allowance(self):
        budget = probe.authored._live_command_budget
        initial = {"steps": 0, "acknowledgedBattles": 0, "run": {"autoBattleReplays": []}}
        self.assertEqual(800, budget(800, initial, initial))
        current = {"steps": 192, "acknowledgedBattles": 2, "run": {"autoBattleReplays": [{}, {}, {}]}}
        self.assertEqual(803, budget(800, initial, current))
        resumed = {"steps": 799, "acknowledgedBattles": 2, "run": {"autoBattleReplays": [{}, {}, {}]}}
        self.assertEqual(2, budget(800, resumed, resumed))
        at_cap = {"steps": 800, "acknowledgedBattles": 0, "run": {"autoBattleReplays": []}}
        self.assertEqual(1, budget(800, at_cap, at_cap))
        self.assertEqual(97, budget(96, initial, {"run": {"autoBattleReplays": [{}]}}))
        with self.assertRaises(ValueError): budget(0, initial, initial)
        with self.assertRaises(AssertionError): budget(800, initial, {"acknowledgedBattles": 1})
        after = {**current, "acknowledgedBattles": 3}
        probe.authored._assert_live_ack_progress(current, after)
        with self.assertRaises(AssertionError): probe.authored._assert_live_ack_progress(current, current)
        with self.assertRaises(AssertionError):
            probe.authored._assert_live_ack_progress(current, {**after, "run": {"autoBattleReplays": [{}, {}, {}, {}]}})


class MatureHistoryBudgetRegression(unittest.TestCase):
    def test_actual_two_run_claim_observes_retention_without_changing_claim_or_ack(self):
        report = probe.build_report(strategy='FAST', target_runs=2)
        self.assertEqual(2, report['historyPolicy']['targetRuns'])
        self.assertEqual(1, len(report['continuation']))
        row = report['continuation'][0]
        self.assertEqual('OK', row['claimStatus'])
        self.assertTrue(row['ackJobRemoved'])
        self.assertTrue(row['history']['retentionWitnesses'])
        proof = row['history']['retentionWitnesses'][-1]
        self.assertEqual(row['history']['count'], proof['afterCount'])
        self.assertTrue(proof['newestRecordUnchanged'])
        self.assertTrue(proof['minimalOldestPrefix'])
        self.assertEqual([], report['changedInputsDuringRun'])

    def test_dual_limit_witness_rejects_excess_eviction_wrong_order_and_content_changes(self):
        sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
        from run_history_size_regression import RunHistorySizeRegression
        fixture = RunHistorySizeRegression()
        fixture.setUp()
        h = fixture.h
        h.lua.execute('''
            witnessInput=makeHistory(20,450)
            witnessInput.entries['settlement-1'].padding=''
            local base=#stored(_HttpService:JSONEncode(witnessInput))
            assert(base<historyDescriptor.maxBytes)
            witnessInput.entries['settlement-1'].padding=string.rep('x',historyDescriptor.maxBytes+1000-base)
            witnessBefore=_HttpService:JSONEncode(witnessInput)
            witnessAfter=history:BuildBoundedPayload(witnessInput)
        ''')
        before, after = str(h.lua.globals().witnessBefore), str(h.lua.globals().witnessAfter)
        proof = probe._history_retention_witness(h, before, after)
        self.assertGreater(proof['evictedCount'], 0)
        self.assertLess(proof['afterCount'], proof['countLimit'])
        self.assertLessEqual(proof['storedBytes'], proof['maxStoredBytes'])
        data = json.loads(after)
        ordered = sorted((key for key in data['entries'] if key != 'schemaVersion'),
                         key=lambda key: data['entries'][key]['sequence'])
        altered = json.loads(after)
        altered['entries'].pop(ordered[0])
        with self.assertRaisesRegex(AssertionError, 'non-minimal oldest prefix'):
            probe._history_retention_witness(h, before, json.dumps(altered))
        altered = json.loads(after)
        altered['entries'].pop(ordered[-1])
        with self.assertRaisesRegex(AssertionError, 'non-minimal oldest prefix'):
            probe._history_retention_witness(h, before, json.dumps(altered))
        altered = json.loads(after)
        altered['entries'][ordered[-1]]['reportFacts'][0]['text'] = 'changed'
        with self.assertRaisesRegex(AssertionError, 'non-minimal oldest prefix'):
            probe._history_retention_witness(h, before, json.dumps(altered))
        h.lua.execute('''
            witnessInput=makeHistory(21,1)
            witnessBefore=_HttpService:JSONEncode(witnessInput)
            witnessAfter=history:BuildBoundedPayload(witnessInput)
        ''')
        proof = probe._history_retention_witness(h, str(h.lua.globals().witnessBefore), str(h.lua.globals().witnessAfter))
        self.assertEqual(20, proof['afterCount'])
        self.assertEqual(1, proof['evictedCount'])


class MaturePhysicalAccountRegression(unittest.TestCase):
    def test_authored_loader_executes_rival_plunder_and_duplicate_guard(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        case = account['_case']
        case.lua.execute('''
            _ManualExplorationRivalPlunderPolicyLogic=nil
            _ManualExplorationActivitySupportLogic=nil
        ''')
        probe.authored._restore_authored_scheduler(case)
        case.lua.execute('''
            local policy=_ManualExplorationRivalPlunderPolicyLogic
            local summary=_ManualRewardSummaryDomainLogic
            local cargo=_ManualProgressionCargoSupportLogic
            local winner={partyId='P01',supply=0,maxSupply=100,
                recoveredResources=summary:CreateRecoveredResources(),
                recoveredItems=cargo:CreateRecoveredItems()}
            local loser={partyId='P02',supply=80,maxSupply=100,
                recoveredResources=summary:CreateRecoveredResources(),
                recoveredItems=cargo:CreateRecoveredItems()}
            loser.recoveredResources.low_mana_stone=40
            local run={seed=17,turn=4,elapsedTicks=80,parties={P01=winner,P02=loser}}
            assert(policy:EnsureRivalPlunderPolicy(run).ok)
            local battleKey=policy:BuildRivalPlunderBattleKey(run,winner,loser)
            local built=policy:BuildRivalPlunderPlan(run,winner,loser,battleKey)
            assert(built.ok)
            local plan=built.plan
            local result=_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,winner,loser,plan)
            assert(result.ok and not result.duplicate)
            assert(winner.supply==plan.supplyAmount and loser.supply==80-plan.supplyAmount)
            assert(winner.recoveredResources.low_mana_stone+loser.recoveredResources.low_mana_stone==40)
            assert(policy:IsRivalPlunderApplied(run,battleKey))
            local saved=_HttpService:JSONEncode(run)
            local repeated=_ManualExplorationActivityDomainLogic:ApplyRivalPlunderPlan(run,winner,loser,plan)
            assert(repeated.ok and repeated.duplicate)
            assert(_HttpService:JSONEncode(run)==saved)
            local altered=_AsyncSnapshotLogic:CopyValue(plan)
            altered.supplyAmount=altered.supplyAmount+1
            assert(not policy:ValidateRivalPlunderRetry(run,altered).ok)
        ''')

    def test_real_levelup_offers_are_resolved_saved_and_repeat_without_work(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        case = account['_case']
        probe.authored._restore_authored_scheduler(case)
        probe.authored._prepare_account_components(case,
            probe.authored._validate_pre_dispatch_account(account['_preDispatchAccount']))
        g = case.lua.globals()
        context = {'utcMs': int(g.DateTime.UtcNow.Elapsed),
                   'elapsedSeconds': float(g._UtilLogic.ElapsedSeconds),
                   'guidNamespace': 'd738413b-2a90-5a0d-a8e2-cd700f420f56', 'guidCounter': 500}
        probe.authored._install_connected_engine_context(case, context)
        probe._install_healing_application(case)
        probe.settlement_probe._extend(case, 'SettlementRewardPolicyLogic', None)
        case.lua.execute('''
            local characters=owner:GetComponent('script.CharacterDataComponent')
            local data=characters:CreateWorkingCopy()
            for _,row in ipairs(data.characters) do
                local required=0
                local cap=math.min(_CharacterProgressionRepositoryLogic:GetMaxLevel(),
                    _CharacterLifecycleCatalogLogic:GetLevelCap(row.promotion))
                for level=row.level,cap-1 do
                    required=required+_SettlementRewardPolicyLogic:RequiredExpForLevel(level)
                end
                assert(required > 0)
                local result=_SettlementRewardPolicyLogic:ApplyExperienceToCharacter(row,required,'mature-growth-input')
                assert(result.gainedLevels > 0 and row.pendingLevelUps.count > 0)
            end
            characters:ReplaceData(data)
            local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
            coordinator:MarkDomainDirty('Characters')
            assert(coordinator:SaveDirtyAndWait('MATURE_GROWTH_INPUT'))
        ''')
        result = probe._normal_growth_if_needed(case, context, 4)
        self.assertTrue(result['executed'])
        self.assertGreaterEqual(len(result['actions']), 3)
        self.assertTrue(any(row['operation'] == 'ResolveLevelUp' for row in result['actions']))
        self.assertTrue(any(row['operation'] in {'ResolveSkillChoice', 'RejectSkillChoice'}
                            for row in result['actions']))
        self.assertEqual(probe.full_flow.summarize_storage_events(result['_events']), result['storage'])
        characters = g.owner.GetComponent(g.owner, 'script.CharacterDataComponent')
        pending = g.owner.GetComponent(g.owner, 'script.PendingJobComponent')
        for row in json.loads(str(characters.PayloadJson))['characters']:
            self.assertEqual(0, row['pendingLevelUps']['count'])
            self.assertTrue(characters.GetEligibility(characters, row['characterId'], pending).ok)
        probe._state_from_case(case, context, account['_stores'])
        before = str(characters.PayloadJson)
        repeated = probe._normal_growth_if_needed(case, context, 4)
        self.assertFalse(repeated['executed'])
        self.assertEqual([], repeated['_events'])
        self.assertEqual(before, str(characters.PayloadJson))

    def test_all_injured_members_finish_natural_clinic_before_redispatch(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        case = account['_case']
        probe.authored._restore_authored_scheduler(case)
        probe.authored._prepare_account_components(case,
            probe.authored._validate_pre_dispatch_account(account['_preDispatchAccount']))
        g = case.lua.globals()
        context = {'utcMs': int(g.DateTime.UtcNow.Elapsed),
                   'elapsedSeconds': float(g._UtilLogic.ElapsedSeconds),
                   'guidNamespace': 'd738413b-2a90-5a0d-a8e2-cd700f420f56', 'guidCounter': 200}
        probe.authored._install_connected_engine_context(case, context)
        # All actual roster members are valid injured inputs. Treatment, clocks,
        # eligibility, transactions and durable decoding remain current product code.
        case.lua.execute('''
            local characters=owner:GetComponent('script.CharacterDataComponent')
            local data=characters:CreateWorkingCopy()
            for _,row in ipairs(data.characters) do
                row.injury={severity='HEAVY',healCompleteAtUtcMs=0}
            end
            characters:ReplaceData(data)
            local coordinator=owner:GetComponent('script.PlayerSaveCoordinatorComponent')
            coordinator:MarkDomainDirty('Characters')
            assert(coordinator:SaveDirtyAndWait('MATURE_MULTI_CLINIC_INPUT'))
        ''')
        result = probe._normal_heal_if_needed(case, context, 3)
        characters = g.owner.GetComponent(g.owner, 'script.CharacterDataComponent')
        pending = g.owner.GetComponent(g.owner, 'script.PendingJobComponent')
        rows = json.loads(str(characters.PayloadJson))['characters']
        self.assertGreater(len(rows), 1)
        for row in rows:
            self.assertEqual('NONE', row['injury']['severity'])
            self.assertTrue(characters.GetEligibility(characters, row['characterId'], pending).ok)
        self.assertEqual(len(rows), result['healedCount'])
        self.assertEqual(len(rows), len(result['patients']))
        self.assertEqual(len(rows), len({row['characterIdSha256'] for row in result['patients']}))
        self.assertTrue(all(row['naturalCompletion'] and row['injuryAfter'] == 'NONE'
                            for row in result['patients']))
        self.assertEqual(probe.full_flow.summarize_storage_events(result['_events']), result['storage'])
        probe._state_from_case(case, context, account['_stores'])
        repeated = probe._normal_heal_if_needed(case, context, 4)
        self.assertFalse(repeated['executed'])
        self.assertEqual([], repeated['_events'])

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
        witness = history["finalRetentionWitness"]
        self.assertEqual(witness["afterCount"], history["finalCount"])
        self.assertGreaterEqual(history["finalCount"], 1)
        self.assertLessEqual(history["finalCount"], current_limit)
        for row in self.report["continuation"]:
            self.assertTrue(row["history"]["retentionWitnesses"])
            for proof in row["history"]["retentionWitnesses"]:
                self.assertEqual(current_limit, proof["countLimit"])
                self.assertLessEqual(proof["storedBytes"], proof["maxStoredBytes"])
                self.assertEqual(proof["beforeCount"] - proof["evictedCount"], proof["afterCount"])
                self.assertTrue(proof["exactNewestSuffix"])
                self.assertTrue(proof["minimalOldestPrefix"])
                self.assertTrue(proof["newestRecordUnchanged"])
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
            self.assertEqual(healing["healedCount"], len(healing["patients"]))
            self.assertGreater(healing["healedCount"], 0)
            for patient in healing["patients"]:
                self.assertTrue(patient["naturalCompletion"])
                self.assertEqual("NONE", patient["injuryAfter"])
                self.assertEqual(64, len(patient["characterIdSha256"]))

    def test_final_leave_and_fresh_cold_bootstrap_preserve_all_domains(self) -> None:
        boundary = self.report["finalLeaveAndCold"]
        self.assertTrue(boundary["actualUserLeaveHandlerExecuted"])
        self.assertTrue(boundary["synchronousFlushSucceeded"])
        self.assertFalse(boundary["dirtyAfterLeave"])
        self.assertTrue(boundary["durableAll13DecodeEqualBeforeCold"])
        self.assertTrue(boundary["freshColdRequestReady"])
        self.assertTrue(boundary["freshColdPreHookAll13Equal"])

    def test_observed_growth_actions_and_storage_remain_in_continuation_costs(self) -> None:
        for row in self.report["_rows"]:
            growth = row["growth"]
            self.assertEqual(bool(growth["actions"]), growth["executed"])
            self.assertEqual(probe.full_flow.summarize_storage_events(growth["_events"]), growth["storage"])
            for action in growth["actions"]:
                self.assertIn(action["operation"], {"ResolveLevelUp", "ResolveSkillChoice", "RejectSkillChoice"})
                self.assertEqual(64, len(action["characterIdSha256"]))
                self.assertEqual(64, len(action["offerIdSha256"]))
            for group in probe.GROUPS:
                self.assertGreaterEqual(row["costs"][group], growth["storage"]["totals"].get(group, 0))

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
        assert_public_field_boundary(public)
        witnesses = self.report["_rawIdentityWitnesses"]
        identities = [witnesses["profile"], witnesses["firstHistoryId"], witnesses["baseJobId"],
                      *witnesses["historyIds"], *witnesses["retentionIds"]]
        for raw_identity in identities:
            if raw_identity:
                self.assertNotIn(raw_identity, serialized, "public report exposed a raw identity")
        self.assertEqual(64, len(public["sameProfileSha256"]))
        self.assertTrue(capacity.source_status(serialized)["currentSourceVerified"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
