"""Production dispatch DTOs keep frozen rivals and exact league participant counts."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost
from tools.msw.balance.power_simulator import base_build


class AutoRivalDispatchRegression(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={})
        self.reference = [self.h.snapshot(base_build('physical', 10)) for _ in range(3)]
        for index, snapshot in enumerate(self.reference):
            snapshot['characterId'] = 'player:' + str(index)

    def tearDown(self):
        self.h.verify()

    def roster(self, count, rule='DUNGEON_LOADOUT_V3'):
        parties = []
        for index in range(count):
            generated = self.h.plain(self.h.call('RivalSquadGenerationLogic', 'BuildSquad',
                self.reference, 1600 + index * 160, 77 + index, 'fixture:dispatch:' + str(index)))
            if index == 1:
                generated = self.h.plain(self.h.call('AsyncSnapshotLogic', 'Publish', dict(
                    publicOwnerId='OTHER', combatants=generated['combatants'], power=generated['power']), 1000, 10000, 1))
                generated['sourceKind'] = 'USER_SNAPSHOT'
            if rule == 'LEAGUE_LOADOUT_V3':
                generated['leagueTeamId'] = 'TEAM_' + str(index)
            parties.append(generated)
        return dict(parties=parties, userCount=1, npcCount=count - 1, targetCount=count,
                    matchingRule=rule, playerHuntToken='HUNT', playerAvoidToken='AVOID', playerOwnerToken='SELF')

    def freeze(self, match):
        return self.h.plain(self.h.call('PendingJobSupportLogic', 'SupportBuildAutoFrozenSnapshot',
            dict(squadId='squad', memberIds=[x['characterId'] for x in self.reference]), self.reference, match,
            dict(dungeonId='DUN_LOW_FOREST', themeId='FOREST', grade='LOWER', partyCount=1 + len(match['parties'])),
            77, 1, dict(id='NONE'), dict(environmentGimmicks={}), 30000, {}, 'SELF'))

    def test_dispatch_writer_and_reader_keep_every_frozen_team_without_generation(self):
        for count, rule in ((3, 'DUNGEON_LOADOUT_V3'), (5, 'LEAGUE_LOADOUT_V3'), (7, 'DUNGEON_LOADOUT_V3')):
            with self.subTest(count=count, rule=rule):
                match = self.roster(count, rule)
                before = copy.deepcopy(match)
                frozen = self.freeze(match)
                self.assertEqual(frozen['rivalRoster']['schemaVersion'], 2)
                self.assertEqual(frozen['rivalRoster']['parties'], match['parties'])
                self.assertEqual(frozen['rivalRoster']['matchingRule'], rule)
                self.h.lua.globals()._ManualExplorationRunDomainLogic.BuildGeneratedRivalSnapshots = (
                    lambda *_: self.fail('a frozen roster must never generate replacement rivals'))
                for source in (frozen, json.loads(json.dumps(frozen))):
                    normalized = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'NormalizeRivalRoster',
                                                         999, source['rivalRoster']))
                    self.assertTrue(normalized['ok'], normalized)
                    self.assertEqual(normalized['parties'], match['parties'])
                    self.assertEqual((normalized['userCount'], normalized['npcCount'], normalized['targetCount']),
                                     (1, count - 1, count))
                    self.assertEqual(normalized['matchingRule'], rule)
                self.assertEqual(match, before)
                frozen['rivalRoster']['parties'][0]['combatants'][0]['power'] = -1
                self.assertNotEqual(match['parties'][0]['combatants'][0]['power'], -1)

    def test_old_dispatch_array_is_preserved_with_its_actual_count(self):
        match = self.roster(5, 'LEAGUE_LOADOUT_V3')
        original = copy.deepcopy(match['parties'])
        normalized = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'NormalizeRivalRoster', 999, original))
        self.assertTrue(normalized['ok'], normalized)
        self.assertEqual(normalized['parties'], original)
        self.assertEqual(normalized['targetCount'], 5)
        self.assertEqual((normalized['userCount'], normalized['npcCount']), (1, 4))
        self.assertEqual(original, match['parties'])

    def test_corrupt_current_roster_is_rejected_instead_of_replaced(self):
        match = self.roster(3)
        for change in ('COUNT', 'MISSING', 'TYPE', 'VERSION'):
            with self.subTest(change=change):
                roster = dict(copy.deepcopy(match), schemaVersion=2)
                if change == 'COUNT':
                    roster['targetCount'] = 5
                elif change == 'MISSING':
                    roster.pop('parties')
                elif change == 'TYPE':
                    roster['parties'] = False
                else:
                    roster['schemaVersion'] = 99
                result = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'NormalizeRivalRoster', 77, roster))
                self.assertFalse(result['ok'], result)
                self.assertEqual(result['code'], 'RECOVERY_REQUIRED')
                session = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'CreateFrozenSession',
                    77, self.reference, self.h.call('AutoExplorationPolicyCatalogLogic', 'GetSurvivalDirective'),
                    roster, 'DUN_LOW_FOREST', dict(dungeonLayout=dict(schemaVersion=3))))
                self.assertFalse(session['ok'], session)
                self.assertEqual(session['code'], 'RECOVERY_REQUIRED')

    def test_missing_legacy_roster_keeps_the_existing_fallback(self):
        result = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'NormalizeRivalRoster', 77, None))
        self.assertEqual(result['userCount'], 0)
        self.assertEqual(result['targetCount'], 7)
        self.assertEqual(len(result['parties']), 7)

    def test_real_ai_frozen_runs_reach_terminal_state_without_storage_or_client_translation(self):
        h = self.h
        self.assertTrue(h.call('DungeonCatalogLogic', 'ReloadAndValidate').ok)
        h.lua.execute('''
            _UtilLogic={ElapsedSeconds=0,NewGuid=function(self)
                self.guid=(self.guid or 0)+1;return 'auto-flow-'..self.guid end}
        ''')
        dungeon = h.plain(h.call('DungeonCatalogLogic', 'GetDungeon', 'DUN_LOW_FOREST'))
        roster = self.roster(3)
        strategies = [h.call('AutoExplorationPolicyCatalogLogic', 'GetSurvivalDirective')]
        strategies += h.plain(h.call('AutoExplorationPolicyCatalogLogic', 'GetCanonicalStrategyIds'))
        for live in (False, True):
            for index, strategy in enumerate(strategies):
                with self.subTest(live=live, strategy=strategy):
                    seed = 77 + index
                    layout = h.plain(h.call('PendingJobSupportLogic', 'SupportBuildAutoDungeonLayout',
                                           seed, dungeon, 'flow:' + str(seed), roster))
                    frozen = h.plain(h.call('PendingJobSupportLogic', 'SupportBuildAutoFrozenSnapshot',
                        dict(squadId='squad', memberIds=[x['characterId'] for x in self.reference]),
                        self.reference, roster, dungeon, seed, 1, dict(id='NONE'), layout,
                        h.call('ExplorationRuleCatalogLogic', 'GetCollapseTick', dungeon['grade']), {}, 'SELF'))
                    plan = h.plain(h.call('AutoExplorationPolicyCatalogLogic', 'TryBuildStrategyPlanFromDirective',
                                          strategy, None))
                    if plan is not None:
                        frozen['strategyPlan'] = plan
                    session = h.call('AutoExplorationSimulationLogic', 'CreateFrozenSession',
                                     seed, self.reference, strategy, frozen['rivalRoster'], dungeon['dungeonId'], frozen)
                    self.assertTrue(session.ok, session.code)
                    session.run.liveAuto = live
                    session.run.runId = 'flow:' + str(seed)
                    session.steps = 0
                    session.noProgressRepeat = 0
                    max_steps = h.call('AutoExplorationPolicyCatalogLogic', 'GetInteger', 'AUTO_MAX_STEPS')
                    job = dict(directive=strategy, dungeonId=dungeon['dungeonId'])
                    for step_index in range(max_steps + 1):
                        step = h.call('LiveAutoExplorationApplicationLogic', 'Advance', session, job)
                        self.assertTrue(step.ok, step.code)
                        player = session.run.parties[session.run.playerPartyId]
                        if session.finished:
                            break
                    self.assertTrue(session.finished, 'real AI did not reach its authoritative completion boundary')
                    if player.state == 'ACTIVE':
                        self.assertEqual(session.steps, max_steps)
                    else:
                        self.assertEqual(player.pendingEncounter.kind, 'NONE')
                        self.assertEqual(player.pendingActivity.kind, 'NONE')
                    result = h.call('AutoExplorationSimulationLogic', 'BuildFrozenSimulationResult',
                                    session.run, session.summary, strategy, session.normalized)
                    self.assertTrue(result.ok, result.code)
        h.verify()

    def test_expired_alliance_removes_impossible_cooperation_from_ai_candidates(self):
        h = self.h
        party = dict(partyId='P01')
        other = dict(partyId='P02')
        context = dict(scores=dict(ATTACK=10, COOPERATE=1000, RETREAT=5),
                       situation=dict(retreatNeighborAvailable=True), powerRatio=50)
        for state in ('EXPIRED', 'DECLINED'):
            with self.subTest(state=state):
                run = dict(seed=77, turn=2, alliances={'A:P01:P02': dict(state=state)})
                detail = h.plain(h.call('RivalEncounterPolicyLogic', 'SupportSelectEncounterActionFromScores',
                                        run, party, other, context))
                self.assertNotEqual(detail['action'], 'COOPERATE')
                self.assertNotIn('COOPERATE', detail['eligibleActions'])
                actor = dict(partyId='P01', state='ACTIVE', pendingEncounter=dict(
                    kind='SQUAD', otherPartyId='P02', rivalChoice='COOPERATE', postStop='NONE'))
                target = dict(partyId='P02', state='ACTIVE')
                manual_run = h.table(dict(run, parties=dict(P01=actor, P02=target)))
                before = h.plain(manual_run)
                stop = h.call('ManualExplorationEncounterDomainLogic', 'ResolveEncounterChoice',
                              manual_run, manual_run.parties.P01, 'COOPERATE')
                self.assertEqual(stop, 'SQUAD_ENCOUNTER')
                self.assertEqual(h.plain(manual_run), before)
        fresh = h.call('RivalEncounterPolicyLogic', 'SupportSelectEncounterActionFromScores',
                       dict(seed=77, turn=2, alliances={}), party, other, context)
        self.assertEqual(fresh.action, 'COOPERATE')

    def test_ai_retreat_obeys_both_frozen_manual_choice_and_current_vacancy(self):
        h = self.h
        other = dict(partyId='P02')
        run = dict(seed=77, turn=2, alliances={})
        for frozen, vacant in ((False, True), (True, False), (True, True)):
            with self.subTest(frozen=frozen, vacant=vacant):
                party = dict(partyId='P01', pendingEncounter=dict(
                    kind='SQUAD', otherPartyId='P02', retreatAvailable=frozen))
                context = dict(scores=dict(ATTACK=10, COOPERATE=0, RETREAT=1000),
                               situation=dict(retreatNeighborAvailable=vacant), powerRatio=50)
                detail = h.plain(h.call('RivalEncounterPolicyLogic', 'SupportSelectEncounterActionFromScores',
                                        run, party, other, context))
                self.assertEqual(detail['action'], 'RETREAT' if frozen and vacant else 'ATTACK')

    def test_layout_count_mismatch_stops_before_creating_a_run(self):
        self.h.call('AutoExplorationSimulationLogic', 'ValidateFrozenLayoutSnapshot', None)
        self.h.lua.globals()._AutoExplorationSimulationLogic.ValidateFrozenLayoutSnapshot = (
            lambda *_: self.h.table(dict(ok=True, graph=dict(startOrder=list(range(6))))))
        self.h.lua.globals()._ExplorationFrozenLayoutSupportLogic.BuildFrozenInitialEnvironment = (
            lambda *_: self.h.table({}))
        self.h.lua.globals()._ManualExplorationRunDomainLogic.CreateRunWithGraph = (
            lambda *_: self.fail('a mismatched frozen roster must not create a run'))
        roster = dict(self.roster(3), schemaVersion=2)
        frozen = dict(dungeonLayout=dict(schemaVersion=3, partyCount=6, dungeonId='DUN_LOW_FOREST'),
                      dungeonTheme='FOREST', dungeonGrade='LOWER')
        result = self.h.plain(self.h.call('AutoExplorationSimulationLogic', 'CreateFrozenSession', 77,
            self.reference, self.h.call('AutoExplorationPolicyCatalogLogic', 'GetSurvivalDirective'),
            roster, 'DUN_LOW_FOREST', frozen))
        self.assertFalse(result['ok'], result)
        self.assertEqual(result['code'], 'RECOVERY_REQUIRED')

    def test_league_layout_uses_exactly_six_starts_even_when_the_dungeon_has_eight(self):
        self.h.lua.execute('''
            _DungeonCatalogLogic={GetGraph=function() return {graphId='LARGE',startOrder={1,2,3,4,5,6,7,8}} end,
                GetGraphForPartyCount=function(_,count)
                    assert(count==6);return {graphId='MEDIUM',startOrder={1,2,3,4,5,6}} end}
            _AutoExplorationLogic={BuildDungeonLayoutSnapshotForSession=function(_,seed,dungeon,id)
                return {schemaVersion=3,partyCount=dungeon.partyCount,nodeMapId=dungeon.nodeMapId,startOrder={1,2,3,4,5,6}}
            end}
        ''')
        dungeon = dict(dungeonId='DUN_TOP_FOREST', nodeMapId='LARGE', partyCount=8, themeId='FOREST', grade='HIGHEST')
        before = copy.deepcopy(dungeon)
        result = self.h.plain(self.h.call('PendingJobSupportLogic', 'SupportBuildAutoDungeonLayout', 77, dungeon,
                                        'fixture:league', dict(matchingRule='LEAGUE_LOADOUT_V3', parties=[{} for _ in range(5)])))
        self.assertEqual((result['partyCount'], result['nodeMapId'], len(result['startOrder'])), (6, 'MEDIUM', 6))
        self.assertEqual(dungeon, before)


if __name__ == '__main__':
    unittest.main()
