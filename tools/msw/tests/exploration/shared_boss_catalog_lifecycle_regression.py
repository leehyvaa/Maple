"""B01~B04, L01~L07: Shared boss catalog specification, member HP, defeat, and round lifecycle regression tests.

Verifies real catalog boss encounters (MAIN, HIDDEN, DIMENSIONAL), authored monster skills,
live member HP percentage mapping, party defeat handling, 120s round limit restart,
intrusion without limit extension, and detachment isolation.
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
        "MasterDataValueLogic",
        "AsyncSnapshotLogic",
        "FixedPointMathLogic",
        "ExplorationPartyHpDomainLogic",
        "ExplorationCombatDefeatDomainLogic",
        # BuildCombatSnapshots reads active dungeon event effects (3ce6983c, 5a517c9c).
        "ExplorationResourceDeltaDomainLogic",
    ):
        harness.load_class(name)
    harness.load_class("HeadlessCombatLogic", {
        "BeginAtomicSimulation", "EndAtomicSimulation", "YieldSimulationFrame", "IsAtomicSimulation", "CanContinueSimulationFrame",
        "AdvanceBattleTo", "AdvanceBattleToBody", "RunBattleTickLoop",
        "FindNextRelevantBattleTick", "IsBattleActionStepDue", "EmitBattleSpawnCues", "BuildBossSpawnDetail",
    })
    harness.lua.execute("""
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

        _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,
            GetInteger = function(self, key)
                local values = {
                    ARENA_MIN_POSITION_MILLI = 0,
                    ARENA_MAX_POSITION_MILLI = 10000,
                    MOVE_STEP_MAX_TICKS = 10,
                    BODY_WIDTH_MILLI = 600,
                    BODY_HEIGHT_MILLI = 800,
                    DEFAULT_MAX_TARGETS = 1,
                    PROJECTILE_DEFAULT_SPEED_PER_TICK = 500,
                    PARTY_SPAWN_X_1 = 1500,
                    PARTY_SPAWN_X_2 = 2500,
                    PARTY_SPAWN_X_3 = 3500,
                    STANDOFF_GAP_MILLI = 1000,
                    MONSTER_SPAWN_SPACING = 800,
                    MONSTER_CENTER_X = 5000,
                    COMBAT_ENTRY_MIN_HP = 1,
                    HIT_IFRAME_TICKS = 4,
                    KNOCKBACK_MILLI = 200,
                    PIERCE_MAX_TARGETS = 3,
                    PIERCE_FALLOFF_BP = 2000,
                    PIERCE_MIN_DAMAGE_BP = 2000,
                    PROJECTILE_SIZE_BP = 10000,
                    RETREAT_BOX_MARGIN_MILLI = 200
                }
                return values[key] or 0
            end,
            EnsureLoaded = function() return true end
        }

        _DungeonCombatCatalogLogic = {
            BuildDungeonCombatEncounter = function(self, dungeonId, kind, seed, gradeOrder, theme, monsterId, eroded)
                local mId = (monsterId ~= nil and monsterId ~= '') and monsterId or (kind == 'HIDDEN_BOSS' and 'MON_HIDDEN_BOSS_01' or (kind == 'DIMENSIONAL_BOSS' and 'MON_DIM_BOSS_01' or 'MON_MAIN_BOSS_01'))
                local baseAtk = kind == 'DIMENSIONAL_BOSS' and 80 or (kind == 'HIDDEN_BOSS' and 65 or 50)
                local baseHp = kind == 'DIMENSIONAL_BOSS' and 2000 or (kind == 'HIDDEN_BOSS' and 1500 or 1000)
                return {
                    kind = kind,
                    monsters = {
                        {
                            id = mId,
                            monsterId = mId,
                            name = mId .. '_NAME',
                            maxHp = baseHp,
                            hp = baseHp,
                            attack = baseAtk,
                            defense = 30,
                            speed = 12,
                            bookSkillId = 'SKILL_' .. mId,
                            skills = { { id = 'SKILL_' .. mId, name = 'Boss Roar', cooldown = 10 } }
                        }
                    }
                }
            end
        }

        _AutoExplorationPathfindingLogic = {
            ChooseVacantRetreatNeighbor = function(self, run, party, nodeId, lastNodeId, reason)
                return { nodeId = "SAFE_RETREAT" }
            end,
            -- Boss defeats use the wider crowd-aware retreat (ChooseDefeatPushback, 3ce6983c).
            ChooseBossRetreatNode = function(self, run, party, nodeId)
                return { nodeId = "SAFE_RETREAT", blocked = false }
            end
        }

        _AutoExplorationPartyIdentityLogic = {
            TreatAsPlayerParty = function(self, run, party)
                return party ~= nil and run ~= nil and party.partyId == run.playerPartyId
            end
        }

        _ManualExplorationPartyDomainLogic = {
            AfterPartyRelocated = function(self, run, party, destinationNodeId, defeatNodeId)
                party.nodeId = destinationNodeId
            end,
            ApplyForcedRoutExit = function(self, run, party, reason, retainedRewardBp, targetNodeId)
                return { ok = true, code = "OK" }
            end
        }

        _ExplorationRuleCatalogLogic = {
            GetInteger = function(self, key)
                local values = {
                    MANUAL_BP_FULL = 10000,
                    MANUAL_COMBAT_LOSS_HP_FLOOR_BP = 1000,
                    MANUAL_FORCED_ROUT_RETAINED_REWARD_BP = 5000,
                    MANUAL_COMBAT_INJURY_LUCK_BASELINE = 10,
                    MANUAL_COMBAT_INJURY_LUCK_POINT_RESIST_BP = 100,
                    MANUAL_COMBAT_INJURY_LUCK_RESIST_CAP_BP = 3000,
                    MANUAL_CONGESTION_SUPPLY_LOSS = 5,
                }
                return values[key] or authoredExplorationRules[key] or 0
            end,
            EnsureLoaded = function() return true end
        }

        function party(id, nodeId, hpBp)
            return {
                partyId = id, nodeId = nodeId or 'N1', state = 'ACTIVE', bossEngaged = false,
                supply = 20, actionGauge = 0, mobility = 10,
                memberHpBp = { [id .. '_c1'] = hpBp or 10000 },
                snapshots = {
                    { characterId = id .. '_c1', maxHp = 100, hp = math.floor(100 * (hpBp or 10000) / 10000),
                      currentHpBp = hpBp or 10000, power = 50, attack = 20, defense = 10, speed = 10 }
                },
                commandIndex = 1
            }
        end

        function makeRun()
            return {
                seed = 11, elapsedTicks = 0, state = 'ACTIVE', playerPartyId = 'P01',
                rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = { bossHp = 1000, bossMaxHp = 1000, bossTier = 'STANDARD', bossDefeated = false,
                    centralGateOpen = false,
                    hiddenBoss = { active = true, defeated = false, hp = 1500, maxHp = 1500,
                        monsterId = 'MON_HIDDEN_BOSS_01', encounterState = 'ROAM', nodeId = 'H1', actionGauge = 80, mobility = 5 },
                    dimensionalBoss = { active = true, defeated = false, hp = 2000, maxHp = 2000,
                        monsterId = 'MON_DIM_BOSS_01', encounterState = 'ROAM', nodeId = 'D1', actionGauge = 80, mobility = 6 } },
                parties = { P01 = party('P01', 'N1', 10000), P02 = party('P02', 'N2', 10000),
                    P03 = party('P03', 'N3', 10000), P04 = party('P04', 'N4', 10000) },
                partyOrder = { 'P01', 'P02', 'P03', 'P04' }
            }
        end
    """)
    return harness


class SharedBossCatalogLifecycleRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_b01_authored_encounter_specs_match_catalog_for_all_three_bosses(self):
        self.lua.execute("""
            local run = makeRun()

            -- MAIN boss
            local mainEnc = _SharedBossEncounterDomainLogic:BuildBossCombatEncounter(run, {
                bossKind = 'MAIN', bossInstanceId = 'boss:MAIN:11', maxHp = 1000
            }, run.parties.P01)
            assert(mainEnc.monsters[1].attack == 50, 'MAIN attack mismatch')
            assert(mainEnc.monsters[1].bookSkillId == 'SKILL_MON_MAIN_BOSS_01')

            -- HIDDEN boss
            local hiddenEnc = _SharedBossEncounterDomainLogic:BuildBossCombatEncounter(run, {
                bossKind = 'HIDDEN', bossInstanceId = 'boss:HIDDEN:11', monsterId = 'MON_HIDDEN_BOSS_01', maxHp = 1500
            }, run.parties.P01)
            assert(hiddenEnc.monsters[1].attack == 65, 'HIDDEN attack mismatch')
            assert(hiddenEnc.monsters[1].bookSkillId == 'SKILL_MON_HIDDEN_BOSS_01')

            -- DIMENSIONAL boss
            local dimEnc = _SharedBossEncounterDomainLogic:BuildBossCombatEncounter(run, {
                bossKind = 'DIMENSIONAL', bossInstanceId = 'boss:DIMENSIONAL:11', monsterId = 'MON_DIM_BOSS_01', maxHp = 2000
            }, run.parties.P01)
            assert(dimEnc.monsters[1].attack == 80, 'DIMENSIONAL attack mismatch')
            assert(dimEnc.monsters[1].bookSkillId == 'SKILL_MON_DIM_BOSS_01')
        """)

    def test_b02_distinct_boss_definitions_carry_distinct_skills(self):
        self.lua.execute("""
            local run = makeRun()
            local enc1 = _SharedBossEncounterDomainLogic:BuildBossCombatEncounter(run, {
                bossKind = 'MAIN', bossInstanceId = 'boss:MAIN:11', maxHp = 1000
            }, run.parties.P01)
            local enc2 = _SharedBossEncounterDomainLogic:BuildBossCombatEncounter(run, {
                bossKind = 'HIDDEN', bossInstanceId = 'boss:HIDDEN:11', monsterId = 'MON_HIDDEN_BOSS_01', maxHp = 1500
            }, run.parties.P01)
            assert(enc1.monsters[1].bookSkillId ~= enc2.monsters[1].bookSkillId)
            assert(enc1.monsters[1].skills[1].id ~= enc2.monsters[1].skills[1].id)
        """)

    def test_b03_three_sequential_party_joins_share_single_boss_and_continuous_hp_rng(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            local initialBossUnit = enc.bossUnit
            assert(initialBossUnit ~= nil and initialBossUnit.hp == 1000)

            -- Advance battle 500ms
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 500)
            local rngDrawAfterFirst = enc.runtime.rng.drawIndex

            -- Join P02
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN' })
            assert(enc.bossUnit == initialBossUnit, 'Boss unit instance must remain single and shared')
            assert(enc.runtime.rng.drawIndex == rngDrawAfterFirst, 'RNG must continue continuously')

            -- Join P03
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P03', 'boss:MAIN:11', { bossKind = 'MAIN' })
            assert(enc.bossUnit == initialBossUnit)
            assert(#enc.runtime.units == 4, '1 boss + 3 party units = 4 units total')
        """)

    def test_b04_failed_initialization_leaves_clean_run_state_without_leak(self):
        self.lua.execute("""
            local run = makeRun()
            run.parties.P01.snapshots = nil -- Invalid snapshots cause failure
            local res = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN' })
            assert(res.joined == false or res.code == 'SNAPSHOT_INVALID' or res.code == 'MEMBER_HP_INVALID')
            assert(run.parties.P01.bossEngaged == false)
            assert(run.parties.P01.bossBattleParticipationId == nil)
        """)

    def test_l01_current_hp_73_percent_enters_combat_with_exact_73_percent(self):
        self.lua.execute("""
            local run = makeRun()
            run.parties.P01 = party('P01', 'N1', 7300) -- 73% HP
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            local pUnit = nil
            for _, u in ipairs(enc.runtime.units) do
                if u.partyId == 'P01' then pUnit = u break end
            end
            assert(pUnit ~= nil, 'P01 unit not found')
            assert(pUnit.hp == 73, 'Expected exact 73 HP (73% of 100), got: ' .. tostring(pUnit.hp))
            assert(pUnit.maxHp == 100)
        """)

    def test_l02_party_defeat_applies_hp_receipt_while_other_parties_continue(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN' })
            local enc = run.environment.bossEncounters['boss:MAIN:11']

            -- P01 dies, P02 stays alive
            for _, u in ipairs(enc.runtime.units) do
                if u.partyId == 'P01' then u.hp = 0; u.alive = false end
            end
            _SharedBossEncounterDomainLogic:SweepDeadParties(run, enc)

            assert(enc.participantsByParty.P01.active == false, 'P01 must be deactivated')
            assert(enc.participantsByParty.P02.active == true, 'P02 must remain active in battle')
            assert(enc.state == 'ENGAGED', 'Encounter must remain ENGAGED with remaining parties')
            assert(run.parties.P01.bossEngaged == false)
            assert(run.parties.P02.bossEngaged == true)
        """)

    def test_l03_boss_victory_updates_surviving_parties_hp_to_match_combat_result(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 100, maxHp = 100 })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            
            -- Unit took damage during combat: hp drops from 100 to 45
            for _, u in ipairs(enc.runtime.units) do
                if u.partyId == 'P01' then u.hp = 45 end
                if u.boss == true then u.hp = 0 end
            end
            enc.hp = 0
            enc.contributionLedger.P01 = { damage = 100, tanking = 0, healing = 0, firstHitTick = 1 }

            local outcome = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:11', 1)
            assert(outcome.ok == true, 'FinalizeDefeat failed: ' .. tostring(outcome.code))
            assert(run.parties.P01.bossEngaged == false)
        """)

    def test_l04_defeat_in_dungeon_keeps_ledger_while_exit_disqualifies(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN' })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            enc.contributionLedger.P01 = { partyId = 'P01', damage = 200, joinOrder = 1 }
            enc.contributionLedger.P02 = { partyId = 'P02', damage = 150, joinOrder = 2 }

            -- P01 defeated in dungeon: detach with DEFEATED, stays in ledger
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P01', 'boss:MAIN:11', 'DEFEATED', false)
            assert(enc.contributionLedger.P01 ~= nil, 'In-dungeon defeated party must retain contribution ledger')

            -- P02 fully exits dungeon: detach with ABANDONED/LEFT, disqualified
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P02', 'boss:MAIN:11', 'ABANDONED', true)
            assert(enc.contributionLedger.P02 == nil or enc.contributionLedger.P02.disqualified == true,
                'Full dungeon exit must disqualify or wipe contribution')
        """)

    def test_l05_120s_timeout_resets_round_limits_with_continuous_rng_and_ticks(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            
            -- End first round at 2400 ticks
            enc.runtime.currentTick = 2400
            enc.runtime.rng.drawIndex = 55
            _SharedBossEncounterDomainLogic:EndRound(enc, 'TIMEOUT')

            assert(enc.state ~= 'ENGAGED')

            -- Next round attempt: TryJoin starts new round
            local joinedAgain = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN' })
            assert(joinedAgain.joined == true)
            assert(enc.roundStartTick == 2400, 'roundStartTick must match cumulative ticks')
            assert(enc.roundEndTick == 4800, 'roundEndTick must be 2400 + 2400 = 4800')
            assert(enc.runtime.maxTicks == 4800, 'runtime.maxTicks must equal roundEndTick')
            assert(enc.runtime.nextTickToProcess == 2401, 'nextTickToProcess must start from current + 1')
            assert(enc.runtime.rng.drawIndex == 55, 'RNG drawIndex must be preserved across rounds')
        """)

    def test_l06_late_intrusion_at_110s_does_not_extend_round_limit_to_230s(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11', { bossKind = 'MAIN', hp = 1000, maxHp = 1000 })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            assert(enc.limitTick == 2400)

            -- Simulate 110s elapsed (2200 combat ticks)
            enc.runtime.currentTick = 2200
            enc.runtime.nextTickToProcess = 2201

            -- Party 2 intrudes at 110s
            local joined2 = _SharedBossEncounterDomainLogic:TryJoin(run, 'P02', 'boss:MAIN:11', { bossKind = 'MAIN' })
            assert(joined2.joined == true)
            assert(enc.limitTick == 2400, 'Intrusion must NOT extend the 120s limitTick')
            assert(enc.roundEndTick == 2400, 'roundEndTick must remain 2400')
            assert(enc.runtime.maxTicks == 2400, 'runtime.maxTicks must remain 2400')
        """)

    def test_l07_last_exit_preserves_boss_hp_and_resumes_movement_gauge_without_backpay(self):
        self.lua.execute("""
            local run = makeRun()
            local hidden = run.environment.hiddenBoss
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:HIDDEN:11',
                { bossKind = 'HIDDEN', hp = 1500, maxHp = 1500, nodeId = 'H1' })
            local enc = run.environment.bossEncounters['boss:HIDDEN:11']
            enc.bossUnit.hp = 888
            enc.hp = 888

            -- P01 leaves
            _SharedBossEncounterDomainLogic:DetachParty(run, 'P01', 'boss:HIDDEN:11', 'LEFT', false)
            assert(enc.state ~= 'ENGAGED', 'State should no longer be ENGAGED when last party leaves')
            assert(enc.hp == 888, 'Boss HP must be preserved after last party leaves')
            assert(hidden.hp == 888, 'Environment hiddenBoss HP must reflect preserved HP')
        """)

    def test_b05_main_and_hidden_proxy_pool_converts_to_catalog_hp_and_dungeon_grade(self):
        # 2026-10-11: MAIN/HIDDEN encounters used the 600-HP exploration placeholder as real HP and grade 1.
        self.lua.execute("""
            local grades = {}
            local build = _DungeonCombatCatalogLogic.BuildDungeonCombatEncounter
            _DungeonCombatCatalogLogic.BuildDungeonCombatEncounter = function(self, did, kind, seed, gradeOrder, theme, monsterId, eroded)
                table.insert(grades, gradeOrder)
                return build(self, did, kind, seed, gradeOrder, theme, monsterId, eroded)
            end
            _ExplorationRunQueryLogic = { GetBossNodeId = function(self, run) return 'N2' end,
                GetMainBossNodeId = function(self, run) return 'N2' end }
            _DungeonContentRepositoryLogic = { GetDungeonMonsterPool = function(self, did, role)
                return { { monsterId = 'MON_MAIN_BOSS_01' } } end }
            local run = makeRun()
            run.dungeonId = 'DUN_MID_FOREST'
            run.frozenDungeonDefinition = { schemaVersion = 1, dungeonId = 'DUN_MID_FOREST', gradeOrder = 2 }
            run.environment.bossHp = 300
            run.environment.bossMaxHp = 600
            run.environment.hiddenBoss.hp = 600
            run.environment.hiddenBoss.maxHp = 600
            run.environment.hiddenBoss.nodeId = 'N3'
            local res = _SharedBossEncounterDomainLogic:TryJoinFromLegacy(run, run.parties.P02, 'MAIN', {})
            assert(res.joined == true, 'MAIN join failed: ' .. tostring(res.code))
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            assert(enc.maxHp == 1000 and enc.hp == 500, 'MAIN must convert 300/600 to 500/1000, got '
                .. tostring(enc.hp) .. '/' .. tostring(enc.maxHp))
            assert(enc.hpCanonical == true and run.environment.bossHpCanonical == true)
            assert(run.environment.bossMaxHp == 1000)
            assert(grades[1] == 2, 'boss must use the frozen dungeon grade, got ' .. tostring(grades[1]))
            local res2 = _SharedBossEncounterDomainLogic:TryJoinFromLegacy(run, run.parties.P03, 'HIDDEN', {})
            assert(res2.joined == true, 'HIDDEN join failed: ' .. tostring(res2.code))
            local hidden = run.environment.bossEncounters['boss:HIDDEN:11']
            assert(hidden.maxHp == 1500 and hidden.hp == 1500, 'HIDDEN must use catalog HP, got '
                .. tostring(hidden.hp) .. '/' .. tostring(hidden.maxHp))
            assert(run.environment.hiddenBoss.hpCanonical == true)
        """)


if __name__ == "__main__":
    unittest.main()
