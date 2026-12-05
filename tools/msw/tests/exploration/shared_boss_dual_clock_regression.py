"""Two authored boss battles share accepted dungeon time, pause gates and failure boundaries."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_boss_map_clock_regression as map_clock_fixture


class SharedBossDualClockTests(unittest.TestCase):
    tearDown = map_clock_fixture.SharedBossMapClockTests.tearDown

    def setUp(self):
        map_clock_fixture.SharedBossMapClockTests.setUp(self)
        self.h.lua.execute("""
            function dualBossData(seed)
                assert(_DungeonCatalogLogic:LoadAndValidate())
                local data=makeBossData(seed);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                r.parties.P01.nodeId='F01';r.parties.P01.actionGauge=100;r.stopReason='USER_CHOICE'
                data.run.combat.status='PENDING'
                r.environment.hiddenBoss={active=true,defeated=false,nodeId='F05',hp=1000000,maxHp=1000000,
                    hpCanonical=true,monsterId='boss_hidden_stumpy',encounterState='ROAM',actionGauge=0,mobility=10}
                assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
                assert(d:TryJoinFromLegacy(r,r.parties.P03,'HIDDEN',{}).joined)
                for _,enc in pairs(r.environment.bossEncounters) do
                    enc.hp=1000000;enc.maxHp=1000000
                    for _,unit in ipairs(enc.runtime.units) do unit.hp=1000000;unit.maxHp=1000000 end
                end
                return data
            end
            function dualEnc(r,kind)
                local d=_SharedBossEncounterDomainLogic
                return d:GetEncounter(r,d:InstanceId(r,kind))
            end
            function assertDualTicks(r,main,hidden)
                assert(dualEnc(r,'MAIN').runtime.currentTick==main,'main clock mismatch')
                assert(dualEnc(r,'HIDDEN').runtime.currentTick==hidden,'hidden clock mismatch')
            end
            function startDualPlayer(data,ephemeral)
                local r=data.run.manual;local d=_SharedBossEncounterDomainLogic;r.parties.P01.nodeId='F05'
                assert(d:TryJoinFromLegacy(r,r.parties.P01,'MAIN',{}).code=='BOSS_PREPARATION_REQUIRED')
                local preview=d:BuildPreparationReplay(r,r.parties.P01,r.parties.P01.snapshots);assert(preview.ok)
                r.preparedCombat={sharedBoss=r.parties.P01.pendingSharedBoss,preview=preview.replay,applied={stopReason='REPLAY'}}
                r.stopReason='REPLAY'
                local c=installFrameData(data,ephemeral)
                local started=c:ApplyManualCommand('fixture-owner',data.run.runId,'START_COMBAT','[1,2,3]',7,'start',{})
                assert(started.ok)
                if ephemeral then
                    _UtilLogic.NewGuid=function() return 'fixture-dual-live-replay' end -- Native GUID source only.
                    assert(_ExplorationBattleReplayPersistenceLogic:PrepareEphemeral(nil,c,started,data.run.runId).ok)
                end
                return c
            end
        """)

    def assert_expected_errors(self, prefix, count=1):
        self.assertEqual(len(self.h.errors), count, self.h.errors)
        self.assertTrue(all(message.startswith(prefix) for message in self.h.errors), self.h.errors)
        self.h.errors.clear()

    def test_both_fights_advance_ten_ticks_then_freeze_for_manual_input_in_both_storage_shapes(self):
        self.h.lua.execute("""
            for _,ephemeral in ipairs({false,true}) do
                local data=dualBossData(5510);local id=data.run.runId;local c=installFrameData(data,ephemeral)
                local before=_HttpService:JSONEncode(frameData(c,id,ephemeral))
                for i=1,3 do c:OnUpdate(60) end
                assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                for action=1,2 do
                    assert(c:ApplyManualCommand('fixture-owner',id,'RECON','',6+action,'wait-'..action,{}).ok)
                    local current=frameData(c,id,ephemeral);local r=current.run.manual
                    assert(r.elapsedTicks==10*action and r.parties.P01.actionGauge==100 and r.stopReason=='USER_CHOICE')
                    assertDualTicks(r,200*action,200*action)
                    assert(dualEnc(r,'MAIN').hp<1000000 and dualEnc(r,'HIDDEN').hp<1000000)
                    before=_HttpService:JSONEncode(current)
                    for i=1,3 do c:OnUpdate(60) end
                    assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                    assert(c:ApplyManualCommand('fixture-owner',id,'RECON','',6+action,'wait-'..action,{}).mutated==false)
                    assertJsonSame(_HttpService:JSONEncode(frameData(c,id,ephemeral)),before)
                end
            end
        """)

    def test_either_boss_can_die_without_stopping_or_double_advancing_the_other(self):
        self.h.lua.execute("""
            for _,dying in ipairs({'MAIN','HIDDEN'}) do
                local data=dualBossData(5511);local r=data.run.manual;local enc=dualEnc(r,dying)
                enc.hp=1;enc.bossUnit.hp=1
                local c=installFrameData(data,false);local id=data.run.runId
                local result=c:ApplyManualCommand('fixture-owner',id,'RECON','',7,'kill',{})
                assert(result.ok,tostring(result.code))
                r=c:GetData().run.manual;enc=dualEnc(r,dying)
                local other=dualEnc(r,dying=='MAIN' and 'HIDDEN' or 'MAIN')
                assert(r.elapsedTicks==10 and r.parties.P01.actionGauge==100)
                assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.runtime.currentTick<200)
                assert(other.state=='ENGAGED' and other.runtime.currentTick==200)
                assert(enc.contributionLedger.P01==nil and other.contributionLedger.P01==nil)
                local before=_HttpService:JSONEncode(c:GetData());c:OnUpdate(600)
                assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
            end
        """)

    def test_live_join_and_player_wipe_pause_both_at_the_same_partial_dungeon_tick(self):
        self.h.lua.execute("""
            local data=dualBossData(5512);local id=data.run.runId;local c=startDualPlayer(data,false)
            c:OnUpdate(.35)
            local r=c:GetData().run.manual;assertDualTicks(r,7,7)
            assert(r.elapsedTicks==0 and r.clock.subTickMs==350)
            for _,unit in ipairs(dualEnc(r,'MAIN').runtime.units) do
                if unit.partyId=='P01' then unit.hp=0;unit.alive=false end
            end
            c:OnUpdate(60)
            r=c:GetData().run.manual;assertDualTicks(r,8,8)
            assert(not r.parties.P01.bossEngaged and r.clock.combatDebtMs==0 and r.clock.subTickMs==400)
            assert(dualEnc(r,'MAIN').state=='ENGAGED' and dualEnc(r,'HIDDEN').state=='ENGAGED')
            local before=_HttpService:JSONEncode(c:GetData());c:OnUpdate(600)
            assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
        """)

    def test_map_combat_exception_restores_both_battles_and_all_outer_combat_bindings(self):
        self.h.lua.execute("""
            local data=dualBossData(5513);local r=data.run.manual
            local original=_HeadlessCombatLogic.AdvanceBattleToBody;local count=0
            local policy=_SharedBossCombatPolicyLogic;local actions=_HeadlessCombatActionLogic;local results=_HeadlessCombatResultLogic
            local outerContext={bossInstanceId='outer'};local outerConsts={stepMs=999};local outerBudget={marker='outer'}
            policy.ActiveContext=outerContext;actions.CombatConstsScratch=outerConsts;results._T.boundCueBudget=outerBudget
            local before=_HttpService:JSONEncode(r)
            _HeadlessCombatLogic.AdvanceBattleToBody=function(self,state,target)
                local out=original(self,state,target);count=count+1
                if count==2 then error('INJECTED_SECOND_BOSS_FAILURE') end
                return out
            end
            local failed=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r)
            _HeadlessCombatLogic.AdvanceBattleToBody=original
            assert(not failed.ok and failed.code=='SHARED_BOSS_MAP_TICK_FAILED')
            assertJsonSame(_HttpService:JSONEncode(r),before)
            assert(policy.ActiveContext==outerContext and #policy.ActiveContextStack==0)
            assert(actions.CombatConstsScratch==outerConsts and results._T.boundCueBudget==outerBudget)
            policy.ActiveContext=nil;actions.CombatConstsScratch=nil;results._T.boundCueBudget=nil
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            assertDualTicks(r,20,20);assert(r.elapsedTicks==1)
            local clean=dualBossData(5513).run.manual
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(clean).ok)
            assertJsonSame(_HttpService:JSONEncode(r),_HttpService:JSONEncode(clean))
        """)
        self.assert_expected_errors("DE-BOSS MAP_TICK_ROLLBACK code=SHARED_BOSS_MAP_TICK_FAILED")

    def test_live_exception_restores_entire_frame_batch_and_retry_matches_clean_run(self):
        self.h.lua.execute("""
            local data=dualBossData(5514);local c=startDualPlayer(data,false);c:OnUpdate(.35)
            local r=c:GetData().run.manual;local before=_HttpService:JSONEncode(r)
            local original=_HeadlessCombatLogic.AdvanceBattleToBody;local count=0
            _HeadlessCombatLogic.AdvanceBattleToBody=function(self,state,target)
                count=count+1;if count==4 then error('INJECTED_LATE_SECOND_BOSS_FAILURE') end
                return original(self,state,target)
            end
            local failed=_SharedBossClockSupportLogic:AdvanceAuthority(r,1000)
            _HeadlessCombatLogic.AdvanceBattleToBody=original
            assert(not failed.ok and failed.code=='SHARED_BOSS_CLOCK_FAILED' and failed.advancedCombatTicks==0)
            assertJsonSame(_HttpService:JSONEncode(r),before);assertDualTicks(r,7,7)
            assert(_SharedBossCombatPolicyLogic.ActiveContext==nil and _HeadlessCombatResultLogic._T.boundCueBudget==nil)
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,650).ok)
            assert(r.elapsedTicks==1 and r.clock.subTickMs==0);assertDualTicks(r,20,20)
            local clean=_HttpService:JSONDecode(before)
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(clean,650).ok)
            assertJsonSame(_HttpService:JSONEncode(r),_HttpService:JSONEncode(clean))
        """)
        self.assert_expected_errors("DE-BOSS CLOCK_BATCH_ROLLBACK reason=")

    def test_simultaneous_wipes_do_not_depend_on_encounter_hash_iteration_order(self):
        self.h.lua.execute("""
            local expected=nil
            for _,reverse in ipairs({false,true}) do
                local data=dualBossData(5515);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
                local ids={d:InstanceId(r,'MAIN'),d:InstanceId(r,'HIDDEN')};if reverse then ids={ids[2],ids[1]} end
                for _,enc in pairs(r.environment.bossEncounters) do
                    for _,unit in ipairs(enc.runtime.units) do if unit.boss~=true then unit.hp=0;unit.alive=false end end
                end
                -- Model both legal hash traversal orders without replacing any combat/retreat method.
                setmetatable(r.environment.bossEncounters,{__pairs=function(rows)
                    local index=0
                    return function() index=index+1;local id=ids[index];if id then return id,rows[id] end end
                end})
                d:AdvanceActiveCombats(r,1)
                setmetatable(r.environment.bossEncounters,nil)
                assert(r.parties.P02.nodeId~=r.parties.P03.nodeId)
                local actual=_HttpService:JSONEncode({p02=r.parties.P02,p03=r.parties.P03,
                    receipts=r.processedCombatDefeatKeys,main=dualEnc(r,'MAIN'),hidden=dualEnc(r,'HIDDEN')})
                if expected then assertJsonSame(actual,expected) else expected=actual end
            end
        """)

    def test_world_failure_after_two_kills_rolls_back_both_rewards_before_retry(self):
        self.h.lua.execute("""
            local data=dualBossData(5516);local r=data.run.manual
            for _,enc in pairs(r.environment.bossEncounters) do enc.hp=0;enc.bossUnit.hp=0;enc.bossUnit.alive=false end
            local before=_HttpService:JSONEncode(r)
            local original=_HiddenBossAltarDomainLogic.AdvanceSummon
            _HiddenBossAltarDomainLogic.AdvanceSummon=function() return {ok=false,code='INJECTED_WORLD_FAILURE'} end
            local failed=_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r)
            _HiddenBossAltarDomainLogic.AdvanceSummon=original
            assert(not failed.ok and failed.code=='INJECTED_WORLD_FAILURE')
            assertJsonSame(_HttpService:JSONEncode(r),before)
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            for _,kind in ipairs({'MAIN','HIDDEN'}) do
                local enc=dualEnc(r,kind)
                assert(enc.state=='DEFEATED' and enc.settlementReceipt and enc.contributionLedger.P01==nil)
            end
            local receipts=_HttpService:JSONEncode(r.environment.bossEncounters)
            assert(_ManualExplorationRunDomainLogic:AdvanceDungeonTick(r).ok)
            assertJsonSame(_HttpService:JSONEncode(r.environment.bossEncounters),receipts)
        """)
        self.assert_expected_errors("DE-BOSS MAP_TICK_ROLLBACK code=INJECTED_WORLD_FAILURE")

    def test_hidden_boss_spawning_during_refill_only_receives_time_after_its_join(self):
        self.h.lua.execute("""
            local data=makeBossData(5517);local r=data.run.manual;local d=_SharedBossEncounterDomainLogic
            r.parties.P01.nodeId='F01';r.parties.P01.actionGauge=0
            assert(d:TryJoinFromLegacy(r,r.parties.P02,'MAIN',{}).joined)
            local main=dualEnc(r,'MAIN');main.hp=1000000;main.maxHp=1000000
            main.bossUnit.hp=1000000;main.bossUnit.maxHp=1000000
            r.environment.hiddenBoss={active=false,defeated=false,nodeId='F05',summonDueTick=4,hp=1000000,maxHp=1000000,
                hpCanonical=true,monsterId='boss_hidden_stumpy',encounterState='SUMMONING',actionGauge=0,mobility=10}
            assert(_ManualExplorationRunDomainLogic:PrepareActionGauge(r,r.parties.P01).ready)
            assert(r.elapsedTicks==10);assertDualTicks(r,200,120)
            local c=installFrameData(data,false);local before=_HttpService:JSONEncode(c:GetData())
            c:OnUpdate(600);assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
        """)

    def test_reloaded_two_bosses_preserve_accepted_fraction_and_discard_only_wait_debt(self):
        self.h.lua.execute("""
            local data=dualBossData(5518);local r=data.run.manual
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(r,350).ok);assertDualTicks(r,7,7)
            r.clock.combatDebtMs=9000
            r.processedCombatDefeatKeys={schemaVersion=1,old={battleKey='keep',applied=true}}
            r.parties.P01.carriedItems={{instanceId='old-equipment',quantity=1,enhancementLevel=3}}
            local c=installFrameData(data,false);c:OnUpdate(600)
            r=c:GetData().run.manual;assertDualTicks(r,7,7)
            assert(r.clock.subTickMs==350 and r.clock.combatDebtMs==0)
            assert(c:ApplyManualCommand('fixture-owner',data.run.runId,'RECON','',7,'reload-step',{}).ok)
            r=c:GetData().run.manual;assertDualTicks(r,200,200)
            assert(r.elapsedTicks==10 and r.clock.subTickMs==0 and r.processedCombatDefeatKeys.old.applied)
            assert(r.parties.P01.carriedItems[1].instanceId=='old-equipment')
            local before=_HttpService:JSONEncode(c:GetData())
            c:RestorePayload(c:EncodeData(c:GetData(),'MANUAL_COMMAND'));c:OnUpdate(600)
            assertJsonSame(_HttpService:JSONEncode(c:GetData()),before)
        """)

    def test_permanent_live_exception_stops_after_three_attempts_and_owned_retry_resumes_both(self):
        self.h.lua.execute("""
            local data=dualBossData(5519);local id=data.run.runId;local c=startDualPlayer(data,true)
            c.Entity={PlayerComponent={UserId='fixture-owner'}}
            local notices=0;c.ReceiveSharedBossReplay=function() notices=notices+1 end -- Native client transport only.
            local before=_HttpService:JSONEncode(frameData(c,id,true));local header=c.PayloadJson
            local original=_HeadlessCombatLogic.AdvanceBattleToBody;local attempts=0
            _HeadlessCombatLogic.AdvanceBattleToBody=function(self,state,target)
                attempts=attempts+1;error('INJECTED_PERMANENT_DUAL_FAILURE')
            end
            for i=1,100 do c:OnUpdate(.05) end
            _HeadlessCombatLogic.AdvanceBattleToBody=original
            local current=frameData(c,id,true)
            assert(attempts==3 and notices==1 and c._T.sharedBossRecovery.blocked)
            assertJsonSame(_HttpService:JSONEncode(current),before)
            assert(c.PayloadJson==header and frameDirty==0);assertDualTicks(current.run.manual,0,0)
            assert(c:RetrySharedBossRecovery(id,current.run.pendingBattle.battleId).ok)
            c:OnUpdate(.05);assertDualTicks(frameData(c,id,true).run.manual,1,1)
            assert(c._T.sharedBossRecovery==nil and frameData(c,id,true).run.manual.elapsedTicks==0)
        """)
        self.assertEqual(len(self.h.errors), 4, self.h.errors)
        self.assertTrue(all(x.startswith("DE-BOSS CLOCK_BATCH_ROLLBACK reason=") for x in self.h.errors[:3]))
        self.assertTrue(self.h.errors[3].startswith("DE-BOSS RECOVERY_REQUIRED run="))
        self.h.errors.clear()


if __name__ == '__main__':
    unittest.main()
