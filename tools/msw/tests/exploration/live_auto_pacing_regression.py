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
        self.h.load_class('LiveAutoExplorationUILogic', {'HandleResult', 'Install', 'GetContext'})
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


if __name__ == '__main__':
    unittest.main(verbosity=2)
