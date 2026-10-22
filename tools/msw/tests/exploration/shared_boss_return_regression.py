"""Authored shared-boss return boundaries; UI, combat and storage remain host ports."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class SharedBossReturnRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        for name in ("SharedBossEncounterDomainLogic", "ExplorationRunQueryLogic",
                     "AsyncSnapshotLogic", "ManualExplorationMapViewPolicyLogic"):
            cls.h.load_class(name)
        cls.h.load_class("PlayerRunStateSupportLogic", {
            "SupportAcknowledgeBattleReplay", "SupportFinalizeManualCommandSettlement",
            "SupportBuildManualCommandResult"})
        cls.h.load_class("ManualExplorationSimulationDomainLogic", {"AdvanceUntilStop"})
        cls.h.load_class("ManualExplorationCommandDomainLogic", {"SupportApplyCommandCore"})
        cls.h.load_class("AutoExplorationPartyIdentityLogic")
        # Runs without nodeLootRuleVersion keep the uncapped bag; the real gate proves that.
        cls.h.load_class("NodeLootDomainLogic")
        cls.h.load_class("DimensionalInvasionDomainLogic", {"HasPendingPlayerBattle"})
        cls.h.load_class("PlayerRunStateComponent", {"PublishSharedBossReplay"})
        cls.h.load_class("ExplorationBattleReplayPersistenceLogic", {"Load"})
        cls.h.load_class("PlayerRunStateClientProjectionSupportLogic", {"CopyClientSafe"})
        cls.h.load_class("ExpeditionCombatSessionOrchestratorLogic", {
            "Install", "GetContext", "HandleReplayPresentationEvent"})

    def setUp(self):
        self.lua.execute("""
            reportCalls = 0
            _DungeonResultReportLogic = {Build=function(self, manual, mode, terminal)
                assert(terminal and manual.parties.p.state ~= 'ACTIVE')
                reportCalls=reportCalls+1
                return {summary={exitCode='FORCED_ROUTED'}}
            end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            _ManualExplorationSimulationDomainLogic.SelectNextSimulationActor=function(self,run)
                return {kind='PARTY',party=run.parties.p} end
            _ManualExplorationSimulationDomainLogic.TryResolveDeferredNodeFunctionIfReady=function() return false end
            support=_PlayerRunStateSupportLogic
            handle={EncodeData=function(self,data) return _HttpService:JSONEncode(data) end,
                Success=function(self,run,version,mutated)
                    return {ok=true,run=copy(run),version=version,mutated=mutated} end,
                Failure=function(self,code,version) return {ok=false,code=code,version=version} end}
            function returnData(state)
                local party={partyId='p',state=state,nodeId='retreat',bossEngaged=false,
                    resourceScore=80,retainedRewardBp=0,injuryCause='DIMENSIONAL_BOSS_FAILURE',
                    recoveredResources={dimension_crystal_fragment=15}}
                local manual={playerPartyId='p',parties={p=party},state='ACTIVE',
                    currentNodeType='MONSTER',stopReason=state=='ACTIVE' and 'COMBAT_DEFEAT_PUSHBACK' or 'SETTLEMENT',
                    frozenNodeLayout={retreat={nodeId='retreat',nodeType='REST'}},environment={}}
                return {state='ACTIVE_WAITING_INPUT',version=7,run={runId='run',state='ACTIVE_WAITING_INPUT',
                    version=7,currentNodeId='battle',pendingBattle={battleId='replay'},manual=manual}}
            end
        """)

    def test_routed_live_defeat_ack_publishes_terminal_settlement_once(self):
        self.lua.execute("""
            data=returnData('FORCED_ROUTED')
            local result=support:SupportAcknowledgeBattleReplay(data,handle,'replay','ack')
            assert(result.ok and data.run.pendingBattle==nil)
            assert(data.state=='FINISHED_UNCLAIMED' and result.run.state=='FINISHED_UNCLAIMED',
                'live defeat returned an unplayable ACTIVE run instead of settlement')
            assert(result.stopReason=='SETTLEMENT' and reportCalls==1)
            assert(data.run.rewardAmount==0 and data.run.injuryCause=='DIMENSIONAL_BOSS_FAILURE')
            assert(data.run.manual.parties.p.recoveredResources.dimension_crystal_fragment==15)
            local retry=support:SupportAcknowledgeBattleReplay(data,handle,'replay','ack-retry')
            assert(retry.ok and not retry.mutated and reportCalls==1 and data.version==8)
        """)

    def test_recoverable_live_defeat_ack_refreshes_map_location_without_settlement(self):
        self.lua.execute("""
            data=returnData('ACTIVE')
            local result=support:SupportAcknowledgeBattleReplay(data,handle,'replay','ack')
            assert(result.ok and data.state=='ACTIVE_WAITING_INPUT' and reportCalls==0)
            assert(data.run.currentNodeId=='retreat' and data.run.manual.currentNodeType=='REST',
                'ACK published the pre-defeat node after server relocation')
            assert(result.stopReason=='COMBAT_DEFEAT_PUSHBACK')
            local actions=_ManualExplorationMapViewPolicyLogic:BuildContextActions(data.run.manual,'REST')
            assert(actions.firstEnabled and actions.secondEnabled and not actions.hideCombatActions)
        """)

    def test_wrong_ack_cannot_finalize_or_release_the_pending_battle(self):
        self.lua.execute("""
            data=returnData('FORCED_ROUTED')
            local before=_HttpService:JSONEncode(data)
            local result=support:SupportAcknowledgeBattleReplay(data,handle,'other','ack')
            assert(not result.ok and result.code=='BATTLE_REPLAY_ID_MISMATCH')
            assert(_HttpService:JSONEncode(data)==before and reportCalls==0)
        """)

    def test_saved_record_round_trip_keeps_existing_loot_and_receipts_on_ack_retry(self):
        self.lua.execute("""
            local data=returnData('FORCED_ROUTED')
            data.schemaVersion=1;data.run.schemaVersion=1
            data.run.manual.processedCombatDefeatKeys={schemaVersion=1,kill={battleKey='kill',routed=true}}
            data.run.manual.environment.bossEncounters={dim={schemaVersion=1,hp=0,maxHp=100,
                settlementReceipt={bossInstanceId='dim',defeatEventId='done',crystalAllocations={{key='p',quantity=1}}}}}
            data.run.manual.parties.p.monsterDropBattleKeys={schemaVersion=1,battle=true}
            storedOriginal=_HttpService:JSONEncode({loot=data.run.manual.parties.p.recoveredResources,
                defeats=data.run.manual.processedCombatDefeatKeys,
                rewards=data.run.manual.environment.bossEncounters,
                drops=data.run.manual.parties.p.monsterDropBattleKeys})
            -- Stored full-run shape predates this fix; ACK requires no new schema fields or migration.
            data=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
            assert(support:SupportAcknowledgeBattleReplay(data,handle,'replay','ack').ok)
            data=_HttpService:JSONDecode(_HttpService:JSONEncode(data))
            assert(support:SupportAcknowledgeBattleReplay(data,handle,'replay','retry').ok)
            assert(data.version==8 and reportCalls==1 and data.run.runId=='run')
            storedAfter=_HttpService:JSONEncode({loot=data.run.manual.parties.p.recoveredResources,
                defeats=data.run.manual.processedCombatDefeatKeys,
                rewards=data.run.manual.environment.bossEncounters,
                drops=data.run.manual.parties.p.monsterDropBattleKeys})
        """)
        self.assertEqual(json.loads(self.lua.globals().storedOriginal), json.loads(self.lua.globals().storedAfter))

    def test_another_squads_boss_fight_does_not_hold_recovered_player_input(self):
        self.lua.execute("""
            local data=returnData('ACTIVE')
            local manual=data.run.manual
            manual.environment.bossEncounters={dim={state='ENGAGED',participantsByParty={npc={active=true}}}}
            manual.stopReason='BOSS_SESSION_WAITING'
            local result=_ManualExplorationSimulationDomainLogic:AdvanceUntilStop(manual,'p',2,2,1,'old','old')
            assert(result.ok and result.stopReason=='USER_CHOICE',
                'another squad kept the recovered player in BOSS_SESSION_WAITING')
            manual.parties.p.bossEngaged=true
            manual.stopReason='BOSS_SESSION_WAITING'
            local waiting=_ManualExplorationSimulationDomainLogic:AdvanceUntilStop(manual,'p',2,2,1,'old','old')
            assert(waiting.ok and waiting.stopReason=='BOSS_SESSION_WAITING')
        """)

    def test_wait_reason_follows_local_participation_for_every_boss_kind(self):
        self.lua.execute("""
            local domain=_ManualExplorationCommandDomainLogic
            domain.ValidateApplyCommandPreconditions=function(self,run)
                return {ok=true,party=run.parties.p,percentCap=100,gaugeReady=100,bossNodeId='battle'} end
            domain.ExecuteApplyCommandAction=function() return {ok=true,stop='BOSS_SESSION_WAITING'} end
            domain.AppendTrace=function() end
            _ManualExplorationEnvironmentDomainLogic={UpdateEarthquake=function() end,
                UpdateEnvironment=function() return {ok=true} end}
            for _,kind in ipairs({'BOSS','HIDDEN_BOSS','DIMENSIONAL_BOSS'}) do
                for _,engaged in ipairs({false,true}) do
                    local data=returnData('ACTIVE')
                    local manual=data.run.manual
                    manual.parties.p.lastCombatDefeat={defeatKind=kind}
                    manual.parties.p.bossEngaged=engaged
                    local result=domain:SupportApplyCommandCore(manual,'p','SKIP_NODE','',1,'old','old')
                    assert(result.ok and result.stopReason==(engaged and 'BOSS_SESSION_WAITING' or 'COMBAT_DEFEAT_PUSHBACK'),
                        'old defeat kind overrode current combat ownership: '..kind)
                end
            end
        """)

    def test_moving_boss_reuses_hp_and_ledger_at_its_new_node(self):
        self.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local run={seed=4,rules={bossCombatMode='SHARED_INCREMENTAL_V1'},environment={}}
                local id=_SharedBossEncounterDomainLogic:InstanceId(run,kind)
                local first=_SharedBossEncounterDomainLogic:EnsureEncounter(run,id,
                    {bossKind=kind,nodeId='old',hp=80,maxHp=100,monsterId='boss'})
                first.contributionLedger.p={damage=20}
                first.combatSerial=3
                local again=_SharedBossEncounterDomainLogic:EnsureEncounter(run,id,
                    {bossKind=kind,nodeId='new',hp=100,maxHp=100,monsterId='boss'})
                assert(again==first and again.nodeId=='new','roaming encounter kept its old node')
                assert(again.hp==80 and again.combatSerial==3 and again.contributionLedger.p.damage==20)
                again.state='ENGAGED'
                _SharedBossEncounterDomainLogic:EnsureEncounter(run,id,{bossKind=kind,nodeId='wrong'})
                assert(again.nodeId=='new','active combat location changed during a join')
            end
        """)

    def test_defeated_roaming_boss_remains_defeated_when_movement_releases(self):
        self.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local actor={defeated=true,active=false,encounterState='DEFEATED',
                    movementFrozenByCombat=true,movementStateBeforeEngage='NONE',actionGauge=23}
                local run={environment={hiddenBoss=actor,dimensionalBoss=actor}}
                _SharedBossEncounterDomainLogic:ReleaseMovement(run,{bossKind=kind})
                assert(actor.encounterState=='DEFEATED' and not actor.movementFrozenByCombat,
                    'movement release overwrote the committed boss death')
                assert(actor.actionGauge==23 and actor.defeated and not actor.active)
            end
        """)

    def test_dimensional_reward_failure_restores_original_party_and_runtime_aliases(self):
        self.lua.execute("""
            local party={partyId='p',state='ACTIVE',bossEngaged=true,
                recoveredResources={dimension_crystal=2}}
            local boss={id='boss',boss=true,hp=0,maxHp=100,alive=false}
            local encounter={bossInstanceId='dim',bossKind='DIMENSIONAL',tier='DIMENSIONAL',
                state='ENGAGED',hp=0,maxHp=100,bossUnit=boss,runtime={units={boss}},
                contributionLedger={p={damage=100,joinOrder=1}},slots={'p','',''},
                participantsByParty={p={active=true}},monsterId='boss'}
            local run={parties={p=party},environment={bossEncounters={dim=encounter},
                invasionActive=true,erodedNodes={A=5},
                dimensionalBoss={active=true,defeated=false,encounterState='ENGAGED'}},sharedBossFailSettlement=true}
            _ManualRewardSummaryDomainLogic={
                AllocateLargestRemainder=function(self,total,rows)
                    return {ok=true,allocations={{key=rows[1].key,quantity=total}}} end,
                AddRecoveredResources=function(self,p,rows)
                    for key,qty in pairs(rows) do p.recoveredResources[key]=(p.recoveredResources[key] or 0)+qty end end,
                BuildCandidate=function() return {ok=true} end}
            local failed=_SharedBossEncounterDomainLogic:FinalizeDefeat(run,'dim','kill')
            assert(not failed.ok and failed.code=='SETTLEMENT_COMMIT_FAILED')
            assert(run.parties.p==party and encounter.bossUnit==boss and encounter.runtime.units[1]==boss,
                'reward rollback invalidated aggregate references still held by the clock')
            assert(party.recoveredResources.dimension_crystal==2 and party.bossEngaged)
            assert(encounter.settlementReceipt==nil and encounter.state=='ENGAGED')
            assert(run.environment.erodedNodes.A==5 and run.environment.invasionActive)
            local retried=_SharedBossEncounterDomainLogic:FinalizeDefeat(run,'dim','kill')
            assert(retried.ok and party.recoveredResources.dimension_crystal==3)
            assert(_SharedBossEncounterDomainLogic:FinalizeDefeat(run,'dim','kill').alreadyDefeated)
            assert(party.recoveredResources.dimension_crystal==3)
        """)

    def test_uncommitted_terminal_combat_cannot_release_replay_or_advance_past_end(self):
        self.lua.execute("""
            for _,pending in ipairs({'settlementPending','roundEndPending','participantDetachPending'}) do
                local party={partyId='p',bossEngaged=true,sharedBossReplayInstanceId='dim',
                    sharedBossReplayReady=true,sharedBossReplayCombatId=1,sharedBossReplayCursor=0}
                local encounter={bossInstanceId='dim',state='ENGAGED',hp=0,maxHp=100,combatSerial=1,
                    runtime={terminal=true,currentTick=9,cues={
                        {type='DAMAGE',tick=8},{type='END',tick=9,winner='PARTY'}}}}
                encounter[pending]=true
                local run={environment={bossEncounters={dim=encounter}}}
                local chunk=_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)
                assert(chunk~=nil and not chunk.terminal and #chunk.cues==1,
                    'failed gameplay commit released the combat outro')
                assert(party.sharedBossReplayCursor==1 and party.sharedBossReplayInstanceId=='dim')
                assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)==nil)
                encounter[pending]=nil;encounter.state='DEFEATED';party.bossEngaged=false
                local committed=_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)
                assert(committed.terminal and #committed.cues==1 and committed.cues[1].type=='END')
                assert(party.sharedBossReplayInstanceId==nil)
                assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)==nil)
            end
        """)

    def test_lost_live_transport_recovers_committed_end_from_existing_retained_replay(self):
        self.lua.execute("""
            local party={partyId='p',bossEngaged=false,sharedBossReplayInstanceId='dim',
                sharedBossReplayReady=true,sharedBossReplayCombatId=1,sharedBossReplayCursor=0}
            local encounter={bossInstanceId='dim',state='IDLE',hp=50,maxHp=100,combatSerial=1,
                runtime={terminal=false,currentTick=9,cues={{type='END',tick=9,winner='MONSTER'}}}}
            local data={run={runId='run',pendingBattle={battleId='battle',storageModel='EPHEMERAL_RUN_V1'},
                manual={playerPartyId='p',parties={p=party},environment={bossEncounters={dim=encounter}}}}}
            local retained={battleId='battle',replay={streamMode='LIVE',runId='run',bossInstanceId='dim',
                combatId=1,terminal=false,cues={{type='SPAWN',tick=0}}}}
            local state=setmetatable({_T={ephemeralBattleReplays={run=retained}},
                Entity={PlayerComponent={UserId='u',ProfileCode='owner'}}},{__index=_PlayerRunStateComponent})
            state.ReceiveSharedBossReplay=function() end -- Client no longer owns the closed battle view.
            state:PublishSharedBossReplay(data)
            assert(party.sharedBossReplayInstanceId==nil)
            local owner={PlayerComponent=state.Entity.PlayerComponent,GetComponent=function() return state end}
            local loaded=_ExplorationBattleReplayPersistenceLogic:Load(owner,data.run)
            assert(loaded.ok and loaded.replay.terminal and loaded.replay.cues[2].type=='END',
                'reopening returned the initial LIVE roster after terminal transport was consumed')
            assert(loaded.replay.cues[2].winner=='MONSTER' and data.run.pendingBattle.battleId=='battle')
            loaded.replay.cues[2].winner='PARTY'
            local retry=_ExplorationBattleReplayPersistenceLogic:Load(owner,data.run)
            assert(retry.replay.cues[2].winner=='MONSTER','recovery replay escaped by reference')
            state:PublishSharedBossReplay(data)
            assert(#retained.replay.cues==2,'quiet transport duplicated the terminal cue')
        """)

    def test_recovered_committed_victory_stages_recap_without_waiting_for_a_chunk(self):
        self.lua.execute("""
            local starts,recaps=0,0
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(self,topic,action,json)
                return _HttpService:JSONDecode(json) end}
            _BossVictoryOverlayLogic={StageVictory=function(self,victory)
                assert(victory.bossInstanceId=='dim' and victory.rows[1].quantity==1)
                recaps=recaps+1 end}
            local orchestration=_ExpeditionCombatSessionOrchestratorLogic
            orchestration:Install('recovery',{BeginCombatReplay=function() starts=starts+1 end})
            local replay={streamMode='LIVE',terminal=true,bossInstanceId='dim',combatId=1,
                victory={bossInstanceId='dim',rows={{resourceId='dimension_crystal',quantity=1}}}}
            orchestration:HandleReplayPresentationEvent('recovery',{
                Topic='REPLAY',Action='BEGIN',PayloadJson=_HttpService:JSONEncode(replay)})
            assert(starts==1 and recaps==1,'completed recovery lost its committed reward recap')
            replay.terminal=false
            orchestration:HandleReplayPresentationEvent('recovery',{
                Topic='REPLAY',Action='BEGIN',PayloadJson=_HttpService:JSONEncode(replay)})
            assert(starts==2 and recaps==1,'running replay presented an uncommitted recap')
        """)

    def test_live_roster_cannot_publish_uncommitted_runtime_terminal(self):
        self.lua.execute("""
            local previous=_HeadlessCombatLogic
            _HeadlessCombatLogic={SimRuleVersion='placement-hex-56-rival-loadout-v13',
                EmitBattleSpawnCues=function(self,units,cues)
                    table.insert(cues,{type='SPAWN',unitId='boss',team='MONSTER'}) end}
            local encounter={bossInstanceId='dim',state='ENGAGED',hp=0,maxHp=100,combatSerial=1,
                runtime={terminal=true,currentTick=9,units={}}}
            local replay=_SharedBossEncounterDomainLogic:BuildRosterReplay(encounter,'p',false)
            _HeadlessCombatLogic=previous
            assert(replay.streamMode=='LIVE' and replay.terminal==false,
                'late LIVE entrance completed before reward or defeat commit')
        """)

    def test_next_npc_round_cannot_hide_the_players_previous_round_end(self):
        self.lua.execute("""
            local party={partyId='p',bossEngaged=false,sharedBossReplayInstanceId='dim',
                sharedBossReplayReady=true,sharedBossReplayCombatId=1,sharedBossReplayCursor=0}
            local encounter={bossInstanceId='dim',state='ENGAGED',hp=70,maxHp=100,combatSerial=2,
                runtime={terminal=false,currentTick=11,cues={
                    {type='DEATH',tick=9,unitId='p:1'},
                    {type='END',tick=9,winner='MONSTER',combatSerial=1},
                    {type='SPAWN',tick=10,unitId='npc:1'},
                    {type='DAMAGE',tick=11,amount=30}}}}
            local run={environment={bossEncounters={dim=encounter}}}
            local before=_HttpService:JSONEncode(encounter)
            local chunk=_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)
            assert(chunk~=nil and chunk.terminal and chunk.combatId==1 and #chunk.cues==2,
                'NPC rejoin replaced the round needed to release the player replay')
            assert(chunk.cues[2].type=='END' and chunk.cues[2].winner=='MONSTER' and chunk.victory==nil)
            assert(party.sharedBossReplayInstanceId==nil and party.sharedBossReplayCursor==2)
            assert(before==_HttpService:JSONEncode(encounter),'transport mutated the new NPC fight')
            assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)==nil)
            party.sharedBossReplayInstanceId='dim';party.bossEngaged=true
            assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(run,party)==nil,
                'previous round transport must not terminate a new active participation')
        """)


if __name__ == '__main__':
    unittest.main(verbosity=2)
