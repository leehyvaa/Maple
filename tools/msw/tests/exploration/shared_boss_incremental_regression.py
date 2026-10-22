"""Shared incremental boss combat. Host Lua executes the authored mLua bodies.

This is not a Maker build, a published DataStorage test, or a visual UI pass.
"""
import json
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
    ):
        harness.load_class(name)
    harness.load_class("HeadlessCombatLogic", {
        "AdvanceBattleTo", "AdvanceBattleToBody", "RunBattleTickLoop",
        "FindNextRelevantBattleTick", "IsBattleActionStepDue", "EmitBattleSpawnCues", "BuildBossSpawnDetail",
    })
    harness.load_class("HiddenBossAltarDomainLogic", {"AdvanceSummon"})
    harness.lua.execute("""
        -- This fixture supplies routes explicitly; the separately tested NPC AI has no work by default.
        -- The clock now propagates NPC step failures (acc09be9), so the default stands in for the
        -- real AI's minimal successful command: an in-place WAIT that spends one ready gauge.
        _ManualExplorationSimulationDomainLogic = { SupportAdvanceNpcPartyStep = function(self, runIn, npc)
            local ready = _ExplorationRuleCatalogLogic:GetInteger('MANUAL_ACTION_GAUGE_READY')
            npc.actionGauge = math.max(0, (npc.actionGauge or 0) - ready)
            return { ok = true, code = 'NO_TEST_ROUTE' }
        end }
        function party(id, nodeId)
            return { partyId = id, nodeId = nodeId or 'N1', state = 'ACTIVE', bossEngaged = false,
                supply = 20, actionGauge = 0, mobility = 10, snapshots = {}, commandIndex = 1 }
        end
        function makeRun()
            return {
                seed = 11, elapsedTicks = 0, state = 'ACTIVE', playerPartyId = 'P01',
                rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = { bossHp = 500, bossMaxHp = 500, bossTier = 'STANDARD', bossDefeated = false,
                    centralGateOpen = false, hiddenBoss = { active = true, defeated = false, hp = 80, maxHp = 80,
                        encounterState = 'ROAM', nodeId = 'H1', actionGauge = 80, mobility = 5 },
                    dimensionalBoss = { active = true, defeated = false, hp = 90, maxHp = 90,
                        encounterState = 'ROAM', nodeId = 'D1', actionGauge = 80, mobility = 6 } },
                parties = { P01 = party('P01'), P02 = party('P02','N2'), P03 = party('P03','N3'),
                    P04 = party('P04','N4') },
                partyOrder = { 'P01', 'P02', 'P03', 'P04' }
            }
        end
    """)
    return harness


class SharedBossJoinAndPolicyRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_invalid_member_hp_rejects_join_without_runtime_or_slot_mutation(self):
        self.harness.load_class('ExplorationPartyHpDomainLogic')
        self.harness.load_class('ExplorationResourceDeltaDomainLogic')
        self.lua.execute('''
            -- These entry failures precede combat; use an explicit boss-definition port.
            _HeadlessCombatLogic.EmitBattleSpawnCues=function() end
            _SharedBossEncounterDomainLogic.BuildBossCombatEncounter=function(_,r,e,p)
                return {kind='BOSS',monsters={{id=e.bossInstanceId,boss=true,hp=e.hp,maxHp=e.maxHp}}}
            end
            local run=makeRun();local party=run.parties.P01
            party.snapshots={{characterId='hero',maxHp=100,currentHpBp=10000}}
            party.memberHpBp={schemaVersion=2,hero=-1}
            beforeJoinJson=_HttpService:JSONEncode(run)
            local joined=_SharedBossEncounterDomainLogic:TryJoin(run,'P01','boss:MAIN:11',
                {bossKind='MAIN',hp=500,maxHp=500,nodeId='B1'})
            assert(not joined.ok and not joined.joined and joined.code=='MEMBER_HP_VALUE_INVALID',
                'invalid member HP was replaced by a fallback shared fight')
            assert(run.parties.P01==party)
            afterJoinJson=_HttpService:JSONEncode(run)
        ''')
        self.assertEqual(json.loads(self.lua.globals().beforeJoinJson),
                         json.loads(self.lua.globals().afterJoinJson))

    def test_rejected_battle_initializer_does_not_fall_back_to_a_default_boss(self):
        self.lua.execute('''
            _HeadlessCombatLogic.EmitBattleSpawnCues=function() end
            _SharedBossEncounterDomainLogic.BuildBossCombatEncounter=function(_,r,e,p)
                return {kind='BOSS',monsters={{id=e.bossInstanceId,boss=true,hp=e.hp,maxHp=e.maxHp}}}
            end
            local run=makeRun();local party=run.parties.P01
            party.snapshots={{characterId='hero',maxHp=100,currentHpBp=10000}}
            beforeJoinJson=_HttpService:JSONEncode(run)
            local calls=0
            _HeadlessCombatLogic.InitializeBattleState=function()
                calls=calls+1;return {invalid=true}
            end
            local joined=_SharedBossEncounterDomainLogic:TryJoin(run,'P01','boss:MAIN:11',
                {bossKind='MAIN',hp=500,maxHp=500,nodeId='B1'})
            assert(not joined.ok and not joined.joined and joined.code=='SHARED_BOSS_RUNTIME_INVALID',
                'invalid initialized battle was accepted as a fallback runtime')
            assert(calls==1 and run.parties.P01==party)
            afterJoinJson=_HttpService:JSONEncode(run)
        ''')
        self.assertEqual(json.loads(self.lua.globals().beforeJoinJson),
                         json.loads(self.lua.globals().afterJoinJson))

    def test_authored_tuning_preserves_original_values_and_is_cached(self):
        self.lua.execute("""
            local rules = _SharedBossEncounterDomainLogic:GetTuning()
            assert(rules.maxSlots == 3 and rules.maxTicks == 2400 and rules.maxHp == 100)
            assert(rules.attack == 30 and rules.magic == 30 and rules.defense == 10 and rules.resist == 10)
            assert(rules.congestionLoss == 5 and rules.damageWeight == 4000)
            assert(rules.tankingWeight == 3000 and rules.healingWeight == 3000 and rules.minimumShare == 0.1)
            local threat = _SharedBossCombatPolicyLogic:GetThreatRules()
            assert(threat.damage == 2 and threat.heal == 1 and threat.switch == 110 and threat.percent == 100)
            _ExplorationRuleCatalogLogic.GetInteger = function() error('unexpected repeated catalog lookup') end
            assert(_SharedBossEncounterDomainLogic:GetTuning() == rules)
            assert(_SharedBossCombatPolicyLogic:GetThreatRules() == threat)
        """)

    def test_rejected_late_cohort_preserves_existing_boss_units_rng_and_history(self):
        self.harness.load_class('AsyncSnapshotLogic')
        self.harness.load_class('ExplorationPartyHpDomainLogic')
        self.harness.load_class('ExplorationResourceDeltaDomainLogic')
        self.lua.execute('''
            local run=makeRun();local shared=_SharedBossEncounterDomainLogic
            for _,id in ipairs({'P01','P02'}) do
                run.parties[id].snapshots={{characterId=id..':hero',maxHp=100,currentHpBp=10000}}
                run.parties[id].memberHpBp={schemaVersion=2,[id..':hero']=10000}
            end
            shared.BuildBossCombatEncounter=function(_,r,e,p) return {kind='BOSS',monsters={}} end
            _HeadlessCombatLogic.InitializeBattleState=function(_,snapshots,encounter,seed)
                return {units={{id='boss',boss=true,team='MONSTER',hp=500,maxHp=500,alive=true},
                    {id='initial',characterId='P01:hero',team='PARTY',hp=100,maxHp=100,alive=true}},
                    currentTick=43,cues={{type='SPAWN',tick=0}},maxTicks=2400,rng={state=99,drawIndex=7}}
            end
            assert(shared:TryJoin(run,'P01','boss:MAIN:11',{bossKind='MAIN',hp=500,maxHp=500}).joined)
            local e=run.environment.bossEncounters['boss:MAIN:11']
            local runtime,boss=e.runtime,e.bossUnit
            local history={partyId='P02',damage=37,joinOrder=8,exited=true,disqualified=true}
            e.contributionLedger.P02=history
            beforeJoinJson=_HttpService:JSONEncode(run)
            _HeadlessCombatLogic.BuildUnits=function() return nil end
            local joined=shared:TryJoin(run,'P02','boss:MAIN:11',{bossKind='MAIN',requestId='bad-cohort'})
            assert(not joined.ok and joined.code=='SHARED_BOSS_RUNTIME_INVALID')
            assert(e.runtime==runtime and e.bossUnit==boss and e.contributionLedger.P02==history)
            assert(history.exited and history.disqualified and history.damage==37)
            assert(runtime.currentTick==43 and runtime.rng.drawIndex==7 and #runtime.units==2 and #runtime.cues==1)
            afterJoinJson=_HttpService:JSONEncode(run)
        ''')
        self.assertEqual(json.loads(self.lua.globals().beforeJoinJson),
                         json.loads(self.lua.globals().afterJoinJson))

    def test_authored_congestion_rule_changes_charge_without_changing_retry(self):
        self.lua.execute("""
            authoredExplorationRules.MANUAL_CONGESTION_SUPPLY_LOSS = 7
            _ExplorationRuleCatalogLogic.GetInteger = function(self, key) return authoredExplorationRules[key] end
            local run = makeRun()
            for i = 1, 3 do
                _SharedBossEncounterDomainLogic:TryJoin(run, 'P0' .. i, 'boss:MAIN:11', { bossKind='MAIN' })
            end
            local context = { bossKind='MAIN', requestId='tuning-retry', chargeCongestion=true, manageNode=false }
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P04', 'boss:MAIN:11', context)
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P04', 'boss:MAIN:11', context)
            assert(run.parties.P04.supply == 13 and run.parties.P04.congestionCharges == 1)
        """)

    def test_authored_share_threshold_keeps_inclusive_boundary(self):
        self.lua.execute("""
            authoredExplorationRules.SHARED_BOSS_ELIGIBLE_SHARE_BP = 2000
            _ExplorationRuleCatalogLogic.GetInteger = function(self, key) return authoredExplorationRules[key] end
            local rows = _SharedBossEncounterDomainLogic:ScoreLedger({ contributionLedger = {
                A={damage=20,joinOrder=1}, B={damage=19,joinOrder=2}, C={damage=61,joinOrder=3}
            } })
            assert(rows[1].eligible == true and rows[1].displayBp == 2000)
            assert(rows[2].eligible == false and rows[2].displayBp == 1900)
            assert(rows[3].eligible == true and rows[3].displayBp == 6100)
        """)

    def test_three_slots_fourth_rejected_and_retry_is_free(self):
        self.lua.execute("""
            run = makeRun()
            local a = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, nodeId = 'B1', requestId = 'a' })
            local b = _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11',
                { bossKind = 'MAIN', requestId = 'b', manageNode = false })
            local c = _SharedBossEncounterDomainLogic:TryJoin(run, 'P03', 'boss:MAIN:11',
                { bossKind = 'MAIN', requestId = 'c', manageNode = false })
            local d = _SharedBossEncounterDomainLogic:TryJoin(run, 'P04', 'boss:MAIN:11',
                { bossKind = 'MAIN', requestId = 'd', chargeCongestion = true, manageNode = false })
            local again = _SharedBossEncounterDomainLogic:TryJoin(run, 'P04', 'boss:MAIN:11',
                { bossKind = 'MAIN', requestId = 'd', chargeCongestion = true, manageNode = false })
            assert(a.joined and a.slotId == 1 and b.slotId == 2 and c.slotId == 3)
            assert(d.joined == false and d.code == 'BOSS_NODE_CONGESTED')
            assert(run.parties.P04.supply == 15 and run.parties.P04.congestionCharges == 1)
            assert(again.code == 'BOSS_NODE_CONGESTED' and run.parties.P04.supply == 15)
            assert(run.parties.P04.nodeId == 'N4')
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(encounter.runtime ~= nil and encounter.bossUnit ~= nil and encounter.bossUnit.cell == 21)
            assert(encounter.hp == 500)
        """)

    def test_slot_reuse_keeps_the_other_parties_in_place(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 500, maxHp = 500 })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN' })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P03', 'boss:MAIN:11', { bossKind = 'MAIN' })
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P02', 'boss:MAIN:11', 'DEFEATED', false)
            local joined = _SharedBossEncounterDomainLogic:TryJoin(run, 'P04', 'boss:MAIN:11', { bossKind = 'MAIN' })
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(joined.slotId == 2)
            assert(encounter.participantsByParty.P01.slotId == 1)
            assert(encounter.participantsByParty.P03.slotId == 3)
            assert(encounter.participantsByParty.P01.active == true)
        """)

    def test_parties_are_neutral_and_boss_hits_only_the_committed_party(self):
        self.lua.execute("""
            local a = { id = 'A', team = 'PARTY', partyId = 'P01', bossCombatMode = 'SHARED_BOSS',
                alive = true, hp = 10, joinOrder = 1 }
            local b = { id = 'B', team = 'PARTY', partyId = 'P02', bossCombatMode = 'SHARED_BOSS',
                alive = true, hp = 10, joinOrder = 2 }
            local boss = { id = 'BOSS', team = 'MONSTER', boss = true, bossCombatMode = 'SHARED_BOSS',
                alive = true, targetPartyId = 'P01', committedAttackPartyId = 'P01' }
            assert(_SharedBossCombatPolicyLogic:IsAlly(a, b) == false)
            assert(_SharedBossCombatPolicyLogic:IsHostile(a, b) == false)
            assert(_SharedBossCombatPolicyLogic:CanReceiveEffect(a, b, { kind = 'DAMAGE' }) == false)
            assert(_SharedBossCombatPolicyLogic:CanReceiveEffect(a, b, { kind = 'HEAL' }) == false)
            assert(_SharedBossCombatPolicyLogic:IsHostile(a, boss) == true)
            assert(_SharedBossCombatPolicyLogic:IsHostile(boss, a) == true)
            assert(_SharedBossCombatPolicyLogic:IsHostile(boss, b) == false)
            assert(_SharedBossCombatPolicyLogic:BlocksCell(a, b) == false)
            boss.state = 'WINDUP'
            boss.tauntPartyId = 'P02'
            boss.tauntUntilTick = 10
            _SharedBossCombatPolicyLogic:RefreshBossTarget({ a, b }, boss, 3)
            assert(boss.committedAttackPartyId == 'P01')
            boss.state = 'IDLE'
            _SharedBossCombatPolicyLogic:RefreshBossTarget({ a, b }, boss, 3)
            assert(boss.committedAttackPartyId == 'P02')
        """)

    def test_boss_hit_clock_is_per_attacking_party(self):
        self.lua.execute("""
            local boss = { id = 'BOSS', boss = true, bossCombatMode = 'SHARED_BOSS', lastHitTick = -1000000,
                lastHitTickByParty = {}, hitIFrameTicks = 8 }
            local a = { partyId = 'P01', bossCombatMode = 'SHARED_BOSS' }
            local b = { partyId = 'P02', bossCombatMode = 'SHARED_BOSS' }
            _SharedBossCombatPolicyLogic:WriteLastHitTick(boss, a, 10)
            assert(_SharedBossCombatPolicyLogic:ReadLastHitTick(boss, a) == 10)
            assert(_SharedBossCombatPolicyLogic:ReadLastHitTick(boss, b) == -1000000)
            assert(boss.lastHitTick == -1000000)
        """)

    def test_front_cells_of_each_slot_are_within_one_hex_of_the_boss(self):
        self.lua.execute("""
            local boss = _SharedBossCombatPolicyLogic:BossAnchorCell()
            for slot = 1, 3 do
                local cell = _SharedBossCombatPolicyLogic:SlotAnchorCell(slot, 1)
                assert(_PlacementCombatGridLogic:Distance(boss, cell) == 1, 'slot '..slot)
            end
            local anchor = _SharedBossCombatPolicyLogic:PresentationAnchor(0)
            assert(anchor.x == 0.50 and anchor.y == 0.25)
        """)


class SharedBossClockAndRewardRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua
        self.lua.execute("""
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                state.nextTickToProcess = target + 1
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target, maxTicks = state.maxTicks }
            end }
        """)

    def test_twenty_seconds_are_twenty_ticks_for_one_or_two_bosses(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', hp = 500, maxHp = 500, nodeId = 'B1' })
            run.parties.P02.sharedBossRoute = { { nodeId = 'N9' }, 'JOIN' }
            local one = _SharedBossClockSupportLogic:AdvanceAuthority(run, 20000)
            assert(one.dungeonTicks == 20 and run.elapsedTicks == 20 and one.subTickMs == 0)
            assert(run.parties.P02.externalActionCount == 2)
            assert(run.parties.P02.bossEngaged == true)
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(encounter.participantsByParty.P02.slotId == 2)
            assert(encounter.runtime.currentTick == 400)
            local hidden = _SharedBossEncounterDomainLogic:TryJoin(run, 'P03',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'),
                { bossKind = 'HIDDEN', hp = 80, maxHp = 80, nodeId = 'H1' })
            assert(hidden.joined == true)
            local before = run.elapsedTicks
            local two = _SharedBossClockSupportLogic:AdvanceAuthority(run, 20000)
            assert(two.dungeonTicks == 20 and run.elapsedTicks == before + 20)
        """)

    def test_fractional_second_is_preserved(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 10, maxHp = 10 })
            local advanced = _SharedBossClockSupportLogic:AdvanceAuthority(run, 20350)
            assert(advanced.dungeonTicks == 20 and advanced.subTickMs == 350 and run.elapsedTicks == 20)
        """)

    def test_engaged_hidden_boss_does_not_gain_movement_gauge(self):
        self.harness.load_class("ManualExplorationRunDomainLogic", {"AdvanceDungeonTick"})
        self.lua.execute("""
            _ExplorationRuleCatalogLogic = { GetInteger = function(self, key)
                if key == "MANUAL_ACTION_GAUGE_READY" then return 100 end
                return authoredExplorationRules[key]
            end }
            -- Movement-gauge isolation: quake expiry is covered by the dedicated clock fixture.
            _ManualExplorationEnvironmentDomainLogic = { UpdateDungeonGlobalClocks = function() return {} end,
                UpdateEarthquake = function() end, SupportExpireEnvironmentTraces = function() end }
            _ManualExplorationPartyDomainLogic = { IsGaugeFrozen = function() return false end,
                ExpireRivalIntel = function() end }
            -- These runs have no event effects; keep the tick interface explicit.
            _ExplorationResourceDeltaDomainLogic = {ApplyThemeActionResult=function(_,_,r) return r end,
                ExpireMobility = function() end, ExpireEventEffects = function() end }
            _DimensionalInvasionDomainLogic = { Advance = function() return { ok = true } end }
            run = makeRun()
            run.partyOrder = {}
            local hidden = run.environment.hiddenBoss
            hidden.encounterState = 'ENGAGED'
            hidden.actionGauge = 80
            local advanced = _ManualExplorationRunDomainLogic:AdvanceDungeonTick(run)
            assert(advanced.ok == true and hidden.actionGauge == 80 and hidden.nodeId == 'H1')
            assert(run.elapsedTicks == 1)
        """)

    def test_contribution_uses_measured_values_without_a_time_multiplier(self):
        self.lua.execute("""
            run = makeRun()
            local encounter = _SharedBossEncounterDomainLogic:EnsureEncounter(run, 'boss:MAIN:11',
                { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            encounter.contributionLedger = {
                P01 = { partyId = 'P01', damage = 9999, tanking = 0, healing = 0, joinOrder = 1 },
                P02 = { partyId = 'P02', damage = 90001, tanking = 0, healing = 0, joinOrder = 2 }
            }
            local low = _SharedBossEncounterDomainLogic:ScoreLedger(encounter)
            local lowA = nil
            for _, row in ipairs(low) do if row.partyId == 'P01' then lowA = row end end
            assert(lowA.eligible == false and lowA.damage == 9999)
            encounter.contributionLedger.P01.damage = 10000
            encounter.contributionLedger.P02.damage = 90000
            local exact = _SharedBossEncounterDomainLogic:ScoreLedger(encounter)
            for _, row in ipairs(exact) do
                if row.partyId == 'P01' then assert(row.eligible == true and row.score >= 0.1) end
            end
            encounter.contributionLedger = {
                P01 = { partyId = 'P01', damage = 50, tanking = 0, healing = 0, joinOrder = 1 },
                P02 = { partyId = 'P02', damage = 30, tanking = 0, healing = 0, joinOrder = 2 },
                P03 = { partyId = 'P03', damage = 20, tanking = 0, healing = 0, joinOrder = 3 }
            }
            local rows = _SharedBossEncounterDomainLogic:ScoreLedger(encounter)
            local crystal = _SharedBossEncounterDomainLogic:AllocateIntegerPool(1, rows)
            local qty = {}
            for _, allocation in ipairs(crystal.allocations) do qty[allocation.key] = allocation.quantity end
            assert(qty.P01 == 1 and (qty.P02 or 0) == 0 and (qty.P03 or 0) == 0)
            local solo = _SharedBossEncounterDomainLogic:WeightedChanceBp(
                { { partyId = 'P01', eligible = true, score = 1 } }, nil, 2500)
            assert(solo == 2500)
            local first = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:11', 'defeat:1')
            local second = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:11', 'defeat:1')
            assert(first.code == 'OK' and second.code == 'ALREADY_SETTLED')
            assert(run.environment.centralGateOpen == true and run.environment.bossHp == 0)
            assert(second.receipt == first.receipt)
        """)

    def test_hidden_and_dimensional_defeats_do_not_open_the_center_gate(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'),
                { bossKind = 'HIDDEN', tier = 'HIDDEN', hp = 5, maxHp = 5, nodeId = 'H1', monsterId = 'hidden-fixture' })
            run.environment.bossEncounters[_SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN')].contributionLedger.P01.damage = 5
            _SharedBossEncounterDomainLogic:FinalizeDefeat(run,
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'), 'hidden')
            assert(run.environment.hiddenBossDefeated == true and run.environment.centralGateOpen ~= true)
            local sources = run.environment.bossEncounters[_SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN')].dropSources
            local contexts = {}
            for _, source in ipairs(sources) do contexts[source.dropContext] = true end
            assert(contexts.HIDDEN == true and contexts.BASE == true)
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'DIMENSIONAL'),
                { bossKind = 'DIMENSIONAL', tier = 'DIMENSIONAL', hp = 1, maxHp = 1, nodeId = 'D1',
                    monsterId = 'dimensional-fixture' })
            run.environment.bossEncounters[_SharedBossEncounterDomainLogic:InstanceId(run, 'DIMENSIONAL')].contributionLedger.P01.damage = 1
            _SharedBossEncounterDomainLogic:FinalizeDefeat(run,
                _SharedBossEncounterDomainLogic:InstanceId(run, 'DIMENSIONAL'), 'dimensional')
            local dimensional = run.environment.bossEncounters[_SharedBossEncounterDomainLogic:InstanceId(run, 'DIMENSIONAL')]
            assert(dimensional.dropSources[1].skillBooksOnly == true)
            assert(run.environment.centralGateOpen ~= true)
            assert(run.environment.invasionActive ~= true or run.environment.dimensionalBoss.defeated == true)
        """)

    def test_checkpoint_restores_rng_and_hp(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 40, maxHp = 80 })
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            encounter.runtime.rng.drawIndex = 7
            encounter.bossUnit.hp = 33
            encounter.hp = 33
            local checkpoint = _SharedBossEncounterDomainLogic:BuildCheckpoint(encounter)
            run.environment.bossEncounters = nil
            local restored = _SharedBossEncounterDomainLogic:RestoreCheckpoint(run, checkpoint)
            local again = run.environment.bossEncounters['boss:MAIN:11']
            assert(restored.ok == true and again.runtime.rng.drawIndex == 7 and again.hp == 33)
        """)


class SharedBossKernelRegression(unittest.TestCase):
    def test_split_advance_matches_one_shot_and_budgets_stay_separate(self):
        harness = boot()
        lua = harness.lua
        lua.execute("""
            _HeadlessCombatLogic.NormalMaxTicks = 6
            _HeadlessCombatLogic.BossMaxTicks = 6
            _CombatRuntimeCatalogLogic = {
                GetInteger = function(self, key)
                    if key == 'MAX_CUES' then return 100 end
                    if key == 'CUE_CRITICAL_RESERVE' then return 2 end
                    if key == 'EMIT_EVIDENCE_CUES' then return 0 end
                    return 1
                end,
                GetString = function() return 'MONSTER' end
            }
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end, GetInteger = function() return 1 end }
            local visits = {}
            _HeadlessCombatEffectLogic = { AdvanceTick = function(self, units, projectiles, cues, tick)
                table.insert(visits, tick)
            end }
            _HeadlessCombatActionLogic = { StepUnits = function() end }
            function fresh()
                visits = {}
                return { units = {
                        { id = 'P', team = 'PARTY', alive = true, hp = 5, state = 'IDLE',
                            nextDecisionTick = 99, nextActionTick = 99, statuses = {}, shieldStacks = {},
                            uniqueTimedBonuses = {} },
                        { id = 'M', team = 'MONSTER', alive = true, hp = 5, state = 'IDLE',
                            nextDecisionTick = 99, nextActionTick = 99, statuses = {}, shieldStacks = {},
                            uniqueTimedBonuses = {} }
                    }, cues = {}, projectiles = {}, coverage = {}, rng = { state = 1, drawIndex = 0 },
                    encounter = { kind = 'NORMAL' }, cueBudget = { dropped = 0, damageEvents = 0, degraded = 0 },
                    barrierTicks = { 3 } }
            end
            local split = fresh()
            _HeadlessCombatLogic:AdvanceBattleTo(split, 2)
            local afterTwo = { table.unpack(visits) }
            _HeadlessCombatLogic:AdvanceBattleTo(split, 6)
            local splitVisits = { table.unpack(visits) }
            local whole = fresh()
            whole.barrierTicks = { 3 }
            _HeadlessCombatLogic:AdvanceBattleTo(whole, 6)
            assert(#splitVisits == #visits)
            for index = 1, #splitVisits do assert(splitVisits[index] == visits[index]) end
            assert(afterTwo[1] == 1 and afterTwo[#afterTwo] <= 2)
            assert(split.terminal ~= true)
            local looped = fresh()
            looped.cueBudget = nil
            local outcome = _HeadlessCombatLogic:RunBattleTickLoop(looped)
            assert(outcome.winner == 'MONSTER' and outcome.endTick == 6)
            local ends = 0
            for _, cue in ipairs(looped.cues) do if cue.type == 'END' then ends = ends + 1 end end
            assert(ends == 1)

            local budgetA = { dropped = 0, damageEvents = 0, degraded = 0 }
            local budgetB = { dropped = 0, damageEvents = 0, degraded = 0 }
            local frame = _HeadlessCombatResultLogic:PushCueBudget(budgetA)
            _HeadlessCombatResultLogic:PushCue({}, { type = 'DAMAGE' })
            _HeadlessCombatResultLogic:PopCueBudget(frame)
            frame = _HeadlessCombatResultLogic:PushCueBudget(budgetB)
            _HeadlessCombatResultLogic:PushCue({}, { type = 'DAMAGE' })
            _HeadlessCombatResultLogic:PushCue({}, { type = 'DAMAGE' })
            _HeadlessCombatResultLogic:PopCueBudget(frame)
            assert(budgetA.damageEvents == 1 and budgetB.damageEvents == 2)
        """)

    def test_live_replay_waits_instead_of_stopping_on_an_empty_chunk(self):
        harness = boot()
        harness.load_class("CombatReplayDirectorLogic", {"OnReplayTick", "AppendReplayCues"})
        harness.lua.execute("""
            _CombatReplayDirectorLogic.ReplayData = { streamMode = 'LIVE', terminal = false,
                cues = { { type = 'SPAWN', tick = 0, sequence = 1 } } }
            _CombatReplayDirectorLogic.CueIndex = 2
            _CombatReplayDirectorLogic.TimerId = 0
            _CombatReplayDirectorLogic.CursorTick = 0
            _CombatReplayDirectorLogic:OnReplayTick()
            assert(_CombatReplayDirectorLogic.WaitingForChunk == true)
            assert(_CombatReplayDirectorLogic.ReplayData ~= nil)
            _CombatReplayDirectorLogic:AppendReplayCues('{"cues":[{"type":"DAMAGE","tick":1,"sequence":2}],"terminal":false}')
            assert(#_CombatReplayDirectorLogic.ReplayData.cues == 2)
            assert(_CombatReplayDirectorLogic.WaitingForChunk == false)
        """)


class SharedBossRemainingContractRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_failed_join_restores_slot_and_node(self):
        self.lua.execute("""
            run = makeRun()
            run.parties.P01.nodeId = 'START'
            local failed = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', hp = 40, maxHp = 40, nodeId = 'B1', failCommit = true, manageNode = true })
            assert(failed.ok == false and failed.joined == false and failed.code == 'JOIN_COMMIT_FAILED')
            assert(run.parties.P01.nodeId == 'START' and run.parties.P01.bossEngaged ~= true)
            assert(run.environment.bossEncounters == nil,
                'rejected first join must restore the original absence of encounter state')
        """)

    def test_other_pending_battle_is_not_replaced(self):
        self.lua.execute("""
            run = makeRun()
            run.parties.P01.pendingNodeBattle = { encounterKind = 'MONSTER', battleKey = 'keep' }
            local result = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', hp = 10, maxHp = 10 })
            assert(result.joined == false and result.code == 'OTHER_BATTLE_ACTIVE')
            assert(run.parties.P01.pendingNodeBattle.battleKey == 'keep')
            assert(run.environment.bossEncounters == nil or run.environment.bossEncounters['boss:MAIN:11'] == nil
                or run.environment.bossEncounters['boss:MAIN:11'].slots[1] == '')
        """)

    def test_auto_boss_uses_the_shared_clock_and_keeps_combat_identity(self):
        self.harness.load_class("AutoExplorationCombatLogic", {"ResolveSharedAutoBoss"})
        self.lua.execute("""
            _ExplorationRunQueryLogic.GetBossNodeId=function() return '' end
            run = makeRun()
            run.parties.P01.snapshots = {}
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                state.nextTickToProcess = target + 1
                for _, unit in ipairs(state.units or {}) do
                    if unit.boss == true and target >= 20 then unit.hp = 0 end
                end
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target, maxTicks = state.maxTicks or 2400 }
            end }
            local summary = { combatCount = 0 }
            local stop = _AutoExplorationCombatLogic:ResolveSharedAutoBoss(run, run.parties.P01, 'BOSS', summary)
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(stop == 'NONE' and summary.combatCount == 1)
            assert(encounter.settlementReceipt ~= nil and encounter.hp == 0)
            assert(run.elapsedTicks == 1)
            local handoff = run.parties.P01.lastSharedBossHandoff
            assert(handoff[1].bossInstanceId == 'boss:MAIN:11' and handoff[1].hp == 0)
            assert(handoff[1].combatSerial == encounter.combatSerial)
        """)

    def test_ready_npc_is_stepped_and_the_player_is_not(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 50, maxHp = 50 })
            run.parties.P02.actionGauge = 90
            run.parties.P02.mobility = 10
            run.parties.P01.actionGauge = 100
            local calls = {}
            _ManualExplorationSimulationDomainLogic = { SupportAdvanceNpcPartyStep = function(self, runIn, party)
                table.insert(calls, party.partyId)
                return { ok = true }
            end }
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target }
            end }
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            assert(#calls == 1 and calls[1] == 'P02')
            assert(run.parties.P01.externalActionCount == nil)
        """)

    def test_shared_drop_pool_is_claimed_once_and_keeps_the_skill_book_source(self):
        self.lua.execute("""
            run = makeRun()
            local encounter = _SharedBossEncounterDomainLogic:EnsureEncounter(run, 'boss:DIMENSIONAL:11',
                { bossKind = 'DIMENSIONAL', tier = 'DIMENSIONAL', hp = 1, maxHp = 1, monsterId = 'dimensional-fixture' })
            encounter.contributionLedger.P01 = { partyId = 'P01', damage = 1, joinOrder = 1 }
            encounter.dropSources = { { monsterId = 'dimensional-fixture', dropContext = 'BASE', skillBooksOnly = true } }
            local first = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(encounter, 10000)
            local second = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(encounter, 10000)
            assert(first == second)
            assert(first.P01[1].skillBooksOnly == true and first.P01[1].quantity == 1)
            local again = _SharedBossEncounterDomainLogic:ClaimSharedDropItems(encounter, 0)
            assert(#again.P01 == 1)
        """)

    def test_closure_boundary_beats_the_same_instant_hit(self):
        self.lua.execute("""
            run = makeRun()
            run.environment.collapseTick = 1
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 30, maxHp = 30 })
            local hits = 0
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                hits = hits + 1
                state.currentTick = target
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target }
            end }
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(run.elapsedTicks == 1 and encounter.hp == 30 and hits == 19)
        """)

    def test_clock_edges_cap_catchup_late_join_and_client_ticks(self):
        self.lua.execute("""
            run = makeRun()
            local idle = _SharedBossClockSupportLogic:AdvanceAuthority(run, 5000)
            assert(idle.code == 'NO_ACTIVE_BOSS' and run.elapsedTicks == 0)
            local ignored = _SharedBossClockSupportLogic:RejectClientTickAuthority(run, 40)
            assert(ignored.code == 'CLIENT_TICKS_IGNORED' and run.elapsedTicks == 0)
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 40, maxHp = 40 })
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            local limitTick = encounter.limitTick
            local serial = encounter.combatSerial
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                state.nextTickToProcess = target + 1
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target, maxTicks = state.maxTicks }
            end }
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1500)
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1500)
            assert(run.elapsedTicks == 3 and run.clock.subTickMs == 0)
            local tickBeforeJoin = encounter.runtime.currentTick
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN', manageNode = false })
            assert(encounter.limitTick == limitTick and encounter.combatSerial == serial)
            assert(encounter.runtime.currentTick == tickBeforeJoin)
            local handoff = _SharedBossEncounterDomainLogic:DescribeHandoff(run)
            assert(handoff[1].combatSerial == serial and handoff[1].currentTick == tickBeforeJoin)
        """)

    def test_defeat_is_before_same_tick_join_and_erosion_survives(self):
        self.lua.execute("""
            run = makeRun()
            run.environment.invasionActive = true
            run.environment.erodedNodes = { N2 = 1 }
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:DIMENSIONAL:11',
                { bossKind = 'DIMENSIONAL', hp = 5, maxHp = 5, nodeId = 'D1', monsterId = 'dimensional-fixture' })
            run.parties.P02.sharedBossRoute = { 'JOIN' }
            run.parties.P02.actionGauge = 100
            run.parties.P02.nodeId = 'D1'
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                for _, unit in ipairs(state.units or {}) do
                    if unit.boss == true then unit.hp = 0 end
                end
                return { status = 'TERMINAL', winner = 'PARTY', endTick = target }
            end }
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)
            local encounter = run.environment.bossEncounters['boss:DIMENSIONAL:11']
            assert(encounter.settlementReceipt ~= nil)
            assert(encounter.participantsByParty.P02 == nil or encounter.participantsByParty.P02.active ~= true)
            assert(run.environment.invasionActive == true and run.environment.erodedNodes.N2 == 1)
            assert(run.environment.centralGateOpen ~= true)
        """)

    def test_last_exit_resumes_movement_gauge_without_backpay(self):
        self.harness.load_class("ManualExplorationRunDomainLogic", {"AdvanceDungeonTick"})
        self.lua.execute("""
            _CombatRuntimeCatalogLogic = { GetInteger = function(self, key)
                if key == 'MAX_CUES' then return 1000 end
                if key == 'CUE_CRITICAL_RESERVE' then return 10 end
                return 0
            end }
            _ExplorationRuleCatalogLogic = { GetInteger = function(self, key)
                if key == "MANUAL_ACTION_GAUGE_MAX" then return 299 end
                return authoredExplorationRules[key]
            end }
            _ManualExplorationEnvironmentDomainLogic = { UpdateDungeonGlobalClocks = function()
                clocks = (clocks or 0) + 1
                return {}
            end,
                -- Movement-gauge isolation; this fixture does not exercise earthquake expiry.
                UpdateEarthquake = function() end, SupportExpireEnvironmentTraces = function() end }
            _ManualExplorationPartyDomainLogic = { IsGaugeFrozen = function() return false end,
                ExpireRivalIntel = function() end }
            -- These runs have no event effects; keep the tick interface explicit.
            _ExplorationResourceDeltaDomainLogic = {ApplyThemeActionResult=function(_,_,r) return r end,
                ExpireMobility = function() end, ExpireEventEffects = function() end }
            _DimensionalInvasionDomainLogic = { Advance = function() return { ok = true } end }
            run = makeRun()
            run.partyOrder = {}
            local hidden = run.environment.hiddenBoss
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'),
                { bossKind = 'HIDDEN', hp = 9, maxHp = 9, nodeId = 'H1' })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'),
                { bossKind = 'HIDDEN', manageNode = false })
            assert(hidden.encounterState == 'ENGAGED' and hidden.actionGauge == 80)
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P02',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'), 'LEFT', false)
            assert(hidden.encounterState == 'ENGAGED')
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P01',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'), 'LEFT', false)
            assert(hidden.encounterState ~= 'ENGAGED')
            local before = hidden.actionGauge
            _ManualExplorationRunDomainLogic:AdvanceDungeonTick(run)
            assert(hidden.actionGauge == before + (hidden.mobility or 0))
            assert(clocks >= 1)
        """)

    def test_catalog_drop_row_is_claimed_into_the_bag_once(self):
        self.harness.load_class("AsyncSnapshotLogic", {"CopyValue"})
        self.harness.load_class("ManualProgressionCargoSupportLogic", {"AppendAuthoredMonsterDropsForBattle", "ResolveSourceDropEntries", "ResolveRunThemeId", "MaterializeCombatRewards"})
        self.lua.execute("""
            run = makeRun()
            run.parties.P01.monsterDropSources = {}
            local encounter = _SharedBossEncounterDomainLogic:EnsureEncounter(run, 'boss:DIMENSIONAL:11',
                { bossKind = 'DIMENSIONAL', hp = 1, maxHp = 1, monsterId = 'dimensional-fixture' })
            encounter.state = 'DEFEATED'
            encounter.contributionLedger.P01 = { partyId = 'P01', damage = 1, joinOrder = 1, exited = false,
                eligible = true, score = 1 }
            encounter.settlementReceipt = { rows = { encounter.contributionLedger.P01 } }
            encounter.dropSources = { { monsterId = 'dimensional-fixture', dropContext = 'BASE', skillBooksOnly = true } }
            _DungeonCatalogLogic = { GetDungeon = function() return { gradeOrder = 1 } end }
            _ExplorationRuleCatalogLogic = { GetInteger = function(self, key)
                if key == "MANUAL_BP_FULL" then return 10000 end
                return authoredExplorationRules[key]
            end }
            _DungeonContentRepositoryLogic = { GetMonsterDropEntries = function()
                return { { chanceBp = 10000, itemKind = 'SKILL_STONE', entryId = 'book',
                    itemTemplateId='skill_stone.dimensional-fixture',minQuantity=1,maxQuantity=1 } }
            end }
            local items, repeated = {}, {}
            local cargo = _ManualProgressionCargoSupportLogic
            cargo:AppendAuthoredMonsterDropsForBattle(items, run, run.parties.P01, 10000, 10000, '')
            cargo:AppendAuthoredMonsterDropsForBattle(repeated, run, run.parties.P01, 10000, 10000, '')
            local books = 0
            for _, item in ipairs(items) do if item.skillBooksOnly == true then books = books + 1 end end
            assert(books == 1)
            assert(#repeated == #items and run.parties.P01.sharedBossDropClaimed == nil)
            -- Rendering candidates is a read; only the authored materializer commits bag/claim receipts.
            _GrowthItemCatalogLogic = { GetSnapshot = function() return {} end }
            _InventoryOperationCatalogLogic = {IsRetiredUnusedMaterial=function()return false end,
                CanonicalEngravingScrollId=function(_,id)return id end}
            -- a68c9f651: carried skill stones resolve through the owned-skill read (same nil fixture).
            _SkillDefinitionCatalogLogic = { GetSkill = function() return nil end,
                GetOwnedSkill = function() return nil end }
            _ResourceEconomyCatalogLogic = {GetSettlementGrade=function() return {normalEquipmentChanceBp=0} end,
                GetSettlementNumber=function()return 10000 end}
            _DungeonExplorationRulesLogic = {GetRareRewardChanceBp=function() return 0 end}
            _SettlementRewardPolicyLogic = { NormalizeProgressionGrade = function(_,grade) return grade end,
                ApplyThemeDropRateBp = function(_,chance) return chance end }
            run.carriedItemRuleVersion='manual-carried-items-v1'
            run.dungeonGrade='LOW'; run.runId='shared-catalog-test'
            local wrapper={manual=run,dungeonGrade='LOW',runId=run.runId}
            local first=cargo:MaterializeCombatRewards(wrapper,run.parties.P01)
            assert(first.ok and first.added==1, tostring(first.code)..' added='..tostring(first.added))
            local second=cargo:MaterializeCombatRewards(wrapper,run.parties.P01)
            assert(second.ok and second.added==0)
            assert(#run.parties.P01.recoveredItems.rows==1 and run.parties.P01.recoveredItems.rows[1].quantity==1)
        """)

    def test_boss_acts_once_per_tick_and_overkill_is_not_contribution(self):
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 5, maxHp = 5 })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN', manageNode = false })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P03', 'boss:MAIN:11', { bossKind = 'MAIN', manageNode = false })
            local bossSteps = 0
            _HeadlessCombatLogic = { AdvanceBattleTo = function(self, state, target)
                state.currentTick = target
                local bosses = 0
                for _, unit in ipairs(state.units or {}) do if unit.boss == true then bosses = bosses + 1 end end
                bossSteps = bosses
                return { status = 'RUNNING', winner = 'TIMEOUT', endTick = target }
            end }
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 50)
            assert(bossSteps == 1)
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            local boss = encounter.bossUnit
            local source = { partyId = 'P01', ownerPartyId = 'P01', bossCombatMode = 'SHARED_BOSS',
                contributionLedger = encounter.contributionLedger }
            _SharedBossCombatPolicyLogic:RecordMeasuredEvent(source, boss, 'DAMAGE', 1)
            assert(encounter.contributionLedger.P01.damage == 1)
            _SharedBossCombatPolicyLogic:RecordMeasuredEvent(source, boss, 'DAMAGE', 0)
            assert(encounter.contributionLedger.P01.damage == 1)
        """)

    def test_same_tick_arrivals_fill_slots_by_gauge_then_mobility(self):
        self.lua.execute("""
            run = makeRun()
            run.parties.P01.actionGauge = 10
            run.parties.P02.actionGauge = 90
            run.parties.P03.actionGauge = 90
            run.parties.P03.mobility = 4
            run.parties.P02.mobility = 12
            run.parties.P04.actionGauge = 5
            local results = _SharedBossEncounterDomainLogic:TryJoinMany(run, 'boss:MAIN:11',
                { 'P01', 'P04', 'P03', 'P02' }, { bossKind = 'MAIN', hp = 80, maxHp = 80, manageNode = false })
            assert(results.P02.joined == true and results.P02.slotId == 1)
            assert(results.P03.joined == true and results.P03.slotId == 2)
            assert(results.P01.joined == true and results.P01.slotId == 3)
            assert(results.P04.joined == false and results.P04.code == 'BOSS_NODE_CONGESTED')
        """)

    def test_engagement_clears_a_reserved_move_and_defeat_commit_can_roll_back(self):
        self.lua.execute("""
            run = makeRun()
            run.environment.hiddenBoss.reservedNodeId = 'H9'
            run.environment.hiddenBoss.pendingNodeId = 'H8'
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01',
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'),
                { bossKind = 'HIDDEN', hp = 12, maxHp = 12, nodeId = 'H1' })
            local hidden = run.environment.hiddenBoss
            assert(hidden.encounterState == 'ENGAGED' and hidden.reservedNodeId == nil and hidden.pendingNodeId == nil)
            local gauge = hidden.actionGauge
            run.sharedBossFailSettlement = true
            local failed = _SharedBossEncounterDomainLogic:FinalizeDefeat(run,
                _SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN'), 'hidden-fail')
            local encounter = run.environment.bossEncounters[_SharedBossEncounterDomainLogic:InstanceId(run, 'HIDDEN')]
            assert(failed.code == 'SETTLEMENT_COMMIT_FAILED' and encounter.settlementReceipt == nil)
            assert(encounter.hp == 12 and run.environment.centralGateOpen ~= true)
            assert(hidden.actionGauge == gauge)
        """)

    def test_new_mode_does_not_fall_back_when_the_shared_runtime_is_missing(self):
        self.harness.load_class("ManualExplorationBossDomainLogic", {"RegisterBossParticipant"})
        self.lua.execute("""
            run = makeRun()
            _SharedBossEncounterDomainLogic = nil
            local joined = _ManualExplorationBossDomainLogic:RegisterBossParticipant(run, run.parties.P01)
            assert(joined == false)
            assert(run.environment.bossSession == nil or run.environment.bossSession.endTick == nil)
        """)


if __name__ == "__main__":
    unittest.main()
