"""Boss entry waits for formation; late joins preserve the running fight and RAM skill queues."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
from shared_boss_runtime_persistence_regression import boot


class SharedBossPreparation(unittest.TestCase):
    def test_transport_ready_uses_owned_ingress_and_revalidates_run_after_queue(self):
        h = create_harness()
        h.load_class('GameRequestBridgeExplorationLogic', {'RequestSharedBossReplayReady'})
        h.load_class('GameRequestBridgeSupportLogic', {'IsCallerBridge', 'IsRequestEnvelope'})
        h.load_class('PlayerRunStateComponent', {'MarkSharedBossReplayReady'})
        h.lua.execute('''
            local ready=_PlayerRunStateComponent
            local party={sharedBossReplayInstanceId='boss',sharedBossReplayCombatId=2,sharedBossReplayReady=false}
            local data={run={runId='run',manual={playerPartyId='P01',parties={P01=party}}}}
            ready.GetEphemeralRuntimeData=function(_,runId)return runId=='run' and data or nil end
            local owner={PlayerComponent={UserId='owner'}}
            local bridge={Entity=owner}
            owner.GetComponent=function(_,key)
                if key=='script.GameRequestBridgeComponent' then return bridge end
                if key=='script.PlayerRunStateComponent' then return ready end
            end
            _UserService={GetUserEntityByUserId=function(_,id)return id=='owner' and owner or nil end}
            local admitted,authorized=true,true
            local queued,count=nil,0
            local support=_GameRequestBridgeSupportLogic
            support.RunRequest=function(_,candidate,userId,name,invoke)
                assert(candidate==bridge and userId=='owner' and name=='RequestSharedBossReplayReady')
                if admitted then count=count+1;queued=invoke end
            end
            support.AuthorizeRead=function(_,candidate,userId)assert(userId=='owner');return authorized and 'OK' or 'LOAD_NOT_READY' end
            local rpc=_GameRequestBridgeExplorationLogic
            senderUserId='foreign';rpc:RequestSharedBossReplayReady(bridge,'run','boss',2)
            senderUserId='owner';rpc:RequestSharedBossReplayReady(nil,'run','boss',2)
            rpc:RequestSharedBossReplayReady(bridge,string.rep('x',16385),'boss',2)
            rpc:RequestSharedBossReplayReady(bridge,'run','boss',2.5)
            rpc:RequestSharedBossReplayReady(bridge,'run','boss',0)
            assert(count==0 and not party.sharedBossReplayReady)
            admitted=false;rpc:RequestSharedBossReplayReady(bridge,'run','boss',2)
            assert(count==0 and not party.sharedBossReplayReady)
            admitted=true;rpc:RequestSharedBossReplayReady(bridge,'run','boss',2)
            assert(count==1 and not party.sharedBossReplayReady)
            party.sharedBossReplayCombatId=3;senderUserId='foreign';queued()
            assert(not party.sharedBossReplayReady,'queued prior round changed a new fight')
            party.sharedBossReplayCombatId=2;authorized=false;queued()
            assert(not party.sharedBossReplayReady,'unhydrated account released transport')
            authorized=true;queued();assert(party.sharedBossReplayReady)
            queued();assert(party.sharedBossReplayReady,'duplicate readiness must remain idempotent')
        ''')

    def test_late_live_replay_clock_starts_at_captured_tick(self):
        h = create_harness()
        h.load_class('CombatReplayDirectorLogic',{'StartReplay','BeginReplayAfterIntro'})
        h.lua.execute('''
            local d=_CombatReplayDirectorLogic
            d.StopReplay=function() end;d.ScheduleTick=function() end
            _HttpService.JSONDecode=function() return {replay={streamMode='LIVE',currentTick=900,
                stepSeconds=.05,cues={{type='SPAWN',tick=900}},cueLimit=1}} end
            _ExpeditionPresentationRuleCatalogLogic={GetNumber=function() return 1 end,
                IsReplaySpeedSupported=function() return true end}
            _GameAudioPresentationLogic={}
            _UIPresentationEventBusLogic={Replay=function() end}
            d:StartReplay('fixture')
            assert(d.CursorTick==900)
            d.CueIndex=2;d.IntroActive=true
            d:BeginReplayAfterIntro()
            assert(d.CursorTick==900 and d.CombatStarted,'quiet late join rewound to zero')
        ''')

    def test_saved_shared_run_can_release_live_transport_without_rejoining_or_rewriting(self):
        h = create_harness()
        h.load_class('PlayerRunStateComponent', {'GetData', 'IsEphemeralHeader', 'MarkSharedBossReplayReady'})
        h.load_class('SharedBossEncounterDomainLogic', {'GetEncounter', 'TakeReplayChunk'})
        h.lua.execute('''
            local r=_PlayerRunStateComponent
            r.GetEphemeralRuntimeData=function() return nil end
            local saved={version=9,run={runId='saved-run',state='ACTIVE',manual={
                playerPartyId='P01',rules={bossCombatMode='SHARED_INCREMENTAL_V1'},
                parties={P01={partyId='P01',bossEngaged=true,sharedBossReplayReady=false,
                    sharedBossReplayInstanceId='boss',sharedBossReplayCombatId=2,sharedBossReplayCursor=0}},
                environment={bossEncounters={boss={bossInstanceId='boss',state='ENGAGED',
                    combatSerial=2,hp=77,maxHp=100,contributionLedger={P01={damage=23}},
                    runtime={currentTick=40,terminal=false,rng={state=11,drawIndex=3},
                        cues={{type='DAMAGE',tick=40,unitId='boss',amount=23}}}}}}}}}
            r.PayloadJson=_HttpService:JSONEncode(saved)
            local raw=r.PayloadJson
            local data=r:GetData();local manual=data.run.manual;local party=manual.parties.P01
            assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(manual,party)==nil)
            r:MarkSharedBossReplayReady('another-run','boss',2)
            r:MarkSharedBossReplayReady('saved-run','another-boss',2)
            r:MarkSharedBossReplayReady('saved-run','boss',3)
            assert(not party.sharedBossReplayReady,'stale readiness changed the saved fight')
            r:MarkSharedBossReplayReady('saved-run','boss',2)
            assert(party.sharedBossReplayReady,'saved-format shared boss transport stayed locked')
            local chunk=_SharedBossEncounterDomainLogic:TakeReplayChunk(manual,party)
            assert(chunk and #chunk.cues==1 and chunk.cues[1].sequence==1)
            assert(_SharedBossEncounterDomainLogic:TakeReplayChunk(manual,party)==nil)
            r:MarkSharedBossReplayReady('saved-run','boss',2)
            local encounter=manual.environment.bossEncounters.boss
            assert(encounter.hp==77 and encounter.runtime.currentTick==40 and encounter.runtime.rng.drawIndex==3)
            assert(encounter.contributionLedger.P01.damage==23 and r.PayloadJson==raw)
            assert(r:GetData()==data,'readiness discarded the authoritative cache')
            r.PayloadJson=_HttpService:JSONEncode({version=9,run={runId='saved-run',
                storageModel='EPHEMERAL_RUN_V1',manual=manual}})
            r.CachedJson='';r.CachedData=nil
            local header=r:GetData();header.run.manual.parties.P01.sharedBossReplayReady=false
            r:MarkSharedBossReplayReady('saved-run','boss',2)
            assert(not header.run.manual.parties.P01.sharedBossReplayReady,
                'missing ephemeral RAM was treated as a saved-format fight')
        ''')

    def test_produced_live_roster_enters_current_replay_instead_of_legacy_result_only(self):
        h = boot()
        h.load_class('ExpeditionCombatSessionOrchestratorLogic',{'BeginCombatReplay'})
        h.lua.execute('''
            local started,began=false,false
            local enc={bossInstanceId='boss',combatSerial=1,hp=600,maxHp=600,
                runtime={currentTick=37,terminal=false,units={{id='boss',team='MONSTER',boss=true,hp=600,maxHp=600}}}}
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(self,units,cues)
                table.insert(cues,{type='SPAWN',unitId='boss',team='MONSTER',boss=true,tick=0})
            end
            local replay=_SharedBossEncounterDomainLogic:BuildRosterReplay(enc,'P01',false)
            assert(replay.simRuleVersion=='placement-hex-56-rival-loadout-v13')
            assert(_SharedBossEncounterDomainLogic:BuildRosterReplay(enc,'P01',true).streamMode==nil)
            local orchestrator=_ExpeditionCombatSessionOrchestratorLogic
            orchestrator.ClearPostCombatTransitionTimer=function() end
            orchestrator.GetContext=function() return {
                SetCombatPresentationKind=function() end,GetCombatPresentationKind=function() return 'BOSS' end,
                GetBattlePanel=function() return {Enable=true} end,GetReplayOwner=function() return 'MANUAL' end
            } end
            _PlacementCombatPresenterLogic={Preparing=true,PreparedSessionKey='default',
                BeginWithCompletion=function() began=true end,ApplyCue=function() error('premature END') end}
            _PartyStatusHudSinkLogic={EnterManualReplay=function() end}
            _CombatReplayDirectorLogic={StopReplay=function() error('current live roster rejected as legacy') end,
                ContinueStartupAfterReady=function() started=true end}
            orchestrator:BeginCombatReplay('default',replay)
            assert(began and started)
        ''')

    def test_shared_drag_keeps_false_reservation_and_live_rpc_filters_identity(self):
        h = create_harness()
        h.load_class('PlacementCombatDragLogic',{'IsReservedCell'})
        h.load_class('PlayerRunStateComponent',{'ReceiveSharedBossReplay'})
        h.load_class('ExpeditionCombatSessionOrchestratorLogic',{'HandleReplayPresentationEvent'})
        h.lua.execute('''
            local drag=_PlacementCombatDragLogic
            drag.GetContext=function() return {IsReservedCell=function(cell) return cell==29 end} end
            _PlacementCombatGridLogic={IsReserved=function() return true end}
            assert(not drag:IsReservedCell(37) and drag:IsReservedCell(29),'false fell back to ordinary enemy half')
            local deliveries=0
            _UIPresentationEventBusLogic={Replay=function(self,action,json) assert(action=='CHUNK');deliveries=deliveries+1 end,
                DecodePresentationEnvelope=function(self,topic,action,raw,expectedTopic)
                    assert(topic==expectedTopic);return _HttpService:JSONDecode(raw) end,
                DecodeObject=function(self,raw) return _HttpService:JSONDecode(raw) end}
            _CombatReplayDirectorLogic={ReplayData={streamMode='LIVE',runId='run',bossInstanceId='boss',combatId=2}}
            function UIPresentationEvent() return {} end
            local receiver=_PlayerRunStateComponent
            local orchestrator=_ExpeditionCombatSessionOrchestratorLogic
            orchestrator.InstalledContexts={default={}}
            receiver.Entity={SendEvent=function(self,event)
                assert(event.Topic=='REPLAY_TRANSPORT' and event.Action=='CHUNK')
                orchestrator:HandleReplayPresentationEvent('default',event)
            end}
            local function receive(run,boss,serial)
                receiver:ReceiveSharedBossReplay(run,_HttpService:JSONEncode({bossInstanceId=boss,combatId=serial}))
            end
            receive('other-run','boss',2)
            assert(deliveries==0)
            receive('run','other-boss',2)
            assert(deliveries==0)
            receive('run','boss',1)
            assert(deliveries==0,'prior combat round reached the current replay event bus')
            receive('run','boss',2)
            assert(deliveries==1)
            _CombatReplayDirectorLogic.ReplayData.streamMode=nil
            receive('run','boss',2)
            assert(deliveries==1,'preparation accepted a live fight update')
        ''')

    def test_stale_terminal_chunk_cannot_stage_victory_before_replay_rejects_it(self):
        h = create_harness()
        h.load_class('ExpeditionCombatSessionOrchestratorLogic',{'HandleReplayPresentationEvent'})
        h.load_class('CombatReplayDirectorLogic',{'AppendReplayCues'})
        h.lua.execute('''
            local staged=0
            local payload={combatId=1,terminal=true,cues={{type='END',sequence=1,winner='PARTY'}},victory={rows={{}}}}
            local director=_CombatReplayDirectorLogic
            director.ReplayData={combatId=2,cues={}}
            director.CombatStarted=false
            local orchestrator=_ExpeditionCombatSessionOrchestratorLogic
            orchestrator.GetContext=function() return {} end
            _HttpService.JSONDecode=function() return payload end
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function() return payload end}
            _BossVictoryOverlayLogic={StageVictory=function() staged=staged+1 end}
            local event={Topic='REPLAY',Action='CHUNK',PayloadJson='fixture'}
            orchestrator:HandleReplayPresentationEvent('default',event)
            assert(staged==0,'rejected old combat still staged a victory overlay')
            assert(#director.ReplayData.cues==0 and director.ReplayData.terminal~=true)
            payload.combatId=2
            orchestrator:HandleReplayPresentationEvent('default',event)
            assert(staged==1 and #director.ReplayData.cues==1 and director.ReplayData.terminal==true,
                'matching terminal chunk lost its replay or victory recap')
        ''')

    def test_start_command_accepts_right_slot_and_rejects_boss_cell(self):
        h = boot()
        h.load_class('CoreSchemaLogic')
        h.load_class('PlayerRunStateSupportLogic',{'SupportStartPreparedCombat'})
        h.lua.execute('''
            _ExplorationRunQueryLogic={GetBossNodeId=function() return 'N1' end,GetMainBossNodeId=function() return 'N1' end}
            local d=_SharedBossEncounterDomainLogic
            local r=makeRun();local p=r.parties.P01
            p.snapshots={p.snapshots[1],{characterId='c2',maxHp=100,hp=100},{characterId='c3',maxHp=100,hp=100}}
            d:TryJoinFromLegacy(r,p,'MAIN',{})
            local pending=p.pendingSharedBoss
            d:TryJoin(r,'P02',pending.bossInstanceId,{manageNode=false})
            r.preparedCombat={sharedBoss=pending,applied={stopReason='REPLAY'}}
            local data={version=1,run={runId='r',dungeonId='d',manual=r}}
            local runHandle={BuildCurrentBattleSnapshots=function() return {ok=true,snapshots=p.snapshots} end,
                Failure=function(self,code) return {ok=false,code=code} end}
            local support=_PlayerRunStateSupportLogic
            support.SupportBuildManualCommandResult=function(self,current,handle,applied,replay,command)
                assert(command=='START_COMBAT' and applied.stopReason=='BOSS_SESSION_WAITING')
                return {ok=true,replay=replay}
            end
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(self,units,cues)
                for _,u in ipairs(units) do table.insert(cues,{type='SPAWN',unitId=u.id,team=u.team,
                    partyId=u.partyId,cell=u.cell,boss=u.boss,currentHp=u.hp}) end
            end
            local bossCell=_SharedBossCombatPolicyLogic:BossAnchorCell()
            _HttpService.JSONDecode=function() return {bossCell,2,3} end
            local rejected=support:SupportStartPreparedCombat(data,nil,runHandle,'','bad')
            assert(not rejected.ok and rejected.code=='PLACEMENT_INVALID' and not p.bossEngaged)
            local cells={}
            for i=1,56 do
                if _PlacementCombatGridLogic:IsReserved(i) and i~=bossCell and #cells<3 then table.insert(cells,i) end
            end
            _HttpService.JSONDecode=function() return cells end
            local result=support:SupportStartPreparedCombat(data,nil,runHandle,'','start')
            assert(result.ok and result.replay.streamMode=='LIVE' and result.replay.runId=='r')
            assert(p.bossEngaged and r.preparedCombat==nil and p.pendingSharedBoss==nil)
            local index=0
            for _,u in ipairs(d:GetEncounter(r,pending.bossInstanceId).runtime.units) do
                if u.partyId=='P01' then index=index+1;assert(u.cell==cells[index]) end
            end
            assert(index==3 and p.sharedBossReplayReady==false)
            for i,snapshot in ipairs(p.snapshots) do
                assert(p.lastPlacementByCharacterId[snapshot.characterId]==cells[i])
            end
        ''')

    def test_first_entry_and_late_entry_wait_without_authority_mutation(self):
        h = boot()
        h.lua.execute('''
            _ExplorationRunQueryLogic={GetBossNodeId=function() return 'N1' end,GetMainBossNodeId=function() return 'N1' end}
            _HeadlessCombatLogic.EmitBattleSpawnCues=function(self,units,cues)
                for _,u in ipairs(units) do table.insert(cues,{type='SPAWN',unitId=u.id,
                    partyId=u.partyId,team=u.team,cell=u.cell,boss=u.boss,currentHp=u.hp}) end
            end
            local d=_SharedBossEncounterDomainLogic
            local r=makeRun()
            local p=r.parties.P01
            local entry=d:TryJoinFromLegacy(r,p,'MAIN',{})
            assert(entry.code=='BOSS_PREPARATION_REQUIRED' and not p.bossEngaged)
            local enc=d:GetEncounter(r,p.pendingSharedBoss.bossInstanceId)
            assert(enc.runtime==nil and d:CountActive(enc)==0)
            local preview=d:BuildPreparationReplay(r,p,p.snapshots)
            assert(preview.ok and preview.replay.preparation and #preview.replay.cues==2)
            assert(enc.runtime==nil and not p.bossEngaged,'preview joined authority')
            local npc=d:TryJoin(r,'P02',enc.bossInstanceId,{manageNode=false})
            assert(npc.joined)
            enc.runtime.currentTick=37
            enc.runtime.rng.drawIndex=19
            enc.bossUnit.hp=321;enc.hp=321
            local oldUnit=enc.runtime.units[2]
            oldUnit.cell=27;oldUnit.hp=63
            local late=d:BuildPreparationReplay(r,p,p.snapshots)
            assert(late.ok and late.replay.bossHp==321 and late.replay.currentTick==37)
            local mine,existing=0,0
            for _,cue in ipairs(late.replay.cues) do
                assert(cue.tick==0 and cue.type=='SPAWN','historical fight replayed in preview')
                if cue.isLocalParty then mine=mine+1 end
                if cue.partyId=='P02' then existing=existing+1;assert(cue.cell==27 and cue.currentHp==63) end
            end
            assert(mine==1 and existing==1 and not p.bossEngaged)
            assert(enc.runtime.currentTick==37 and enc.runtime.rng.drawIndex==19 and #enc.runtime.units==2)
            local joined=d:TryJoinFromLegacy(r,p,'MAIN',{confirmPreparation=true})
            assert(joined.joined and joined.slotId==2 and p.bossEngaged)
            d:ApplyParticipantFormation(enc,'P01',{35})
            local live=d:BuildRosterReplay(enc,'P01',false)
            assert(live.streamMode=='LIVE' and live.currentTick==37)
            assert(enc.runtime.units[2]==oldUnit and oldUnit.cell==27 and oldUnit.hp==63)
            assert(enc.runtime.units[3].cell==35 and enc.hp==321 and enc.runtime.rng.drawIndex==19)
            local retry=d:TryJoinFromLegacy(r,p,'MAIN',{confirmPreparation=true})
            assert(retry.joined and #enc.runtime.units==3,'duplicate start added another cohort')
        ''')

    def test_live_chunks_wait_for_ready_deduplicate_cursor_and_finish(self):
        h = boot()
        h.lua.execute('''
            local d=_SharedBossEncounterDomainLogic
            local r=makeRun()
            d:TryJoin(r,'P01','boss',{bossKind='MAIN'})
            local p=r.parties.P01;local enc=d:GetEncounter(r,'boss')
            p.sharedBossReplayInstanceId='boss';p.sharedBossReplayCombatId=enc.combatSerial
            p.sharedBossReplayCursor=#enc.runtime.cues
            local cursor=p.sharedBossReplayCursor
            table.insert(enc.runtime.cues,{type='DAMAGE',tick=40,amount=9})
            assert(d:TakeReplayChunk(r,p)==nil and p.sharedBossReplayCursor==cursor)
            p.sharedBossReplayReady=true
            local chunk=d:TakeReplayChunk(r,p)
            assert(#chunk.cues==1 and chunk.cues[1].sequence==cursor+1 and not chunk.terminal)
            assert(d:TakeReplayChunk(r,p)==nil,'resent old cues')
            p.bossEngaged=false
            local last=d:TakeReplayChunk(r,p)
            assert(last.terminal and last.cues[1].type=='END' and p.sharedBossReplayInstanceId==nil)
            assert(d:TakeReplayChunk(r,p)==nil)
        ''')

    def test_legacy_empty_owned_state_recovers_without_erasing_effects(self):
        h = create_harness()
        for name in ('UniqueSkillEffectPolicyLogic','UniqueSkillTimelineEffectLogic'):
            h.load_class(name)
        h.lua.execute('''
            _UniqueSkillEvolutionRuntimeDomainLogic={BehaviorKey=function() return '' end}
            local state={rule={parameters={}},combo=7,cooldown=91}
            local unit={id='u',evolutions={state},evolution={combo=-1}}
            local target={id='t',hp=10,alive=true}
            _UniqueSkillEffectPolicyLogic:States(unit)
            assert(unit.evolution==state and type(state.owned)=='table' and type(state.events)=='table')
            _UniqueSkillTimelineEffectLogic:TickOwned({},{source=unit,state=state,units={target}})
            state.owned.t={pressure=3};state.events[1]={tick=100}
            _UniqueSkillEffectPolicyLogic:States(unit)
            assert(state.combo==7 and state.cooldown==91 and state.owned.t.pressure==3 and #state.events==1)
            target.alive=false
            _UniqueSkillTimelineEffectLogic:TickOwned({},{source=unit,state=state,units={target}})
            assert(state.owned.t==nil)
        ''')

    def test_command_publishes_ram_draft_instead_of_json_projection(self):
        h = create_harness()
        h.load_class('PlayerRunStateComponent',{'ApplyManualCommand'})
        h.lua.execute('''
            local component=_PlayerRunStateComponent
            local draft={run={runId='r',owned={},events={}},version=1}
            component.CreateWorkingCopy=function() return {run={runId='r'}} end
            component.IsEphemeralHeader=function() return true end
            component.CreateEphemeralRuntimeWorkingCopy=function() return draft end
            component.BuildSupportHandle=function() return {} end
            local published=nil
            component.ReplaceEphemeralRuntimeData=function(self,id,data) published=data;return true end
            _PlayerRunStateSupportLogic={SupportApplyManualCommand=function(self,data)
                data.version=2
                return {ok=true,mutated=true,payloadJson='transport-lacks-empty-maps'}
            end}
            _HttpService.JSONDecode=function() error('transport must not restore RAM state') end
            local result=component:ApplyManualCommand('owner','r','MOVE_PARTY','N2',1,'action',{})
            assert(result.ok and result.ephemeral and result.payloadJson==nil and published==draft)
            assert(published.version==2 and type(published.run.owned)=='table' and type(published.run.events)=='table')
        ''')


if __name__ == '__main__':
    unittest.main()
