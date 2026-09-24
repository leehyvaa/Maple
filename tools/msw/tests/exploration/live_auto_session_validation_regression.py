"""Validate stored live-session summaries before cache publication and commands.

Uses the existing authored live orchestration/response/UoW fixture. Native IO and
the simulated action are its explicit ports; action-call counts prove admission,
not gameplay formulas. The summary matches CreateFrozenSession's stored shape.
Malformed records are saved-input variants, not evidence of damaged user accounts.
"""
import unittest

import live_auto_checkpoint_regression as checkpoint


class LiveAutoSessionValidationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkpoint.LiveAutoCheckpointRegression.setUpClass()
        cls.h = checkpoint.LiveAutoCheckpointRegression.h
        cls.lua = cls.h.lua

    def setUp(self):
        checkpoint.LiveAutoCheckpointRegression.setUp(self)
        self.lua.execute("""
            session.summary={schemaVersion=1,playerMoveCount=0,rivalMoveCount=0,
                nodeResolutionCount=0,miniGameCount=0,eventCount=0,combatCount=0,
                encounterCount=0,cooperationCount=0,rivalBattleCount=0,
                obstacleRetryCount=0,partyCount=2,graphId='fixture-graph'}
            job.liveCheckpoint=_LiveAutoExplorationApplicationLogic:SaveSession(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            stored=checkpointRecords[job.liveCheckpoint.prefix]
        """)

    def test_invalid_summary_is_rejected_without_cache_publication(self):
        variants = (
            "stored.summary=nil", "stored.summary=false", "stored.summary='bad'",
            "stored.summary={}", "stored.summary.playerMoveCount=nil",
            "stored.summary.eventCount='1'", "stored.summary.combatCount=-1",
            "stored.summary.miniGameCount=1.5", "stored.summary.schemaVersion=99",
            "stored.run=false", "stored.steps=nil", "stored.acknowledgedBattles='0'",
        )
        for mutation in variants:
            with self.subTest(mutation=mutation):
                self.setUp()
                self.lua.execute(mutation)
                self.lua.execute("""
                    local before,count=pending.PayloadJson,checkpointSerial
                    local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                    assert(not loaded.ok and loaded.code=='CHECKPOINT_INVALID',
                        'invalid session admitted: '..tostring(loaded.ok)..' '..tostring(loaded.code))
                    assert(pending._T.liveAutoSessions[job.jobId]==nil)
                    assert(pending.PayloadJson==before and checkpointSerial==count and simulateCalls==0)
                """)

    def test_step_returns_validation_failure_before_action_or_save(self):
        self.lua.execute("""
            stored.summary=nil
            local before,count=pending.PayloadJson,checkpointSerial
            local result=executeAuto('AUTO_STEP','',1,'invalid-step')
            assert(not result.ok and result.code=='CHECKPOINT_INVALID',
                'step admitted missing summary: ok='..tostring(result.ok)..' actions='..tostring(simulateCalls))
            assert(simulateCalls==0 and checkpointSerial==count and pending.PayloadJson==before)
            assert(pending._T.liveAutoSessions[job.jobId]==nil)
        """)

    def test_corrected_same_reference_can_reload_and_execute_once(self):
        self.lua.execute("""
            local summary=copy(stored.summary)
            stored.summary=nil
            local rejected=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(not rejected.ok and rejected.code=='CHECKPOINT_INVALID')
            stored.summary=summary
            stored.acknowledgedBattles=nil -- Existing PendingBattle compatibility: no ACK yet.
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(loaded.ok and loaded.value.summary.playerMoveCount==0)
            loaded.value.summary.playerMoveCount=999
            local detached=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(detached.value.summary.playerMoveCount==0,'caller mutated cached summary')
            assert(executeAuto('AUTO_STEP','',1,'valid-retry').ok and simulateCalls==1)
        """)

    def test_failed_replay_load_keeps_previous_cache_and_retry_can_publish_new_session(self):
        self.lua.execute("""
            assert(_LiveAutoExplorationApplicationLogic:LoadSession(owner,job).ok)
            local oldCache=pending._T.liveAutoSessions[job.jobId]
            local oldBytes=_HttpService:JSONEncode(oldCache)
            session.run.autoBattleReplays={{replay={winner='PARTY',cues={}}}}
            job.liveCheckpoint=_LiveAutoExplorationApplicationLogic:SaveSession(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            local newStored=checkpointRecords[job.liveCheckpoint.prefix]
            local archive=checkpointRecords[newStored.battleReplayCheckpoint.prefix]
            archive.jobId='different-job'
            local before,count=pending.PayloadJson,checkpointSerial
            local failed=executeAuto('AUTO_LOAD','',1,'load-bad-archive')
            assert(not failed.ok and failed.code=='CHECKPOINT_REPLAY_MISMATCH')
            assert(pending.PayloadJson==before and checkpointSerial==count and simulateCalls==0)
            assert(pending._T.liveAutoSessions[job.jobId]==oldCache)
            assert(_HttpService:JSONEncode(oldCache)==oldBytes)
            archive.jobId=job.jobId
            local retried=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(retried.ok and #retried.value.run.autoBattleReplays==1)
            assert(pending._T.liveAutoSessions[job.jobId].prefix==job.liveCheckpoint.prefix)
            assert(pending.PayloadJson==before)
        """)

    def test_legacy_stored_run_without_new_fields_recovers_unknown_versions(self):
        self.lua.execute("""
            _HeadlessCombatLogic.SimRuleVersion='V2-LIVE'
            _ManualExplorationLogic.BalanceVersion='V2-LIVE'
            _ManualExplorationLogic.ContentVersion='V2-LIVE'
            for _,key in ipairs({'contentVersion','balanceVersion','simRuleVersion','runRulesVersion','contentBundleId','patchPolicyId'}) do
                stored.run[key]=nil
            end
            pending._T={}
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(loaded.ok)
            local body=loaded.value.run
            assert(body.parties.P01.nodeId=='N01' and body.parties.P01.recoveredResources.gold==2)
            assert(body.graph.nodeOrder[1]=='N01')
            assert(body.contentVersion==nil and body.balanceVersion==nil and body.simRuleVersion==nil)
            assert(body.runRulesVersion==nil and body.contentBundleId==nil and body.patchPolicyId==nil)
            local built=_LiveAutoExplorationApplicationLogic:BuildRun(owner,job,loaded.value,job.version)
            assert(built.contentVersion=='LEGACY_UNKNOWN' and built.balanceVersion=='LEGACY_UNKNOWN')
            assert(built.simRuleVersion=='LEGACY_UNKNOWN' and built.runRulesVersion=='LEGACY_UNKNOWN')
            assert(built.contentBundleId=='LEGACY_UNKNOWN' and built.patchPolicyId=='LEGACY_UNKNOWN')
            assert(built.currentNodeId=='N01' and built.dungeonId=='DUN_LOW_FOREST')
            assert(built.manual.parties.P01.nodeId=='N01')
            assert(built.manual.parties.P01.recoveredResources.gold==2)
            assert(built.manual.graph.nodeOrder[1]=='N01')
            assert(stored.run.contentVersion==nil and stored.run.contentBundleId==nil and stored.run.patchPolicyId==nil)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
