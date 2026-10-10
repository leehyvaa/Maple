"""Authored invasion entry, withdrawal, pacing and recovery. No player or live DB writes."""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
import dimensional_spawn_failure_regression as spawn_fixture
from shared_boss_runtime_persistence_regression import boot


def rows(name):
    with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')).open(encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source))


class InvasionEntryRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spawn_fixture.DimensionalSpawnFailureRegression.setUpClass()
        cls.h = spawn_fixture.DimensionalSpawnFailureRegression.h
        cls.lua = cls.h.lua

    def setUp(self):
        self.lua.execute('''
            makeSpawnRun();run.rules={bossCombatMode='SHARED_INCREMENTAL_V1'}
            npc.nodeId=otherNode;player.nodeId=spawnNode;run.graph.bossNodeId=otherNode
            player.actionGauge=0;player.mobility=10
        ''')

    def test_spawn_interrupts_gauge_before_pending_command_is_consumed(self):
        self.lua.execute('''
            local result=applySpawnCommand('CLOSE_DUNGEON')
            local party=run.parties.P01
            assert(result.ok and result.stopReason=='REPLAY')
            assert(run.elapsedTicks==1 and party.commandIndex==2)
            assert(party.pendingSharedBoss.bossKind=='DIMENSIONAL')
            assert(party.nodeId==spawnNode and run.environment.centralGateOpen)
            assert(run.environment.closureWarning~=true,'the interrupted original command still ran')
            assert(_DimensionalInvasionDomainLogic:HasPendingPlayerBattle(run))
            local second=_ManualExplorationRunDomainLogic:PrepareActionGauge(run,party)
            assert(second.interrupted and not second.ready and run.elapsedTicks==1)
        ''')

    def test_pending_preparation_stops_every_actor_selector_and_excludes_auto(self):
        self.lua.execute('''
            run.elapsedTicks=1
            assert(_DimensionalInvasionDomainLogic:Advance(run).stopReason=='REPLAY')
            assert(_ManualExplorationSimulationDomainLogic:SelectNextSimulationActor(run,100)==nil)
            assert(_ManualExplorationSimulationDomainLogic:SelectNextActingParty(run,100)==nil)
            assert(_ManualExplorationSimulationDomainLogic:SelectNextRivalParty(run)==nil)
            assert(run.elapsedTicks==1)
            run.autoMode=true;assert(not _DimensionalInvasionDomainLogic:HasPendingPlayerBattle(run))
            run.autoMode=false;player.state='ROUTED'
            assert(not _DimensionalInvasionDomainLogic:HasPendingPlayerBattle(run))
        ''')


class InvasionWithdrawalRegression(unittest.TestCase):
    def setUp(self):
        self.h = boot()
        self.lua = self.h.lua
        self.lua.execute('''
            r=makeRun();shared=_SharedBossEncounterDomainLogic
            _ExplorationRunQueryLogic={GetBossNodeId=function() return 'N1' end}
        ''')

    def test_live_main_battle_ends_neutrally_preserving_hp_loot_and_receipts(self):
        self.lua.execute('''
            local joined=shared:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{confirmPreparation=true})
            assert(joined.joined)
            local enc=shared:GetEncounter(r,joined.bossInstanceId)
            local p=r.parties.P01
            p.recoveredResources={dimension_crystal=7,dimension_crystal_fragment=29}
            p.oldReceipt={operationId='keep',amount=11}
            local hp=enc.hp
            local removed=shared:WithdrawMainBossForInvasion(r)
            assert(removed.ok and r.environment.centralGateOpen and not r.environment.bossDefeated)
            assert(enc.state=='EXPIRED' and enc.hp==hp and not p.bossEngaged and p.state=='ACTIVE')
            assert(p.recoveredResources.dimension_crystal==7 and p.oldReceipt.operationId=='keep')
            assert(p.lastCombatDefeat==nil and enc.settlementReceipt==nil)
            local ends=0
            for _,cue in ipairs(enc.runtime.cues) do
                if cue.type=='END' then ends=ends+1;assert(cue.winner=='CANCELLED' and cue.reason=='INVASION') end
            end
            assert(ends==1)
            assert(shared:WithdrawMainBossForInvasion(r).ok)
            local again=0;for _,cue in ipairs(enc.runtime.cues) do if cue.type=='END' then again=again+1 end end
            assert(again==ends and enc.settlementReceipt==nil)
            assert(shared:FinalizeDefeat(r,enc.bossInstanceId,'late').code=='BOSS_REMOVED_BY_INVASION')
            r.environment.invasionActive=true
            assert(shared:TryJoinFromLegacy(r,p,'MAIN',{}).code=='BOSS_REMOVED_BY_INVASION')
        ''')

    def test_hp_failure_rolls_back_withdrawal_before_gate_or_preparation_changes(self):
        self.lua.execute('''
            local joined=shared:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{confirmPreparation=true})
            local enc=shared:GetEncounter(r,joined.bossInstanceId)
            local original=r.parties.P01
            local prior=_HttpService:JSONEncode(r)
            shared.CommitActiveParticipantHp=function() return {ok=false,code='HP_PORT_REFUSED'} end
            local result=shared:WithdrawMainBossForInvasion(r)
            assert(not result.ok and result.code=='HP_PORT_REFUSED')
            assert(_HttpService:JSONEncode(r)==prior and r.parties.P01==original)
            assert(enc.state=='ENGAGED' and not r.environment.centralGateOpen)
        ''')

    def test_terminal_replay_retry_keeps_invasion_withdrawal_neutral(self):
        self.lua.execute('''
            local p=r.parties.P01
            local joined=shared:TryJoinFromLegacy(r,p,'MAIN',{confirmPreparation=true})
            local enc=shared:GetEncounter(r,joined.bossInstanceId)
            assert(shared:WithdrawMainBossForInvasion(r).ok)
            r.environment.invasionActive=true
            p.sharedBossReplayReady=true
            p.sharedBossReplayInstanceId=enc.bossInstanceId
            p.sharedBossReplayCombatId=enc.combatSerial
            p.sharedBossReplayCursor=#enc.runtime.cues
            local replay=shared:TakeReplayChunk(r,p)
            assert(replay.terminal and #replay.cues==1)
            assert(replay.cues[1].winner=='CANCELLED' and replay.cues[1].reason=='INVASION',
                'a replay retry turned main boss withdrawal into defeat')
            assert(enc.settlementReceipt==nil and not r.environment.bossDefeated)
        ''')

    def test_preparation_is_cancelled_but_completed_legacy_rewards_are_untouched(self):
        self.lua.execute('''
            local p=r.parties.P01
            assert(shared:TryJoinFromLegacy(r,p,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
            r.preparedCombat={sharedBoss=p.pendingSharedBoss,preview={preparation=true}}
            r.environment.bossSession={schemaVersion=2,status='VICTORY',receipt={operationId='old'}}
            assert(shared:WithdrawMainBossForInvasion(r).ok)
            assert(p.pendingSharedBoss==nil and r.preparedCombat==nil)
            assert(r.environment.bossSession.status=='VICTORY' and r.environment.bossSession.receipt.operationId=='old')
            local enc={bossKind='MAIN',state='DEFEATED',bossInstanceId='old',settlementReceipt={id='keep'}}
            r.environment.bossEncounters.old=enc
            assert(shared:WithdrawMainBossForInvasion(r).ok and enc.settlementReceipt.id=='keep')
        ''')

    def test_gate_overlay_and_erosion_do_not_mutate_frozen_layout(self):
        self.h.load_class('ExplorationRunQueryLogic', {'GetNodeForRun'})
        self.h.load_class('ManualExplorationMapViewPolicyLogic', {'BuildBossNodeHealth'})
        self.h.load_class('DimensionalInvasionDomainLogic', {'IsEroded'})
        self.lua.execute('''
            r.graph={bossNodeId='N1',adjacency={N1={}}}
            r.frozenNodeLayout={N1={nodeId='N1',nodeType='BOSS',encounterId='original'}}
            r.environment.invasionActive=true;r.environment.erodedNodes={}
            local gate=_ExplorationRunQueryLogic:GetNodeForRun(r,'N1')
            assert(gate.nodeType=='BOSS_GATE' and gate.encounterId=='')
            assert(r.frozenNodeLayout.N1.nodeType=='BOSS' and r.frozenNodeLayout.N1.encounterId=='original')
            assert(not _ManualExplorationMapViewPolicyLogic:BuildBossNodeHealth(r,r.parties.P01,'N1','BOSS').visible)
            r.environment.erodedNodes.N1=90
            assert(_ExplorationRunQueryLogic:GetNodeForRun(r,'N1').nodeType=='MONSTER')
        ''')

    def test_legacy_preparation_cannot_recreate_withdrawn_boss_or_rewards(self):
        self.h.load_class('ManualExplorationBossDomainLogic', {'ResolveSharedBossSession','RegisterBossParticipant'})
        self.lua.execute('''
            r.rules={};r.environment.invasionActive=true
            local p=r.parties.P01
            p.pendingNodeBattle={encounterKind='BOSS',battleKey='old-preparation'};p.bossEngaged=true
            r.preparedCombat={encounter={kind='BOSS'},preview={preparation=true}}
            r.environment.bossSession={status='ENGAGED',participantOrder={'P01'},participants={P01={}}}
            assert(shared:WithdrawMainBossForInvasion(r).ok)
            assert(p.pendingNodeBattle==nil and not p.bossEngaged and r.preparedCombat==nil)
            assert(r.environment.bossSession.status=='EXPIRED')
            _ManualExplorationBossDomainLogic:ResolveSharedBossSession(r,p,true)
            assert(not r.environment.bossDefeated and r.environment.bossHp==500)
            assert(not _ManualExplorationBossDomainLogic:RegisterBossParticipant(r,p))
        ''')

    def test_previously_earned_shared_kill_settles_once_instead_of_being_discarded(self):
        self.lua.execute('''
            local joined=shared:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{confirmPreparation=true})
            local enc=shared:GetEncounter(r,joined.bossInstanceId)
            enc.hp=0;enc.bossUnit.hp=0;enc.settlementPending=true
            assert(shared:WithdrawMainBossForInvasion(r).ok)
            assert(enc.state=='DEFEATED' and enc.settlementReceipt~=nil and r.environment.bossDefeated)
            local receipt=enc.settlementReceipt
            assert(shared:WithdrawMainBossForInvasion(r).ok and enc.settlementReceipt==receipt)
        ''')


class InvasionPacingRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=create_harness()
        for name in ('DimensionalInvasionDomainLogic','SharedBossEncounterDomainLogic','DeterministicRandomLogic'):
            cls.h.load_class(name)
        cls.h.load_class('DungeonExplorationRulesLogic', {'HashDeterministic','GetDimensionalInvaderDestination'})
        cls.lua=cls.h.lua

    def test_one_frontier_node_per_interval_and_old_run_reloads_without_erasing_progress(self):
        self.lua.execute('''
            local inv=_DimensionalInvasionDomainLogic
            local interval=_ExplorationRuleCatalogLogic:GetInteger('INVASION_EROSION_INTERVAL_TICKS')
            local r={seed=1,state='ACTIVE',elapsedTicks=100,parties={},partyOrder={},nodeStates={},
              graph={nodeOrder={'A','B','C'},adjacency={A={'B','C'},B={'A'},C={'A'}}},
              frozenNodeLayout={A={nodeType='REST'},B={nodeType='PORT'},C={nodeType='BOSS'}},
              environment={invasionActive=true,invasionStartTick=1,erodedNodes={A=1},erosionRevision=1,
              dimensionalBoss={defeated=true,hp=0},retainedReceipt={id='earned'},portOpenTick=360}}
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(r))
            assert(inv:Advance(restored).ok)
            assert(restored.environment.invasionNextSpreadTick==100+interval)
            assert(restored.environment.erosionRevision==1 and restored.environment.erodedNodes.A==1)
            local raw=_HttpService:JSONEncode(restored)
            restored=_HttpService:JSONDecode(raw);assert(inv:Advance(restored).ok)
            assert(restored.environment.invasionNextSpreadTick==100+interval,'repeated load changed the clock')
            assert(restored.environment.erosionRevision==1 and restored.environment.erodedNodes.A==1)
            restored.elapsedTicks=100+interval;assert(inv:Advance(restored).ok)
            assert(restored.environment.erosionRevision==2,'frontier spread was not bounded to one node')
            assert(inv:Advance(restored).ok and restored.environment.erosionRevision==2)
            restored.elapsedTicks=100+2*interval;assert(inv:Advance(restored).ok)
            assert(restored.environment.erosionRevision==3)
            assert(restored.environment.retainedReceipt.id=='earned' and restored.environment.portOpenTick==360)
            assert(restored.environment.dimensionalBoss.hp==0 and restored.environment.dimensionalBoss.defeated)
        ''')

    def test_all_authored_dungeons_keep_uneroded_nodes_until_regular_ports_open(self):
        nodes={r['nodeId']:{**r,'x':float(r['x']),'y':float(r['y'])} for r in rows('DungeonNodeData')}
        membership=rows('DungeonGraphNodeData');edges=rows('DungeonEdgeData')
        grade={key:int(r['portOpenTick']) for r in rows('ExplorationGradeRuleData')
               for key in [r['gradeId'], *r['aliasesPipe'].split('|')] if key}
        mobility={r['dungeonId']:int(r['mobility']) for r in rows('DungeonDimensionalBossPoolData')}
        for dungeon in rows('DungeonCatalogData'):
            with self.subTest(dungeon=dungeon['dungeonId']):
                ids=[r['nodeId'] for r in membership if r['graphId']==dungeon['nodeMapId'] and r['enabled']=='true']
                adjacency={n:[] for n in ids}
                for edge in edges:
                    a,b=edge['fromNodeId'],edge['toNodeId']
                    if a in adjacency and b in adjacency:adjacency[a].append(b);adjacency[b].append(a)
                port=grade[dungeon['grade']];speed=mobility[dungeon['dungeonId']]
                interval=int(next(r['value'] for r in rows('ExplorationNumericRuleData') if r['ruleId']=='INVASION_EROSION_INTERVAL_TICKS'))
                self.assertLess(1+(port-1)//interval+((port-1)*speed)//100,len(ids),'even all distinct visits must leave an un-eroded node')
                self.lua.globals().graph=self.lua.table_from({'nodeOrder':ids,'adjacency':adjacency},recursive=True)
                self.lua.globals().layout=self.lua.table_from({n:nodes[n] for n in ids},recursive=True)
                self.lua.globals().portTick=port;self.lua.globals().speed=speed
                self.lua.globals().spreadInterval=interval
                self.lua.execute('''
                    local inv=_DimensionalInvasionDomainLogic
                    for seed=1,8 do
                        local r={seed=seed,state='ACTIVE',elapsedTicks=1,graph=graph,frozenNodeLayout=layout,parties={},partyOrder={},nodeStates={},
                          environment={invasionActive=true,invasionStartTick=1,invasionNextSpreadTick=1+spreadInterval,portOpenTick=portTick}}
                        local node=inv:ChooseCornerNode(r);inv:ErodeNode(r,node,1)
                        local gauge=0
                        for tick=2,portTick do
                            r.elapsedTicks=tick;gauge=gauge+speed;assert(inv:Advance(r).ok)
                            if gauge>=100 then
                                gauge=gauge-100
                                node=_DungeonExplorationRulesLogic:GetDimensionalInvaderDestination(seed,tick,'DIMENSIONAL_BOSS',graph.nodeOrder,node)
                                inv:ErodeNode(r,node,tick)
                            end
                        end
                        assert(r.environment.erosionRevision<#graph.nodeOrder)
                        assert(r.environment.portOpenTick==portTick and r.environment.centralGateOpen)
                    end
                ''')


class InvasionPresentationRecoveryRegression(unittest.TestCase):
    def test_stale_preparation_loads_current_run_and_returns_through_registered_route(self):
        h=create_harness();h.load_class('ManualExplorationRequestViewPolicyLogic')
        h.lua.execute('''
            _ManualExplorationActivityPresenterLogic={FormatRequestError=function(_,code) return code end}
            _UIPresentationEventBusLogic={DecodeObject=function(_,raw) return _HttpService:JSONDecode(raw) end}
            local policy=_ManualExplorationRequestViewPolicyLogic
            local state={requestPhase='COMMAND:START_COMBAT',now=10,requestTimeoutSeconds=12,run={runId='R'}}
            local failed=policy:ProcessLoadOperationFailure('ManualCommand','COMBAT_NOT_PREPARED',state,{})
            assert(failed.request.kind=='DETAIL' and state.requestPhase=='LOADING:PREPARATION_RECOVERY')
            local loaded=policy:ProcessLoadOperationLoadSuccess('ManualRunDetail',_HttpService:JSONEncode({
              activeRun={state='ACTIVE_WAITING_INPUT',run={runId='R',manual={graph={},environment={invasionActive=true,centralGateOpen=true}}}}}),state,{})
            assert(loaded.navigateAction=='RESUME_MANUAL' and loaded.request==nil)
            assert(state.requestPhase=='IDLE' and state.run.runId=='R')
        ''')


if __name__=='__main__':
    unittest.main(verbosity=2)
