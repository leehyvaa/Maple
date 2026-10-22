"""T01~T09: Shared boss authority clock, NPC scheduling, and boundary integration regression tests (R04).

Verifies 1 second of combat = 1 dungeon tick, non-inflation with multiple bosses/parties,
stop-on-defeat without burning remaining delta, external AI candidate ordering by gauge/mobility/id,
and preservation of sub-tick milliseconds.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


def boot():
    harness = create_harness()
    for name in (
        "SharedBossCombatPolicyLogic",
        "SharedBossEncounterDomainLogic",
        "SharedBossClockSupportLogic",
        "HeadlessCombatResultLogic",
        "PlacementCombatGridLogic",
        "CombatRuntimeCatalogLogic",
        "FixedPointMathLogic",
        "AsyncSnapshotLogic",
    ):
        harness.load_class(name)
    harness.load_class("HeadlessCombatLogic", {
        "OnUpdate", "BeginAtomicSimulation", "EndAtomicSimulation", "YieldSimulationFrame", "IsAtomicSimulation", "CanContinueSimulationFrame", "HasSimulationFrameBudget",
        "AdvanceBattleTo", "AdvanceBattleToBody", "RunBattleTickLoop",
        "FindNextRelevantBattleTick", "IsBattleActionStepDue", "EmitBattleSpawnCues", "BuildBossSpawnDetail",
    })
    harness.lua.execute("""
        -- Clock-only cases use a successful idle NPC command; scheduling cases replace this port.
        _ManualExplorationSimulationDomainLogic = { SupportAdvanceNpcPartyStep = function(self,run,party)
            party.actionGauge = 0
            return { ok = true, code = 'OK' }
        end }
        _HeadlessCombatLogic.AdvanceBattleTo = function(self, state, target)
            local deltaTicks = target - (state.currentTick or 0)
            state.currentTick = target
            state.nextTickToProcess = target + 1
            state.rng = state.rng or { drawIndex = 0 }
            state.rng.drawIndex = (state.rng.drawIndex or 0) + deltaTicks
            for _, u in ipairs(state.units or {}) do
                if u.boss == true and state.bossDamagePerTick ~= nil then
                    u.hp = math.max(0, (u.hp or 500) - state.bossDamagePerTick * deltaTicks)
                end
            end
            local outcome = { status = "RUNNING", winner = "TIMEOUT", endTick = target, maxTicks = state.maxTicks or 2400 }
            if state.currentTick >= (state.maxTicks or 2400) then
                outcome.status = "TIMEOUT"
                outcome.winner = "TIMEOUT"
            end
            return outcome
        end

        if _CombatRuntimeCatalogLogic ~= nil then
            _CombatRuntimeCatalogLogic.Integers = {
                STEP_MS = 50,
                NORMAL_MAX_TICKS = 1200,
                BOSS_MAX_TICKS = 2400,
                MAX_CUES = 3000,
                CUE_CRITICAL_RESERVE = 200,
                EMIT_EVIDENCE_CUES = 0,
                MAX_UNITS = 20,
                MAX_PROJECTILES = 50,
                MAX_EFFECT_DEPTH = 10,
                MOVEMENT_CUE_INTERVAL_TICKS = 5,
                AI_DECISION_INTERVAL_MS = 250,
                BASIC_ATTACK_MIN_INTERVAL_MS = 500,
                BASIC_ATTACK_MAX_INTERVAL_MS = 1500,
                BASIC_ATTACK_DEFAULT_INTERVAL_MS = 1000,
                BASIC_DAMAGE_BP_PER_INTERVAL_MS = 1000,
                DEFAULT_WINDUP_TICKS = 4,
                DEFAULT_RECOVERY_TICKS = 6,
                DEFAULT_COOLDOWN_TICKS = 20,
                ACTIVE_COOLDOWN_RECOVERY_PADDING_TICKS = 0,
                MAX_LOADOUT_SKILLS = 5,
                DEFAULT_ROLE_COUNT = 4
            }
            _CombatRuntimeCatalogLogic.Strings = {}
            _CombatRuntimeCatalogLogic.EnsureLoaded = function() return true end
        end

        function makeRun()
            return {
                seed = 11,
                elapsedTicks = 0,
                state = "ACTIVE",
                playerPartyId = "P01",
                rules = { bossCombatMode = "SHARED_INCREMENTAL_V1" },
                clock = { subTickMs = 0, combatDebtMs = 0, advanceSequence = 0, drive = false },
                environment = {
                    bossHp = 1000,
                    bossMaxHp = 1000,
                    bossTier = "STANDARD",
                    bossDefeated = false,
                    bossEncounters = {}
                },
                parties = {
                    P01 = { partyId = "P01", nodeId = "N1", state = "ACTIVE", bossEngaged = false, supply = 20, actionGauge = 0, mobility = 10, snapshots = { { characterId = "c1", maxHp = 100, hp = 100 } } },
                    P02 = { partyId = "P02", nodeId = "N2", state = "ACTIVE", bossEngaged = false, supply = 20, actionGauge = 100, mobility = 10, snapshots = { { characterId = "c2", maxHp = 100, hp = 100 } } },
                    P03 = { partyId = "P03", nodeId = "N3", state = "ACTIVE", bossEngaged = false, supply = 20, actionGauge = 100, mobility = 20, snapshots = { { characterId = "c3", maxHp = 100, hp = 100 } } }
                },
                partyOrder = { "P01", "P02", "P03" }
            }
        end
    """)
    return harness


class SharedBossClockIntegrationRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua


    def test_auto_join_inside_native_frame_does_not_add_or_drain_time(self):
        self.harness.load_class('AutoExplorationCombatLogic', {'ResolveSharedAutoBoss'})
        # 5ee0524f0: StartAutoReplay asks the real party-identity policy whether to capture the replay.
        self.harness.load_class('AutoExplorationPartyIdentityLogic')
        self.lua.execute('''
            local run=makeRun();run.autoMode=true
            _ExplorationRunQueryLogic.GetBossNodeId=function() return '' end
            DateTime={UtcNow={Elapsed=100}}
            _HeadlessCombatLogic.SimulationBudget={running=true,frame=0,deadlineMs=0,
                budgetMs=8,resumeSeconds=.001,atomicDepth=0,yields=0}
            local before=run.clock.advanceSequence
            local scope=_HeadlessCombatLogic:BeginAtomicSimulation()
            local summary={combatCount=0}
            local stop=_AutoExplorationCombatLogic:ResolveSharedAutoBoss(run,run.parties.P02,'BOSS',summary)
            _HeadlessCombatLogic:EndAtomicSimulation(scope)
            assert(stop=='BOSS_SESSION_WAITING' and run.parties.P02.bossEngaged)
            assert(run.clock.combatDebtMs==0 and run.clock.advanceSequence==before)
            assert(summary.combatCount==0 and _HeadlessCombatLogic.SimulationBudget.yields==0)
        ''')

    def test_join_and_nested_advance_share_only_the_outer_clock(self):
        self.harness.load_class('AutoExplorationCombatLogic', {'ResolveSharedAutoBoss'})
        # 5ee0524f0: StartAutoReplay asks the real party-identity policy whether to capture the replay.
        self.harness.load_class('AutoExplorationPartyIdentityLogic')
        self.lua.execute('''
            local run=makeRun();run.autoMode=true
            _ExplorationRunQueryLogic.GetBossNodeId=function() return '' end
            local id=_SharedBossEncounterDomainLogic:InstanceId(run,'MAIN')
            assert(_SharedBossEncounterDomainLogic:TryJoin(run,'P01',id,{bossKind='MAIN',hp=10000,maxHp=10000}).ok)
            local joins=0
            _ManualExplorationSimulationDomainLogic={SupportAdvanceNpcPartyStep=function(_,r,p)
                p.actionGauge=0
                assert(_SharedBossClockSupportLogic:IsAdvancing(r))
                local before=r.clock.advanceSequence
                local nested=_SharedBossClockSupportLogic:AdvanceAuthority(r,1000)
                assert(nested.ok and nested.deferred and nested.advancedCombatTicks==0)
                assert(_AutoExplorationCombatLogic:ResolveSharedAutoBoss(r,p,'BOSS',{})=='BOSS_SESSION_WAITING')
                assert(r.clock.advanceSequence==before,'NPC join recursively advanced the Run')
                joins=joins+1
                return {ok=true,code='OK'}
            end}
            local result=_SharedBossClockSupportLogic:AdvanceAuthority(run,1250)
            assert(result.ok and result.advancedCombatTicks==25 and joins==2)
            assert(run.elapsedTicks==1 and run.clock.subTickMs==250 and run.clock.combatDebtMs==0)
            assert(not _SharedBossClockSupportLogic:IsAdvancing(run))
        ''')

    def test_clock_scope_is_per_run_and_cleared_after_exception(self):
        self.lua.execute('''
            local first=makeRun();local second=makeRun()
            for _,r in ipairs({first,second}) do
                assert(_SharedBossEncounterDomainLogic:TryJoin(r,'P01','boss:MAIN:1',
                    {bossKind='MAIN',hp=10000,maxHp=10000}).ok)
            end
            local body=_SharedBossClockSupportLogic.SupportAdvanceAuthority
            _SharedBossClockSupportLogic.SupportAdvanceAuthority=function(self,r,ms)
                assert(self:IsAdvancing(r))
                if r==first then
                    local other=self:AdvanceAuthority(second,50)
                    assert(other.ok and other.advancedCombatTicks==1,'independent Run was blocked')
                    error('CLOCK_SCOPE_FAILURE')
                end
                return body(self,r,ms)
            end
            local failed=_SharedBossClockSupportLogic:AdvanceAuthority(first,500)
            assert(not failed.ok and failed.batchRolledBack)
            assert(first.clock.advanceSequence==0 and second.clock.advanceSequence==1)
            assert(not _SharedBossClockSupportLogic:IsAdvancing(first))
            assert(not _SharedBossClockSupportLogic:IsAdvancing(second))
            _SharedBossClockSupportLogic.SupportAdvanceAuthority=body
            local retry=_SharedBossClockSupportLogic:AdvanceAuthority(first,500)
            assert(retry.ok and retry.advancedCombatTicks==10)
        ''')

    def test_frame_budget_retains_and_drains_accepted_debt_without_waiting(self):
        self.lua.execute('''
            local whole=makeRun(); local split=makeRun()
            for _,r in ipairs({whole,split}) do
                assert(_SharedBossEncounterDomainLogic:TryJoin(r,'P01','boss:MAIN:1',
                    {bossKind='MAIN',hp=10000,maxHp=10000}).ok)
            end
            assert(_SharedBossClockSupportLogic:AdvanceAuthority(whole,1250).ok)
            DateTime={UtcNow={Elapsed=100}}
            _HeadlessCombatLogic.SimulationBudget={running=true,frame=0,deadlineMs=0,
                budgetMs=8,resumeSeconds=.001,atomicDepth=0,yields=0}
            local advance=_SharedBossEncounterDomainLogic.AdvanceActiveCombats
            _SharedBossEncounterDomainLogic.AdvanceActiveCombats=function(self,...)
                local result=advance(self,...)
                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+9
                return result
            end
            wait=function() error('native frame suspended') end
            local delta=1250; local calls=0
            repeat
                _HeadlessCombatLogic:OnUpdate(.016)
                local scope=_HeadlessCombatLogic:BeginAtomicSimulation()
                local result=_SharedBossClockSupportLogic:AdvanceAuthority(split,delta)
                _HeadlessCombatLogic:EndAtomicSimulation(scope)
                assert(result.ok and result.advancedCombatTicks==1)
                delta=0; calls=calls+1
                assert(calls<=25)
            until split.clock.combatDebtMs==0
            assert(calls==25 and split.clock.advanceSequence==whole.clock.advanceSequence)
            assert(split.elapsedTicks==whole.elapsedTicks and split.clock.subTickMs==whole.clock.subTickMs)
            assert(_HttpService:JSONEncode(split.environment)==_HttpService:JSONEncode(whole.environment))
        ''')

    def test_t01_npc_step_execution_and_gauge_consumption(self):
        self.lua.execute("""
            local run = makeRun()
            local steppedParty = nil
            _ManualExplorationSimulationDomainLogic = {
                SupportAdvanceNpcPartyStep = function(self, r, party, pId, gv, rrv, rrv2)
                    steppedParty = party.partyId
                    party.actionGauge = 0
                    return { ok = true, code = "OK" }
                end
            }

            _SharedBossClockSupportLogic:ResolveExternalRoutes(run)
            assert(steppedParty ~= nil, 'An NPC party with 100 gauge should step')
            assert(run.parties[steppedParty].externalActionCount == 1)
        """)

    def test_t02_failed_command_does_not_increment_external_action_count(self):
        self.lua.execute("""
            local run = makeRun()
            _ManualExplorationSimulationDomainLogic = {
                SupportAdvanceNpcPartyStep = function(self, r, party, pId, gv, rrv, rrv2)
                    return { ok = false, code = "MOVE_BLOCKED" }
                end
            }

            _SharedBossClockSupportLogic:ResolveExternalRoutes(run)
            for _, p in pairs(run.parties) do
                assert(p.externalActionCount == nil or p.externalActionCount == 0, 'Failed action must not increment count')
            end
        """)

    def test_t03_ready_candidates_sorted_by_gauge_desc_mobility_desc_id_asc(self):
        self.lua.execute("""
            local run = makeRun()
            run.parties.P02.actionGauge = 100
            run.parties.P02.mobility = 10
            run.parties.P03.actionGauge = 100
            run.parties.P03.mobility = 30 -- Higher mobility should act first!

            local executionOrder = {}
            _ManualExplorationSimulationDomainLogic = {
                SupportAdvanceNpcPartyStep = function(self, r, party, pId, gv, rrv, rrv2)
                    table.insert(executionOrder, party.partyId)
                    party.actionGauge = 0
                    return { ok = true, code = "OK" }
                end
            }

            _SharedBossClockSupportLogic:ResolveExternalRoutes(run)
            assert(#executionOrder == 2)
            assert(executionOrder[1] == "P03", 'P03 has higher mobility (30 vs 10), must act first')
            assert(executionOrder[2] == "P02", 'P02 acts second')
        """)

    def test_t04_frozen_pending_and_engaged_parties_are_skipped(self):
        self.lua.execute("""
            local run = makeRun()
            run.parties.P02.bossEngaged = true
            run.parties.P03.state = "PENDING_BATTLE"

            local stepped = 0
            _ManualExplorationSimulationDomainLogic = {
                SupportAdvanceNpcPartyStep = function(self, r, party, pId, gv, rrv, rrv2)
                    stepped = stepped + 1
                    return { ok = true, code = "OK" }
                end
            }

            _SharedBossClockSupportLogic:ResolveExternalRoutes(run)
            assert(stepped == 0, 'Engaged or pending parties must not be chosen for external routing')
        """)

    def test_prior_npc_action_invalidates_later_candidates_before_they_execute(self):
        self.harness.load_class('ManualExplorationPartyDomainLogic', {'IsGaugeFrozen'})
        self.lua.execute('''
            local changes={
                function(p) p.actionGauge=99 end,
                function(p) p.gaugeFrozenUntilTick=168 end,
                function(p) p.frozen=true end,
                function(p) p.pendingNodeBattle={id='new-battle'} end,
                function(p) p.pendingChoice={kind='EVENT'} end,
                function(p) p.bossEngaged=true end,
                function(p) p.state='ROUTED' end
            }
            for index,change in ipairs(changes) do
                local run=makeRun();run.elapsedTicks=158
                local old=run.parties.P02
                local order={}
                _ManualExplorationSimulationDomainLogic={SupportAdvanceNpcPartyStep=function(_,r,p)
                    table.insert(order,p.partyId)
                    assert(p.partyId=='P03','stale NPC candidate executed after an earlier action: '..index)
                    -- Production ApplyCommand replaces nested tables after a successful command.
                    r.parties=_MasterDataValueLogic:CopyValue(r.parties)
                    r.parties.P03.actionGauge=0
                    change(r.parties.P02)
                    return {ok=true,code='OK'}
                end}
                local result=_SharedBossClockSupportLogic:ResolveExternalRoutes(run)
                assert(result.ok and #order==1 and order[1]=='P03')
                assert(run.parties.P02~=old and old.actionGauge==100)
                assert(run.parties.P02.externalActionCount==nil and run.parties.P03.externalActionCount==1)
            end
        ''')

    def test_spent_external_boss_gauge_is_rechecked_before_its_queued_step(self):
        self.lua.execute('''
            local run=makeRun()
            run.environment.hiddenBoss={active=true,defeated=false,actionGauge=100,mobility=1}
            local bossSteps=0
            _SharedBossClockSupportLogic:RegisterExternalBossStepPort(function()
                bossSteps=bossSteps+1;return {ok=true} end)
            _ManualExplorationSimulationDomainLogic={SupportAdvanceNpcPartyStep=function(_,r,p)
                p.actionGauge=0;r.environment.hiddenBoss.actionGauge=0
                return {ok=true,code='OK'} end}
            assert(_SharedBossClockSupportLogic:ResolveExternalRoutes(run).ok)
            assert(bossSteps==0,'external boss acted using a consumed queued gauge')
        ''')

    def test_rival_fight_freeze_cannot_roll_back_an_active_boss_clock_boundary(self):
        self.harness.load_class('ManualExplorationPartyDomainLogic', {'IsGaugeFrozen', 'FreezeActionGauge'})
        self.lua.execute('''
            local run=makeRun();run.elapsedTicks=157
            local joined=_SharedBossEncounterDomainLogic:TryJoin(run,'P01','boss:MAIN:1',
                {bossKind='MAIN',hp=10000,maxHp=10000})
            assert(joined.ok)
            local order={}
            _ManualExplorationSimulationDomainLogic={SupportAdvanceNpcPartyStep=function(_,r,p)
                table.insert(order,p.partyId)
                assert(p.partyId=='P03','the rival fight already consumed/froze the later NPC')
                p.actionGauge=0
                _ManualExplorationPartyDomainLogic:FreezeActionGauge(r,r.parties.P02,'RIVAL','RIVAL_WIN')
                return {ok=true,code='OK'}
            end}
            local first=_SharedBossClockSupportLogic:AdvanceAuthority(run,1000)
            assert(first.ok and first.dungeonTicks==1 and run.elapsedTicks==158)
            assert(#order==1 and run.parties.P02.externalActionCount==nil)
            local second=_SharedBossClockSupportLogic:AdvanceAuthority(run,1000)
            assert(second.ok and second.dungeonTicks==1 and run.elapsedTicks==159)
            assert(#order==1 and run.environment.bossEncounters['boss:MAIN:1'].state=='ENGAGED')
        ''')

    def test_t05_boss_defeat_at_350ms_stops_clock_without_burning_remaining_delta(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:1']
            
            -- Setup boss to take damage and die at 350ms (step 7)
            enc.runtime.bossDamagePerTick = 15 -- 7 ticks * 15 = 105 dmg -> hp hits 0
            
            local externalSteps = 0
            _ManualExplorationSimulationDomainLogic = {
                SupportAdvanceNpcPartyStep = function() externalSteps = externalSteps + 1 return { ok = true } end
            }

            -- Request 1000ms advance
            local res = _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            
            assert(res.ok == true)
            assert(res.dungeonTicks == 0, 'Defeat before 1000ms boundary must yield 0 dungeon ticks')
            assert(res.subTickMs == 350, 'subTickMs must be exactly 350ms, got: ' .. tostring(res.subTickMs))
            assert(run.clock.combatDebtMs == 0, 'Remaining debt must be discarded upon final boss defeat')
            assert(externalSteps == 0, 'No external AI steps should execute after boss defeat')
        """)

    def test_t06_20s_combat_equals_20_dungeon_ticks_regardless_of_parallel_boss_count(self):
        self.lua.execute("""
            local run = makeRun()
            -- Two active boss encounters in parallel!
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 50000, maxHp = 50000 })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:HIDDEN:1', { bossKind = 'HIDDEN', hp = 50000, maxHp = 50000 })
            
            -- Advance 20.35s = 20350ms
            local res = _SharedBossClockSupportLogic:AdvanceAuthority(run, 20350)
            
            assert(res.ok == true)
            assert(res.dungeonTicks == 20, '20.35s must equal exactly 20 dungeon ticks, got: ' .. tostring(res.dungeonTicks))
            assert(res.subTickMs == 350, 'Remaining subTickMs must be 350ms, got: ' .. tostring(res.subTickMs))
            assert(run.elapsedTicks == 20, 'run.elapsedTicks must be exactly 20, not 40')
        """)

    def test_t07_split_delta_and_single_delta_produce_identical_results(self):
        self.lua.execute("""
            local runA = makeRun()
            local runB = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(runA, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 10000, maxHp = 10000 })
            _SharedBossEncounterDomainLogic:TryJoin(runB, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 10000, maxHp = 10000 })

            -- runA: one single 1250ms advance
            local resA = _SharedBossClockSupportLogic:AdvanceAuthority(runA, 1250)

            -- runB: split across 500ms + 750ms
            local resB1 = _SharedBossClockSupportLogic:AdvanceAuthority(runB, 500)
            local resB2 = _SharedBossClockSupportLogic:AdvanceAuthority(runB, 750)

            assert(runA.elapsedTicks == runB.elapsedTicks, 'Elapsed ticks must match between single and split delta')
            assert(runA.clock.subTickMs == runB.clock.subTickMs, 'subTickMs must match between single and split delta')
            assert(runA.elapsedTicks == 1)
            assert(runA.clock.subTickMs == 250)
        """)

    def test_t08_exact_1000ms_boundary_increments_dungeon_tick(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:1', { bossKind = 'MAIN', hp = 10000, maxHp = 10000 })

            local res = _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            assert(res.dungeonTicks == 1)
            assert(res.subTickMs == 0)
            assert(run.elapsedTicks == 1)
        """)

    def test_t09_no_active_boss_returns_cleanly_without_advancing(self):
        self.lua.execute("""
            local run = makeRun()
            -- No boss joined
            local res = _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            assert(res.ok == true)
            assert(res.dungeonTicks == 0)
            assert(run.elapsedTicks == 0)
        """)


class SharedBossFrameClockRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HeadlessCombatLogic', {'BeginAtomicSimulation', 'EndAtomicSimulation'})
        self.h.load_class('PlayerRunStateComponent', {'OnUpdate', 'UpdateSharedBossFrame', 'ScheduleSharedBossFrame', 'GetData', 'CreateWorkingCopy',
            'ReplaceData', 'RestorePayload'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {'RunAccountOperation'})
        self.h.load_class('PlayerRunStateSupportLogic', {'SupportRecoverFinishedBossPreparation'})
        self.h.load_class('ExplorationRunQueryLogic', {'IsPlayerTerminalForSettlement'})
        self.h.load_class('SharedBossEncounterDomainLogic', {'HasActiveEncounter', 'IsPlayerCombatActive'})
        self.h.lua.execute('''
            r=_PlayerRunStateComponent;save=_PlayerSaveCoordinatorComponent
            save.OperationInProgress=false;save.WriteInProgress=false;save.Closing=false
            -- RunAccountOperation records request context on the manager's engine _T table.
            manager={_T={},RequestReady=true,BlockUnsafeSaves=function(_,code) blockedCode=code end}
            local owner={PlayerComponent={UserId='owner'}}
            owner.GetComponent=function(_,name)
                if name=='script.PlayerSaveCoordinatorComponent' then return save end
                if name=='script.PlayerDBManagerComponent' then return manager end
            end
            r.Entity=owner;save.Entity=owner;r.IsServer=function() return true end
            r.PublishSharedBossReplay=function() end
            r.PayloadJson=_HttpService:JSONEncode({version=1,run={runId='clock',manual={
                state='ACTIVE',elapsedTicks=0,rules={bossCombatMode='SHARED_INCREMENTAL_V1'},playerPartyId='P01',
                parties={P01={partyId='P01',state='ACTIVE',bossEngaged=true}},
                environment={bossEncounters={main={state='ENGAGED',participantsByParty={P01={active=true}}}}}}}})
            r.CachedJson='';r.CachedData=nil
            advancedMs=0;clockCalls=0
            _CombatRuntimeCatalogLogic={GetInteger=function() return 50 end}
            -- Native frame delivery and battle stepping are ports; owner methods and account FIFO are real.
            _SharedBossClockSupportLogic={AdvanceAuthority=function(_,manual,ms)
                clockCalls=clockCalls+1;advancedMs=advancedMs+ms
                manual.elapsedTicks=math.floor(advancedMs/1000)
                return {ok=true,dungeonTicks=1,advancedCombatTicks=1,subTickMs=advancedMs%1000}
            end}
            _PersistenceHooksLogic={MarkDomainDirty=function() end}
        ''')

        # Execute the production lifecycle-state composition callback; retain only the existing dirty port.
        old_dirty = self.h.lua.globals()._PersistenceHooksLogic.MarkDomainDirty
        hooks = self.h.load_class("PersistenceHooksLogic", {"SaveCoordinatorState"})
        hooks.MarkDomainDirty = old_dirty
        self.h.lua.globals()._PersistenceHooksLogic = hooks
        self.h.lua.execute('''
            frameTimers={};timerSerial=0
            _TimerService={SetTimerOnce=function(_,callback)
                timerSerial=timerSerial+1;frameTimers[timerSerial]=callback;return timerSerial end,
                ClearTimer=function(_,id) frameTimers[id]=nil end}
            function flushFrame()
                local batch=frameTimers;frameTimers={}
                for _,callback in pairs(batch) do callback() end
            end
            function updateFrame(delta) r:OnUpdate(delta);flushFrame() end
        ''')


    def test_native_update_never_runs_a_yielding_npc_boundary_and_has_one_worker(self):
        self.h.lua.execute('''
            local advance=_SharedBossClockSupportLogic.AdvanceAuthority
            _SharedBossClockSupportLogic.AdvanceAuthority=function(self,manual,ms)
                assert(save.OperationInProgress,'yielding frame has no account owner')
                coroutine.yield('NPC_BATTLE_SLICE')
                return advance(self,manual,ms)
            end
            r:OnUpdate(.1)
            assert(clockCalls==0 and timerSerial==1 and r._T.sharedBossFrameWork~=nil,
                'native OnUpdate entered a potentially whole NPC battle')
            local callback=frameTimers[1];frameTimers={}
            local worker=coroutine.create(callback)
            local ok,why=coroutine.resume(worker);assert(ok and why=='NPC_BATTLE_SLICE')
            assert(save.OperationInProgress)
            r:OnUpdate(.2);r:OnUpdate(.15)
            assert(timerSerial==1 and clockCalls==0 and r._T.sharedBossFrameClock.pendingMs==350)
            local rejected=save:RunAccountOperation('concurrent-command',false,function() error('overlap') end)
            assert(rejected.code=='ACCOUNT_BUSY')
            assert(coroutine.resume(worker))
            assert(not save.OperationInProgress and r._T.sharedBossFrameWork==nil and advancedMs==100)
            _SharedBossClockSupportLogic.AdvanceAuthority=advance
            updateFrame(0);assert(advancedMs==450 and r._T.sharedBossFrameClock.pendingMs==0)
        ''')

    def test_worker_revalidates_run_and_closing_after_timer_was_queued(self):
        self.h.lua.execute('''
            r:OnUpdate(1)
            local data=r:CreateWorkingCopy();data.run.runId='replacement';r:ReplaceData(data)
            flushFrame();assert(advancedMs==0,'queued timer applied old elapsed time to a new run')
            r:OnUpdate(.1);save.Closing=true;flushFrame()
            assert(advancedMs==0 and r._T.sharedBossFrameWork==nil and not save.OperationInProgress)
        ''')

    def test_failed_timer_keeps_delta_for_retry_and_does_not_leave_busy_work(self):
        self.h.lua.execute('''
            local schedule=_TimerService.SetTimerOnce
            _TimerService.SetTimerOnce=function() return 0 end
            r:OnUpdate(.5)
            assert(r._T.sharedBossFrameWork==nil and r._T.sharedBossFrameClock.pendingMs==500)
            _TimerService.SetTimerOnce=schedule
            updateFrame(0);assert(advancedMs==500)
        ''')

    def test_queued_user_request_goes_before_next_background_frame_batch(self):
        self.h.lua.execute('''
            local get=r.Entity.GetComponent
            local bridge={_T={activeOperation='RequestManualCommand'}}
            r.Entity.GetComponent=function(self,name)
                if name=='script.GameRequestBridgeComponent' then return bridge end
                return get(self,name)
            end
            updateFrame(.5)
            assert(clockCalls==0 and r._T.sharedBossFrameClock.pendingMs==500)
            assert(r._T.sharedBossFrameWork==nil and not save.OperationInProgress)
            bridge._T.activeOperation='';updateFrame(0)
            assert(advancedMs==500,'deferred background time was lost')
        ''')

    def test_whole_batch_rollback_recredits_delta_once_before_retry(self):
        self.h.lua.execute('''
            local advance=_SharedBossClockSupportLogic.AdvanceAuthority
            _SharedBossClockSupportLogic.AdvanceAuthority=function()
                return {ok=false,code='SHARED_BOSS_CLOCK_FAILED',batchRolledBack=true,
                    advancedCombatTicks=0,dungeonTicks=0}
            end
            updateFrame(.5)
            assert(r._T.sharedBossFrameClock.pendingMs==500 and advancedMs==0,
                'whole-batch rollback lost the newly delivered frame time')
            _SharedBossClockSupportLogic.AdvanceAuthority=advance
            updateFrame(0)
            assert(advancedMs==500 and r._T.sharedBossFrameClock.pendingMs==0,
                'restored frame time was lost or applied twice')
        ''')


    def test_deferred_clock_retains_new_delta_without_double_counting(self):
        self.h.lua.execute('''
            local advance=_SharedBossClockSupportLogic.AdvanceAuthority
            _SharedBossClockSupportLogic.AdvanceAuthority=function()
                return {ok=true,code='CLOCK_ALREADY_ADVANCING',deferred=true,
                    advancedCombatTicks=0,dungeonTicks=0}
            end
            updateFrame(.4)
            assert(r._T.sharedBossFrameClock.pendingMs==400 and advancedMs==0)
            _SharedBossClockSupportLogic.AdvanceAuthority=advance
            updateFrame(.1)
            assert(advancedMs==500 and r._T.sharedBossFrameClock.pendingMs==0)
        ''')

    def test_unexpected_clock_exception_restores_scope_and_frame_time(self):
        self.h.lua.execute('''
            local advance=_SharedBossClockSupportLogic.AdvanceAuthority
            DateTime={UtcNow={Elapsed=100}}
            _HeadlessCombatLogic.SimulationBudget={running=true,frame=0,deadlineMs=0,
                budgetMs=8,resumeSeconds=.001,atomicDepth=0,yields=0}
            _SharedBossClockSupportLogic.AdvanceAuthority=function() error('OUTER_CLOCK_FAILURE') end
            updateFrame(.5)
            assert(blockedCode=='ACCOUNT_OPERATION_EXCEPTION' and not save.OperationInProgress)
            assert(_HeadlessCombatLogic.SimulationBudget.atomicDepth==0)
            assert(r._T.sharedBossFrameWork==nil and r._T.sharedBossFrameClock.pendingMs==500)
            _SharedBossClockSupportLogic.AdvanceAuthority=advance
            updateFrame(0)
            assert(advancedMs==500 and r._T.sharedBossFrameClock.pendingMs==0)
        ''')

    def test_sixty_fractional_frames_preserve_one_second_of_authority_time(self):
        self.h.lua.execute('''
            for i=1,60 do updateFrame(1/60) end
            assert(advancedMs>=999 and advancedMs<=1000,
                'fractional frame milliseconds were discarded: '..tostring(advancedMs))
            for i=1,60 do updateFrame(1/60) end
            assert(advancedMs>=1999 and advancedMs<=2000)
        ''')

    def test_account_operation_defers_frames_before_its_old_draft_can_overwrite_them(self):
        self.h.lua.execute('''
            local result=save:RunAccountOperation('clock-fixture',false,function()
                local draft=r:CreateWorkingCopy()
                updateFrame(1)
                assert(clockCalls==0,'server frame mutated the run inside an account operation')
                draft.run.manual.operationCommitted=true
                r:ReplaceData(draft)
                return {ok=true}
            end)
            assert(result.ok and not save.OperationInProgress, 'frame mutated during account operation: '..tostring(blockedCode))
            updateFrame(.05)
            assert(advancedMs==1050 and r:GetData().run.manual.operationCommitted)
        ''')

    def test_write_wait_retains_time_but_replacement_run_drops_old_debt(self):
        self.h.lua.execute('''
            save.WriteInProgress=true
            updateFrame(1)
            assert(clockCalls==0)
            save.WriteInProgress=false
            updateFrame(.05)
            assert(advancedMs==1050)
            save.OperationInProgress=true
            updateFrame(2)
            local draft=r:CreateWorkingCopy()
            draft.run.runId='replacement'
            r:ReplaceData(draft)
            save.OperationInProgress=false
            updateFrame(.05)
            assert(advancedMs==1100,'old run time leaked into the replacement')
        ''')

    def test_closing_or_blocked_profile_neither_advances_nor_accumulates_time(self):
        self.h.lua.execute('''
            save.Closing=true; updateFrame(5)
            save.Closing=false; manager.RequestReady=false; updateFrame(5)
            assert(clockCalls==0)
            manager.RequestReady=true; updateFrame(.05)
            assert(advancedMs==50)
        ''')

    def test_boundary_failure_publishes_earlier_steps_and_retry_debt_to_command_draft(self):
        self.h.lua.execute('''
            _SharedBossClockSupportLogic.AdvanceAuthority=function(_,manual,ms)
                manual.elapsedTicks=1
                manual.clock={combatDebtMs=50,subTickMs=950}
                return {ok=false,code='BOUNDARY_RETRY',dungeonTicks=1,advancedCombatTicks=19}
            end
            updateFrame(1)
            local draft=r:CreateWorkingCopy()
            assert(draft.run.manual.elapsedTicks==1)
            assert(draft.run.manual.clock.combatDebtMs==50)
        ''')


    def test_claimed_run_with_pruned_boss_status_never_reenters_combat(self):
        self.h.load_class('PlayerRunStateComponent', {'CommitRunClaim', 'FinalizeEphemeralSettlement',
            'GetEphemeralRuntimeData', 'OnUpdate', 'GetData', 'RestorePayload'})
        self.h.lua.execute('''
            local unit={id='hidden',alive=true,hp=99,combatStatusState={channels={},owned={},instanceSequence=3}}
            local manual={state='ACTIVE',elapsedTicks=185,playerPartyId='P01',
                parties={P01={state='FORCED_ROUTED',injuryCause='SUPPLY_EXHAUSTION'}},
                environment={bossEncounters={hidden={state='ENGAGED',runtime={units={unit},currentTick=27,
                    rng={state=44,drawIndex=18},cues={{type='DAMAGE',tick=27}}}}}}}
            local data={version=32,state='FINISHED_UNCLAIMED',run={runId='clock',manual=manual,
                state='FINISHED_UNCLAIMED',storageModel='EPHEMERAL_RUN_V1',
                settlement={phase='COMPLETE',receipt='existing-receipt',cargo={gold=10}},
                resultReport={outcome='FAILED',exitCode='SUPPLY_EXHAUSTION'}}}
            local memory={ephemeralRuns={},ephemeralSettlementDrafts={}}
            r.EnsureEphemeralRuntimeState=function() return memory end
            r.BuildEphemeralHeader=function(_,d) return {version=d.version,state=d.state,
                run={runId='clock',storageModel='EPHEMERAL_RUN_V1',state=d.run.state}} end
            r.IsEphemeralHeader=function() return true end
            r.Success=function(_,run,version) return {ok=true,run=run,version=version} end
            local result=r:CommitRunClaim(data,'claim-once',{ok=true,settlement={cargo={gold=10}}})
            assert(result.ok and data.state=='CLAIMED')
            r:FinalizeEphemeralSettlement('clock')
            local retained=r:GetEphemeralRuntimeData('clock')
            local encounter=retained.run.manual.environment.bossEncounters.hidden
            assert(encounter.runtime.units[1].combatStatusState.channels==nil,'fixture must follow actual settlement pruning')
            local original=_HttpService:JSONEncode(retained)
            r._T.sharedBossFrameClock={runId='clock',pendingMs=999}
            r._T.sharedBossRecovery={runId='clock',blocked=true}
            r.PublishSharedBossReplay=function() error('claimed replay must stay immutable') end
            for frame=1,600 do updateFrame(1/60) end
            assert(clockCalls==0,'settled hidden boss resumed after player left')
            assert(r._T.sharedBossFrameClock==nil and r._T.sharedBossRecovery==nil)
            assert(_HttpService:JSONEncode(retained)==original,'terminal archive or receipt changed')
        ''')

    def test_terminal_outer_and_player_states_stop_without_waiting_for_claim(self):
        self.h.lua.execute('''
            local cases={
                {'FINISHED_UNCLAIMED','ACTIVE','ACTIVE'},
                {'CLAIMED','ACTIVE','ACTIVE'},
                {'ACTIVE_WAITING_INPUT','FORCED_ROUTED','ACTIVE'},
                {'ACTIVE_WAITING_INPUT','FINISHED_PORT','ACTIVE'},
                {'ACTIVE_WAITING_INPUT','FINISHED_ESCAPE','ACTIVE'},
                {'ACTIVE_WAITING_INPUT','ACTIVE','TIMEOUT'}
            }
            for _,case in ipairs(cases) do
                local data={version=1,state=case[1],run={runId='clock',state=case[1],manual={
                    state=case[3],elapsedTicks=185,playerPartyId='P01',parties={P01={state=case[2]}},
                    rules={bossCombatMode='SHARED_INCREMENTAL_V1'}}}}
                r:RestorePayload(_HttpService:JSONEncode(data))
                r._T.sharedBossFrameClock={runId='clock',pendingMs=1000}
                updateFrame(1)
                assert(clockCalls==0,'terminal state advanced: '..case[1]..'/'..case[2]..'/'..case[3])
                assert(r._T.sharedBossFrameClock==nil)
            end
        ''')

    def test_active_player_and_pending_live_boss_replay_keep_advancing(self):
        self.h.lua.execute('''
            local data=r:GetData()
            data.state='ACTIVE_WAITING_INPUT';data.run.state='ACTIVE_WAITING_INPUT'
            data.run.pendingBattle={battleId='live-boss-replay'}
            data.run.manual.playerPartyId='P01'
            data.run.manual.parties.P01.injuryCause='OLD_NONTERMINAL_MARKER'
            r:RestorePayload(_HttpService:JSONEncode(data))
            updateFrame(.05)
            assert(clockCalls==1 and advancedMs==50,'active run or pending replay incorrectly frozen')
        ''')


if __name__ == "__main__":
    unittest.main()
