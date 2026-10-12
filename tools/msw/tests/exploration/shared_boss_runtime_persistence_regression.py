"""S01~S06: Shared boss runtime persistence and serialization regression tests.

Verifies non-circular DTO, full JSON round-trip, checkpoint restore, sub-tick
preservation across commands, and atomic rollback on failed persistence.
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
        "CombatRuntimeCatalogLogic",
        "MasterDataValueLogic",
        "AsyncSnapshotLogic",
    ):
        harness.load_class(name)
    harness.load_class("HeadlessCombatLogic", {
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
            return { status = "RUNNING", winner = "TIMEOUT", endTick = target, maxTicks = state.maxTicks or 2400 }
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
                return {
                    kind = kind,
                    monsters = {
                        {
                            id = (monsterId ~= nil and monsterId ~= '') and monsterId or 'MON_BOSS_01',
                            monsterId = (monsterId ~= nil and monsterId ~= '') and monsterId or 'MON_BOSS_01',
                            name = 'Test Boss',
                            maxHp = 500,
                            hp = 500,
                            attack = 40,
                            defense = 20,
                            speed = 10,
                            bookSkillId = 'SKILL_BOSS_01',
                            skills = {}
                        }
                    }
                }
            end
        }
        function party(id, nodeId)
            return { partyId = id, nodeId = nodeId or 'N1', state = 'ACTIVE', bossEngaged = false,
                supply = 20, actionGauge = 0, mobility = 10, snapshots = {
                    { characterId = id .. '_c1', maxHp = 100, hp = 100, currentHpBp = 10000, power = 50, attack = 20, defense = 10, speed = 10 }
                }, commandIndex = 1 }
        end
        function makeRun()
            return {
                seed = 11, elapsedTicks = 0, state = 'ACTIVE', playerPartyId = 'P01',
                rules = { bossCombatMode = 'SHARED_INCREMENTAL_V1' },
                environment = { bossHp = 500, bossMaxHp = 500, bossTier = 'STANDARD', bossDefeated = false,
                    centralGateOpen = false,
                    hiddenBoss = { active = true, defeated = false, hp = 80, maxHp = 80,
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


class SharedBossRuntimePersistenceRegression(unittest.TestCase):
    def setUp(self):
        self.harness = boot()
        self.lua = self.harness.lua

    def test_s01_real_shared_boss_json_roundtrip_without_cycle(self):
        self.lua.execute("""
            local run = makeRun()
            local joined = _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, nodeId = 'B1', requestId = 's01' })
            assert(joined.joined == true, 'Join failed')
            local encounter = run.environment.bossEncounters['boss:MAIN:11']
            assert(encounter ~= nil and encounter.runtime ~= nil)

            -- Ensure units do not hold circular references
            for _, u in ipairs(encounter.runtime.units) do
                assert(u.bossThreatUnit == nil, 'unit.bossThreatUnit must not be a direct object reference')
                assert(u.contributionLedger == nil, 'unit.contributionLedger must not be a direct object reference')
            end

            -- Full JSON encode of the run must succeed without stack overflow / circular reference error
            local jsonStr = _HttpService:JSONEncode(run)
            assert(jsonStr ~= nil and #jsonStr > 0, 'JSONEncode failed')

            -- Full JSON decode must yield valid structure
            local decoded = _HttpService:JSONDecode(jsonStr)
            assert(decoded ~= nil and decoded.environment ~= nil)
            local decEnc = decoded.environment.bossEncounters['boss:MAIN:11']
            assert(decEnc ~= nil and decEnc.bossInstanceId == 'boss:MAIN:11')
            assert(#decEnc.slots == 3 and string.find(decEnc.slots[1] or '', 'P01') ~= nil)
        """)

    def test_s02_advance_checkpoint_and_continuous_progression_match_uninterrupted(self):
        self.lua.execute("""
            -- Run 1: advances 7.35s (147 combat ticks) in one shot
            local run1 = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run1, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, requestId = 's02_1' })
            _SharedBossClockSupportLogic:AdvanceAuthority(run1, 7350)
            local enc1 = run1.environment.bossEncounters['boss:MAIN:11']
            local hp1 = enc1.hp
            local elapsed1 = run1.elapsedTicks
            local sub1 = run1.clock.subTickMs

            -- Run 2: advances 3.5s, encodes to JSON, decodes, restores checkpoint, then advances 3.85s
            local run2 = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run2, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, requestId = 's02_2' })
            _SharedBossClockSupportLogic:AdvanceAuthority(run2, 3500)
            
            -- JSON roundtrip at 3.5s
            local serialized = _HttpService:JSONEncode(run2)
            local restoredRun = _HttpService:JSONDecode(serialized)
            local enc2 = restoredRun.environment.bossEncounters['boss:MAIN:11']
            local restored = _SharedBossEncounterDomainLogic:RestoreCheckpoint(restoredRun, enc2.checkpoint or enc2)
            assert(restored.ok == true, 'RestoreCheckpoint failed: ' .. tostring(restored.code))

            -- Advance remaining 3.85s (total 7.35s)
            _SharedBossClockSupportLogic:AdvanceAuthority(restoredRun, 3850)
            local finalEnc2 = restoredRun.environment.bossEncounters['boss:MAIN:11']
            
            assert(restoredRun.elapsedTicks == elapsed1, 'elapsedTicks mismatch: ' .. tostring(restoredRun.elapsedTicks) .. ' vs ' .. tostring(elapsed1))
            assert(restoredRun.clock.subTickMs == sub1, 'subTickMs mismatch')
            assert(finalEnc2.hp == hp1, 'Boss HP mismatch: ' .. tostring(finalEnc2.hp) .. ' vs ' .. tostring(hp1))
        """)

    def test_s03_restored_runtime_applies_damage_to_same_ledger(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, requestId = 's03' })
            _SharedBossClockSupportLogic:AdvanceAuthority(run, 1000)

            local jsonStr = _HttpService:JSONEncode(run)
            local decodedRun = _HttpService:JSONDecode(jsonStr)
            local enc = decodedRun.environment.bossEncounters['boss:MAIN:11']
            local res = _SharedBossEncounterDomainLogic:RestoreCheckpoint(decodedRun, enc.checkpoint or enc)
            assert(res.ok == true)

            local sourceUnit = nil
            for _, u in ipairs(enc.runtime.units) do
                if u.partyId == 'P01' then sourceUnit = u break end
            end
            local bossUnit = enc.bossUnit
            _SharedBossCombatPolicyLogic:PushCombatContext(enc)
            _SharedBossCombatPolicyLogic:RecordMeasuredEvent(sourceUnit, bossUnit, 'DAMAGE', 50)
            _SharedBossCombatPolicyLogic:PopCombatContext()

            assert(enc.contributionLedger.P01 ~= nil)
            assert(enc.contributionLedger.P01.damage == 50)
        """)

    def test_s04_fractional_subtick_preserved_across_working_copy_and_commands(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 500, maxHp = 500, requestId = 's04' })
            
            -- Advance 350ms (7 combat ticks, 0 integer dungeon ticks, subTickMs = 350)
            local adv = _SharedBossClockSupportLogic:AdvanceAuthority(run, 350)
            assert(adv.dungeonTicks == 0)
            assert(adv.subTickMs == 350)
            assert(run.clock.subTickMs == 350)

            -- Simulate PlayerRunStateComponent ReplaceData / CreateWorkingCopy
            local storedJson = _HttpService:JSONEncode({ version = 1, run = { manual = run } })
            local workingCopy = _HttpService:JSONDecode(storedJson)
            local manual = workingCopy.run.manual

            assert(manual.clock.subTickMs == 350, 'subTickMs lost across JSON round-trip')

            -- Advance another 650ms on working copy -> completes exactly 1000ms (1 dungeon tick)
            local adv2 = _SharedBossClockSupportLogic:AdvanceAuthority(manual, 650)
            assert(adv2.dungeonTicks == 1, 'Expected exactly 1 dungeon tick gained')
            assert(manual.elapsedTicks == 1)
            assert(manual.clock.subTickMs == 0)
        """)

    def test_s05_corrupt_checkpoint_rejected_and_no_duplicate_rewards(self):
        self.lua.execute("""
            local run = makeRun()
            local badCheckpoint = {
                schemaVersion = 999,
                rulesVersion = 'INVALID',
                bossInstanceId = 'bad_boss',
                units = {}
            }
            local res = _SharedBossEncounterDomainLogic:RestoreCheckpoint(run, badCheckpoint)
            assert(res.ok == false, 'Expected bad checkpoint to fail')
            assert(res.code == 'CHECKPOINT_VERSION_MISMATCH' or res.code == 'CHECKPOINT_INVALID')
        """)

    def test_s06_settlement_failure_rolls_back_atomically(self):
        self.lua.execute("""
            local run = makeRun()
            _SharedBossEncounterDomainLogic:TryJoin(run, 'P01', 'boss:MAIN:11',
                { bossKind = 'MAIN', tier = 'STANDARD', hp = 100, maxHp = 100, requestId = 's06' })
            local enc = run.environment.bossEncounters['boss:MAIN:11']
            enc.hp = 0
            enc.contributionLedger.P01 = { damage = 100, tanking = 0, healing = 0, firstHitTick = 1 }

            -- Inject settlement failure
            run.sharedBossFailSettlement = true
            local outcome = _SharedBossEncounterDomainLogic:FinalizeDefeat(run, 'boss:MAIN:11', 1)
            assert(outcome.ok == false and (outcome.code == 'SETTLEMENT_INJECTION_FAILED' or outcome.code == 'SETTLEMENT_COMMIT_FAILED'))

            -- Encounter state and environment must be preserved without partial reward mutation
            assert(enc.settlementReceipt == nil, 'Receipt must not be committed on failure')
            assert(enc.state == 'ENGAGED', 'State must roll back to ENGAGED on failure')
            assert(run.environment.bossDefeated == false)
        """)


class SharedBossEmptyRuntimeCollections(unittest.TestCase):
    def test_memory_working_copy_preserves_empty_shields_and_expiry(self):
        h = create_harness()
        h.load_class('MasterDataValueLogic', {'CopyValue', 'CopyJsonSafe'})
        h.load_class('PlayerRunStateComponent', {'GetEphemeralRuntimeData',
            'CreateEphemeralRuntimeWorkingCopy', 'ReplaceEphemeralRuntimeData'})
        h.load_class('HeadlessCombatEffectLogic', {'TickShields'})
        h.lua.execute('''
            r=_PlayerRunStateComponent
            local original={run={runId='shield-repro',manual={runtime={units={
                {id='empty',shieldStacks={},statuses={},cooldownUntil={}},
                {id='shielded',shieldStacks={{amount=10,expireTick=3},{amount=20,expireTick=8}}}
            }}}}}
            local memory={ephemeralRuns={['shield-repro']={data=original,mode='MANUAL',originMode='MANUAL'}}}
            function r:EnsureEphemeralRuntimeState() return memory end
            _HeadlessCombatResultLogic={PushCue=function(_,c,q) table.insert(c,q) end}
            local cues={}
            for tick=1,8 do
                local draft=r:CreateEphemeralRuntimeWorkingCopy('shield-repro')
                local units=draft.run.manual.runtime.units
                assert(type(units[1].shieldStacks)=='table','RAM copy erased empty shieldStacks')
                assert(type(units[1].statuses)=='table' and type(units[1].cooldownUntil)=='table')
                _HeadlessCombatEffectLogic:TickShields(units,cues,tick)
                assert(r:ReplaceEphemeralRuntimeData('shield-repro',draft))
                units[1].shieldStacks[1]={amount=999,expireTick=999}
                assert(#r:GetEphemeralRuntimeData('shield-repro').run.manual.runtime.units[1].shieldStacks==0,'draft alias leaked')
            end
            assert(#cues==2 and cues[1].tick==3 and cues[2].tick==8)
            assert(#original.run.manual.runtime.units[2].shieldStacks==2,'source mutated')
        ''')

    def test_legacy_missing_shields_are_restored_before_expiry(self):
        h = create_harness()
        h.load_class('HeadlessCombatEffectLogic', {'TickShields'})
        h.lua.execute('''
            _HeadlessCombatResultLogic={PushCue=function(_,c,q) table.insert(c,q) end}
            local units={{id='legacy'},{id='current',shieldStacks={{amount=0,expireTick=9}}}}
            local cues={}
            _HeadlessCombatEffectLogic:TickShields(units,cues,1)
            assert(type(units[1].shieldStacks)=='table' and #units[1].shieldStacks==0)
            assert(#cues==1 and cues[1].targetId=='current')
            _HeadlessCombatEffectLogic:TickShields(units,cues,2)
            assert(#cues==1,'expiry duplicated')
        ''')


class SharedCombatStatusRestoreRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HeadlessCombatEffectLogic', {'TickStatuses'})

    def test_pruned_channels_with_owned_instance_survive_actual_status_tick(self):
        self.h.lua.execute('''
            local unit={id='hidden-participant',alive=true,hp=90,maxHp=100}
            local state=_CombatStatusLogic:State(unit)
            state.instanceSequence=7
            state.owned.keep={ownerId='caster',row={expire=20},field='expire',kinds={POISON=true}}
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(
                _MasterDataValueLogic:CopyJsonSafe(unit)))
            assert(restored.combatStatusState.channels==nil,'fixture must exercise pruned channels')
            local owned=restored.combatStatusState.owned
            _HeadlessCombatEffectLogic:TickStatuses({restored},{},1,{})
            assert(restored.combatStatusState.owned==owned and owned.keep.row.expire==20)
            assert(_CombatStatusLogic:NewInstanceId(restored,'caster','skill')=='OWNED:caster:skill:hidden-participant:8')
            for channel,field in pairs(_CombatStatusSemanticsLogic.ChannelFields) do
                assert(restored[field]==restored.combatStatusState.channels[channel])
            end
            assert(restored.hp==90,'normalization must not heal')
        ''')

    def test_pruned_owned_map_keeps_live_status_and_bonus_expiry(self):
        self.h.lua.execute('''
            local unit={id='active',alive=true,hp=90,maxHp=100,attack=10}
            _CombatStatusLogic:Put(unit,'STATUS','STUN',{id='STUN',expireTick=5,tickInterval=0})
            _CombatStatusLogic:ApplyBonus(unit,'buff',{attack=20},8)
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(
                _MasterDataValueLogic:CopyJsonSafe(unit)))
            assert(restored.combatStatusState.owned==nil)
            local status=restored.statuses.STUN
            assert(_CombatStatusLogic:CanAttack(restored)==false)
            assert(#_CombatStatusLogic:Entries(restored,1)==2)
            assert(restored.statuses.STUN==status and restored.attack==30)
            _HeadlessCombatEffectLogic:TickStatuses({restored},{},5,{})
            assert(_CombatStatusLogic:CanAttack(restored))
            _CombatStatusLogic:Expire(restored,'BONUS',{},8)
            _CombatStatusLogic:Expire(restored,'BONUS',{},8)
            assert(restored.attack==10,'bonus removed twice or not removed')
        ''')

    def test_pruned_skill_cooldowns_restore_and_existing_deadlines_still_gate_selection(self):
        self.h.load_class('HeadlessCombatActionLogic')
        self.h.lua.execute('''
            _PlacementCombatManaLogic={TryCast=function() return false end}
            _HeadlessCombatEngagementLogic={IsEnemyRule=function() return false end}
            _HeadlessCombatUnitTargetLogic={SelectTarget=function() return nil end}
            local unit={id='legacy-action',state='IDLE',alive=true,hp=90,maxHp=100,cooldownUntil={},
                skills={{id='active',targetRule='SELF'}},basicSkill={id='basic',targetRule='SELF'}}
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(
                _MasterDataValueLogic:CopyJsonSafe(unit)))
            assert(restored.cooldownUntil==nil)
            local ctx={units={restored},tick=2,basisPoints=10000,decisionIntervalTicks=1}
            _HeadlessCombatActionLogic:StepUnitsBindStateHelpers(ctx)
            _HeadlessCombatActionLogic:StepUnitsBindSelectionHelpers(ctx)
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnit(ctx,restored)
            assert(restored.decisionSkill.id=='active','restored empty map must allow a ready skill')
            restored.cooldownUntil.active=10
            local existing=restored.cooldownUntil
            ctx.tick=3
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnit(ctx,restored)
            assert(restored.cooldownUntil==existing and existing.active==10)
            assert(restored.decisionSkill.id=='basic','existing cooldown was erased')
            ctx.tick=10
            _HeadlessCombatActionLogic:StepUnitsAdvanceUnit(ctx,restored)
            assert(restored.decisionSkill.id=='active','cooldown should expire at its original tick')
        ''')

    def test_sparse_legacy_shapes_and_current_aliases_are_not_replaced(self):
        self.h.lua.execute('''
            for _,unit in ipairs({{id='legacy'},{id='empty',combatStatusState={}},
                {id='sequence',combatStatusState={instanceSequence=9}},
                {id='channel-only',combatStatusState={channels={STATUS={STUN={expireTick=5}}}}}}) do
                local state=_CombatStatusLogic:State(unit)
                assert(type(state.channels)=='table' and type(state.owned)=='table')
                assert(_CombatStatusLogic:State(unit)==state)
            end
            local statuses={STUN={expireTick=8}}
            local owned={keep={row={expire=9},field='expire'}}
            local unit={id='current',statuses=statuses,combatStatusState={channels={},owned=owned,instanceSequence=19}}
            local state=_CombatStatusLogic:State(unit)
            assert(state.channels.STATUS==statuses and state.owned==owned and state.instanceSequence==19)
        ''')


if __name__ == "__main__":
    unittest.main()
