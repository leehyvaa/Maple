"""Player-only live pacing: real batching/rollback methods with deterministic scheduler outcomes."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class LiveAutoPacingTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HeadlessCombatLogic', {'YieldSimulationFrame', 'IsAtomicSimulation', 'CanContinueSimulationFrame', 'HasSimulationFrameBudget'})
        self.h.load_class('LiveAutoExplorationApplicationLogic', {'AdvanceRuntimeStep', 'GetTuning'})
        self.h.lua.execute('''
            app=_LiveAutoExplorationApplicationLogic
            DateTime={UtcNow={Elapsed=10000}}
            Environment={IsPublishedPlay=function()return false end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,id)
                return id=='LIVE_AUTO_STEP_INTERVAL_MS' and 1250 or 64 end}
            app.Tuning=nil
            app.PendingBattle=function(_,session)return session.battle end
            runtime={job={jobId='old-job',version=7,lastLiveAction='old-action'},
                session={steps=0,run={seed=17},summary={score=23}}}
            outcomes={};calls=0
            app.Advance=function(_,session,job)
                calls=calls+1;session.steps=session.steps+1
                local row=outcomes[calls] or {ok=true}
                session.run.lastActor=row.playerActed and 'P01' or 'P02'
                if row.finished then session.finished=true end
                if row.battle then session.battle={battleId='replay-1'} end
                if row.throw then error('failure after NPC mutation') end
                return row
            end
        ''')

    def test_npcs_advance_in_same_request_until_one_player_action(self):
        self.h.lua.execute('''
            outcomes={{ok=true},{ok=true},{ok=true,playerActed=true},{ok=true,playerActed=true}}
            assert(app:AdvanceRuntimeStep(runtime).ok)
            assert(calls==3 and runtime.session.steps==3 and runtime.job.nextStepUtcMs==11250)
            assert(runtime.job.version==7 and runtime.job.lastLiveAction=='old-action')
            assert(runtime.session.run.seed==17 and runtime.session.summary.score==23)
        ''')

    def test_npc_only_budget_yields_without_player_delay(self):
        self.h.lua.execute('''
            runtime.job.nextStepUtcMs=9000
            assert(app:AdvanceRuntimeStep(runtime).ok)
            assert(calls==64 and runtime.session.steps==64 and runtime.job.nextStepUtcMs==9000)
        ''')

    def test_player_presentations_and_terminal_state_stop_the_batch(self):
        for stop in ('playerBoundary', 'battle', 'finished'):
            with self.subTest(stop=stop):
                self.setUp()
                self.h.lua.execute("outcomes={{ok=true},{ok=true," + stop + "=true},{ok=true,playerActed=true}}")
                self.h.lua.execute('''
                    assert(app:AdvanceRuntimeStep(runtime).ok)
                    assert(calls==2 and runtime.session.steps==2 and runtime.job.nextStepUtcMs==nil)
                ''')

    def test_later_npc_failure_rolls_back_the_entire_batch(self):
        for failure in ('ok=false,code="NPC_FAILED"', 'throw=true'):
            with self.subTest(failure=failure):
                self.setUp()
                self.h.lua.execute("outcomes={{ok=true},{ok=true},{" + failure + "}}")
                self.h.lua.execute('''
                    local before=_MasterDataValueLogic:CopyValue(runtime)
                    local result=app:AdvanceRuntimeStep(runtime)
                    assert(not result.ok and result.version==7 and calls==3)
                    local function same(a,b)
                        if type(a)~='table' then return a==b end
                        if type(b)~='table' then return false end
                        for k,v in pairs(a) do if not same(v,b[k]) then return false end end
                        for k in pairs(b) do if a[k]==nil then return false end end
                        return true
                    end
                    assert(same(runtime,before))
                ''')

    def test_scheduler_failure_after_completed_replay_rolls_back_the_entire_step(self):
        self.h.load_class('AutoExplorationSimulationLogic', {'SimulateFrozenSnapshotStep'})
        self.h.load_class('ManualExplorationSimulationDomainLogic', {'SelectNextActingParty'})
        self.h.lua.globals().app.Advance = None
        actual = self.h.load_class('LiveAutoExplorationApplicationLogic', {'Advance'})
        self.h.lua.globals().app.Advance = actual.Advance
        self.h.lua.execute('''
            local rewardCaptures=0
            app.CaptureBattleReward=function() rewardCaptures=rewardCaptures+1 end
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _ExplorationJournalDomainLogic={CommandKind=function()return 'BOSS' end,RecordOutcome=function()end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function()return 100 end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 100 end}
            _ExplorationRunQueryLogic={GetPlayerPreparationStopReason=function()return '' end}
            _ManualExplorationPartyDomainLogic={IsGaugeFrozen=function()return false end}
            runtime.session.run={liveAuto=true,autoMode=true,playerPartyId='P01',state='ACTIVE',
                turn=7,elapsedTicks=20,partyOrder={'P01'},parties={P01={partyId='P01',
                    nodeId='N01',state='ACTIVE',actionGauge=0,mobility=1}}}
            local ticks,failTick=0,true
            -- One accepted clock tick can complete a boss before another tick fails while
            -- the real selector is still filling the next actor's gauge.
            _ManualExplorationRunDomainLogic={AdvanceDungeonTick=function(_,run)
                ticks=ticks+1
                if ticks==1 then
                    run.elapsedTicks=run.elapsedTicks+1
                    run.autoBattleReplays={{partyId='P01',encounterKind='BOSS',replay={winner='PARTY'}}}
                    return {ok=true,timeout=false}
                end
                if failTick then return {ok=false,code='BOSS_REWARD_COMMIT_FAILED'} end
                run.elapsedTicks=run.elapsedTicks+1
                run.parties.P01.actionGauge=100
                return {ok=true,timeout=false}
            end}
            local before=_MasterDataValueLogic:CopyValue(runtime)
            local result=app:AdvanceRuntimeStep(runtime)
            assert(ticks==2, 'fixture must exercise the real multi-tick selector: ticks='..ticks..' code='..tostring(result.code))
            assert(not result.ok and result.code=='BOSS_REWARD_COMMIT_FAILED',
                'a completed replay swallowed the later scheduler failure')
            assert(rewardCaptures==0, 'failed step cannot publish rewards')
            local function same(a,b)
                if type(a)~='table' then return a==b end
                if type(b)~='table' then return false end
                for key,value in pairs(a) do if not same(value,b[key]) then return false end end
                for key in pairs(b) do if a[key]==nil then return false end end
                return true
            end
            assert(result.version==7 and same(runtime,before),
                'failed action must preserve job, clock, replay, summary and request identity')
            ticks,failTick=0,false
            assert(app:AdvanceRuntimeStep(runtime).ok)
            assert(ticks==2 and rewardCaptures==1 and runtime.session.steps==1)
            assert(runtime.session.run.elapsedTicks==22 and #runtime.session.run.autoBattleReplays==1)
            assert(runtime.session.run.parties.P01.actionGauge==100,
                'recovered replay must still precede the next map action')
        ''')

    def test_client_uses_remaining_delay_and_does_not_rearm_npc_or_load(self):
        self.h.load_class('LiveAutoExplorationUILogic', {'HandleResult', 'Install', 'GetContext','RecoveryState','RecoveryPorts'})
        self.h.load_class('LiveAutoRequestRecoveryLogic')
        self.h.lua.execute('''
            live=_LiveAutoExplorationUILogic;live.JobId='job'
            local request='request';local phase='COMMAND:AUTO_STEP'
            live:Install('default',{GetPendingRequestId=function()return request end,
                SetPendingRequestId=function(v)request=v end,GetRequestPhase=function()return phase end,
                SetRequestPhase=function(v)phase=v end,SetRequestDeadline=function()end})
            live.ApplyLiveResult=function()return true end
            live.ScheduleRecovery=function()error('unexpected recovery')end
            _UtilLogic.ElapsedSeconds=10
            for _,delay in ipairs({1.25,0,0.4}) do
                request='request';phase='COMMAND:AUTO_LOAD'
                _UIPresentationEventBusLogic={DecodeObject=function()
                    return {run={runId='job'},liveAutoStepDelaySeconds=delay} end}
                assert(live:HandleResult('default','ManualCommand',{ok=true,clientActionId=request}))
                assert(live.NextStepAt==10+delay)
            end
        ''')

    def test_real_advance_ignores_none_placeholders_and_reports_player_boundary(self):
        self.h.lua.globals().app.Advance = None
        actual = self.h.load_class('LiveAutoExplorationApplicationLogic', {'Advance'})
        self.h.lua.globals().app.Advance = actual.Advance
        self.h.lua.execute('''
            app.CaptureBattleReward=function()end
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,id)
                return id=='AUTO_MAX_STEPS' and 1000 or 64 end}
            _ExplorationJournalDomainLogic={CommandKind=function()return 'WAIT' end,RecordOutcome=function()end}
            runtime.session.run={playerPartyId='P01',state='ACTIVE',parties={
                P01={nodeId='N01',state='ACTIVE',pendingEncounter={kind='NONE'},pendingActivity={kind='NONE'}}}}
            local simulationCalls=0
            _AutoExplorationSimulationLogic={SimulateFrozenSnapshotStep=function()
                simulationCalls=simulationCalls+1
                return {ok=true,shouldContinue=true,progressChanged=true,command='WAIT',
                    partyId=simulationCalls==3 and 'P01' or 'P02'} end}
            assert(app:AdvanceRuntimeStep(runtime).ok)
            assert(simulationCalls==3 and runtime.session.steps==3 and runtime.job.nextStepUtcMs==11250)
            simulationCalls=0;runtime.session.run.parties.P01.pendingEncounter={kind='SQUAD'}
            local result=app:Advance(runtime.session,runtime.job)
            assert(result.playerBoundary and not result.playerActed)
        ''')

    def test_boss_join_runs_on_to_the_replay_in_the_same_batch(self):
        # 2026-10-16: the boss join used to start another 1.25 s pace and round trip before the fight ran.
        self.h.lua.globals().app.Advance = None
        actual = self.h.load_class('LiveAutoExplorationApplicationLogic', {'Advance', 'IsBossArrivalPending'})
        self.h.lua.globals().app.Advance = actual.Advance
        self.h.lua.globals().app.IsBossArrivalPending = actual.IsBossArrivalPending
        self.h.lua.execute('''
            app.CaptureBattleReward=function()end
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,id)
                return id=='AUTO_MAX_STEPS' and 1000 or 64 end}
            _ExplorationJournalDomainLogic={CommandKind=function()return 'WAIT' end,RecordOutcome=function()end,
                RecordChangedOutcome=function()end}
            _ExplorationRunQueryLogic={GetBossNodeId=function()return 'B01' end,GetMainBossNodeId=function() return 'B01' end,GetNodeForRun=function()return nil end}
            local player={nodeId='B01',state='ACTIVE',pendingEncounter={kind='NONE'},pendingActivity={kind='NONE'},
                deferredNodeFunction=true,deferredNodeReason='ARRIVAL_WINDOW',deferredNodeId='B01'}
            runtime.session.run={playerPartyId='P01',state='ACTIVE',parties={P01=player}}
            assert(app:IsBossArrivalPending(runtime.session.run))
            player.nodeId='N01';player.deferredNodeId='N01'
            assert(not app:IsBossArrivalPending(runtime.session.run), 'only the boss node skips the pace')
            player.nodeId='B01';player.deferredNodeId='B01'
            local calls=0
            app.PendingBattle=function(_,session) return session.replayReady and {battleId='boss'} or nil end
            _AutoExplorationSimulationLogic={SimulateFrozenSnapshotStep=function(_,run)
                calls=calls+1
                if calls==1 then
                    player.deferredNodeFunction=false;player.bossEngaged=true
                    return {ok=true,shouldContinue=true,progressChanged=true,command='ARRIVAL_WINDOW',partyId='P01'}
                end
                if calls==3 then runtime.session.replayReady=true end
                return {ok=true,shouldContinue=true,progressChanged=true,command='WAIT',partyId='P02'} end}
            runtime.job.nextStepUtcMs=9000
            assert(app:AdvanceRuntimeStep(runtime).ok)
            assert(calls==3, 'join and fight ticks share one request: calls='..calls)
            assert(runtime.job.nextStepUtcMs==9000, 'the join does not start a new step interval')
            calls=0;runtime.session.replayReady=false;player.bossEngaged=false;player.deferredNodeFunction=true
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                calls=calls+1;player.deferredNodeFunction=false
                return {ok=true,shouldContinue=true,progressChanged=true,command='ARRIVAL_WINDOW',partyId='P01'} end
            assert(app:AdvanceRuntimeStep(runtime).ok and calls==1 and runtime.job.nextStepUtcMs==11250,
                'an arrival that did not join (slot full) stays a paced player action')
        ''')

    def test_rival_defeat_at_the_boss_is_shown_before_the_join(self):
        # 2026-10-16: a rival wiped at the boss and our join came back in one response, so the
        # join replay looked like a lone fight with the other squad's damage already on the recap.
        self.h.lua.globals().app.Advance = None
        actual = self.h.load_class('LiveAutoExplorationApplicationLogic',
                                   {'Advance', 'IsBossArrivalPending', 'BossSceneSignature'})
        for name in ('Advance', 'IsBossArrivalPending', 'BossSceneSignature'):
            self.h.lua.globals().app[name] = actual[name]
        self.h.lua.execute('''
            app.CaptureBattleReward=function()end
            _ManualRewardSummaryDomainLogic={CaptureParty=function()return {} end}
            _AutoExplorationPolicyCatalogLogic={GetInteger=function(_,id)
                return id=='AUTO_MAX_STEPS' and 1000 or 64 end}
            _ExplorationJournalDomainLogic={CommandKind=function()return 'WAIT' end,RecordOutcome=function()end,
                RecordChangedOutcome=function()end}
            _ExplorationRunQueryLogic={GetBossNodeId=function()return 'B01' end,GetMainBossNodeId=function() return 'B01' end,GetNodeForRun=function()return nil end}
            local player={nodeId='B01',state='ACTIVE',pendingEncounter={kind='NONE'},pendingActivity={kind='NONE'},
                deferredNodeFunction=true,deferredNodeReason='ARRIVAL_WINDOW',deferredNodeId='B01'}
            local encounter={bossKind='MAIN',state='ACTIVE',combatSerial=1,
                participantsByParty={P04={active=true}}}
            runtime.session.run={playerPartyId='P01',state='ACTIVE',parties={P01=player},
                environment={bossEncounters={['boss:MAIN']=encounter}}}
            local before=app:BossSceneSignature(runtime.session.run)
            encounter.participantsByParty.P04.active=false
            assert(app:BossSceneSignature(runtime.session.run)~=before, 'a detached squad changes the scene')
            encounter.participantsByParty.P04.active=true
            local calls=0
            _AutoExplorationSimulationLogic={SimulateFrozenSnapshotStep=function()
                calls=calls+1
                if calls==2 then encounter.participantsByParty.P04.active=false;encounter.state='IDLE' end
                return {ok=true,shouldContinue=true,progressChanged=true,command='WAIT',partyId='P04'} end}
            runtime.job.nextStepUtcMs=9000
            local result=app:AdvanceRuntimeStep(runtime)
            assert(result.ok and result.bossSceneChanged and calls==2,
                'the rival defeat ends the batch before our join: calls='..calls)
            assert(runtime.job.nextStepUtcMs==11250 and runtime.holdBossArrival==true,
                'the defeat stays on screen one step interval')
            assert(runtime.session.run.parties.P01.deferredNodeFunction, 'our squad has not joined yet')
            calls=0
            assert(app:AdvanceRuntimeStep(runtime).ok and runtime.holdBossArrival==nil,
                'the next step clears the hold')
            player.nodeId='N01';player.deferredNodeId='N01';calls=0
            encounter.participantsByParty.P04.active=true
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function()
                calls=calls+1
                if calls==1 then encounter.participantsByParty.P04.active=false end
                return {ok=true,shouldContinue=true,progressChanged=true,command='WAIT',
                    partyId=calls==3 and 'P01' or 'P04'} end
            assert(app:AdvanceRuntimeStep(runtime).ok and calls==3,
                'away from the boss, a rival boss defeat does not pace the batch')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
