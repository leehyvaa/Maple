"""Production battle results and both rival replay transactions preserve each side's HP."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class RivalBattleHpRegression(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.reference = [self.h.snapshot(base_build('physical', 20)) for _ in range(3)]
        for index, snapshot in enumerate(self.reference):
            snapshot['characterId'] = 'player:' + str(index)
        generated = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'BuildSquad',
                                          self.reference, 3620, 77, 'rival:hp'))
        self.rivals = generated['combatants']
        self.rival_roster = generated

    def tearDown(self):
        self.h.verify()

    def run_fixture(self):
        built = self.h.call('ManualExplorationRunDomainLogic', 'SupportBuildRunParties',
                            77, self.reference, [self.rival_roster], ['N1', 'N2'], 2)
        self.assertTrue(built.ok)
        version = self.h.lua.globals()._ExplorationRunVersionLogic
        run = self.h.call('ManualExplorationRunDomainLogic', 'BuildInitialRunState', dict(
            seed=77, partyCount=2, built=built.built, graphSchemaVersion=version.GraphSchemaVersion,
            runRuleVersion=version.RunRuleVersion, runRulesVersion=version.RunRulesVersion,
            graph=dict(graphId='fixture', nodeOrder=['N1', 'N2'], adjacency=dict(N1=['N2'], N2=['N1']),
                       edgeOrder=[dict(edgeId='edge', fromNodeId='N1', toNodeId='N2', cost=1)]),
            environment=dict(closedEdges={})))
        run.runId = 'fixture:rival:hp'
        started = self.h.call('ManualExplorationEncounterDomainLogic', 'StartRivalBattle',
                              run, run.parties.P01, run.parties.P02, False)
        self.assertTrue(started.ok)
        return run

    def replay(self, winner='PARTY', hp=(0, 0, 0)):
        return dict(winner=winner, endTick=10,
                    partyStates=[dict(characterId=x['characterId'], hpBp=8000 if winner == 'PARTY' else 0)
                                 for x in self.reference],
                    rivalStates=[dict(characterId=x['characterId'], hpBp=value)
                                 for x, value in zip(self.rivals, hp)])

    def transition(self, mode, replay):
        run = self.run_fixture()
        if mode == 'MANUAL':
            data = self.h.table(dict(run=dict(manual=self.h.plain(run), runId=run.runId,
                                             dungeonTheme='FOREST', state='ACTIVE_WAITING_INPUT')))
            before = copy.deepcopy(self.h.plain(data))
            reward = self.h.call('ManualRewardSummaryDomainLogic', 'CaptureParty', data.run.manual.parties.P01)
            result = self.h.call('PlayerRunStateSupportLogic', 'SupportApplyRivalReplayOutcome',
                                 data, dict(stopReason='RIVAL_REPLAY'), data.run.manual.parties.P01,
                                 replay, 100, reward)
            return result, data.run.manual, before, self.h.plain(data)
        run.pendingRivalBattle.resolution = self.h.table(dict(battle=replay))
        before = copy.deepcopy(self.h.plain(run))
        result = self.h.call('AutoExplorationEncounterLogic', 'SupportResolveAutoRivalReplay',
                             run, run.parties.P01, run.parties.P02)
        return result, run, before, self.h.plain(run)

    def test_result_reports_exact_rival_hp_from_completed_production_battle(self):
        encounter = self.h.call('ManualExplorationEncounterDomainLogic', 'BuildRivalCombatEncounter', self.rivals)
        state = self.h.call('HeadlessCombatLogic', 'InitializeBattleState', self.reference, encounter, 77)
        self.h.call('HeadlessCombatLogic', 'EmitBattleSpawnCues', state.units, state.cues)
        outcome = self.h.call('HeadlessCombatLogic', 'RunBattleTickLoop', state)
        battle = self.h.plain(self.h.call('HeadlessCombatLogic', 'AssembleBattleResult',
            state.units, state.cues, state.projectiles, state.coverage, state.rng, state.encounter,
            state.seed, outcome.winner, outcome.endTick, state.basisPoints, outcome.maxTicks))
        expected = [dict(characterId=u['characterId'], hp=u['hp'], maxHp=u['maxHp'],
                         hpBp=int(max(0, u['hp']) * state.basisPoints // max(1, u['maxHp'])))
                    for u in self.h.plain(state.units) if u['team'] == 'MONSTER' and u.get('isRivalCharacter')]
        self.assertEqual(battle['rivalStates'], expected)
        self.assertEqual(len(battle['partyStates']), 3)
        self.assertFalse({x['characterId'] for x in battle['partyStates']} & {x['characterId'] for x in expected})
        self.assertEqual(json.loads(json.dumps(battle))['rivalStates'], expected)

    def test_defeated_rival_gets_hp_floor_from_actual_zero_hp(self):
        for mode in ('MANUAL', 'AUTO'):
            with self.subTest(mode=mode):
                result, run, _, _ = self.transition(mode, self.replay())
                self.assertTrue(result.ok, self.h.plain(result))
                self.assertTrue(all(run.parties.P02.memberHpBp[x['characterId']] == 3000 for x in self.rivals))
                self.assertTrue(all(run.parties.P01.memberHpBp[x['characterId']] == 8000 for x in self.reference))

    def test_winning_rival_keeps_its_exact_remaining_hp(self):
        expected = (4300, 6200, 3100)
        for mode in ('MANUAL', 'AUTO'):
            with self.subTest(mode=mode):
                result, run, _, _ = self.transition(mode, self.replay('MONSTER', expected))
                self.assertTrue(result.ok, self.h.plain(result))
                self.assertEqual([run.parties.P02.memberHpBp[x['characterId']] for x in self.rivals], list(expected))

    def test_live_defeat_replay_retains_battle_node_before_outcome_relocation(self):
        run = self.run_fixture()
        run.liveAuto = True
        battle_node = run.parties.P01.nodeId
        run.pendingRivalBattle.resolution = self.h.table(dict(battle=self.replay('MONSTER', (4300, 6200, 3100))))
        self.h.lua.execute('''
            _AutoExplorationEncounterLogic.SupportApplyAutoRivalBattleOutcome=function(_,r,p)
                p.nodeId='PUSHBACK';return {ok=true,stopReason='NONE'}
            end
        ''')
        result = self.h.call('AutoExplorationEncounterLogic', 'SupportResolveAutoRivalReplay',
                             run, run.parties.P01, run.parties.P02)
        self.assertTrue(result.ok, self.h.plain(result))
        self.assertEqual(run.parties.P01.nodeId, 'PUSHBACK')
        self.assertEqual(run.autoBattleReplays[1].nodeId, battle_node)
        self.assertEqual(run.autoBattleReplays[1].replay.winner, 'MONSTER')

    def test_malformed_rival_hp_rejects_both_transactions_without_partial_writes(self):
        for mode in ('MANUAL', 'AUTO'):
            for invalid in ('UNKNOWN', 'MISSING', 'DUPLICATE', 'OUT_OF_RANGE', 'TYPE'):
                with self.subTest(mode=mode, invalid=invalid):
                    replay = self.replay()
                    if invalid == 'UNKNOWN':
                        replay['rivalStates'][0]['characterId'] = 'player:0'
                    elif invalid == 'MISSING':
                        replay['rivalStates'].pop()
                    elif invalid == 'DUPLICATE':
                        replay['rivalStates'][1]['characterId'] = replay['rivalStates'][0]['characterId']
                    elif invalid == 'OUT_OF_RANGE':
                        replay['rivalStates'][0]['hpBp'] = 10001
                    else:
                        replay['rivalStates'] = False
                    result, _, before, after = self.transition(mode, replay)
                    self.assertFalse(result.ok)
                    self.assertTrue(result.code.startswith('MEMBER_HP_BATTLE_'), result.code)
                    self.assertEqual(after, before)

    def test_legacy_results_keep_the_previous_rival_hp_behavior(self):
        replay = self.replay()
        replay.pop('rivalStates')
        for mode in ('MANUAL', 'AUTO'):
            with self.subTest(mode=mode):
                result, run, _, _ = self.transition(mode, replay)
                self.assertTrue(result.ok, self.h.plain(result))
                self.assertTrue(all(run.parties.P02.memberHpBp[x['characterId']] == 10000 for x in self.rivals))

    def test_ordinary_monsters_keep_the_existing_result_schema(self):
        encounter = self.h.plain(self.h.call('ManualExplorationEncounterDomainLogic', 'BuildRivalCombatEncounter', self.rivals))
        encounter.pop('rivalCombatants')
        battle = self.h.plain(self.h.call('HeadlessCombatLogic', 'RunBattle', self.reference, encounter, 77))
        self.assertNotIn('rivalStates', battle)
        self.assertEqual(len(battle['partyStates']), 3)


if __name__ == '__main__':
    unittest.main()
