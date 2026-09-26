"""Regression checks for the authored connected exploration credit probe."""
from __future__ import annotations

import json
import sys
import unittest
from functools import cached_property
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))

import credit_authored_exploration_flow_probe as probe
import credit_capacity_scenario as capacity


class CreditAuthoredExplorationFlowRegression(unittest.TestCase):
    @cached_property
    def report(self):
        # Pure schema/normalization cases do not execute an unrelated live run.
        return probe.run_probe()

    def test_connected_dispatch_reaches_authored_live_claimable(self):
        live = self.report["live"]
        self.assertEqual("CLAIMABLE", live["final"]["state"])
        self.assertTrue(live["final"]["finished"])
        self.assertGreater(live["commands"]["count"], 0)
        self.assertGreater(live["commands"]["steps"], 0)
        self.assertGreater(live["commands"]["battleReplayCount"], 0)
        self.assertEqual(live["commands"]["battleReplayCount"], live["commands"]["ackCount"])
        self.assertTrue(all(row["stateAfter"] in {"RUNNING", "CLAIMABLE"}
                            for row in live["commands"]["transitions"]))

    def test_every_live_command_consumes_the_exact_prior_persisted_output(self):
        handoff = self.report["live"]["handoff"]
        self.assertTrue(handoff["firstCommandConsumedExactDispatchPending"])
        self.assertTrue(handoff["allCommandInputsMatchPriorOutputs"])
        transitions = self.report["live"]["commands"]["transitions"]
        for previous, current in zip(transitions, transitions[1:]):
            self.assertEqual(previous["outputPendingSha256"], current["inputPendingSha256"])
        self.assertEqual(self.report["dispatch"]["jobId"], self.report["live"]["jobId"])
        self.assertEqual(self.report["dispatch"]["squadId"], self.report["live"]["squadId"])

    def test_storage_groups_include_checkpoint_writes_and_keep_cleanup_visible(self):
        storage = self.report["live"]["storage"]
        self.assertGreater(storage["totals"]["Get"], 0)
        self.assertGreater(storage["totals"]["Set"], 0)
        self.assertGreater(storage["checkpointKeysSet"], 0)
        self.assertGreaterEqual(storage["checkpointKeysDeleted"], 0)
        self.assertGreaterEqual(storage["replayKeysSet"], 0)
        self.assertGreaterEqual(storage["replayKeysDeleted"], 0)
        self.assertIn("AUTHORED_STEP", storage["byPhase"])

    def test_same_dispatch_snapshot_keeps_legacy_and_inline_gameplay_identical(self):
        comparison = self.report["comparison"]
        self.assertTrue(comparison["sameStartingSnapshot"]["exactSamePrivateInputsReused"])
        self.assertTrue(all(comparison["equalBehavior"].values()))
        legacy = comparison["legacy"]
        inline = comparison["inline"]
        self.assertEqual(legacy["commands"]["count"], inline["commands"]["count"])
        self.assertEqual(legacy["commands"]["ackCount"], inline["commands"]["ackCount"])
        self.assertEqual(legacy["final"]["logicalSessionSha256"], inline["final"]["logicalSessionSha256"])
        self.assertEqual(legacy["final"]["determinismSha256"], inline["final"]["determinismSha256"])
        self.assertEqual(legacy["coldReconnect"]["nextAction"], inline["coldReconnect"]["nextAction"])
        self.assertEqual(legacy["settlementBoundary"], inline["settlementBoundary"])

    def test_cold_reconnect_reads_persisted_owner_and_preserves_claimable_boundary(self):
        for mode in ("legacy", "inline"):
            with self.subTest(mode=mode):
                live = self.report["comparison"][mode]
                reconnect = live["coldReconnect"]
                self.assertTrue(reconnect["persistedPendingRead"])
                self.assertTrue(reconnect["cacheDiscarded"])
                self.assertTrue(reconnect["pendingUnchanged"])
                self.assertTrue(reconnect["jobIdSame"])
                self.assertTrue(reconnect["versionSame"])
                self.assertTrue(reconnect["logicalSessionSame"])
                self.assertEqual("CLAIMABLE", live["settlementBoundary"]["readyState"])

    def test_inline_cost_is_compared_as_an_alternative_without_double_counting_dispatch(self):
        accounting = self.report["comparison"]["costAccounting"]
        self.assertGreater(accounting["commonDispatch"]["Set"], 0)
        self.assertLessEqual(accounting["inlineLiveThroughColdReconnect"]["Set"],
                             accounting["legacyLiveThroughColdReconnect"]["Set"])
        self.assertLessEqual(accounting["inlineLiveThroughColdReconnect"]["Delete"],
                             accounting["legacyLiveThroughColdReconnect"]["Delete"])
        self.assertIn("must not be summed", accounting["rule"])
        self.assertFalse(self.report["fullFlowComplete"])
        self.assertTrue(any("settlement reward generation" in row for row in self.report["excludedCosts"]))

    def test_current_source_manifest_covers_added_and_deleted_producers(self):
        self.assertEqual(capacity.PRODUCER_MANIFEST_KIND, self.report["producerManifestKind"])
        self.assertGreater(len(self.report["sourceHashes"]), 0)
        self.assertEqual([], self.report["changedInputsDuringRun"])
        current = capacity.producer_hashes()
        self.assertEqual(set(current), set(self.report["sourceHashes"]))
        self.assertEqual(current, self.report["sourceHashes"])

    def test_private_adapter_boundary_keeps_actual_claimable_values_out_of_public_report(self):
        inline = self.report["_inline"]
        self.assertEqual("CLAIMABLE", inline["_job"]["state"])
        self.assertEqual(inline["_job"]["result"], inline["_result"])
        self.assertIsInstance(inline["_resources"], str)
        self.assertIsInstance(inline["_session"], str)
        self.assertIsNone(inline["_characters"])
        public = probe._public_report(self.report)
        self.assertNotIn("_inline", public)
        self.assertNotIn("_legacy", public)
        self.assertNotIn("_dispatch", public)
        self.assertFalse(public["comparison"]["settlementAdapterCoverage"]["matchingCharactersBlobAvailable"])

    def test_logical_session_preserves_generic_empty_and_nested_physical_named_values(self):
        source = {
            "battleReplayCheckpoint": {"prefix": "root-physical-tail"},
            "battleReplaySegments": [{"reference": {"prefix": "root-physical-segment"}}],
            "savedBattleReplayCount": 2,
            "emptyListMustSurvive": [],
            "emptyObjectMustSurvive": {},
            "nested": {
                "emptyListMustSurvive": [],
                "battleReplayCheckpoint": {"prefix": "logical-user-value"},
                "monsterDropSources": {"user": "logical"},
                "deeper": {
                    "battleReplaySegments": [{"reference": {"prefix": "logical-user-segment"}}],
                    "savedBattleReplayCount": 99,
                    "emptyObjectMustSurvive": {},
                },
            },
            "trace": {
                "traceKind": "AUTO_DECISION",
                "topCandidates": {},
                "selectedComponents": {},
            },
            "battle": {
                "winner": "PARTY", "endTick": 1, "monsterDefeated": 0,
                "defeatedMonsterIds": {},
            },
            "run": {"parties": {"P01": {"monsterDropSources": {}}}},
        }
        logical = probe._logical_session(source)
        self.assertEqual([], logical["emptyListMustSurvive"])
        self.assertEqual({}, logical["emptyObjectMustSurvive"])
        self.assertEqual([], logical["nested"]["emptyListMustSurvive"])
        self.assertEqual({}, logical["nested"]["deeper"]["emptyObjectMustSurvive"])
        self.assertNotIn("battleReplayCheckpoint", logical)
        self.assertNotIn("battleReplaySegments", logical)
        self.assertNotIn("savedBattleReplayCount", logical)
        self.assertEqual({"prefix": "logical-user-value"}, logical["nested"]["battleReplayCheckpoint"])
        self.assertEqual([{"reference": {"prefix": "logical-user-segment"}}],
                         logical["nested"]["deeper"]["battleReplaySegments"])
        self.assertEqual(99, logical["nested"]["deeper"]["savedBattleReplayCount"])
        self.assertEqual({"user": "logical"}, logical["nested"]["monsterDropSources"])
        self.assertEqual([], logical["trace"]["topCandidates"])
        self.assertEqual([], logical["trace"]["selectedComponents"])
        self.assertEqual([], logical["battle"]["defeatedMonsterIds"])
        self.assertEqual([], logical["run"]["parties"]["P01"]["monsterDropSources"])

    def test_pre_dispatch_account_helper_stages_exact_values_without_partial_hydration(self):
        staged = probe._validate_pre_dispatch_account({
            "logical": {"PendingJobs": '{"schemaVersion":1}', "Resources": '{"schemaVersion":4}'},
            "stored": {"PendingJobs": "stored-pending", "Resources": "stored-resources"},
        })
        self.assertEqual('{"schemaVersion":1}', staged["logical"]["PendingJobs"])
        self.assertEqual("stored-resources", staged["stored"]["Resources"])
        with self.assertRaises(ValueError):
            probe._validate_pre_dispatch_account({"logical": {"PendingJobs": "{}"}, "stored": {}})
        with self.assertRaises(ValueError):
            probe._validate_pre_dispatch_account({"logical": {"PendingJobs": "not-json"},
                                                  "stored": {"PendingJobs": "stored"}})

    def test_probe_does_not_override_the_scheduler_or_claim_native_pass(self):
        source = (ROOT / "tools/msw/probes/credit_authored_exploration_flow_probe.py").read_text(encoding="utf-8")
        self.assertNotIn("SimulateFrozenSnapshotStep=function", source.replace(" ", ""))
        self.assertNotIn("state='CLAIMABLE'", source.replace(" ", ""))
        self.assertNotIn('state="CLAIMABLE"', source.replace(" ", ""))
        self.assertNotIn("GetEncounterForRun=function", source.replace(" ", ""))
        self.assertNotIn("_AutoExplorationDecisionLogic.GetSurvivalAdjustment=function", source.replace(" ", ""))
        self.assertIn("full_flow.dispatch_fixture.AutoStartSchemaRetryRegression", source)
        self.assertFalse(self.report["operationalPassClaimed"])
        self.assertFalse(self.report["nativeLoadExecuted"])
        self.assertFalse(self.report["live"]["operationalPassClaimed"])
        self.assertFalse(self.report["live"]["nativeLoadExecuted"])


class CreditAuthoredLogicalSessionRegression(unittest.TestCase):
    def test_event_operation_empty_defaults_do_not_hide_receipts_or_changed_operations(self):
        def session(extra):
            return {"run": {"eventHistory": {"rows": [{"schemaVersion": 1, "eventId": "E", **extra}]}}}
        absent = probe._logical_session(session({}))
        self.assertEqual(absent, probe._logical_session(session({"appliedOps": {}})))
        self.assertEqual(absent, probe._logical_session(session({"appliedOps": []})))
        live = probe._logical_session(session({"appliedOps": ["SUPPLY_FLAT"]}))
        self.assertNotEqual(absent, live)
        self.assertNotEqual(live, probe._logical_session(session({"appliedOps": ["RESOURCE_FLAT"]})))
        for path in ('Resources', 'PendingJobs', 'nested'):
            self.assertNotEqual(probe._logical_session({path: {"appliedOps": {}}}),
                                probe._logical_session({path: {}}))
            self.assertNotEqual(probe._logical_session({path: {"appliedOps": {"receipt": True}}}),
                                probe._logical_session({path: {"appliedOps": {}}}))
        self.assertNotEqual(absent, probe._logical_session(session({"unknownEmpty": {}})))
        self.assertNotEqual(absent, probe._logical_session(session({"appliedOps": None})))

    def test_actual_event_operation_restores_empty_sequence_after_storage_sanitization(self):
        h = probe.full_flow.create_harness()
        h.load_class("MasterDataValueLogic", {"CopyJsonSafe"})
        h.load_class("DungeonEventLogic", {"ApplyCanonicalOperation", "SupportApplyCanonicalResourceOp"})
        h.load_class("ExplorationResourceDeltaDomainLogic")
        h.lua.execute('''
            local before={schemaVersion=1,eventId='E',appliedOps={}}
            local stored=_MasterDataValueLogic:CopyJsonSafe(before)
            assert(before.appliedOps~=nil and stored.appliedOps==nil)
            local a={supply=4,maxSupply=20};local b={supply=4,maxSupply=20}
            local op={op='SUPPLY_FLAT',value=3}
            _DungeonEventLogic:ApplyCanonicalOperation({},a,{},op,before,'case')
            _DungeonEventLogic:ApplyCanonicalOperation({},b,{},op,stored,'case')
            assert(a.supply==7 and b.supply==7)
            assert(#before.appliedOps==1 and #stored.appliedOps==1)
            assert(before.appliedOps[1]=='SUPPLY_FLAT' and stored.appliedOps[1]=='SUPPLY_FLAT')
            local live=_MasterDataValueLogic:CopyJsonSafe(stored)
            assert(#live.appliedOps==1 and live.appliedOps[1]=='SUPPLY_FLAT')
        ''')

    def test_physical_account_bridge_expands_actual_bundles_and_rejects_missing_or_extra_roots(self):
        import credit_connected_bootstrap_probe as bootstrap
        account = bootstrap.run_dispatch_handoff_scenario()
        physical = account["_preDispatchAccount"]
        staged = probe._validate_pre_dispatch_account(physical)
        self.assertEqual(13, len(staged["stored"]))
        self.assertEqual(10, len(physical["stored"]))
        self.assertEqual(physical["logical"], staged["logical"])
        self.assertEqual(bootstrap._expand_profile_store(account["_case"], physical["stored"]),
                         staged["stored"])
        for kind in ("missing", "extra"):
            with self.subTest(kind=kind):
                bad = dict(physical["stored"])
                if kind == "missing":
                    bad.pop("League")
                else:
                    bad["unknown-root"] = "{}"
                with self.assertRaises(ValueError):
                    probe._validate_pre_dispatch_account({"logical": physical["logical"], "stored": bad})

    def test_optional_mobility_empty_matches_absence_but_live_effects_and_other_paths_remain_exact(self):
        def session(party):
            return {"run": {"parties": {"P01": party}}}

        absent = probe._logical_session(session({}))
        self.assertEqual(absent, probe._logical_session(session({"mobilityEffects": {}})))
        self.assertEqual(absent, probe._logical_session(session({"mobilityEffects": []})))
        effect = {"amount": 3, "expiresTick": 8}
        live = probe._logical_session(session({"mobilityEffects": [effect]}))
        self.assertNotEqual(absent, live)
        self.assertEqual([effect], live["run"]["parties"]["P01"]["mobilityEffects"])
        changed = probe._logical_session(session({"mobilityEffects": [{"amount": 4, "expiresTick": 8}]}))
        self.assertNotEqual(live, changed)
        self.assertNotEqual(probe._logical_session({"nested": {"mobilityEffects": {}}}),
                            probe._logical_session({"nested": {}}))
        self.assertNotEqual(probe._logical_session(session({"unknownEmpty": {}})), absent)

    def test_actual_storage_sanitizer_and_mobility_reader_agree_on_empty_and_live_effects(self):
        h = probe.full_flow.create_harness()
        h.load_class("MasterDataValueLogic", {"CopyJsonSafe"})
        h.load_class("ExplorationResourceDeltaDomainLogic", {"GetMobilityBonus"})
        h.lua.execute('''
            local empty={partyId='P01',mobilityEffects={}}
            local stored=_MasterDataValueLogic:CopyJsonSafe(empty)
            assert(empty.mobilityEffects~=nil and stored.mobilityEffects==nil)
            assert(_ExplorationResourceDeltaDomainLogic:GetMobilityBonus(empty)==0)
            assert(_ExplorationResourceDeltaDomainLogic:GetMobilityBonus(stored)==0)
            local live={partyId='P01',mobilityEffects={{amount=3,expiresTick=8}}}
            local roundtrip=_MasterDataValueLogic:CopyJsonSafe(live)
            assert(#roundtrip.mobilityEffects==1 and roundtrip.mobilityEffects[1].expiresTick==8)
            assert(_ExplorationResourceDeltaDomainLogic:GetMobilityBonus(roundtrip)==3)
        ''')


class CreditAuthoredExplorationFullAccountBridgeRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = probe.run_full_account_bridge()

    def test_actual_account_bridge_finishes_same_job_and_exports_exact_settlement_inputs(self):
        report = self.report
        inline = report["_inline"]
        self.assertEqual("BOSS", report["strategy"])
        self.assertTrue(report["dispatch"]["preDispatchAccountApplied"])
        self.assertTrue(report["dispatch"]["preDispatchAccountBridge"]["preDispatchAllDomainsExact"])
        self.assertEqual(13, report["dispatch"]["preDispatchAccountBridge"]["preDispatchDomainCount"])
        self.assertEqual("CLAIMABLE", inline["final"]["state"])
        self.assertTrue(inline["final"]["finished"])
        g = inline["_case"].lua.globals()
        policy = g._AutoExplorationPolicyCatalogLogic
        step_limit = int(policy.GetInteger(policy, "AUTO_MAX_STEPS"))
        self.assertGreater(inline["commands"]["steps"], 0)
        self.assertLessEqual(inline["commands"]["steps"], step_limit)
        if inline["commands"]["steps"] == step_limit:
            # User-approved current cap contract: terminal poll is a no-op;
            # settlement/reconnect/identity checks below remain unchanged.
            def writes():
                return sum('Set' in str(row.method) or 'Delete' in str(row.method)
                           for _, row in g.cycleIo.items())
            before_writes = writes()
            polled, before_pending, after_pending = g.authoredCall("AUTO_STEP", "", "cap-poll-regression")
            self.assertTrue(polled.ok, polled.code)
            self.assertEqual(str(before_pending), str(after_pending))
            self.assertEqual(before_writes, writes())
            self.assertEqual(step_limit, int(g.authoredSession().steps))
        self.assertEqual(13, report["handoff"]["domainCount"])
        self.assertEqual(7, report["handoff"]["settlementDomainCount"])
        self.assertEqual(13, len(report["_actualDomainPayloads"]))
        self.assertEqual(7, len(report["_settlementDomains"]))
        self.assertEqual(set(report["_settlementDomains"]), {
            "PlayerCore", "Characters", "Resources", "Inventory",
            "PendingJobs", "RunHistory", "GameplayFactOutbox",
        })
        job = report["_job"]
        session = json.loads(report["_session"])
        pending = json.loads(report["_actualDomainPayloads"]["PendingJobs"])
        self.assertEqual(report["dispatch"]["jobId"], job["jobId"])
        self.assertEqual(job["jobId"], session["jobId"])
        self.assertEqual(job["jobId"], session["run"]["runId"])
        self.assertEqual(job, pending["jobs"]["AUTO:" + report["dispatch"]["squadId"]])
        self.assertEqual(job["result"], report["_result"])
        for domain, raw in report["_settlementDomains"].items():
            self.assertEqual(raw, report["_actualDomainPayloads"][domain])
        squad_payload = json.loads(report["_actualDomainPayloads"]["Squads"])
        active = next(row for row in squad_payload["squads"]
                      if row["squadId"] == squad_payload["activeSquadId"])
        self.assertEqual(squad_payload["activeSquadId"], report["dispatch"]["squadId"])
        self.assertEqual(active["memberIds"], inline["accountBridge"]["memberIds"])
        self.assertEqual(active["memberIds"], job["snapshot"]["memberIds"])

    def test_actual_account_current_external_and_inline_are_behaviorally_equal(self):
        report = self.report
        self.assertTrue(all(report["equalBehavior"].values()))
        external = report["_external"]
        inline = report["_inline"]
        self.assertEqual(external["commands"]["count"], inline["commands"]["count"])
        self.assertEqual(external["commands"]["ackCount"], inline["commands"]["ackCount"])
        self.assertEqual(external["final"]["logicalSessionSha256"], inline["final"]["logicalSessionSha256"])
        self.assertEqual(external["final"]["determinismSha256"], inline["final"]["determinismSha256"])
        self.assertEqual(external["settlementBoundary"], inline["settlementBoundary"])
        self.assertEqual(external["_result"], inline["_result"])
        accounting = report["costAccounting"]
        self.assertLessEqual(accounting["inlineLiveThroughColdReconnect"]["Set"],
                             accounting["externalLiveThroughColdReconnect"]["Set"])
        self.assertLessEqual(accounting["inlineLiveThroughColdReconnect"]["Delete"],
                             accounting["externalLiveThroughColdReconnect"]["Delete"])
        dispatch = report["dispatch"]
        self.assertEqual("TransactSetAndWait", dispatch["storage"]["aggregate"]["method"])
        self.assertGreater(dispatch["storage"]["nativeHostPort"]["totals"]["Set"], 0)
        self.assertGreaterEqual(dispatch["storage"]["nativeHostPort"]["totals"]["nativeCalls"], 2)
        evidence = dispatch["costEvidence"]
        self.assertEqual(dispatch["cost"]["Set"],
                         evidence["nativeHostPort"]["Set"] + evidence["reconstructedSharedStorage"]["Set"])
        self.assertEqual([], [row for row in report["restoredFixtureStubs"]
                              if not (ROOT / row["currentSource"]).is_file()])
        restored_names = {row["fixtureStub"] for row in report["restoredFixtureStubs"]}
        self.assertIn("PendingJobSupportLogic.SupportBuildAutoExplorationRivals", restored_names)
        self.assertIn("AsyncSnapshotLogic.Publish", restored_names)
        self.assertIn("ManualExplorationLogic", restored_names)
        self.assertIn("AutoExplorationLogic", restored_names)


if __name__ == "__main__":
    unittest.main(verbosity=2)
