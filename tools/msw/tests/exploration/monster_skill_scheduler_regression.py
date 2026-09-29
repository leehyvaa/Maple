"""Monster time events must wake the authored battle loop.

Direct Tick coverage does not prove the skipping scheduler visits those ticks.
Catalog casts, formulas and RunBattleTickLoop are production Lua. The integer-tick
reference calls the same AdvanceTick; it does not reimplement damage.
"""
from __future__ import annotations

import csv
import json
import unittest
from pathlib import Path

import combat_evolution_deadline_regression as evolution_tests


ROOT = Path(__file__).resolve().parents[4]


class MonsterSkillSchedulerRegression(unittest.TestCase):
    def setUp(self):
        evolution_tests.CombatEvolutionDeadlineRegression.setUp(self)
        self.h.load_class("MonsterSkillCatalogLogic")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            runtime = {row["ruleId"]: int(row["integerValue"])
                       for row in csv.DictReader(stream) if row["valueType"] == "INTEGER"}
        # Independent oracle: authored milliseconds, not the Ticks implementation under test.
        self.one_second_ticks = (runtime["MILLISECONDS_PER_SECOND"] + runtime["STEP_MS"] - 1) // runtime["STEP_MS"]
        tables = {}

        def data_table(_, name):
            if name not in tables:
                path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / f"{name}.csv"
                if not path.exists():
                    return None
                with path.open(encoding="utf-8-sig", newline="") as stream:
                    tables[name] = list(csv.DictReader(stream))
                if name == 'MonsterSkillData':
                    # Keep legacy scheduled effects covered; v2 jobs are tested separately.
                    frozen = json.loads((ROOT / 'tools/msw/fixtures/monster_skill_v1_effects.json').read_text(encoding='utf-8'))
                    tables[name] = [{**r, **frozen.get(r['skillId'], {})} for r in tables[name]]
            rows = tables[name]
            return self.lua.table_from({
                "GetRowCount": lambda _, count=len(rows): count,
                "GetCell": lambda _, index, key, rows=rows: rows[index - 1].get(key, ""),
            })

        self.lua.globals()._DataService = self.lua.table_from({"GetTable": data_table})
        self.lua.execute("""
            _MonsterSkillCatalogLogic.IsServer = function() return false end
            assert(_MonsterSkillCatalogLogic:EnsureLoaded())

            function lockCheckpoint(window)
                _HeadlessCombatLogic.NormalMaxTicks = window
                for _, unit in ipairs(units) do
                    unit.state = 'STUNNED'
                    unit.statuses = unit.statuses or {}
                    unit.statuses.STUN = {id='STUN', expireTick=window + 1, tickInterval=0,
                        nextTick=window + 1, amount=0, sourceId='checkpoint'}
                    unit.evolution = nil
                    unit.evolutions = nil
                    unit.shieldStacks = {}
                    unit.nextPassiveHealTick = nil
                    unit.uniqueTimedBonuses = nil
                end
            end

            function freshDuel(hp)
                setupDuel('PARTY', hp or 10000)
                visitedTicks = {}
                first.monsterDots, second.monsterDots = {}, {}
                first.monsterPassives, second.monsterPassives = {}, {}
                first.monsterHealReductionBp, second.monsterHealReductionBp = 0, 0
                first.monsterHealReductionUntil, second.monsterHealReductionUntil = 0, 0
            end

            function runWindow(window, everyTick)
                visitedTicks = {}
                if everyTick then
                    for tick=1,window do
                        _HeadlessCombatEffectLogic:AdvanceTick(units, projectiles, cues, tick, rng, coverage)
                        _HeadlessCombatResultLogic:EvaluateWinner(units, cues, tick)
                    end
                    return 'INTEGER'
                end
                local outcome = _HeadlessCombatLogic:RunBattleTickLoop({units=units, projectiles=projectiles,
                    cues=cues, rng=rng, coverage=coverage, encounter={kind='NORMAL'}})
                return outcome.winner
            end

            function dotCount(unit)
                local count = 0
                for _ in pairs(unit.monsterDots or {}) do count = count + 1 end
                return count
            end

            function observation()
                local events = {}
                for _, cue in ipairs(cues) do
                    if cue.type == 'DAMAGE' or cue.type == 'HEAL' or cue.type == 'MISS' or cue.type == 'DEATH' then
                        table.insert(events, {type=cue.type, tick=cue.tick, amount=cue.amount or 0,
                            sourceId=cue.sourceId, targetId=cue.targetId or cue.unitId})
                    end
                end
                return _HttpService:JSONEncode({
                    firstHp=first.hp, secondHp=second.hp, dots=dotCount(second),
                    healReduction=second.monsterHealReductionBp or 0,
                    draw=rng.drawIndex, events=events,
                    winner=_HeadlessCombatResultLogic:EvaluateWinner(units, cues, _HeadlessCombatLogic.NormalMaxTicks)
                })
            end

            function visitList()
                local values = {}
                for _, tick in ipairs(visitedTicks) do table.insert(values, tick) end
                return _HttpService:JSONEncode(values)
            end

            function passiveFromCatalog(skillId)
                local rule = _MonsterSkillCatalogLogic:Get(skillId)
                assert(rule ~= nil, skillId)
                return {id=rule.skillId, p=_MasterDataValueLogic:CopyValue(rule.parameters),
                    ready=0, used=false, stored=0}
            end
        """)

    def visits(self):
        return json.loads(self.lua.globals().visitList())

    def run_prepared(self, prepare, window):
        self.lua.execute(prepare)
        self.lua.globals().runWindow(window, False)
        skipped_visits = self.visits()
        skipped = json.loads(self.lua.globals().observation())
        self.lua.execute(prepare)
        self.lua.globals().runWindow(window, True)
        reference = json.loads(self.lua.globals().observation())
        return skipped, skipped_visits, reference

    def test_dot_deadline_is_not_skipped_and_matches_integer_ticks(self):
        window = 11 + 2 * self.one_second_ticks + 9
        self.lua.globals().dotObservationWindow = window
        self.lua.execute("""
            freshDuel(10000)
            local step = _MonsterSkillCombatLogic:Ticks(1)
            second.monsterDots.burn = {sourceId=first.id, skillId='synthetic-dot', coefficientBp=2000,
                nextTick=11, expireTick=11 + step * 2}
            lockCheckpoint(dotObservationWindow)
            scheduled = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, dotObservationWindow, 5)
            beforeNext, beforeHp, beforeDraw = second.monsterDots.burn.nextTick, second.hp, rng.drawIndex
            again = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, dotObservationWindow, 5)
            assert(second.monsterDots.burn.nextTick == beforeNext)
            assert(second.hp == beforeHp and rng.drawIndex == beforeDraw)
            assert(again == scheduled)
            assert(first.evolution == nil and second.evolution == nil)
        """)
        self.assertLessEqual(self.lua.globals().scheduled, 11)
        prepare = """
            freshDuel(10000)
            local step = _MonsterSkillCombatLogic:Ticks(1)
            second.monsterDots.burn = {sourceId=first.id, skillId='synthetic-dot', coefficientBp=2000,
                nextTick=11, expireTick=11 + step * 2}
            lockCheckpoint(dotObservationWindow)
        """
        skipped, skipped_visits, reference = self.run_prepared(prepare, window)
        self.assertEqual(skipped, reference)
        damage_ticks = [event["tick"] for event in skipped["events"] if event["type"] == "DAMAGE"]
        expected_ticks = [11 + pulse * self.one_second_ticks for pulse in range(3)]
        self.assertEqual(damage_ticks, expected_ticks)
        self.assertEqual(skipped["dots"], 0)
        self.assertLess(skipped["secondHp"], 10000)
        self.assertEqual(skipped_visits, [1, *expected_ticks])
        self.assertLess(len(skipped_visits), 20)

    def test_last_dot_pulse_on_the_expire_tick_is_applied_once(self):
        self.lua.execute("""
            freshDuel(10000)
            second.monsterDots.burn = {sourceId=first.id, skillId='synthetic-dot', coefficientBp=2000,
                nextTick=31, expireTick=31}
            lockCheckpoint(40)
        """)
        skipped, skipped_visits, reference = self.run_prepared("""
            freshDuel(10000)
            second.monsterDots.burn = {sourceId=first.id, skillId='synthetic-dot', coefficientBp=2000,
                nextTick=31, expireTick=31}
            lockCheckpoint(40)
        """, 40)
        self.assertEqual(skipped, reference)
        self.assertEqual([event["tick"] for event in skipped["events"] if event["type"] == "DAMAGE"], [31])
        self.assertEqual(skipped["dots"], 0)
        self.assertEqual(skipped_visits, [1, 31])

    def test_catalog_cast_registers_the_authored_dot_deadline(self):
        self.lua.execute("""
            freshDuel(10000)
            local rule = _MonsterSkillCatalogLogic:Get('skill_monster_mon_fire_boar')
            assert(rule.parameters.dotBp > 0 and rule.parameters.dotSec > 0)
            local effect = {kind='MONSTER_STRIKE', skillId=rule.skillId,
                parameters=_MasterDataValueLogic:CopyValue(rule.parameters)}
            first.resolvingSkill = {id=rule.skillId}
            _MonsterSkillCombatLogic:Strike({source=first, target=second, effect=effect,
                units=units, cues=cues, tick=5, rng=rng})
            local dot = second.monsterDots[first.id .. ':' .. rule.skillId]
            assert(dot ~= nil)
            assert(dot.nextTick == 5 + _MonsterSkillCombatLogic:Ticks(1))
            assert(dot.expireTick == 5 + _MonsterSkillCombatLogic:Ticks(rule.parameters.dotSec))
            local frozenNext, frozenExpire = dot.nextTick, dot.expireTick
            lockCheckpoint(80)
            scheduled = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 5, 80, 5)
            assert(dot.nextTick == frozenNext and dot.expireTick == frozenExpire)
            assert(scheduled == frozenNext)
            assert(second.evolution == nil)
        """)
        self.assertEqual(self.lua.globals().scheduled, 5 + self.one_second_ticks)

    def test_unrelated_units_keep_the_previous_skip(self):
        self.lua.execute("""
            freshDuel(10000)
            lockCheckpoint(40)
            scheduled = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, 40, 5)
        """)
        self.assertEqual(self.lua.globals().scheduled, 41)
        self.lua.globals().runWindow(40, False)
        self.assertEqual(self.visits(), [1])

    def test_low_guard_wakes_on_its_ready_tick_only_while_the_threshold_holds(self):
        self.lua.execute("""
            freshDuel(10000)
            second.hp = 3500
            local passive = passiveFromCatalog('skill_monster_mon_ruins_dark_leatty')
            assert(passive.p.passive == 'LOW_GUARD')
            passive.ready = 20
            second.monsterPassives = {passive}
            lockCheckpoint(70)
        """)
        self.lua.globals().runWindow(70, False)
        self.assertIn(20, self.visits())
        self.assertLess(len(self.visits()), 8)
        self.assertNotEqual(self.visits(), list(range(1, 71)))
        self.lua.execute("""
            freshDuel(10000)
            second.hp = 3500
            local passive = passiveFromCatalog('skill_monster_mon_ruins_dark_leatty')
            passive.ready = 20
            second.monsterPassives = {passive}
            lockCheckpoint(70)
        """)
        self.lua.globals().runWindow(70, True)
        self.assertGreater(json.loads(self.lua.globals().observation())["secondHp"], 0)
        self.lua.execute("""
            freshDuel(10000)
            local passive = passiveFromCatalog('skill_monster_mon_ruins_dark_leatty')
            passive.ready = 0
            second.monsterPassives = {passive}
            lockCheckpoint(40)
        """)
        self.lua.globals().runWindow(40, False)
        self.assertEqual(self.visits(), [1])

    def test_one_shot_low_heal_waits_for_threshold_and_does_not_poll(self):
        self.lua.execute("""
            freshDuel(10000)
            second.hp = 3500
            local passive = passiveFromCatalog('skill_monster_mon_fire_pyrope')
            assert(passive.p.passive == 'LOW_HEAL')
            passive.ready = 25
            second.monsterPassives = {passive}
            lockCheckpoint(40)
        """)
        healed, visits, reference = self.run_prepared("""
            freshDuel(10000)
            second.hp = 3500
            local passive = passiveFromCatalog('skill_monster_mon_fire_pyrope')
            assert(passive.p.passive == 'LOW_HEAL')
            passive.ready = 25
            second.monsterPassives = {passive}
            lockCheckpoint(40)
        """, 40)
        self.assertEqual(healed, reference)
        self.assertGreater(healed["secondHp"], 3500)
        self.assertIn(25, visits)
        self.assertLess(len(visits), 8)
        self.lua.execute("""
            freshDuel(10000)
            local passive = passiveFromCatalog('skill_monster_mon_fire_pyrope')
            passive.ready = 0
            second.monsterPassives = {passive}
            lockCheckpoint(40)
        """)
        self.lua.globals().runWindow(40, False)
        idle = json.loads(self.lua.globals().observation())
        self.assertEqual(idle["secondHp"], 10000)
        self.assertEqual(self.visits(), [1])

    def test_heal_reduction_expiry_is_visited_before_later_healing(self):
        self.lua.execute("""
            freshDuel(8000)
            local rule = _MonsterSkillCatalogLogic:Get('skill_monster_mon_zombie_lupin')
            assert(rule.parameters.healReductionBp == 3000)
            second.monsterHealReductionBp = rule.parameters.healReductionBp
            second.monsterHealReductionUntil = 15
            second.hp = 4000
            lockCheckpoint(40)
            scheduledHeal = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, 40, 5)
        """)
        self.assertLessEqual(self.lua.globals().scheduledHeal, 15)
        skipped, skipped_visits, reference = self.run_prepared("""
            freshDuel(8000)
            second.monsterHealReductionBp = 3000
            second.monsterHealReductionUntil = 15
            second.hp = 4000
            lockCheckpoint(40)
        """, 40)
        self.assertIn(15, skipped_visits)
        self.assertEqual(skipped["healReduction"], 0)
        self.assertEqual(reference["healReduction"], 0)
        self.lua.execute("""
            freshDuel(8000)
            second.monsterHealReductionBp = 3000
            second.monsterHealReductionUntil = 15
            second.hp = 4000
            lockCheckpoint(40)
            runWindow(40, false)
            local before = second.hp
            _HeadlessCombatEffectLogic:ApplyHealKindEffect(first, second,
                {kind='HEAL', baseHeal=1000, coefficientBp=10000, intScale=0}, units, cues, 40, 10000)
            skippedHeal = second.hp - before
        """)
        skipped_gain = self.lua.globals().skippedHeal
        self.lua.execute("""
            freshDuel(8000)
            second.monsterHealReductionBp = 3000
            second.monsterHealReductionUntil = 15
            second.hp = 4000
            lockCheckpoint(40)
            runWindow(40, true)
            local before = second.hp
            _HeadlessCombatEffectLogic:ApplyHealKindEffect(first, second,
                {kind='HEAL', baseHeal=1000, coefficientBp=10000, intScale=0}, units, cues, 40, 10000)
            referenceHeal = second.hp - before
        """)
        self.assertEqual(skipped_gain, self.lua.globals().referenceHeal)
        self.assertGreater(skipped_gain, 900)

    def test_threshold_transition_wakes_once_and_hit_timers_do_not_poll(self):
        self.lua.execute("""
            freshDuel(10000)
            local passive = passiveFromCatalog('skill_monster_mon_coolie_zombie')
            assert(passive.p.passive == 'LOW_SLOW_RESIST')
            passive.thresholdActive = false
            second.monsterPassives = {passive}
            lockCheckpoint(40)
            runWindow(40, false)
            fullVisits = visitList()
            second.hp = 1000
            transition = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, 40, 5)
            second.monsterPassives[1].thresholdActive = true
            settled = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, 40, 5)
            freshDuel(10000)
            second.monsterControlUntil = 8
            second.monsterChaseUntil = 8
            second.monsterPassives = {
                {id='melee', p={passive='MELEE_GUARD', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1}, ready=0, used=false, stored=0},
                {id='store', p={passive='STORE', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1}, ready=0, used=false, stored=0},
                {id='curse', p={passive='CURSE', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1, statusSec=1}, ready=0, used=false, stored=0},
                {id='heavy', p={passive='HEAVY_SHIELD', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1}, ready=0, used=false, stored=0},
                {id='chase', p={passive='CHASE', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1}, ready=0, used=false, stored=0},
                {id='support', p={passive='SUPPORT_SHIELD', thresholdBp=3500, intervalSec=1, valueBp=1000, durationSec=1, shieldBp=100}, ready=0, used=false, stored=0}
            }
            lockCheckpoint(40)
            runWindow(40, false)
            idleVisits = visitList()
        """)
        self.assertEqual(json.loads(self.lua.globals().fullVisits), [1])
        self.assertEqual(self.lua.globals().transition, 2)
        self.assertEqual(self.lua.globals().settled, 41)
        self.assertEqual(json.loads(self.lua.globals().idleVisits), [1])

    def test_start_guard_is_consumed_on_the_next_tick_without_polling(self):
        self.lua.execute("""
            freshDuel(10000)
            lockCheckpoint(40)
            runWindow(40, false)
            local passive = passiveFromCatalog('skill_monster_mon_forest_mix_golem')
            assert(passive.p.passive == 'START_GUARD' and passive.used == false)
            second.monsterPassives = {passive}
            scheduled = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 1, 40, 5)
            _HeadlessCombatEffectLogic:AdvanceTick(units, projectiles, cues, 2, rng, coverage)
            consumed = second.monsterPassives[1].used == true
            after = _HeadlessCombatLogic:FindNextRelevantBattleTick(units, projectiles, 2, 40, 5)
        """)
        self.assertEqual(self.lua.globals().scheduled, 2)
        self.assertTrue(self.lua.globals().consumed)
        self.assertGreater(self.lua.globals().after, 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
