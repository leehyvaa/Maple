"""Manual map actions own offscreen shared-boss time; authored combat and commands execute unchanged."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class SharedBossMapClockTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={}, verify_each_snapshot=False)
        g = self.h.lua.globals()
        g._UtilLogic = self.h.table({"ElapsedSeconds": 0, "ServerElapsedSeconds": 0})
        g.assertJsonSame = lambda a, b: self.assertEqual(json.loads(a), json.loads(b))
        g.makeBossData = self.h.lua.execute(
            (ROOT / "tools/msw/fixtures/shared_boss_join_lifecycle.lua").read_text(encoding="utf-8"))
        self.h.lua.execute("""
            function mapBossData(seed, durableBoss)
                assert(_DungeonCatalogLogic:LoadAndValidate())
                local data=makeBossData(seed);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                r.parties.P01.nodeId='F01';r.parties.P01.actionGauge=100
                r.stopReason='USER_CHOICE';data.run.combat.status='PENDING'
                for _,id in ipairs({'P02','P03'}) do assert(d:TryJoinFromLegacy(r,r.parties[id],'MAIN',{}).joined) end
                local enc=d:GetEncounter(r,d:InstanceId(r,'MAIN'))
                if durableBoss then enc.hp=1000000;enc.maxHp=1000000;enc.bossUnit.hp=1000000;enc.bossUnit.maxHp=1000000 end
                return data
            end
            local authoredFrameUpdate=_PlayerRunStateComponent.OnUpdate
            local frameTimers,frameTimerId={},0
            _TimerService={SetTimerOnce=function(_,callback)
                frameTimerId=frameTimerId+1;frameTimers[frameTimerId]=callback;return frameTimerId end,
                ClearTimer=function(_,id) frameTimers[id]=nil end}
            _PlayerRunStateComponent.OnUpdate=function(self,delta)
                -- Deliver native timers after the authored frame returned; contention is covered separately.
                authoredFrameUpdate(self,delta)
                local batch=frameTimers;frameTimers={}
                for _,callback in pairs(batch) do callback() end
            end
            function installFrameData(data, ephemeral)
                local c=_PlayerRunStateComponent;c._T={};c.Entity={Id='detached-frame-owner'};local id=data.run.runId
                frameDirty=0
                _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                    MarkDomainDirty=function() frameDirty=frameDirty+1 end,
                    TryAccountOperation=function(_,owner,reason,invoke) return invoke() end}
                if ephemeral then
                    data.run.storageModel='EPHEMERAL_RUN_V1'
                    c._T.ephemeralRuns={[id]={data=data,mode='MANUAL',originMode='MANUAL',headerRevision=1}}
                    c:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,version=7,state='ACTIVE_WAITING_INPUT',
                        run={runId=id,storageModel='EPHEMERAL_RUN_V1',ownerProfileCode='fixture-owner',state='ACTIVE_WAITING_INPUT'}}))
                else c:RestorePayload(c:EncodeData(data,'MANUAL_COMMAND')) end
                return c
            end
            function frameData(c, id, ephemeral)
                return ephemeral and c:GetEphemeralRuntimeData(id) or c:GetData()
            end
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations, [])

    def test_ready_map_frames_never_advance_boss_hp_rng_cues_or_world(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                local data=mapBossData(5401,true);local c=installFrameData(data,ephemeral);local id=data.run.runId
                local before=_HttpService:JSONEncode(frameData(c,id,ephemeral))
                c._T.sharedBossFrameClock={runId=id,pendingMs=9000}
                for i=1,3 do c:OnUpdate(60) end
                assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                assert(frameDirty==0 and c._T.sharedBossFrameClock==nil)
            end
        """)

    def test_wait_command_refills_ten_dungeon_ticks_and_exactly_two_hundred_combat_steps(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                local data=mapBossData(5402,true);local c=installFrameData(data,ephemeral);local id=data.run.runId
                for action=1,2 do
                    local result=c:ApplyManualCommand('fixture-owner',id,'RECON','',6+action,'wait-'..action,{})
                    assert(result.ok,'RECON rejected: '..tostring(result.code))
                    local current=frameData(c,id,ephemeral);local r=current.run.manual
                    local enc=r.environment.bossEncounters['boss:MAIN:5402']
                    assert(r.elapsedTicks==10*action,'dungeon ticks '..tostring(r.elapsedTicks))
                    assert(enc.runtime.currentTick==200*action,'combat ticks '..tostring(enc.runtime.currentTick))
                    assert(r.parties.P01.actionGauge==100 and r.stopReason=='USER_CHOICE')
                    assert(enc.hp<1000000 and enc.state=='ENGAGED')
                    local before=_HttpService:JSONEncode(current)
                    for i=1,3 do c:OnUpdate(60) end
                    assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                    local duplicate=c:ApplyManualCommand('fixture-owner',id,'RECON','',6+action,'wait-'..action,{})
                    assert(duplicate.ok and duplicate.mutated==false)
                    assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                end
            end
        """)

    def test_mobility_and_multiple_bosses_share_one_world_interval(self):
        self.h.lua.execute("""
            for _,mobility in ipairs({7,10,25}) do
                local data=makeBossData(5403);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                local p=r.parties.P01;p.nodeId='F01';p.mobility=mobility;p.actionGauge=0
                assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
                r.environment.hiddenBoss={active=true,defeated=false,nodeId='F04',hp=1000000,maxHp=1000000,
                    hpCanonical=true,monsterId='boss_normal_mano',encounterState='ROAM',actionGauge=100,mobility=10}
                r.parties.P03.nodeId='F04'
                assert(d:TryJoinFromLegacy(r,r.parties.P03,'HIDDEN',{}).joined)
                for _,enc in pairs(r.environment.bossEncounters) do
                    enc.hp=1000000;enc.maxHp=1000000;enc.bossUnit.hp=1000000;enc.bossUnit.maxHp=1000000
                end
                local result=_ManualExplorationRunDomainLogic:PrepareActionGauge(r,p)
                local ticks=math.ceil(100/mobility)
                assert(result.ok and result.ready and r.elapsedTicks==ticks)
                for _,enc in pairs(r.environment.bossEncounters) do
                    assert(enc.runtime.currentTick==ticks*20 and enc.hp<1000000 and enc.state=='ENGAGED')
                end
                assert(r.environment.hiddenBoss.nodeId=='F04' and r.environment.hiddenBoss.actionGauge==100)
            end
        """)

    def test_npc_kill_finishes_player_refill_and_rewards_only_once(self):
        self.h.lua.execute("""
            local data=mapBossData(5404,false);local c=installFrameData(data,false);local id=data.run.runId
            local result=c:ApplyManualCommand('fixture-owner',id,'RECON','',7,'kill-interval',{})
            assert(result.ok,tostring(result.code))
            local r=c:GetData().run.manual;local d=_SharedBossEncounterDomainLogic
            local enc=d:GetEncounter(r,d:InstanceId(r,'MAIN'))
            assert(r.elapsedTicks==10 and r.parties.P01.actionGauge==100 and r.stopReason=='USER_CHOICE')
            assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.runtime.currentTick<200)
            assert(enc.contributionLedger.P01==nil and r.parties.P01.rewardPoints==data.run.manual.parties.P01.rewardPoints)
            local receipt=_HttpService:JSONEncode(enc.settlementReceipt)
            local before=_HttpService:JSONEncode(c:GetData());c:OnUpdate(60)
            assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
            assert(c:ApplyManualCommand('fixture-owner',id,'RECON','',7,'kill-interval',{}).mutated==false)
            r=c:GetData().run.manual;enc=d:GetEncounter(r,d:InstanceId(r,'MAIN'))
            assertJsonSame(_HttpService:JSONEncode(enc.settlementReceipt),receipt)
        """)

    def test_npc_auto_strategy_joins_without_resolving_battle_ahead_of_map_time(self):
        self.h.lua.execute("""
            local data=makeBossData(5405);local r=data.run.manual;r.parties.P01.nodeId='F01'
            local summary={combatCount=0}
            assert(_AutoExplorationCombatLogic:ResolveSharedAutoBoss(r,r.parties.P02,'BOSS',summary)=='BOSS_SESSION_WAITING')
            local enc=_SharedBossEncounterDomainLogic:GetEncounter(r,'boss:MAIN:5405')
            assert(r.elapsedTicks==0 and enc.runtime.currentTick==0 and r.parties.P02.bossEngaged)
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            assert(r.elapsedTicks==1 and enc.runtime.currentTick==20)
            local autoData=makeBossData(5406);local auto=autoData.run.manual;auto.autoMode=true
            assert(_AutoExplorationCombatLogic:ResolveSharedAutoBoss(auto,auto.parties.P01,'BOSS',{})=='NONE')
            assert(auto.environment.bossEncounters['boss:MAIN:5406'].settlementReceipt and auto.elapsedTicks>0)
        """)

    def test_auto_player_boss_join_keeps_map_clock_ownership(self):
        self.h.lua.execute("""
            for _,auto in ipairs({false,true}) do
                local data=mapBossData(5416,true);local r=data.run.manual
                local d=_SharedBossEncounterDomainLogic
                r.autoMode=auto;r.parties.P01.nodeId='F05'
                assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{confirmPreparation=true}).joined)
                local enc=d:GetEncounter(r,'boss:MAIN:5416')
                assert(d:IsPlayerCombatActive(r) and enc.runtime.currentTick==0)
                local before=_HttpService:JSONEncode(r)
                local result=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r)
                assert(result.ok)
                if auto then
                    assert(not result.deferred and r.elapsedTicks==1 and enc.runtime.currentTick==20,
                        'auto boss combat waited for a manual-only frame driver')
                    assert(r.parties.P01.bossEngaged and enc.state=='ENGAGED')
                else
                    assert(result.deferred)
                    assertJsonSame(_HttpService:JSONEncode(r),before)
                end
            end
        """)

    def test_auto_boss_completion_queues_one_watchable_replay_before_ack(self):
        self.h.lua.execute("""
            local data=makeBossData(5420);local r=data.run.manual;r.autoMode=true;r.liveAuto=true
            local d=_SharedBossEncounterDomainLogic;local p=r.parties.P01
            assert(d:TryJoinFromLegacy(r,p,'MAIN',{}).joined)
            for i=1,60 do
                if not p.bossEngaged then break end
                assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            end
            assert(not p.bossEngaged,'fixture must finish the shared boss battle')
            assert(#(r.autoBattleReplays or {})==1,'auto boss result never reached its playback queue')
            local row=r.autoBattleReplays[1];local replay=row.replay
            assert(row.partyId=='P01' and row.nodeId=='F05' and row.encounterKind=='BOSS')
            assert(replay.terminal==true and replay.winner=='PARTY' and replay.stepSeconds==0.05)
            local spawns,damage,ends=0,0,0
            for _,cue in ipairs(replay.cues) do
                if cue.type=='SPAWN' then spawns=spawns+1;assert(cue.tick==0) end
                if cue.type=='DAMAGE' then damage=damage+1 end
                if cue.type=='END' then ends=ends+1;assert(cue.winner=='PARTY') end
            end
            assert(spawns==4 and damage>0 and ends==1)
            local session={jobId='auto:boss',run=r,acknowledgedBattles=0}
            local battle=_ExplorationCheckpointCodecLogic:PendingBattle(session)
            assert(battle.battleId=='auto:boss:1' and battle.replay==replay)
            session.acknowledgedBattles=1
            assert(_ExplorationCheckpointCodecLogic:PendingBattle(session)==nil)
            d:AdvanceActiveCombats(r,1)
            assert(#r.autoBattleReplays==1,'completed boss was enqueued again')
        """)

    def test_auto_late_join_records_current_nine_member_roster_and_original_clock(self):
        self.h.lua.execute("""
            local data=mapBossData(5421,true);local r=data.run.manual;r.autoMode=true;r.liveAuto=true
            local d=_SharedBossEncounterDomainLogic;local p=r.parties.P01;p.nodeId='F05'
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            local enc=d:GetEncounter(r,'boss:MAIN:5421');local startTick=enc.runtime.currentTick
            assert(startTick==20 and d:TryJoinFromLegacy(r,p,'MAIN',{}).joined)
            assert(enc.autoReplayObservers.P01.replay.currentTick==startTick)
            assert(d:BuildCheckpoint(enc).autoReplayObservers==nil,'watching state leaked into persisted checkpoint')
            enc.hp=1;enc.bossUnit.hp=1
            for i=1,60 do
                if not p.bossEngaged then break end
                assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            end
            local replay=r.autoBattleReplays[1].replay
            assert(replay.currentTick==startTick and replay.terminal and replay.victory)
            local own,other,boss=0,0,0
            for _,cue in ipairs(replay.cues) do
                assert(cue.tick>=startTick,'pre-entrance combat was replayed')
                if cue.type=='SPAWN' then
                    assert(cue.tick==startTick)
                    if cue.team=='MONSTER' then boss=boss+1
                    elseif cue.isLocalParty then own=own+1 else other=other+1 end
                end
            end
            assert(own==3 and other==6 and boss==1)
            assert(enc.autoReplayObservers==nil)
        """)

    def test_auto_defeat_closes_only_its_recording_while_other_squads_keep_fighting(self):
        self.h.lua.execute("""
            local data=mapBossData(5422,true);local r=data.run.manual;r.autoMode=true;r.liveAuto=true
            local d=_SharedBossEncounterDomainLogic;local p=r.parties.P01;p.nodeId='F05'
            assert(d:TryJoinFromLegacy(r,p,'MAIN',{}).joined)
            local enc=d:GetEncounter(r,'boss:MAIN:5422')
            for _,unit in ipairs(enc.runtime.units) do
                if unit.partyId=='P01' then unit.hp=0;unit.alive=false end
            end
            d:AdvanceActiveCombats(r,1)
            assert(not p.bossEngaged and enc.state=='ENGAGED' and d:CountActive(enc)==2)
            local replay=r.autoBattleReplays[1].replay
            assert(replay.winner=='MONSTER' and replay.terminal and replay.victory==nil)
            assert(replay.cues[#replay.cues].type=='END')
            local before=_HttpService:JSONEncode(replay)
            d:AdvanceActiveCombats(r,20)
            assert(#r.autoBattleReplays==1)
            assertJsonSame(_HttpService:JSONEncode(replay),before)
        """)

    def test_auto_settlement_failure_keeps_recording_unpublished_until_retry_commits(self):
        self.h.lua.execute("""
            local data=makeBossData(5423);local r=data.run.manual;r.autoMode=true;r.liveAuto=true
            local d=_SharedBossEncounterDomainLogic;local p=r.parties.P01
            assert(d:TryJoinFromLegacy(r,p,'MAIN',{}).joined)
            local enc=d:GetEncounter(r,'boss:MAIN:5423');enc.hp=0;enc.bossUnit.hp=0
            r.sharedBossFailSettlement=true
            local failed=d:FinalizeDefeat(r,enc.bossInstanceId,'boss-receipt')
            assert(not failed.ok and failed.code=='SETTLEMENT_COMMIT_FAILED')
            assert(#(r.autoBattleReplays or {})==0 and enc.autoReplayObservers.P01)
            assert(d:FinalizeDefeat(r,enc.bossInstanceId,'boss-receipt').ok)
            assert(#r.autoBattleReplays==1 and enc.autoReplayObservers==nil)
            local receipt=_HttpService:JSONEncode(enc.settlementReceipt)
            assert(d:FinalizeDefeat(r,enc.bossInstanceId,'boss-receipt').ok)
            assert(#r.autoBattleReplays==1)
            assertJsonSame(_HttpService:JSONEncode(enc.settlementReceipt),receipt)
        """)
        self.assertEqual(self.h.errors, [
            'DE-BOSS SETTLEMENT_COMMIT_FAILED id=boss:MAIN:5423',
            'DE-BOSS SETTLEMENT_ROLLBACK id=boss:MAIN:5423 code=SETTLEMENT_COMMIT_FAILED',
        ])
        self.h.errors.clear()

    def test_live_frame_batch_stops_when_player_detaches_with_npcs_still_fighting(self):
        self.h.lua.execute("""
            local data=mapBossData(5407,true);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F05'
            assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{confirmPreparation=true}).joined)
            assert(d:IsPlayerCombatActive(r))
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,350).advancedCombatTicks==7)
            local enc=d:GetEncounter(r,'boss:MAIN:5407')
            -- A completed lethal quantum is pending its actual detach/retreat application.
            for _,unit in ipairs(enc.runtime.units) do
                if unit.partyId=='P01' then unit.hp=0;unit.alive=false end
            end
            local advanced=_SharedBossClockSupportLogic:AdvanceAuthority(r,10000)
            assert(advanced.ok and advanced.advancedCombatTicks==1,'frame tail advanced after local defeat')
            assert(not r.parties.P01.bossEngaged and enc.state=='ENGAGED' and d:CountActive(enc)==2)
            assert(r.clock.combatDebtMs==0 and r.clock.subTickMs==400 and r.elapsedTicks==0)
            local c=installFrameData(data,false);local before=_HttpService:JSONEncode(c:GetData())
            c:OnUpdate(60);assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
        """)

    def test_old_saved_clock_preserves_partial_time_receipts_cargo_and_reload(self):
        self.h.lua.execute("""
            local data=mapBossData(5408,true);local r=data.run.manual
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,350).ok)
            r.clock.combatDebtMs=9000
            r.processedCombatDefeatKeys={schemaVersion=1,old={battleKey='keep',applied=true}}
            r.parties.P01.carriedItems={{instanceId='saved-equipment',quantity=1,enhancementLevel=3}}
            local c=installFrameData(data,false);c:OnUpdate(60)
            local before=c:GetData().run.manual
            assert(before.clock.combatDebtMs==0 and before.clock.subTickMs==350 and frameDirty==1)
            assert(before.environment.bossEncounters['boss:MAIN:5408'].runtime.currentTick==7)
            assert(c:ApplyManualCommand('fixture-owner',data.run.runId,'RECON','',7,'resume',{}).ok)
            local after=c:GetData().run.manual
            assert(after.elapsedTicks==10 and after.clock.subTickMs==0)
            assert(after.environment.bossEncounters['boss:MAIN:5408'].runtime.currentTick==200)
            assert(after.processedCombatDefeatKeys.old.battleKey=='keep')
            assert(after.parties.P01.carriedItems[1].instanceId=='saved-equipment')
            local raw=c:EncodeData(c:GetData(),'MANUAL_COMMAND');c:RestorePayload(raw)
            assertJsonSame(c:EncodeData(c:GetData(),'MANUAL_COMMAND'),raw)
            local unchanged=_HttpService:JSONEncode(c:GetData());c:OnUpdate(60)
            assertJsonSame(_HttpService:JSONEncode(c:GetData()),unchanged)
        """)

    def test_failed_world_boundary_rolls_back_combat_rng_and_retries_one_interval(self):
        self.h.lua.execute("""
            local data=mapBossData(5409,true);local r=data.run.manual
            local before=_HttpService:JSONEncode(r)
            local altar=_HiddenBossAltarDomainLogic;local original=altar.AdvanceSummon
            altar.AdvanceSummon=function() return {ok=false,code='INJECTED_SUMMON_FAILURE'} end
            local failed=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r)
            altar.AdvanceSummon=original
            assert(failed.ok==false and failed.code=='INJECTED_SUMMON_FAILURE')
            assertJsonSame(_HttpService:JSONEncode(r),before)
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            assert(r.elapsedTicks==1 and r.environment.bossEncounters['boss:MAIN:5409'].runtime.currentTick==20)
        """)
        self.assertEqual(self.h.errors, ["DE-BOSS MAP_TICK_ROLLBACK code=INJECTED_SUMMON_FAILURE"])
        self.h.errors.clear()

    def test_roaming_collision_stops_map_refill_at_player_preparation(self):
        self.h.lua.execute("""
            local data=mapBossData(5410,true);local r=data.run.manual;r.parties.P01.nodeId='F03'
            r.environment.hiddenBoss={active=true,defeated=false,nodeId='F04',hp=10000,maxHp=10000,
                monsterId='boss_normal_mano',encounterState='ROAM',actionGauge=90,mobility=10}
            local c=installFrameData(data,false)
            local result=c:ApplyManualCommand('fixture-owner',data.run.runId,'RECON','',7,'collision',{})
            assert(result.ok and result.replay and result.replay.preparation)
            r=c:GetData().run.manual
            assert(r.elapsedTicks==1 and r.environment.bossEncounters['boss:MAIN:5410'].runtime.currentTick==20)
            assert(r.preparedCombat and r.parties.P01.pendingSharedBoss.bossKind=='HIDDEN')
            local before=_HttpService:JSONEncode(c:GetData());c:OnUpdate(60)
            assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
        """)

    def test_altar_npc_join_during_world_tick_does_not_interrupt_player_gauge(self):
        self.h.lua.execute("""
            local data=makeBossData(5411);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F01';r.parties.P01.actionGauge=0;r.parties.P03.nodeId='F04'
            assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
            r.environment.hiddenBoss={active=false,defeated=false,nodeId='F04',summonDueTick=1,hp=1000000,maxHp=1000000,
                hpCanonical=true,monsterId='boss_normal_mano',encounterState='SUMMONING',actionGauge=0,mobility=10}
            local main=d:GetEncounter(r,'boss:MAIN:5411')
            main.hp=1000000;main.maxHp=1000000;main.bossUnit.hp=1000000;main.bossUnit.maxHp=1000000
            local result=_ManualExplorationRunDomainLogic:PrepareActionGauge(r,r.parties.P01)
            assert(result.ok and result.ready and r.elapsedTicks==10)
            assert(d:GetEncounter(r,'boss:MAIN:5411').runtime.currentTick==200)
            assert(d:GetEncounter(r,'boss:HIDDEN:5411').runtime.currentTick==180,'new join received pre-spawn time')
            assert(r.parties.P01.actionGauge==100 and r.parties.P03.bossEngaged)
        """)

    def test_map_tick_after_last_round_consumes_old_fraction_before_future_battle(self):
        self.h.lua.execute("""
            local data=mapBossData(5412,false);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,10000).ok)
            assert(not d:HasActiveEncounter(r) and r.clock.subTickMs>0)
            local before=r.elapsedTicks
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            assert(r.elapsedTicks==before+1 and r.clock.subTickMs==0 and r.clock.combatDebtMs==0)
        """)

    def test_actual_start_before_any_frame_discards_saved_wait_debt(self):
        self.h.lua.execute("""
            local data=mapBossData(5413,true);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F05'
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,350).ok)
            assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
            local preview=d:BuildPreparationReplay(r,r.parties.P01,r.parties.P01.snapshots);assert(preview.ok)
            r.preparedCombat={sharedBoss=r.parties.P01.pendingSharedBoss,preview=preview.replay,applied={stopReason='REPLAY'}}
            r.clock.combatDebtMs=9000;r.stopReason='REPLAY'
            local c=installFrameData(data,false)
            assert(c:ApplyManualCommand('fixture-owner',data.run.runId,'START_COMBAT','[1,2,3]',7,'start',{}).ok)
            c:OnUpdate(.05)
            r=c:GetData().run.manual
            assert(r.clock.combatDebtMs==0 and r.clock.subTickMs==400 and r.elapsedTicks==0)
            assert(r.environment.bossEncounters['boss:MAIN:5413'].runtime.currentTick==8)
        """)

    def test_manual_scheduler_joins_ready_npc_once_during_player_action_interval(self):
        self.h.lua.execute("""
            local data=makeBossData(5414);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            assert(_DungeonCatalogLogic:LoadAndValidate())
            r.frozenNodeLayout.F05.encounterId='E_BOSS'
            r.frozenEncounterLayout.E_BOSS=_MasterDataValueLogic:CopyValue(_DungeonCatalogLogic:GetEncounter('E_BOSS'))
            r.parties.P01.nodeId='F01';r.parties.P01.actionGauge=100;r.stopReason='USER_CHOICE'
            assert(d:TryJoinFromLegacy(r,r.parties.P03,'MAIN',{}).joined)
            local enc=d:GetEncounter(r,'boss:MAIN:5414')
            enc.hp=1000000;enc.maxHp=1000000;enc.bossUnit.hp=1000000;enc.bossUnit.maxHp=1000000
            local npc=r.parties.P02;npc.actionGauge=90
            npc.deferredNodeFunction=true;npc.deferredNodeReason='NODE_FUNCTION_WAIT';npc.deferredNodeId='F05'
            local c=installFrameData(data,false)
            local result=c:ApplyManualCommand('fixture-owner',data.run.runId,'RECON','',7,'npc-join',{})
            assert(result.ok,tostring(result.code))
            r=c:GetData().run.manual;enc=d:GetEncounter(r,'boss:MAIN:5414');npc=r.parties.P02
            assert(r.elapsedTicks==10 and enc.runtime.currentTick==200 and r.parties.P01.actionGauge==100)
            assert(npc.bossEngaged and enc.joinSerial==2 and d:CountActive(enc)==2,
                'boss='..tostring(npc.bossEngaged)..' node='..npc.nodeId..' commands='..tostring(npc.commandIndex))
            assert(npc.commandIndex==1,'NPC action was repeated by both schedulers')
            local joinedUnits=0
            for _,unit in ipairs(enc.runtime.units) do
                if unit.partyId=='P02' then joinedUnits=joinedUnits+1;assert(unit.spawnTick==20) end
            end
            assert(joinedUnits==3,'NPC did not join at the one-tick boundary')
        """)

    def test_closure_boundary_still_precedes_last_combat_quantum(self):
        self.h.lua.execute("""
            local data=mapBossData(5415,true);local r=data.run.manual;r.environment.collapseTick=1
            local result=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r)
            assert(result.ok and result.timeout and r.elapsedTicks==1 and r.state=='TIMEOUT')
            local enc=r.environment.bossEncounters['boss:MAIN:5415']
            assert(enc.state=='IDLE' and enc.runtime.currentTick==19 and enc.settlementReceipt==nil,
                'state='..tostring(enc.state)..' tick='..tostring(enc.runtime.currentTick))
            assert(not _SharedBossEncounterDomainLogic:HasActiveEncounter(r))
            assert(r.clock.subTickMs==0 and r.clock.combatDebtMs==0)
        """)


if __name__ == "__main__":
    unittest.main()
