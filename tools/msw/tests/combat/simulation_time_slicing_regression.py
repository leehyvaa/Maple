"""Cooperative simulation preserves complete results, RNG and replay data across waits.

Executes authored mLua with PowerHost; the only scheduling port is a virtual wall clock.
Maker verifies native wait/OnUpdate separately. No account or storage is touched here.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.balance.power_host import PowerHost


def make_host(root=ROOT):
    h = PowerHost(root, verify_each_snapshot=False, gates={})
    h.lua.globals().DateTime = h.table({'UtcNow': {'Elapsed': 0}})
    h.lua.execute("""
        local guid=0
        _UtilLogic={ElapsedSeconds=0,
            NewGuid=function() guid=guid+1 return string.format('guid-%08d',guid) end,
            RandomDouble=function() return .5 end,
            RandomIntegerRange=function(_,a,b) return a end}
    """)
    assert h.plain(h.call('DungeonCatalogLogic','ReloadAndValidate'))['ok']
    assert h.call('CombatRuntimeCatalogLogic','EnsureLoaded')
    return h


def enable_slices(h, on_wait=None):
    h.call('HeadlessCombatLogic','OnBeginPlay')
    h.lua.execute("""
        local combat=_HeadlessCombatLogic
        local check=combat.CanContinueSimulationFrame
        local now=0
        SliceWaits=0
        -- Only the scheduler sees the virtual wall clock; game dates stay identical.
        combat.CanContinueSimulationFrame=function(self)
            now=now+1; DateTime.UtcNow.Elapsed=now
            local result=check(self)
            DateTime.UtcNow.Elapsed=0
            return result
        end
        function wait(seconds)
            assert(seconds>0 and seconds<=.016)
            assert(_HeadlessCombatResultLogic._T.boundCueBudget==nil,'cue context leaked over wait')
            SliceWaits=SliceWaits+1
            if SliceOnWait then SliceOnWait() end
            combat:OnUpdate(.016)
        end
    """)
    if on_wait is not None:
        h.lua.globals().SliceOnWait = on_wait


def battle(h, index):
    scenario = h.call('CombatDeterminismFixtureLogic','BuildScenarios')[index]
    return h.plain(h.call('HeadlessCombatLogic','RunBattle',scenario['snapshots'],scenario['encounter'],scenario['seed']))


def auto(h, seed=7, directive='BOSS'):
    return h.plain(h.call('AutoExplorationLogic','Simulate',seed,
        [{'characterId':'C001','power':120},{'characterId':'C002','power':100},
         {'characterId':'C003','power':90}],directive))


def champions(h):
    squads=h.call('ChampionsFixtureLogic','BuildBenchmarkSquads')
    conditions=h.call('ChampionsLeaguePolicyLogic','GetWeeklyConditions','W1')
    return h.plain(h.call('ChampionsSimulationDomainLogic','SimulateSharedChampionshipRound',squads,'TRACK_A',1,conditions))


class SimulationTimeSlicingTests(unittest.TestCase):
    def test_full_battle_results_match_with_and_without_slices(self):
        direct, sliced = make_host(), make_host()
        enable_slices(sliced)
        for index in range(1,7):
            with self.subTest(scenario=index):
                expected=battle(direct,index)
                self.assertNotEqual(expected['winner'],'INVALID')
                self.assertEqual(expected,battle(sliced,index))
        self.assertGreater(sliced.lua.globals().SliceWaits,10)
        self.assertEqual(direct.errors+sliced.errors,[])

    def test_other_battles_between_slices_do_not_mix_counters_or_constants(self):
        direct, sliced = make_host(), make_host()
        expected=battle(direct,1)
        nested_expected=battle(direct,5)
        nested=[]
        def other_battle():
            if nested:
                return
            scope=sliced.call('HeadlessCombatLogic','BeginAtomicSimulation')
            try:
                nested.append(battle(sliced,5))
            finally:
                sliced.call('HeadlessCombatLogic','EndAtomicSimulation',scope)
        enable_slices(sliced,other_battle)
        self.assertEqual(expected,battle(sliced,1))
        self.assertEqual([nested_expected],nested)
        self.assertEqual(sliced.errors,[])

    def test_auto_rewards_trace_and_replays_are_unchanged(self):
        direct, sliced=make_host(),make_host()
        enable_slices(sliced)
        expected=auto(direct)
        self.assertTrue(expected['ok'],expected.get('code'))
        self.assertEqual(expected,auto(sliced))
        self.assertGreater(sliced.lua.globals().SliceWaits,10)
        self.assertEqual(direct.errors+sliced.errors,[])

    def test_six_squad_championship_scores_and_shared_replay_are_unchanged(self):
        direct, sliced=make_host(),make_host()
        enable_slices(sliced)
        expected=champions(direct)
        self.assertTrue(expected['ok'],expected.get('code'))
        self.assertEqual(expected,champions(sliced))
        self.assertGreater(sliced.lua.globals().SliceWaits,10)
        self.assertEqual(direct.errors+sliced.errors,[])

    def test_tick_failure_releases_context_and_next_battle_is_clean(self):
        h=make_host(); expected=battle(h,1)
        enable_slices(h)
        h.lua.execute("""
            OriginalSliceAdvance=_HeadlessCombatEffectLogic.AdvanceTick
            local count=0
            _HeadlessCombatEffectLogic.AdvanceTick=function(self,...)
                count=count+1
                if count==20 then error('INJECTED_SLICE_TICK_FAILURE') end
                return OriginalSliceAdvance(self,...)
            end
        """)
        with self.assertRaisesRegex(Exception,'INJECTED_SLICE_TICK_FAILURE'):
            battle(h,1)
        self.assertGreater(h.lua.globals().SliceWaits,0)
        h.lua.execute("""
            assert(_HeadlessCombatResultLogic._T.boundCueBudget==nil)
            assert(_HeadlessCombatActionLogic.CombatConstsScratch==nil)
            _HeadlessCombatEffectLogic.AdvanceTick=OriginalSliceAdvance
        """)
        self.assertEqual(expected,battle(h,1))

    def test_native_frame_scope_never_suspends_and_restores_after_error(self):
        h=make_host(); enable_slices(h)
        h.lua.execute("""
            local scope=_HeadlessCombatLogic:BeginAtomicSimulation()
            local nested=_HeadlessCombatLogic:BeginAtomicSimulation()
            assert(nested==1)
            _HeadlessCombatLogic:EndAtomicSimulation(nested)
            local ok=pcall(function()
                for i=1,100 do _HeadlessCombatLogic:YieldSimulationFrame() end
                error('FRAME_FAILURE')
            end)
            _HeadlessCombatLogic:EndAtomicSimulation(scope)
            assert(not ok and SliceWaits==0)
            assert(_HeadlessCombatLogic.SimulationBudget.atomicDepth==0)
        """)
        battle(h,1)
        self.assertGreater(h.lua.globals().SliceWaits,0)


    def test_existing_account_operation_stays_owned_during_every_wait(self):
        h=make_host()
        coordinator=h.load('PlayerSaveCoordinatorComponent')
        h.lua.execute("""
            local manager={_T={},RequestReady=true,BlockUnsafeSaves=function() error('unexpected block') end}
            _PlayerSaveCoordinatorComponent.Entity={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent' then return manager end
            end}
            SliceOwnedWaits=0
        """)
        def while_waiting():
            self.assertTrue(coordinator.OperationInProgress)
            result=h.plain(coordinator.RunAccountOperation(coordinator,'SECOND',False,
                h.lua.eval("function() error('overlapping account mutation') end")))
            self.assertEqual(result['code'],'ACCOUNT_BUSY')
            h.lua.globals().SliceOwnedWaits += 1
        enable_slices(h,while_waiting)
        result=coordinator.RunAccountOperation(coordinator,'SIMULATION',False,
            h.lua.eval("""function()
                local s=_CombatDeterminismFixtureLogic:BuildScenarios()[1]
                local r=_HeadlessCombatLogic:RunBattle(s.snapshots,s.encounter,s.seed)
                return {ok=r.winner~='INVALID'}
            end"""))
        self.assertTrue(result['ok'])
        self.assertFalse(coordinator.OperationInProgress)
        self.assertGreater(h.lua.globals().SliceOwnedWaits,0)


    def test_short_waiter_finishes_before_long_job_with_fixed_resume_order(self):
        h=make_host(); enable_slices(h)
        h.lua.execute("""
            wait=function() coroutine.yield() end
            local c=_HeadlessCombatLogic
            local finished,work={}, {0,0}
            local frame=0
            local function worker(index,limit)
                return coroutine.create(function()
                    for i=1,limit do c:YieldSimulationFrame();work[index]=work[index]+1 end
                    finished[index]=frame
                end)
            end
            local long=worker(1,300);local short=worker(2,10)
            for i=1,1000 do
                frame=i;c:OnUpdate(.016)
                -- A fixed native callback order must not let the long job monopolize all frames.
                for _,co in ipairs({long,short}) do
                    if coroutine.status(co)~='dead' then
                        local ok,why=coroutine.resume(co);assert(ok,tostring(why))
                    end
                end
                if finished[1] and finished[2] then break end
            end
            assert(finished[2]<finished[1] and finished[2]<=6,'short request starved behind long job')
            assert(work[1]==300 and work[2]==10)
            assert(#c.SimulationBudget.waiters==0 and c.SimulationBudget.offered==nil)
        """)

    def test_abandoned_waiter_does_not_block_the_queue_or_retain_an_offer(self):
        h=make_host(); enable_slices(h)
        h.lua.execute("""
            local c=_HeadlessCombatLogic
            wait=function() coroutine.yield() end
            c.SimulationBudget.deadlineMs=-1
            local abandoned=coroutine.create(function() c:YieldSimulationFrame() end)
            local finished=false
            local live=coroutine.create(function() c:YieldSimulationFrame();finished=true end)
            assert(coroutine.resume(abandoned));assert(coroutine.resume(live))
            abandoned=nil
            c:OnUpdate(.016) -- An abandoned offer is reclaimed after the native delivery grace.
            assert(coroutine.resume(live));assert(not finished)
            DateTime.UtcNow.Elapsed=c.SimulationBudget.offerExpiresMs
            c:OnUpdate(.016)
            assert(coroutine.resume(live));assert(finished)
            assert(#c.SimulationBudget.waiters==0 and c.SimulationBudget.offered==nil)
        """)


    def test_native_wait_can_resume_after_more_than_one_update(self):
        h=make_host();enable_slices(h)
        h.lua.execute("""
            local c=_HeadlessCombatLogic
            wait=function() coroutine.yield() end
            c.SimulationBudget.deadlineMs=-1
            local finished=false
            local co=coroutine.create(function() c:YieldSimulationFrame();finished=true end)
            assert(coroutine.resume(co))
            for i=1,20 do
                DateTime.UtcNow.Elapsed=i*16
                c:OnUpdate(.016)
                if i%2==0 and coroutine.status(co)~='dead' then
                    local ok,why=coroutine.resume(co);assert(ok,tostring(why))
                end
            end
            assert(finished,'live continuation repeatedly lost its offer before native delivery')
        """)

    def test_real_battles_can_both_suspend_without_mixing_results(self):
        direct,h=make_host(),make_host()
        expected=[battle(direct,1),battle(direct,5)]
        enable_slices(h)
        h.lua.execute("""
            wait=function() coroutine.yield() end
            local inputs=_CombatDeterminismFixtureLogic:BuildScenarios()
            local jobs={};ConcurrentResults={}
            for slot,index in ipairs({1,5}) do
                local s=inputs[index];local output=slot
                jobs[slot]=coroutine.create(function()
                    ConcurrentResults[output]=_HeadlessCombatLogic:RunBattle(s.snapshots,s.encounter,s.seed)
                end)
            end
            for frame=1,5000 do
                _HeadlessCombatLogic:OnUpdate(.016)
                for _,co in ipairs(jobs) do
                    if coroutine.status(co)~='dead' then
                        local ok,why=coroutine.resume(co);assert(ok,tostring(why))
                    end
                end
                if ConcurrentResults[1] and ConcurrentResults[2] then break end
            end
            assert(ConcurrentResults[1] and ConcurrentResults[2])
            assert(_HeadlessCombatResultLogic._T.boundCueBudget==nil)
            assert(_HeadlessCombatLogic.SimulationBudget.atomicDepth==0)
        """)
        self.assertEqual(expected,h.plain(h.lua.globals().ConcurrentResults))
        self.assertEqual(h.errors,[])

    def test_stopped_world_rejects_new_work_instead_of_disabling_slicing(self):
        h=make_host();enable_slices(h)
        h.call('HeadlessCombatLogic','OnEndPlay')
        with self.assertRaisesRegex(Exception,'SIMULATION_SESSION_ENDED'):
            battle(h,1)
        with self.assertRaisesRegex(Exception,'SIMULATION_SESSION_ENDED'):
            h.call('HeadlessCombatLogic','BeginAtomicSimulation')

    def test_world_end_does_not_resume_a_suspended_battle(self):
        h=make_host()
        enable_slices(h,lambda: h.call('HeadlessCombatLogic','OnEndPlay'))
        with self.assertRaisesRegex(Exception,'SIMULATION_SESSION_ENDED'):
            battle(h,1)
        h.lua.execute("assert(_HeadlessCombatResultLogic._T.boundCueBudget==nil)")


if __name__=='__main__':
    unittest.main()
