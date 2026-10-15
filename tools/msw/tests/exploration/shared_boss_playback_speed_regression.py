"""Owned LIVE playback rates scale one run clock; real commands/combat/CSV, no Maker."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_boss_dual_clock_regression as dual_fixture


class SharedBossPlaybackSpeedTests(unittest.TestCase):
    tearDown = dual_fixture.SharedBossDualClockTests.tearDown

    def setUp(self):
        dual_fixture.SharedBossDualClockTests.setUp(self)
        self.h.lua.execute("""
            function speedData(seed)
                local data=dualBossData(seed);local r=data.run.manual
                local roaming=_MasterDataValueLogic:CopyValue(r.parties.P01)
                roaming.partyId='P04';roaming.actionGauge=0;roaming.mobility=5
                r.parties.P04=roaming;table.insert(r.partyOrder,'P04')
                return data
            end
            function speedPlayer(data,ephemeral)
                local c=startDualPlayer(data,ephemeral);local current=frameData(c,data.run.runId,ephemeral)
                for _,enc in pairs(current.run.manual.environment.bossEncounters) do
                    for _,unit in ipairs(enc.runtime.units) do unit.hp=1000000;unit.maxHp=1000000 end
                end
                if not ephemeral then c:ReplaceData(current) end
                return c
            end
            function chooseSpeed(c,id,ephemeral,rate,sequence)
                local p=frameData(c,id,ephemeral).run.manual.parties.P01
                return c:SetSharedBossPlaybackSpeed(id,p.sharedBossReplayInstanceId,p.sharedBossReplayCombatId,rate,sequence)
            end
            function wireSpeedTransport(c)
                -- Native player/entity/RPC delivery ports and the account queue/readiness boundary only.
                -- Caller/envelope checks, the new RPC, rate catalog, run ownership and clock all stay authored.
                local owner={Id='speed-owner',PlayerComponent={UserId='speed-user',ProfileCode='fixture-owner'}}
                local bridge={Entity=owner,_T={}}
                owner.GetComponent=function(_,key)
                    if key=='script.GameRequestBridgeComponent' then return bridge end
                    if key=='script.PlayerRunStateComponent' then return c end
                end
                c.Entity=owner
                _UserService={LocalPlayer=owner,GetUserEntityByUserId=function(_,id) return id=='speed-user' and owner or nil end}
                UIPresentationEvent=function() return {} end
                speedReplies={};speedQueued={};speedHold=false;speedDrop=false;speedAuthorized=true
                owner.SendEvent=function(_,event)
                    local envelope=_HttpService:JSONDecode(event.PayloadJson)
                    local payload=_HttpService:JSONDecode(envelope.replayJson)
                    if payload.speedControl then
                        table.insert(speedReplies,payload)
                        if not speedDrop then _CombatReplayDirectorLogic:AppendReplayCues(envelope.replayJson) end
                    end
                end
                local ingress=_GameRequestBridgeSupportLogic
                ingress.RunRequest=function(_,candidate,userId,name,invoke)
                    assert(candidate==bridge and userId=='speed-user')
                    assert(name=='RequestSharedBossPlaybackSpeed' or name=='RequestSharedBossReplayReady')
                    if speedHold then table.insert(speedQueued,invoke) else invoke() end
                end
                ingress.AuthorizeRead=function(_,candidate,userId,id)
                    assert(candidate==bridge and userId=='speed-user')
                    return speedAuthorized and 'OK' or 'LOAD_NOT_READY'
                end
                senderUserId='speed-user'
                _TimerService={SetTimerOnce=_TimerService.SetTimerOnce,ClearTimer=function() end,SetTimerRepeat=function(_,callback,interval)
                    lastReplayInterval=interval;return 1 end}
                _GameAudioPresentationLogic={CombatPaused=false,StopCombatSounds=function() end}
                replayEvents={}
                _UIPresentationEventBusLogic={Replay=function(_,action,json) table.insert(replayEvents,action) end}
                return bridge
            end
            function beginSpeedReplay(c,id,ephemeral)
                local p=frameData(c,id,ephemeral).run.manual.parties.P01
                _CombatReplayDirectorLogic:StartReplay(_HttpService:JSONEncode({replay={runId=id,streamMode='LIVE',
                    bossInstanceId=p.sharedBossReplayInstanceId,combatId=p.sharedBossReplayCombatId,
                    stepSeconds=.05,cues={{type='SPAWN',tick=0}},cueLimit=1}}))
            end
        """)

    def test_all_rates_advance_both_bosses_and_the_same_dungeon_interval(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                local reference=nil
                for _,rate in ipairs({1,.5,2}) do
                    local data=speedData(5601);local id=data.run.runId;local c=speedPlayer(data,ephemeral)
                    assert(chooseSpeed(c,id,ephemeral,rate,1))
                    c:OnUpdate(10/rate)
                    local current=frameData(c,id,ephemeral);local r=current.run.manual
                    assertDualTicks(r,200,200);assert(r.elapsedTicks==10 and r.clock.subTickMs==0)
                    assert(r.parties.P04.actionGauge==50 and r.parties.P04.nodeId=='F01')
                    local encoded=_HttpService:JSONEncode(current)
                    if reference then assertJsonSame(encoded,reference) else reference=encoded end
                end
            end
        """)

    def test_native_rate_catalog_contract_accepts_the_registered_endpoint(self):
        self.h.lua.execute("""
            local specs=_PersistenceRuntimePolicyCatalogLogic:LoadRequestRateLimitSpecs()
            assert(specs~=nil,'RPC rate catalog rejected duplicate order or invalid row')
            local rate=specs.byFunction.RequestSharedBossPlaybackSpeed
            assert(rate and rate.logicName=='GameRequestBridgeExplorationLogic')
            assert(rate.maxCalls==4 and rate.refillPerSecond==2)
            assert(#specs.order==_DataSetManifestCatalogLogic:GetDeclaredMinimum('RequestRateLimitData'))
        """)

    def test_fractional_time_survives_rate_changes_without_retroactive_scaling(self):
        self.h.lua.execute("""
            local data=speedData(5602);local id=data.run.runId;local c=speedPlayer(data,false)
            local before=c.PayloadJson
            assert(chooseSpeed(c,id,false,.5,1));assert(c.PayloadJson==before)
            c:OnUpdate(.05);assert(c._T.sharedBossFrameClock.pendingMs==25)
            assertDualTicks(c:GetData().run.manual,0,0)
            assert(chooseSpeed(c,id,false,2,2));c:OnUpdate(.0125)
            assertDualTicks(c:GetData().run.manual,1,1)
            assert(chooseSpeed(c,id,false,1,3));c:OnUpdate(.075)
            assertDualTicks(c:GetData().run.manual,2,2);assert(c._T.sharedBossFrameClock.pendingMs==25)
            c:OnUpdate(.025);assertDualTicks(c:GetData().run.manual,3,3)
            assert(c:GetData().run.manual.clock.subTickMs==150 and c._T.sharedBossFrameClock.pendingMs==0)
        """)

    def test_rate_change_after_timer_queue_scales_only_new_frames(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                for _,rates in ipairs({{1,2},{2,.5},{.5,2}}) do
                    local data=speedData(5620);local id=data.run.runId;local c=speedPlayer(data,ephemeral)
                    local scheduled=nil
                    local schedule=_TimerService.SetTimerOnce
                    _TimerService.SetTimerOnce=function(_,callback) scheduled=callback;return 1 end
                    assert(chooseSpeed(c,id,ephemeral,rates[1],1))
                    c:OnUpdate(.2)
                    assert(scheduled and c._T.sharedBossFrameWork)
                    local oldPending=200*rates[1]
                    assert(c._T.sharedBossFrameClock.pendingMs==oldPending)
                    assert(chooseSpeed(c,id,ephemeral,rates[2],2))
                    assert(not chooseSpeed(c,id,ephemeral,rates[1],1), 'stale request changed queued rate')
                    assert(not chooseSpeed(c,id,ephemeral,100,3), 'invalid rate changed queued work')
                    c:OnUpdate(.1)
                    local firstBatch=oldPending+100*rates[2]
                    assert(c._T.sharedBossFrameClock.pendingMs==firstBatch,
                        'queued worker kept old rate or rescaled already accepted time')
                    scheduled();scheduled=nil
                    assertDualTicks(frameData(c,id,ephemeral).run.manual,firstBatch/50,firstBatch/50)
                    c:OnUpdate(.1);assert(scheduled);scheduled()
                    local total=firstBatch+100*rates[2]
                    assertDualTicks(frameData(c,id,ephemeral).run.manual,total/50,total/50)
                    assert(c._T.sharedBossFrameClock.pendingMs==0 and c._T.sharedBossFrameWork==nil)
                    _TimerService.SetTimerOnce=schedule
                end
            end
        """)

    def test_account_write_wait_keeps_already_scaled_time(self):
        self.h.lua.execute("""
            local data=speedData(5603);local id=data.run.runId;local c=speedPlayer(data,true)
            local save={present=true,requestReady=true,writeInProgress=true}
            _PersistenceHooksLogic.SaveCoordinatorState=function() return save end
            assert(chooseSpeed(c,id,true,2,1));c:OnUpdate(.375)
            assert(c._T.sharedBossFrameClock.pendingMs==750);assertDualTicks(frameData(c,id,true).run.manual,0,0)
            assert(chooseSpeed(c,id,true,.5,2));save.writeInProgress=false;c:OnUpdate(.5)
            local r=frameData(c,id,true).run.manual
            assertDualTicks(r,20,20);assert(r.elapsedTicks==1 and r.clock.combatDebtMs==0)
            save.closing=true;c:OnUpdate(100);save.closing=false;save.requestReady=false;c:OnUpdate(100)
            save.requestReady=true;c:OnUpdate(.1)
            assertDualTicks(frameData(c,id,true).run.manual,21,21)
        """)

    def test_client_selected_speed_reaches_server_on_start_and_button_change(self):
        self.h.lua.execute("""
            local data=speedData(5604);local id=data.run.runId;local c=speedPlayer(data,true)
            wireSpeedTransport(c);local d=_CombatReplayDirectorLogic
            d:SetSpeed(2);assert(#speedReplies==0) -- preparation selection
            beginSpeedReplay(c,id,true)
            assert(c._T.sharedBossPlaybackSpeed.speed==2 and d._T.pendingLiveSpeed==nil)
            assert(frameData(c,id,true).run.manual.parties.P01.sharedBossReplayReady)
            c:OnUpdate(5);assertDualTicks(frameData(c,id,true).run.manual,200,200)
            d.CombatStarted=true;d.StartupReady=true;d:SetSpeed(.5)
            assert(c._T.sharedBossPlaybackSpeed.speed==.5 and lastReplayInterval==.1)
            c:OnUpdate(2);assertDualTicks(frameData(c,id,true).run.manual,220,220)
            assert(frameData(c,id,true).run.manual.elapsedTicks==11)
        """)

    def test_lost_ack_and_rapid_choices_retry_only_latest_without_clock_advancement(self):
        self.h.lua.execute("""
            local data=speedData(5605);local id=data.run.runId;local c=speedPlayer(data,true)
            wireSpeedTransport(c);speedDrop=true;beginSpeedReplay(c,id,true)
            local d=_CombatReplayDirectorLogic;d:SetSpeed(2);d:SetSpeed(.5)
            local last=d._T.pendingLiveSpeed.requestSequence;local sent=#speedReplies
            d:OnUpdate(.99);assert(#speedReplies==sent)
            d:OnUpdate(.01);assert(#speedReplies==sent+1)
            assert(speedReplies[#speedReplies].speedRequestSequence==last)
            assert(c._T.sharedBossPlaybackSpeed.speed==.5)
            local idle=d.LiveIdleSeconds;local cue=d.CueIndex
            assert(not d:AppendReplayCues(_HttpService:JSONEncode(speedReplies[1])))
            assert(d._T.pendingLiveSpeed.requestSequence==last)
            speedDrop=false;d:OnUpdate(1)
            assert(d._T.pendingLiveSpeed==nil and d.CueIndex==cue and d.LiveIdleSeconds>idle)
            assertDualTicks(frameData(c,id,true).run.manual,0,0)
            c:OnUpdate(2);assertDualTicks(frameData(c,id,true).run.manual,20,20)
        """)

    def test_queued_request_revalidates_round_and_request_readiness(self):
        self.h.lua.execute("""
            local data=speedData(5606);local id=data.run.runId;local c=speedPlayer(data,true)
            local bridge=wireSpeedTransport(c);local p=frameData(c,id,true).run.manual.parties.P01
            local rpc=_GameRequestBridgeExplorationLogic;speedHold=true
            rpc:RequestSharedBossPlaybackSpeed(bridge,id,p.sharedBossReplayInstanceId,p.sharedBossReplayCombatId,2,1)
            assert(#speedQueued==1 and c._T.sharedBossPlaybackSpeed==nil)
            speedAuthorized=false;speedQueued[1]();assert(c._T.sharedBossPlaybackSpeed==nil)
            speedAuthorized=true;local old=p.sharedBossReplayCombatId;p.sharedBossReplayCombatId=old+1
            speedQueued[1]();assert(c._T.sharedBossPlaybackSpeed==nil and not speedReplies[1].speedAccepted)
            p.sharedBossReplayCombatId=old;speedQueued[1]();assert(c._T.sharedBossPlaybackSpeed.speed==2)
            assert(chooseSpeed(c,id,true,.5,2));speedQueued[1]()
            assert(c._T.sharedBossPlaybackSpeed.speed==.5 and not speedReplies[#speedReplies].speedAccepted)
        """)

    def test_foreign_malformed_and_unsupported_rpc_inputs_never_enter_queue(self):
        self.h.lua.execute("""
            local data=speedData(5607);local id=data.run.runId;local c=speedPlayer(data,true)
            local bridge=wireSpeedTransport(c);local p=frameData(c,id,true).run.manual.parties.P01
            local rpc=_GameRequestBridgeExplorationLogic;local boss=p.sharedBossReplayInstanceId;local round=p.sharedBossReplayCombatId
            speedHold=true
            senderUserId='foreign';rpc:RequestSharedBossPlaybackSpeed(bridge,id,boss,round,2,1)
            senderUserId='speed-user';rpc:RequestSharedBossPlaybackSpeed(nil,id,boss,round,2,1)
            rpc:RequestSharedBossPlaybackSpeed(bridge,string.rep('x',16385),boss,round,2,1)
            for _,bad in ipairs({0,-1,3,100,math.huge,0/0}) do
                rpc:RequestSharedBossPlaybackSpeed(bridge,id,boss,round,bad,1)
            end
            for _,bad in ipairs({0,-1,1.5,math.huge,0/0}) do
                rpc:RequestSharedBossPlaybackSpeed(bridge,id,boss,round,2,bad)
                rpc:RequestSharedBossPlaybackSpeed(bridge,id,boss,bad,2,1)
            end
            assert(#speedQueued==0 and c._T.sharedBossPlaybackSpeed==nil)
            rpc:RequestSharedBossPlaybackSpeed(bridge,id,boss,round,2,1);assert(#speedQueued==1)
        """)

    def test_preparation_and_map_wait_freeze_both_even_with_a_stale_rate(self):
        self.h.lua.execute("""
            local data=speedData(5608);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F05'
            assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
            local c=installFrameData(data,true);local id=data.run.runId
            assert(not chooseSpeed(c,id,true,2,1))
            c._T.sharedBossPlaybackSpeed={runId=id,bossInstanceId=d:InstanceId(r,'MAIN'),combatId=1,speed=2,requestSequence=1}
            c:OnUpdate(300);assertDualTicks(r,0,0);assert(r.elapsedTicks==0 and c._T.sharedBossPlaybackSpeed==nil)
            r.parties.P01.pendingSharedBoss=nil;r.preparedCombat=nil;r.stopReason='USER_CHOICE';r.parties.P01.nodeId='F01'
            c:OnUpdate(300);assertDualTicks(r,0,0);assert(r.elapsedTicks==0)
        """)

    def test_player_wipe_stops_the_scaled_batch_and_later_frames(self):
        self.h.lua.execute("""
            local data=speedData(5609);local id=data.run.runId;local c=speedPlayer(data,true)
            assert(chooseSpeed(c,id,true,2,1));local r=frameData(c,id,true).run.manual
            for _,unit in ipairs(dualEnc(r,'MAIN').runtime.units) do
                if unit.partyId=='P01' then unit.hp=0;unit.alive=false end
            end
            c:OnUpdate(600);assertDualTicks(r,1,1)
            assert(not r.parties.P01.bossEngaged and r.clock.subTickMs==50 and r.clock.combatDebtMs==0)
            c:OnUpdate(600);assertDualTicks(r,1,1);assert(c._T.sharedBossPlaybackSpeed==nil)
            assert(not chooseSpeed(c,id,true,2,2))
        """)

    def test_ordinary_terminal_and_closed_replays_do_not_send_live_speed(self):
        self.h.lua.execute("""
            local data=speedData(5610);local id=data.run.runId;local c=speedPlayer(data,true)
            wireSpeedTransport(c);local d=_CombatReplayDirectorLogic
            d.ReplayData={streamMode='RECORDED',cues={{type='DAMAGE',tick=1}}};d:SetSpeed(2)
            assert(#speedReplies==0 and d.Speed==2 and c._T.sharedBossPlaybackSpeed==nil)
            beginSpeedReplay(c,id,true);local sequence=c._T.sharedBossPlaybackSpeed.requestSequence
            d.ReplayData.terminal=true;d:SetSpeed(.5)
            assert(c._T.sharedBossPlaybackSpeed.requestSequence==sequence)
            d:StopReplay();d:SetSpeed(1);d:OnUpdate(10)
            assert(c._T.sharedBossPlaybackSpeed.requestSequence==sequence and d._T.pendingLiveSpeed==nil)
        """)

    def test_legacy_save_roundtrip_preserves_clock_cargo_receipts_and_defaults_to_one(self):
        self.h.lua.execute("""
            local data=speedData(5611);local id=data.run.runId;local c=speedPlayer(data,false)
            c:OnUpdate(.35);local current=c:GetData()
            current.run.manual.processedCombatDefeatKeys={schemaVersion=1,old={battleKey='keep',applied=true}}
            current.run.manual.parties.P01.carriedItems={{instanceId='old-equipment',quantity=1,enhancementLevel=3}}
            c:ReplaceData(current);local before=c.PayloadJson
            assert(chooseSpeed(c,id,false,2,1));assert(c.PayloadJson==before)
            assert(not string.find(c.PayloadJson,'sharedBossPlaybackSpeed',1,true))
            c._T={};c:RestorePayload(before) -- new component/session loading the released schema
            c:OnUpdate(.65);current=c:GetData()
            assertDualTicks(current.run.manual,20,20);assert(current.run.manual.elapsedTicks==1)
            assert(current.run.manual.processedCombatDefeatKeys.old.applied)
            assert(current.run.manual.parties.P01.carriedItems[1].instanceId=='old-equipment')
            assert(current.run.manual.parties.P01.carriedItems[1].enhancementLevel==3 and current.schemaVersion==data.schemaVersion)
            local saved=c.PayloadJson;c:RestorePayload(saved);assertJsonSame(_HttpService:JSONEncode(c:GetData()),saved)
        """)

    def test_rate_does_not_cross_player_components_or_replacement_runs(self):
        self.h.lua.execute("""
            local data=speedData(5612);local id=data.run.runId;local c=speedPlayer(data,false)
            assert(chooseSpeed(c,id,false,2,1))
            local other=setmetatable({_T={}}, {__index=c})
            assert(other:GetSharedBossPlaybackSpeed(c:GetData())==1 and c:GetSharedBossPlaybackSpeed(c:GetData())==2)
            local replacement=_MasterDataValueLogic:CopyValue(c:GetData());replacement.run.runId='next-run'
            c:ReplaceData(replacement)
            local p=replacement.run.manual.parties.P01
            assert(not c:SetSharedBossPlaybackSpeed(id,p.sharedBossReplayInstanceId,p.sharedBossReplayCombatId,2,2))
            c:OnUpdate(1);assertDualTicks(c:GetData().run.manual,20,20)
            assert(c._T.sharedBossPlaybackSpeed==nil)
        """)

    def test_scaled_time_obeys_closure_before_the_final_combat_quantum(self):
        self.h.lua.execute("""
            local data=speedData(5613);local id=data.run.runId;local c=speedPlayer(data,true)
            local r=frameData(c,id,true).run.manual;r.environment.collapseTick=10
            assert(chooseSpeed(c,id,true,2,1));c:OnUpdate(5)
            assert(r.elapsedTicks==10 and r.state=='TIMEOUT');assertDualTicks(r,199,199)
            c:OnUpdate(100);assertDualTicks(r,199,199);assert(c._T.sharedBossPlaybackSpeed==nil)
            assert(not chooseSpeed(c,id,true,.5,2))
        """)

    def test_same_round_reopening_keeps_sequence_and_terminal_rejection_ends_retry(self):
        self.h.lua.execute("""
            local data=speedData(5614);local id=data.run.runId;local c=speedPlayer(data,true)
            wireSpeedTransport(c);beginSpeedReplay(c,id,true);local d=_CombatReplayDirectorLogic
            d:SetSpeed(2);local first=c._T.sharedBossPlaybackSpeed.requestSequence
            d:StopReplay();beginSpeedReplay(c,id,true)
            assert(c._T.sharedBossPlaybackSpeed.requestSequence>first and c._T.sharedBossPlaybackSpeed.speed==2)
            local r=frameData(c,id,true).run.manual;dualEnc(r,'MAIN').runtime.terminal=true
            d:SetSpeed(.5)
            assert(not speedReplies[#speedReplies].speedAccepted and d._T.pendingLiveSpeed==nil)
            assert(c:GetSharedBossPlaybackSpeed(frameData(c,id,true))==1)
        """)

    def test_speed_retry_also_releases_a_lost_initial_ready_request(self):
        self.h.lua.execute("""
            local data=speedData(5615);local id=data.run.runId;local c=speedPlayer(data,true)
            local bridge=wireSpeedTransport(c);local p=frameData(c,id,true).run.manual.parties.P01
            assert(p.sharedBossReplayReady~=true)
            _GameRequestBridgeExplorationLogic:RequestSharedBossPlaybackSpeed(bridge,id,
                p.sharedBossReplayInstanceId,p.sharedBossReplayCombatId,2,1)
            assert(p.sharedBossReplayReady and c._T.sharedBossPlaybackSpeed.speed==2)
            assertDualTicks(frameData(c,id,true).run.manual,0,0)
        """)

    def test_roaming_npc_moves_on_the_same_scaled_dungeon_boundary(self):
        self.h.lua.execute("""
            local expected=nil
            for _,rate in ipairs({1,2}) do
                local data=speedData(5616);local npc=data.run.manual.parties.P04
                npc.mobility=10;npc.sourceKind='GENERATED';npc.ownerKind='GENERATED'
                -- A real NPC with an existing movement objective; no AI or movement method is replaced.
                npc.pendingEncounter=nil;npc.pendingActivity=nil;npc.autoStrategyState={currentObjectiveNodeId='F02'}
                local id=data.run.runId;local c=speedPlayer(data,true)
                assert(chooseSpeed(c,id,true,rate,1));c:OnUpdate(10/rate)
                local r=frameData(c,id,true).run.manual;assertDualTicks(r,200,200)
                assert(r.parties.P04.nodeId=='F02' and r.parties.P04.externalActionCount==1)
                local actual=_HttpService:JSONEncode(r)
                if expected then assertJsonSame(actual,expected) else expected=actual end
            end
        """)


if __name__ == '__main__':
    unittest.main()
