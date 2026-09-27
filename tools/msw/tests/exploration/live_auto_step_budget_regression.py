"""Regression for live-auto terminalization at the authored step budget.

The existing live checkpoint fixture executes the current LiveAuto application,
real UoW/rollback and checkpoint ownership flow while keeping DataStorage and the
one-step simulator as deterministic host ports.  Product batch/settlement source
contracts are checked separately so this test never invents reward behavior.
"""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import live_auto_checkpoint_regression as checkpoint_fixture


ROOT = Path(__file__).resolve().parents[4]


def method_body(source: str, name: str) -> str:
    match = re.search(
        r"^\tmethod\s+[^\n]*\s" + re.escape(name) + r"\([^\n]*\)\s*\n(.*?)^\tend\s*$",
        source,
        re.M | re.S,
    )
    if match is None:
        raise AssertionError("method boundary changed: " + name)
    return match.group(1)


class AutoTerminalExitRegression(unittest.TestCase):
    def test_terminal_party_does_not_issue_another_exit_but_keeps_cargo_and_hard_failures(self):
        from mlua_test_harness import create_harness
        h = create_harness()
        h.load_class('AutoExplorationSimulationLogic', {'ResolveAutoStop', 'IsAutoSimulationHardFailure'})
        h.lua.execute('''
            local simulation=_AutoExplorationSimulationLogic
            local chooseCalls,commandCalls,cargoCalls=0,0,0
            local commandOk=true
            simulation.ChooseCurrentExitCommand=function(_,run,party)
                chooseCalls=chooseCalls+1
                return 'OPEN_REST_PORTS'
            end
            _ManualExplorationCommandDomainLogic={ApplyCommandForAutoSimulation=function(_,run,id)
                commandCalls=commandCalls+1
                return {ok=commandOk and run.parties[id].state=='ACTIVE',stopReason='NONE',code='PARTY_STATE_INVALID'}
            end}
            _ExplorationRunVersionLogic={GraphSchemaVersion=1,RunRuleVersion='v',RunRulesVersion='v'}
            _AutoExplorationTraceLogic={AppendAutoTrace=function() end}
            _ExplorationRunQueryLogic={FindOtherPartyAtNode=function() return nil end}
            _ManualProgressionCargoSupportLogic={MaterializeAutomaticRewards=function(_,run,party)
                assert(party==run.parties.P)
                cargoCalls=cargoCalls+1
                return {ok=true}
            end}
            local stale={partyId='P',state='ACTIVE'}
            for _,state in ipairs({'FORCED_ROUTED','FORCED_RETIRED','FINISHED_PORT'}) do
                local run={parties={P={partyId='P',state=state}}}
                local before=cargoCalls
                assert(simulation:ResolveAutoStop(run,stale,'USER_CHOICE','FAST','D',{})=='NONE')
                assert(chooseCalls==0 and commandCalls==0 and cargoCalls==before+1)
                before=cargoCalls
                assert(simulation:ResolveAutoStop(run,stale,'AUTO_TEST_FAILED','FAST','D',{})=='AUTO_TEST_FAILED')
                assert(cargoCalls==before)
                assert(simulation:ResolveAutoStop(run,stale,'SETTLEMENT','FAST','D',{})=='SETTLEMENT')
            end
            local active={parties={P={partyId='P',state='ACTIVE'}}}
            assert(simulation:ResolveAutoStop(active,stale,'USER_CHOICE','FAST','D',{})=='NONE')
            assert(chooseCalls==1 and commandCalls==1)
            commandOk=false
            assert(simulation:ResolveAutoStop(active,stale,'USER_CHOICE','FAST','D',{})=='PORT_FAILED')
            assert(chooseCalls==2 and commandCalls==2)
        ''')


class LiveAutoStepBudgetRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checkpoint_fixture.LiveAutoCheckpointRegression.setUpClass()
        cls.h, cls.lua = (
            checkpoint_fixture.LiveAutoCheckpointRegression.h,
            checkpoint_fixture.LiveAutoCheckpointRegression.lua,
        )

    def setUp(self):
        checkpoint_fixture.LiveAutoCheckpointRegression.setUp(self)
        self.lua.execute('''
            budgetMaxSteps=2
            budgetNoProgressLimit=3
            _AutoExplorationPolicyCatalogLogic.GetInteger=function(_,key)
                if key=='AUTO_MAX_STEPS' then return budgetMaxSteps end
                if key=='AUTO_NO_PROGRESS_REPEAT_LIMIT' then return budgetNoProgressLimit end
                return 5
            end
        ''')

    def call(self, command: str, version: int, action: str, battle: str = ''):
        return checkpoint_fixture.LiveAutoCheckpointRegression.call(
            self, command, version, action, battle)

    def job(self) -> dict:
        return json.loads(str(self.lua.globals().pending.PayloadJson))["jobs"]["AUTO:S01"]

    def loaded_session(self) -> dict:
        self.lua.execute('''
            budgetLoadedJob=pending:CreateWorkingCopy().jobs['AUTO:S01']
            budgetLoadedSession=_LiveAutoExplorationApplicationLogic:LoadSession(owner,budgetLoadedJob)
            assert(budgetLoadedSession.ok,budgetLoadedSession.code)
        ''')
        raw = self.lua.globals()._HttpService.JSONEncode(
            self.lua.globals()._HttpService,
            self.lua.globals().budgetLoadedSession.value,
        )
        return json.loads(str(raw))

    def test_last_allowed_step_finishes_exactly_at_cap_and_ack_publishes_claimable(self):
        first_result, first = self.call('AUTO_STEP', 1, 'budget-step-1')
        self.assertTrue(first_result.ok)
        self.assertEqual(1, self.lua.globals().simulateCalls)
        first_battle = first['run']['pendingBattleId']
        self.assertTrue(first_battle)

        ack1, _ = self.call('AUTO_ACK_REPLAY', 2, 'budget-ack-1', first_battle)
        self.assertTrue(ack1.ok)
        self.lua.execute('DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000')

        second_result, second = self.call('AUTO_STEP', 3, 'budget-step-2')
        self.assertTrue(second_result.ok)
        self.assertEqual(2, self.lua.globals().simulateCalls)
        self.assertEqual('RUNNING', self.job()['state'])
        second_session = self.loaded_session()
        self.assertEqual(2, second_session['steps'])
        self.assertTrue(second_session['finished'])
        second_battle = second['run']['pendingBattleId']
        self.assertTrue(second_battle)

        # Neither checkpoint publication nor the owner UoW may expose CLAIMABLE early.
        pending_before_final_ack = str(self.lua.globals().pending.PayloadJson)
        self.lua.globals().checkpointOk = False
        failed_checkpoint, _ = self.call(
            'AUTO_ACK_REPLAY', 4, 'budget-final-ack', second_battle)
        self.assertFalse(failed_checkpoint.ok)
        self.assertEqual('CHECKPOINT_SAVE_FAILED', failed_checkpoint.code)
        self.assertEqual(pending_before_final_ack, str(self.lua.globals().pending.PayloadJson))
        self.assertEqual('RUNNING', self.job()['state'])

        self.lua.globals().checkpointOk = True
        self.lua.globals().save_ok = False
        failed_owner, _ = self.call(
            'AUTO_ACK_REPLAY', 4, 'budget-final-ack', second_battle)
        self.assertFalse(failed_owner.ok)
        self.assertEqual('SAVE_FAILED', failed_owner.code)
        self.assertEqual(pending_before_final_ack, str(self.lua.globals().pending.PayloadJson))
        self.assertEqual('RUNNING', self.job()['state'])

        self.lua.globals().save_ok = True
        final_ack, final = self.call(
            'AUTO_ACK_REPLAY', 4, 'budget-final-ack', second_battle)
        self.assertTrue(final_ack.ok)
        self.assertEqual('CLAIMABLE', self.job()['state'])
        self.assertTrue(final['autoFinished'])
        self.assertEqual(2, self.lua.globals().simulateCalls)

        # A later poll of an already-finished session cannot execute a third simulation step.
        extra, extra_payload = self.call('AUTO_STEP', 5, 'budget-after-finish')
        self.assertTrue(extra.ok)
        self.assertTrue(extra_payload['autoFinished'])
        self.assertEqual(2, self.lua.globals().simulateCalls)

    def test_legacy_checkpoint_already_at_cap_terminalizes_without_simulation(self):
        self.lua.execute('''
            local current=pending:CreateWorkingCopy().jobs['AUTO:S01']
            checkpointRecords[current.liveCheckpoint.prefix].steps=budgetMaxSteps
            pending._T={}
        ''')
        result, payload = self.call('AUTO_STEP', 1, 'legacy-cap-recovery')
        self.assertTrue(result.ok)
        self.assertEqual(0, self.lua.globals().simulateCalls)
        self.assertEqual('CLAIMABLE', self.job()['state'])
        self.assertTrue(payload['autoFinished'])
        session = self.loaded_session()
        self.assertEqual(2, session['steps'])
        self.assertTrue(session['finished'])

    def test_hard_simulation_failure_remains_a_failure(self):
        before = str(self.lua.globals().pending.PayloadJson)
        self.lua.execute('''
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(_,run)
                simulateCalls=simulateCalls+1
                return {ok=false,code='AUTO_TEST_HARD_FAILED',run=run,shouldContinue=false}
            end
        ''')
        result, payload = self.call('AUTO_STEP', 1, 'hard-failure')
        self.assertFalse(result.ok)
        self.assertEqual('AUTO_TEST_HARD_FAILED', result.code)
        self.assertEqual({}, payload)
        self.assertEqual(1, self.lua.globals().simulateCalls)
        self.assertEqual(before, str(self.lua.globals().pending.PayloadJson))

    def test_no_progress_guard_still_fires_before_cap_terminalization(self):
        before = str(self.lua.globals().pending.PayloadJson)
        self.lua.execute('''
            budgetNoProgressLimit=1
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(_,run)
                simulateCalls=simulateCalls+1
                return {ok=true,code='OK',shouldContinue=true,progressChanged=false,run=run}
            end
        ''')
        result, payload = self.call('AUTO_STEP', 1, 'no-progress')
        self.assertFalse(result.ok)
        self.assertEqual('AUTO_NO_PROGRESS_GUARD', result.code)
        self.assertEqual({}, payload)
        self.assertEqual(1, self.lua.globals().simulateCalls)
        self.assertEqual(before, str(self.lua.globals().pending.PayloadJson))

    def test_cap_uses_existing_batch_and_claim_reward_finalization_contract(self):
        auto_source = (
            ROOT / 'RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua'
        ).read_text(encoding='utf-8')
        settlement_source = (
            ROOT / 'RootDesk/MyDesk/Exploration/Application/ExplorationSettlementApplicationLogic.mlua'
        ).read_text(encoding='utf-8')
        live_source = (
            ROOT / 'RootDesk/MyDesk/Exploration/Application/LiveAutoExplorationApplicationLogic.mlua'
        ).read_text(encoding='utf-8')

        live_advance = method_body(live_source, 'Advance')
        step = method_body(auto_source, 'SimulateFrozenSnapshotStep')
        resolve = method_body(auto_source, 'ResolveAutoStop')
        finalize = method_body(auto_source, 'BuildFrozenSimulationResult')
        batch = method_body(auto_source, 'SimulateWithFrozenSnapshot')
        claim = method_body(settlement_source, 'SupportSimulateAutoSettleJob')

        self.assertIn('self:ResolveAutoStop', step)
        self.assertIn('_ManualProgressionCargoSupportLogic:MaterializeAutomaticRewards(run, party)', resolve)
        self.assertIn('_ManualProgressionCargoSupportLogic:MaterializeAllAutomaticRewards(run)', finalize)
        self.assertLess(
            finalize.index('MaterializeAllAutomaticRewards(run)'),
            finalize.index('_DungeonResultReportLogic:Build'),
        )
        self.assertIn('return self:BuildFrozenSimulationResult(run, summary, directive, normalized)', batch)
        self.assertLess(
            claim.index('_ManualProgressionCargoSupportLogic:MaterializeDeferredCargo(session, job)'),
            claim.index('_AutoExplorationSimulationLogic:BuildFrozenSimulationResult(session.run, session.summary'),
        )
        # Cap handling reuses the existing reward paths. The pre-existing live fallback for a
        # no-acting-party terminal step must remain, while normal action rewards stay in ResolveAutoStop.
        self.assertEqual(1, live_advance.count('MaterializeAutomaticRewards'))
        self.assertNotIn('MaterializeAllAutomaticRewards', live_advance)


if __name__ == '__main__':
    unittest.main(verbosity=2)
