"""Pre-zone quake save -> shared authority boundary -> available-move expiry.

Quakes became collapsing node zones on 2026-10-24 (earthquake_zone_regression.py). Runs saved before that
still hold temporary edge closes; this keeps their expiry on the shared clock. Executes quake expiry, closure clock, dungeon
tick, shared clock/rollback, and graph queries. Combat advancement, closure schema,
altar/effect/invasion services and external boss movement use explicit ports.
This does not execute Maker, headless battles, NPC commands, persistence, or UI.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import ROOT, create_harness


class EarthquakeSharedClockExpiry(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()

        def rows(name):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(
                    encoding='utf-8-sig', newline='') as stream:
                return list(csv.DictReader(stream))

        choice = next(r for r in rows('EventChoiceData')
                      if r['choiceId'] == 'evt_dungeon_earthquake__brace')
        operations = json.loads(choice['successJson'])
        self.assertEqual(len(operations), 1)
        self.assertEqual(operations[0]['op'], 'TRIGGER_EARTHQUAKE')
        cache = {
            'operation': operations[0],
            'rules': {r['ruleId']: float(r['value'])
                      for r in rows('ExplorationNumericRuleData') if r['enabled'] == 'true'},
            'combat': {r['ruleId']: int(r['integerValue'])
                       for r in rows('CombatRuntimeRuleData') if r['valueType'] == 'INTEGER'},
        }
        self.assertEqual(cache['rules']['MANUAL_EARTHQUAKE_DURATION_TICKS'], 180)
        self.assertEqual(cache['rules']['MANUAL_EARTHQUAKE_CLOSE_COUNT'], 2)
        h.lua.globals().quake_fixture_json = json.dumps(cache)
        for name, methods in [
                ('DungeonEventLogic', {'SupportApplyCanonicalEncounterOp'}),
                ('ManualExplorationEnvironmentDomainLogic',
                 {'TriggerEarthquake', 'UpdateEarthquake', 'UpdateDungeonGlobalClocks', 'SupportExpireEnvironmentTraces'}),
                ('ManualExplorationRunDomainLogic', {'AdvanceDungeonTick'}),
                ('ExplorationRunQueryLogic', {'BuildAvailableMoves'}),
                ('SharedBossEncounterDomainLogic', {'IsPlayerCombatActive'}),
                ('SharedBossClockSupportLogic', {'AdvanceAuthority'})]:
            h.load_class(name, only=methods)
        h.lua.execute('''
            quakeCache = _HttpService:JSONDecode(quake_fixture_json)
            order, quakeLogs, routeViews = {}, {}, {}
            failSummon, failRoute, combatSteps = false, false, 0
            function log(message) table.insert(quakeLogs,tostring(message)) end
            _ExplorationRuleCatalogLogic = {GetInteger=function(self,key)
                assert(quakeCache.rules[key]~=nil,key) return quakeCache.rules[key] end}
            _CombatRuntimeCatalogLogic = {GetInteger=function(self,key)
                assert(quakeCache.combat[key]~=nil,key) return quakeCache.combat[key] end}
            -- 5ee0524f0: the authority loop reads the headless frame budget; none is installed here.
            _HeadlessCombatLogic = {SimulationBudget=nil}
            _SharedBossEncounterDomainLogic.IsEnabled=function() return true end
            _SharedBossEncounterDomainLogic.HasActiveEncounter=function() return true end
            _SharedBossEncounterDomainLogic.AdvanceActiveCombats=function(self,run,ticks) combatSteps=combatSteps+ticks end
            _ManualExplorationRunEnvironmentSchemaSupportLogic = {
                SupportEnsureClosurePacingSchema=function() end}
            _ManualExplorationBossDomainLogic = {AdvanceBossSession=function()
                table.insert(order,'boss-clock') end}
            _ManualExplorationPartyDomainLogic = {
                ExpireRivalIntel=function() end,
                IsGaugeFrozen=function() return false end,
                ApplyForcedRoutExit=function(self,run,party,cause)
                    assert(cause=='DUNGEON_TIMEOUT') party.state='EXITED'
                    table.insert(order,'timeout') return {ok=true,code='OK'} end}
            function moves(run,node)
                return table.concat(_ExplorationRunQueryLogic:BuildAvailableMoves(run,node),',')
            end
            function assertExpiry(run)
                local expired=run.elapsedTicks>=quakeCache.rules.MANUAL_EARTHQUAKE_DURATION_TICKS
                assert((run.environment.earthquakeState.overrides.E1==nil)==expired)
                assert((run.environment.earthquakeState.overrides.E2==nil)==expired)
            end
            _HiddenBossAltarDomainLogic = {AdvanceSummon=function(self,run)
                assertExpiry(run) table.insert(order,'summon')
                if failSummon then return {ok=false,code='FIXTURE_SUMMON_FAILURE'} end
                return {ok=true,stopReason='NONE'} end}
            _ExplorationResourceDeltaDomainLogic = {
                ExpireMobility=function(self,run,party) table.insert(order,'mobility') end,
                ExpireEventEffects=function(self,run,party) table.insert(order,'effects') end}
            _DimensionalInvasionDomainLogic = {Advance=function(self,run)
                table.insert(order,'invasion') return {ok=true,stopReason='NONE'} end}
            _SharedBossClockSupportLogic.ExternalBossStepPort=function(run,kind)
                assert(kind=='HIDDEN') assertExpiry(run)
                table.insert(order,'route')
                table.insert(routeViews,{a=moves(run,'A'),b=moves(run,'B'),c=moves(run,'C')})
                run.environment.hiddenBoss.actionGauge=0
                if failRoute then return {ok=false,code='FIXTURE_ROUTE_FAILURE'} end
                return {ok=true} end
            function fresh()
                order,quakeLogs,routeViews={}, {}, {}
                combatSteps,failSummon,failRoute=0,false,false
                local party={partyId='P01',nodeId='A',state='ACTIVE',bossEngaged=true,
                    actionGauge=123,pendingActivity={kind='FARMING',activityToken='keep'},
                    recoveredResources={ore=7}}
                local run={seed=11,turn=0,elapsedTicks=0,state='ACTIVE',
                    playerPartyId='P01',partyOrder={'P01'},parties={P01=party},
                    clock={subTickMs=0,combatDebtMs=0,advanceSequence=0,drive=false},
                    graph={adjacency={A={'B','C'},B={'A','C'},C={'B','A'}},edgeOrder={
                        {edgeId='E1',fromNodeId='A',toNodeId='B',closeable=true},
                        {edgeId='E2',fromNodeId='B',toNodeId='C',closeable=true},
                        {edgeId='E3',fromNodeId='A',toNodeId='C',closeable=false}}},
                    environment={closureClockVersion=2,collapseTick=1000,
                        bossEncounters={main={state='ENGAGED',participantsByParty={P01={active=true}}}},
                        closedEdges={E3=true},nodeClaims={A={partyId='P01',token='keep'}},
                        hiddenBoss={active=true,defeated=false,mobility=0,
                            actionGauge=quakeCache.rules.MANUAL_ACTION_GAUGE_READY}}}
                -- The shape TriggerEarthquake wrote before quake zones: two links closed until tick 180.
                run.environment.earthquakeState={schemaVersion=3,cycle=1,activeEdgeId='E1',restoreTick=180,
                    overrides={schemaVersion=1,E1=true,E2=true},restoreTicks={schemaVersion=1,E1=180,E2=180}}
                local state=run.environment.earthquakeState
                assert(state.cycle==1 and state.overrides.E1 and state.overrides.E2)
                assert(state.restoreTicks.E1==180 and state.restoreTicks.E2==180)
                assert(moves(run,'A')=='' and moves(run,'B')=='' and moves(run,'C')=='')
                return run
            end
            function advance(run)
                return _SharedBossClockSupportLogic:AdvanceAuthority(run,
                    quakeCache.rules.SHARED_BOSS_MS_PER_DUNGEON_TICK)
            end
            function preserved(run,graphBefore)
                assert(_HttpService:JSONEncode(run.graph)==graphBefore)
                assert(run.environment.closedEdges.E3==true and run.environment.nodeClaims.A.token=='keep')
                assert(run.parties.P01.pendingActivity.activityToken=='keep')
                assert(run.parties.P01.recoveredResources.ore==7 and run.parties.P01.actionGauge==123)
            end
            function restoredCount()
                local count=0
                for _,message in ipairs(quakeLogs) do
                    if string.find(message,'EARTHQUAKE_RESTORED',1,true) then count=count+1 end
                end
                return count
            end
        ''')

    def test_before_exact_and_overdue_boundaries_before_external_moves(self):
        self.h.lua.execute('''
            for _,startTick in ipairs({178,179,190}) do
                local run=fresh() local graphBefore=_HttpService:JSONEncode(run.graph)
                run.elapsedTicks=startTick
                local result=advance(run)
                assert(result.ok and result.dungeonTicks==1 and run.elapsedTicks==startTick+1)
                assert(table.concat(order,',')=='boss-clock,summon,mobility,effects,invasion,route')
                assert(#routeViews==1)
                if startTick==178 then
                    assert(routeViews[1].a=='' and routeViews[1].b=='' and routeViews[1].c=='')
                    assert(restoredCount()==0)
                else
                    assert(routeViews[1].a=='B' and routeViews[1].b=='A,C' and routeViews[1].c=='B')
                    assert(run.environment.earthquakeState.restoreTick==0)
                    assert(run.environment.earthquakeState.activeEdgeId=='')
                    assert(restoredCount()==1)
                    _ManualExplorationEnvironmentDomainLogic:UpdateEarthquake(run)
                    assert(restoredCount()==1)
                end
                preserved(run,graphBefore)
            end
        ''')

    def test_direct_dungeon_tick_and_shared_tick_have_same_expiry(self):
        self.h.lua.execute('''
            local direct=fresh() direct.elapsedTicks=179
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(direct).ok)
            local directMoves={moves(direct,'A'),moves(direct,'B'),moves(direct,'C')}
            local shared=fresh() shared.elapsedTicks=179 assert(advance(shared).ok)
            assert(moves(shared,'A')==directMoves[1] and moves(shared,'B')==directMoves[2]
                and moves(shared,'C')==directMoves[3])
            local state=shared.environment.earthquakeState
            assert(state.restoreTicks.E1==nil and state.restoreTicks.E2==nil and state.cycle==1)
        ''')

    def test_timeout_keeps_existing_priority_and_skips_later_effects(self):
        self.h.lua.execute('''
            local run=fresh() run.elapsedTicks=179 run.environment.collapseTick=180
            local result=advance(run)
            assert(result.ok and result.dungeonTicks==1 and run.state=='TIMEOUT')
            assert(table.concat(order,',')=='timeout' and #routeViews==0)
            assert(run.environment.earthquakeState.overrides.E1==true and restoredCount()==0)
            assert(combatSteps==quakeCache.rules.SHARED_BOSS_MS_PER_DUNGEON_TICK/
                quakeCache.combat.STEP_MS-1)
        ''')

    def test_failed_boundary_restores_quake_tables_and_retry_expires(self):
        self.h.lua.execute('''
            for _,failure in ipairs({'summon','route'}) do
                local run=fresh() run.elapsedTicks=179
                local env,quake=run.environment,run.environment.earthquakeState
                local overrides,restoreTicks=quake.overrides,quake.restoreTicks
                local party,graph=run.parties.P01,run.graph
                failSummon=failure=='summon' failRoute=failure=='route'
                local failed=advance(run)
                assert(not failed.ok and failed.dungeonTicks==0 and run.elapsedTicks==179)
                assert(run.environment==env and env.earthquakeState==quake and run.graph==graph)
                assert(quake.overrides==overrides and quake.restoreTicks==restoreTicks and run.parties.P01==party)
                assert(overrides.E1==true and overrides.E2==true and restoreTicks.E1==180)
                assert(moves(run,'A')=='' and run.clock.inAuthorityAdvance~=true)
                failSummon,failRoute=false,false order,routeViews={},{}
                local retried=_SharedBossClockSupportLogic:AdvanceAuthority(run,1)
                assert(retried.ok and retried.dungeonTicks==1 and run.elapsedTicks==180)
                assert(table.concat(order,',')=='boss-clock,summon,mobility,effects,invasion,route')
                assert(moves(run,'A')=='B' and moves(run,'B')=='A,C' and #routeViews==1)
                assert(overrides.E1==nil and restoreTicks.E1==nil and quake.cycle==1)
            end
        ''')

    def test_player_live_boss_tick_remains_deferred(self):
        self.h.lua.execute('''
            local run=fresh() run.elapsedTicks=179 run.clock.drive=true
            run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            local result=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(run)
            assert(result.ok and result.deferred and run.elapsedTicks==179)
            assert(#order==0 and run.environment.earthquakeState.overrides.E1==true)
        ''')


if __name__ == '__main__':
    unittest.main()
