"""Placement owns a paused dungeon; actual authored clocks resume without catch-up."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


class SharedBossPreparationPauseTests(unittest.TestCase):
    def setUp(self):
        self.h = PowerHost(ROOT, gates={}, verify_each_snapshot=False)
        g = self.h.lua.globals()
        g._UtilLogic = self.h.table({"ElapsedSeconds": 0, "ServerElapsedSeconds": 0})
        g.assertJsonSame = lambda a, b: self.assertEqual(json.loads(a), json.loads(b))
        g.makeBossData = self.h.lua.execute(
            (ROOT / "tools/msw/fixtures/shared_boss_join_lifecycle.lua").read_text(encoding="utf-8"))
        self.h.lua.execute("""
            function preparingBossData(seed)
                local data=makeBossData(seed);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
                assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,350).ok)
                assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
                local preview=d:BuildPreparationReplay(r,r.parties.P01,r.parties.P01.snapshots);assert(preview.ok)
                r.preparedCombat={sharedBoss=r.parties.P01.pendingSharedBoss,preview=preview.replay,applied={stopReason='REPLAY'}}
                r.stopReason='REPLAY'
                return data
            end
            -- 5ee0524f0: OnUpdate only collects time and schedules one account-serialized timer worker.
            -- Deliver native timers after the authored frame returned (same port as shared_boss_map_clock).
            local authoredFrameUpdate=_PlayerRunStateComponent.OnUpdate
            local frameTimers,frameTimerId={},0
            _TimerService={SetTimerOnce=function(_,callback)
                frameTimerId=frameTimerId+1;frameTimers[frameTimerId]=callback;return frameTimerId end,
                ClearTimer=function(_,id) frameTimers[id]=nil end}
            _PlayerRunStateComponent.OnUpdate=function(self,delta)
                -- The timer worker re-checks isvalid(self.Entity); a detached host owner stands in for it.
                if self.Entity==nil then self.Entity={Id='detached-frame-owner'} end
                authoredFrameUpdate(self,delta)
                local batch=frameTimers;frameTimers={}
                for _,callback in pairs(batch) do callback() end
            end
            function accountOperation(_,owner,reason,invoke) return invoke() end
            function roamingActor(node)
                return {active=true,defeated=false,nodeId=node,hp=10000,maxHp=10000,
                    monsterId='boss_normal_mano',encounterState='ROAM',actionGauge=100,mobility=10}
            end
        """)

    def tearDown(self):
        self.h.verify()
        self.assertEqual(self.h.adaptations, [])

    def test_every_player_placement_kind_freezes_combat_dungeon_timers_and_actor_selection(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'SHARED','MONSTER','RIVAL','SHARED_PENDING','NODE_PENDING','RIVAL_PENDING'}) do
                local data=preparingBossData(5301);local r=data.run.manual;local p=r.parties.P01
                if kind~='SHARED' and kind~='SHARED_PENDING' then p.pendingSharedBoss=nil end
                if kind=='MONSTER' then r.preparedCombat={applied={stopReason='REPLAY'},encounter={kind='NORMAL'}} end
                if kind=='RIVAL' then r.preparedCombat={applied={stopReason='RIVAL_REPLAY'},encounter={kind='RIVAL'}} end
                if kind=='SHARED_PENDING' then r.preparedCombat=nil end
                if kind=='NODE_PENDING' then r.preparedCombat=nil;p.pendingNodeBattle={encounterKind='MONSTER',nodeId=p.nodeId} end
                if kind=='RIVAL_PENDING' then
                    r.preparedCombat=nil;r.pendingRivalBattle={attackerPartyId='P03',defenderPartyId='P01'}
                end
                r.stopReason=(kind=='RIVAL' or kind=='RIVAL_PENDING') and 'RIVAL_REPLAY' or 'REPLAY'
                r.environment.hiddenBoss=roamingActor('F04');r.environment.dimensionalBoss=roamingActor('F02')
                r.environment.collapseTick=1;r.environment.invasionTick=1;r.environment.portOpenTick=1
                local before=_HttpService:JSONEncode(data)
                local advanced=_SharedBossClockSupportLogic:AdvanceAuthority(r,60000)
                assert(advanced.ok and advanced.paused and advanced.advancedCombatTicks==0,'placement clock advanced: '..kind)
                _SharedBossEncounterDomainLogic:AdvanceActiveCombats(r,20)
                assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).paused)
                assert(_ManualExplorationHiddenBossDomainLogic:StepHiddenBoss(r).ok)
                assert(_ManualExplorationDimensionalBossDomainLogic:StepDimensionalBoss(r).ok)
                assert(_ManualExplorationSimulationDomainLogic:SelectNextSimulationActor(r,5)==nil)
                assert(_ManualExplorationSimulationDomainLogic:SelectNextActingParty(r,5)==nil)
                assert(_ManualExplorationSimulationDomainLogic:SelectNextRivalParty(r)==nil)
                assert(_ManualExplorationRunDomainLogic:PrepareActionGauge(r,r.parties.P03).interrupted)
                assertJsonSame(_HttpService:JSONEncode(data),before)
            end
        """)

    def test_preparation_created_mid_authority_call_stops_at_that_boundary_and_drops_remaining_delta(self):
        self.h.lua.execute("""
            local data=makeBossData(5302);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F03';r.parties.P03.nodeId='F01'
            assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
            r.environment.hiddenBoss=roamingActor('F04')
            local advanced=_SharedBossClockSupportLogic:AdvanceAuthority(r,10000)
            assert(advanced.ok and advanced.paused)
            assert(r.elapsedTicks==1 and advanced.advancedCombatTicks==20,'catch-up crossed placement entry')
            assert(r.environment.hiddenBoss.nodeId=='F03' and r.parties.P01.pendingSharedBoss)
            assert(r.clock.combatDebtMs==0 and r.clock.subTickMs==0)
            local before=_HttpService:JSONEncode(r)
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,300000).paused)
            assert(_HttpService:JSONEncode(r)==before)
        """)

    def test_each_boss_locks_from_preparation_through_combat_and_releases_after_round(self):
        self.h.lua.execute("""
            for _,kind in ipairs({'HIDDEN','DIMENSIONAL'}) do
                local data=makeBossData(5303);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                local actor=roamingActor('F05');local key=kind=='HIDDEN' and 'hiddenBoss' or 'dimensionalBoss'
                r.environment[key]=actor
                assert(d:TryJoinFromLegacy(r,r.parties.P01,kind,{}).code=='BOSS_PREPARATION_REQUIRED')
                local enc=d:GetEncounter(r,d:InstanceId(r,kind))
                assert(enc.state=='IDLE' and not r.parties.P01.bossEngaged and d:CountActive(enc)==0)
                local driver=kind=='HIDDEN' and _ManualExplorationHiddenBossDomainLogic or _ManualExplorationDimensionalBossDomainLogic
                local method=kind=='HIDDEN' and 'StepHiddenBoss' or 'StepDimensionalBoss'
                local before=_HttpService:JSONEncode(r)
                assert(driver[method](driver,r).ok)
                assert(_HttpService:JSONEncode(r)==before,'boss moved or consumed gauge during preparation')
                assert(d:TryJoinFromLegacy(r,r.parties.P01,kind,{confirmPreparation=true}).joined)
                r.parties.P01.pendingSharedBoss=nil
                before=_HttpService:JSONEncode(r)
                assert(driver[method](driver,r).ok and _HttpService:JSONEncode(r)==before)
                assert(d:EndRound(r,enc,'NO_PARTICIPANTS').ok)
                r.parties.P01.nodeId='F01';r.parties.P02.nodeId='F01';r.parties.P03.nodeId='F01'
                assert(driver[method](driver,r).ok)
                assert(actor.actionIndex==1,'ended boss retained an orphan movement lock')
            end
        """)

    def test_npc_preparation_locks_its_boss_without_pausing_other_boss_combat(self):
        self.h.lua.execute("""
            local data=makeBossData(5304);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F01'
            assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
            r.environment.hiddenBoss=roamingActor('F04')
            r.parties.P03.nodeId='F04'
            r.parties.P03.pendingSharedBoss={bossKind='HIDDEN',bossInstanceId=d:InstanceId(r,'HIDDEN')}
            local actorBefore=_HttpService:JSONEncode(r.environment.hiddenBoss)
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,1000).ok)
            assert(r.elapsedTicks==1 and r.environment.bossEncounters[d:InstanceId(r,'MAIN')].runtime.currentTick==20)
            assert(_HttpService:JSONEncode(r.environment.hiddenBoss)==actorBefore,'NPC preparation failed to freeze boss gauge/movement')
            assert(_ManualExplorationHiddenBossDomainLogic:StepHiddenBoss(r).ok)
            assert(_HttpService:JSONEncode(r.environment.hiddenBoss)==actorBefore)
        """)

    def test_durable_and_ephemeral_frames_pause_then_real_start_resumes_one_step_without_catchup(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                local data=preparingBossData(5305);local r=data.run.manual
                local c=_PlayerRunStateComponent;c._T={};local id=data.run.runId
                local dirty=0
                _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                    MarkDomainDirty=function() dirty=dirty+1 end,TryAccountOperation=accountOperation}
                if ephemeral then
                    data.run.storageModel='EPHEMERAL_RUN_V1'
                    c._T.ephemeralRuns={[id]={data=data,mode='MANUAL',originMode='MANUAL',headerRevision=1}}
                    c:RestorePayload(_HttpService:JSONEncode({schemaVersion=1,version=7,state='ACTIVE_WAITING_INPUT',
                        run={runId=id,storageModel='EPHEMERAL_RUN_V1',ownerProfileCode='fixture-owner',state='ACTIVE_WAITING_INPUT'}}))
                else c:RestorePayload(_HttpService:JSONEncode(data)) end
                local bytes=c.PayloadJson
                c._T.sharedBossFrameClock={runId=id,pendingMs=5000}
                for i=1,3 do c:OnUpdate(60) end
                local paused=ephemeral and c:GetEphemeralRuntimeData(id) or c:GetData()
                local enc=paused.run.manual.environment.bossEncounters['boss:MAIN:5305']
                assert(enc.runtime.currentTick==7 and paused.run.manual.elapsedTicks==0)
                assert(paused.run.manual.preparedCombat and not paused.run.manual.parties.P01.bossEngaged)
                assert(c.PayloadJson==bytes and dirty==0)
                assert(c._T.sharedBossFrameClock==nil or c._T.sharedBossFrameClock.pendingMs==0)
                local started=c:ApplyManualCommand('fixture-owner',id,'START_COMBAT','[1,2,3]',7,'start',{})
                assert(started.ok and started.replay and started.replay.streamMode=='LIVE')
                c:OnUpdate(.05)
                local after=ephemeral and c:GetEphemeralRuntimeData(id) or c:GetData()
                enc=after.run.manual.environment.bossEncounters['boss:MAIN:5305']
                assert(enc.runtime.currentTick==8 and after.run.manual.elapsedTicks==0,'paused wall time was replayed')
                assert(after.run.manual.preparedCombat==nil and after.run.manual.parties.P01.bossEngaged)
            end
        """)

    def test_saved_preparation_with_debt_resumes_without_replaying_pause_or_changing_receipts(self):
        self.h.lua.execute("""
            local data=preparingBossData(5306);local r=data.run.manual
            r.clock.combatDebtMs=9000
            r.processedCombatDefeatKeys={schemaVersion=1,old={battleKey='keep',applied=true}}
            r.parties.P03.carriedItems={{instanceId='saved-item',quantity=1}}
            local c=_PlayerRunStateComponent
            c:RestorePayload(c:EncodeData(data,'MANUAL_COMMAND'))
            local restored=c:GetData();r=restored.run.manual
            local before=_HttpService:JSONEncode(r)
            local advanced=_SharedBossClockSupportLogic:AdvanceAuthority(r,60000)
            assert(advanced.paused and r.clock.combatDebtMs==0)
            local expected=_HttpService:JSONDecode(before);expected.clock.combatDebtMs=0
            assertJsonSame(_HttpService:JSONEncode(r),_HttpService:JSONEncode(expected))
            c:RestorePayload(c:EncodeData(restored,'MANUAL_COMMAND'))
            local after=c:GetData().run.manual
            assert(after.preparedCombat and after.processedCombatDefeatKeys.old.applied)
            assert(after.parties.P03.carriedItems[1].instanceId=='saved-item')
        """)

    def test_rejected_start_keeps_pause_and_other_runs_keep_their_own_clock(self):
        self.h.lua.execute("""
            local data=preparingBossData(5307);local c=_PlayerRunStateComponent
            c._T={};c:RestorePayload(_HttpService:JSONEncode(data));local saved=c.PayloadJson
            _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                MarkDomainDirty=function() error('rejected preparation must not save') end,
                TryAccountOperation=accountOperation}
            local id=data.run.runId
            assert(c:ApplyManualCommand('fixture-owner',id,'START_COMBAT','[1,1,3]',7,'bad-cells',{}).code=='PLACEMENT_INVALID')
            assert(c:ApplyManualCommand('fixture-owner',id,'START_COMBAT','[1,2,3]',6,'stale',{}).code=='VERSION_CONFLICT')
            assert(c:ApplyManualCommand('foreign',id,'START_COMBAT','[1,2,3]',7,'foreign',{}).code=='NOT_OWNER')
            c:OnUpdate(90);assert(c.PayloadJson==saved)
            local other=makeBossData(5308).run.manual;other.autoMode=true
            assert(_SharedBossEncounterDomainLogic:TryJoinFromLegacy(other,other.parties.P02,'MAIN',{}).joined)
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(other,1000).ok)
            assert(other.elapsedTicks==1 and other.environment.bossEncounters['boss:MAIN:5308'].runtime.currentTick==20)
            assert(c.PayloadJson==saved,'one run shared its pause or progress with another')
        """)

    def test_busy_save_cannot_accumulate_paused_frames_or_write_run_debt(self):
        self.h.lua.execute("""
            local data=preparingBossData(5309);data.run.manual.clock.combatDebtMs=5000
            local c=_PlayerRunStateComponent;c._T={};c:RestorePayload(_HttpService:JSONEncode(data))
            c._T.sharedBossFrameClock={runId=data.run.runId,pendingMs=7000}
            local busy,dirty=true,0
            _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true,writeInProgress=busy} end,
                MarkDomainDirty=function() dirty=dirty+1 end,TryAccountOperation=accountOperation}
            local saved=c.PayloadJson
            c:OnUpdate(60)
            assert(c.PayloadJson==saved and dirty==0 and c:GetData().run.manual.clock.combatDebtMs==5000)
            assert(c._T.sharedBossFrameClock==nil)
            busy=false;c:OnUpdate(60)
            assert(c:GetData().run.manual.clock.combatDebtMs==0 and dirty==1)
            local updated=c.PayloadJson;c:OnUpdate(60)
            assert(c.PayloadJson==updated and dirty==1)
            assert(c:GetData().run.manual.environment.bossEncounters['boss:MAIN:5309'].runtime.currentTick==7)
        """)

    def test_first_boss_preparation_discards_old_debt_even_without_an_active_encounter(self):
        self.h.lua.execute("""
            local data=makeBossData(5310);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
            local preview=d:BuildPreparationReplay(r,r.parties.P01,r.parties.P01.snapshots);assert(preview.ok)
            r.preparedCombat={sharedBoss=r.parties.P01.pendingSharedBoss,preview=preview.replay,applied={stopReason='REPLAY'}}
            r.clock={subTickMs=350,combatDebtMs=9000,advanceSequence=7,drive=false}
            local c=_PlayerRunStateComponent;c._T={};c:RestorePayload(_HttpService:JSONEncode(data))
            _PersistenceHooksLogic={SaveCoordinatorState=function() return {present=true,requestReady=true} end,
                MarkDomainDirty=function() end,TryAccountOperation=accountOperation}
            c:OnUpdate(60)
            local paused=c:GetData().run.manual
            assert(paused.clock.combatDebtMs==0 and paused.clock.subTickMs==350 and paused.preparedCombat)
            assert(not d:HasActiveEncounter(paused))
            local started=c:ApplyManualCommand('fixture-owner',data.run.runId,'START_COMBAT','[1,2,3]',7,'start',{})
            assert(started.ok)
            c:OnUpdate(.05)
            local after=c:GetData().run.manual
            assert(after.environment.bossEncounters['boss:MAIN:5310'].runtime.currentTick==1)
            assert(after.elapsedTicks==0 and after.clock.subTickMs==400)
        """)


if __name__ == '__main__':
    unittest.main()
