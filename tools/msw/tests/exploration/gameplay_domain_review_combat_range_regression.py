"""Targeted Combat regressions found by the gameplay domain review.

Executes authored mLua method bodies through mlua_test_harness; this is not a
substitute for Maker compilation.
"""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class GameplayDomainReviewCombatRangeRegression(unittest.TestCase):
    def test_legal_equipped_range_effect_is_not_rejected_as_melee_only(self):
        h = create_harness()
        h.load_class("CombatColliderLogic", {"IsTargetInAttackBox"})
        h.load_class("HeadlessCombatEffectLogic", {"ApplyEffect"})
        h.lua.execute("""
            _CombatRuntimeCatalogLogic = {GetInteger=function(self, key)
                if key == 'MAX_EFFECT_DEPTH' then return 8 end
                if key == 'BASIS_POINTS' then return 10000 end
                return 1
            end}
            local source = {id='C02', team='PARTY', alive=true, cell=19,
                gridQ=0, gridR=0, rangeCells=2}
            local target = {id='M01', team='MONSTER', alive=true, cell=21,
                gridQ=2, gridR=0}
            assert(_CombatColliderLogic:IsTargetInAttackBox(source, target, {}) == true,
                'production collider must accept an enemy at the equipped two-cell range')

            local applications = 0
            _HeadlessCombatEffectLogic.ApplyDamageKindEffect = function(self, actualSource, actualTarget)
                assert(actualSource == source and actualTarget == target)
                applications = applications + 1
            end
            _HeadlessCombatEffectLogic:ApplyEffect({source=source, target=target,
                effect={kind='DAMAGE'}, units={source,target}, projectiles={}, cues={},
                tick=1, rng={}, coverage={}, depth=0})
            assert(applications == 1,
                'legal ranged target was discarded before its authored effect executed')

            source.rangeCells = 1
            _HeadlessCombatEffectLogic:ApplyEffect({source=source, target=target,
                effect={kind='DAMAGE'}, units={source,target}, projectiles={}, cues={},
                tick=2, rng={}, coverage={}, depth=0})
            assert(applications == 1,
                'effect guard must still reject enemies outside the equipped range')
        """)

    def test_action_terminal_state_is_resolved_before_next_tick_effects(self):
        h = create_harness()
        h.load_class("HeadlessCombatResultLogic")
        h.load_class("HeadlessCombatLogic", {"RunBattleTickLoop", "FindNextRelevantBattleTick", "IsBattleActionStepDue"})
        h.lua.execute("""
            _HeadlessCombatLogic.NormalMaxTicks = 20
            _HeadlessCombatLogic.BossMaxTicks = 20
            _CombatRuntimeCatalogLogic = {
                GetInteger=function(self, key)
                    if key == 'MAX_CUES' then return 1000 end
                    if key == 'CUE_CRITICAL_RESERVE' then return 10 end
                    if key == 'EMIT_EVIDENCE_CUES' then return 0 end
                    if key == 'MOVEMENT_CUE_INTERVAL_TICKS' then return 1 end
                    return 1
                end,
                GetString=function() return 'MONSTER' end,
            }
            _CombatSpatialCatalogLogic = { GetDeploymentRules=function() return authoredCombatDeployment end,GetInteger=function() return 1 end}

            local function unit(id, team)
                return {id=id, team=team, alive=true, hp=1, state='IDLE',
                    nextDecisionTick=1, nextActionTick=1, statuses={}, shieldStacks={}, uniqueTimedBonuses={}}
            end

            local function runCase(step)
                local party = unit('P', 'PARTY')
                local monster = unit('M', 'MONSTER')
                local stepCalls = 0
                _HeadlessCombatEffectLogic = {AdvanceTick=function(self, units, projectiles, cues, tick)
                    if step == 'PARTY_KILL_THEN_DOT' and tick == 2 then units[1].hp = 0 end
                end}
                _HeadlessCombatActionLogic = {StepUnits=function(self, units, all, projectiles, cues, tick)
                    stepCalls = stepCalls + 1
                    if step == 'PARTY_KILL_THEN_DOT' and tick == 1 then
                        units[2].hp = 0
                        units[1].state = 'RECOVERY'
                        units[1].stateUntil = 10
                        units[1].statuses.POISON = {id='POISON', tickInterval=1, nextTick=2, expireTick=3}
                    elseif step == 'MONSTER_KILL' and tick == 1 then
                        units[1].hp = 0
                    elseif step == 'CONTINUE_THEN_PARTY_KILL' then
                        if tick == 1 then
                            units[1].nextDecisionTick, units[1].nextActionTick = 2, 2
                            units[2].nextDecisionTick, units[2].nextActionTick = 2, 2
                        elseif tick == 2 then
                            units[2].hp = 0
                        end
                    elseif step == 'SIMULTANEOUS' and tick == 1 then
                        units[1].hp, units[2].hp = 0, 0
                    end
                end}
                local outcome = _HeadlessCombatLogic:RunBattleTickLoop({units={party, monster}, cues={},
                    projectiles={}, coverage={}, rng={state=1, drawIndex=0}, encounter={kind='NORMAL'}})
                return outcome, party, monster, stepCalls
            end

            local outcome, party, monster = runCase('PARTY_KILL_THEN_DOT')
            assert(outcome.winner == 'PARTY' and outcome.endTick == 1,
                'last enemy death must finish on the action tick before next-tick DOT')
            assert(party.alive == true and monster.alive == false,
                'effects scheduled after the terminal action must not execute')

            outcome = runCase('MONSTER_KILL')
            assert(outcome.winner == 'MONSTER' and outcome.endTick == 1,
                'enemy action kill must finish on the same tick')

            local continueOutcome, _, _, stepCalls = runCase('CONTINUE_THEN_PARTY_KILL')
            assert(stepCalls == 2 and continueOutcome.winner == 'PARTY' and continueOutcome.endTick == 2,
                'both-alive action tick must continue to the next scheduled action')

            outcome = runCase('SIMULTANEOUS')
            assert(outcome.winner == 'MONSTER' and outcome.endTick == 1,
                'simultaneous death must preserve the existing MONSTER tie policy')
        """)


class GameplayDomainReviewCombatLivenessRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in (
            "HeadlessCombatActionLogic", "HeadlessCombatEffectLogic", "HeadlessCombatResultLogic",
            "PlacementCombatGridLogic", "CombatColliderLogic", "HeadlessCombatTargetSelectionLogic",
            "HeadlessCombatDamageResolutionLogic", "HeadlessCombatVitalEffectLogic", "HeadlessCombatHitPipelineLogic",
            "CombatFormulaLogic", "CombatElementKeyLogic", "PlacementCombatManaLogic",
            "CombatManaStateLogic", "UniqueSkillEffectPolicyLogic", "UniqueSkillEvolutionRuntimeDomainLogic",
            "FixedPointMathLogic", "UniqueSkillEvolutionCombatLogic", "MonsterSkillCombatLogic", "MonsterSkillPassiveLogic",
        ):
            self.h.load_class(name)
        self.h.load_class("HeadlessCombatUnitTargetLogic", {"GetUnitById", "PickByRule"})
        self.h.load_class("SkillDefinitionCatalogLogic", {"HasNormalizedTag"})
        self.h.load_class("HeadlessCombatLogic", {
            "RunBattleTickLoop", "IsBattleActionStepDue", "FindNextRelevantBattleTick",
        })
        # Catalog access is a host port. Actions, formulas, evolution hooks and death handling
        # use authored code, including hooks called for units without an evolution state.
        catalogs = Path(__file__).resolve().parents[4] / "RootDesk/MyDesk/Data/Catalogs"
        with (catalogs / "CombatFormulaData.csv").open(encoding="utf-8-sig", newline="") as data:
            formulas = {row["ruleId"]: int(row["numberValue"]) for row in csv.DictReader(data)}
        for name, filename, column, method in (
            ("CombatRuntimeCatalogLogic", "CombatRuntimeRuleData.csv", "integerValue", "GetInteger"),
            ("CombatSpatialCatalogLogic", "CombatSpatialRuleData.csv", "value", "GetInteger"),
            ("CombatDefinitionRepositoryLogic", "CombatFormulaData.csv", "numberValue", "GetCombatInteger"),
        ):
            with (catalogs / filename).open(encoding="utf-8-sig", newline="") as data:
                values = {row["ruleId"]: int(row[column]) for row in csv.DictReader(data) if row[column]}
            if name == "CombatRuntimeCatalogLogic":
                # Runtime access also merges definition integers; never substitute arbitrary fallback values.
                values.update(formulas)
            self.lua.globals()["_" + name] = self.lua.table_from({
                method: lambda _, key, data=values: data[key],
            })
        self.lua.execute("""
            _CombatSpatialCatalogLogic.GetDeploymentRules=function() return authoredCombatDeployment end
            function makeUnit(id, team, cell, index, hp)
                local point = _PlacementCombatGridLogic:Cell(cell)
                local basic = {id='BASIC', targetRule='NEAREST', cooldownTicks=20,
                    windupTicks=1, recoveryTicks=1, tags={},
                    effect={kind='DAMAGE', damageType='PHYSICAL', coefficientBp=10000}}
                return {id=id, team=team, cell=cell, gridQ=point.q, gridR=point.r,
                    rangeCells=1, rangeMilli=1000, positionMilli=math.floor(point.x*10), stableIndex=index,
                    alive=true, hp=hp, maxHp=hp, attack=100, magic=100, criticalBp=0, dodgeBp=0,
                    accuracyBp=0, physicalReductionBp=0, magicReductionBp=0, threat=0,
                    statuses={}, shieldStacks={}, modifiers={}, stats={}, basicSkill=basic, pendingSkill=basic,
                    state='WINDUP', stateUntil=1, cooldownUntil={}, nextActionTick=1, nextDecisionTick=1,
                    maxMp=0, mp=0, hitIFrameTicks=0, speedPerTick=1}
            end
            function setupDuel(team, hp)
                first = makeUnit('FIRST', team, 19, 1, hp)
                second = makeUnit('SECOND', team=='PARTY' and 'MONSTER' or 'PARTY', 20, 2, hp)
                first.pendingTargetId = second.id
                second.pendingTargetId = first.id
                units, cues, projectiles, rng, coverage = {first,second}, {}, {}, {state=123,drawIndex=0}, {}
                _HeadlessCombatResultLogic:ResetCueBudget()
            end
            function stepDuel()
                _HeadlessCombatActionLogic:StepUnits(units, units, projectiles, cues, 1, rng, coverage)
                winner = _HeadlessCombatResultLogic:EvaluateWinner(units, cues, 1)
            end
        """)

    def cues_of_type(self, kind):
        return [cue for _, cue in self.lua.globals().cues.items() if cue["type"] == kind]

    def test_lethal_action_prevents_later_dead_counterattack_for_both_teams(self):
        for team in ("PARTY", "MONSTER"):
            with self.subTest(first_team=team):
                self.lua.globals().setupDuel(team, 1)
                self.lua.execute("stepDuel()")
                self.assertEqual(1, self.lua.globals().first.hp)
                self.assertEqual(0, self.lua.globals().second.hp)
                self.assertEqual(team, self.lua.globals().winner)
                self.assertEqual(["FIRST"], [cue["sourceId"] for cue in self.cues_of_type("DAMAGE")])
                self.assertEqual(["SECOND"], [cue["unitId"] for cue in self.cues_of_type("DEATH")])

    def test_surviving_later_unit_still_resolves_its_attack(self):
        self.lua.globals().setupDuel("PARTY", 1000)
        self.lua.execute("stepDuel()")
        for unit in (self.lua.globals().first, self.lua.globals().second):
            self.assertGreater(unit.hp, 0)
            self.assertLess(unit.hp, 1000)
        self.assertEqual("TIMEOUT", self.lua.globals().winner)
        self.assertEqual(["FIRST", "SECOND"], [cue["sourceId"] for cue in self.cues_of_type("DAMAGE")])
        self.assertEqual([], self.cues_of_type("DEATH"))

    def test_zero_hp_actor_cannot_attack_and_death_is_emitted_once(self):
        self.lua.globals().setupDuel("PARTY", 1000)
        self.lua.execute("""
            first.hp = 0
            _HeadlessCombatActionLogic:StepUnits({first}, units, projectiles, cues, 1, rng, coverage)
            _HeadlessCombatResultLogic:EvaluateWinner(units, cues, 1)
            _HeadlessCombatResultLogic:EvaluateWinner(units, cues, 1)
        """)
        self.assertEqual(1000, self.lua.globals().second.hp)
        self.assertEqual([], self.cues_of_type("DAMAGE"))
        self.assertEqual(["FIRST"], [cue["unitId"] for cue in self.cues_of_type("DEATH")])

    def test_authored_tick_loop_finishes_with_the_living_attacker(self):
        for team in ("PARTY", "MONSTER"):
            with self.subTest(first_team=team):
                self.lua.globals().setupDuel(team, 1)
                self.lua.execute("""
                    local battle = _HeadlessCombatLogic
                    battle.NormalMaxTicks = _CombatRuntimeCatalogLogic:GetInteger('NORMAL_MAX_TICKS')
                    battle.BossMaxTicks = _CombatRuntimeCatalogLogic:GetInteger('BOSS_MAX_TICKS')
                    outcome = battle:RunBattleTickLoop({units=units, cues=cues, projectiles=projectiles,
                        rng=rng, coverage=coverage, encounter={kind='NORMAL'}})
                """)
                self.assertEqual(team, self.lua.globals().outcome.winner)
                self.assertEqual(1, self.lua.globals().outcome.endTick)
                self.assertEqual(1, self.lua.globals().first.hp)
                self.assertEqual(["SECOND"], [cue["unitId"] for cue in self.cues_of_type("DEATH")])
                self.assertEqual([team], [cue["winner"] for cue in self.cues_of_type("END")])

    def test_true_simultaneous_death_preserves_monster_tie_policy(self):
        self.lua.globals().setupDuel("PARTY", 1)
        self.lua.execute("first.hp = 0; second.hp = 0; stepDuel()")
        self.assertEqual("MONSTER", self.lua.globals().winner)
        self.assertEqual([], self.cues_of_type("DAMAGE"))
        self.assertEqual(["FIRST", "SECOND"], [cue["unitId"] for cue in self.cues_of_type("DEATH")])


if __name__ == "__main__":
    unittest.main(verbosity=2)
