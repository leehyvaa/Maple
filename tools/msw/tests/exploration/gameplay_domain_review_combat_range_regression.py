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
    def test_character_teams_chase_to_the_selected_mana_skill_range(self):
        h = create_harness()
        h.load_class('PlacementCombatGridLogic')
        h.load_class('HeadlessCombatEngagementLogic')
        h.load_class('HeadlessCombatActionLogic', {'StepUnitsBindSelectionHelpers', 'StepUnitsAdvanceUnitHandleDecision'})
        h.load_class('PlacementCombatManaLogic', {'TryCast'})
        h.load_class('CombatColliderLogic')
        h.lua.execute("""
            local grid=_PlacementCombatGridLogic
            -- Composition hook port: this case has no voluntary-move passive effects.
            grid:RegisterMoveEffectPort(function()end)
            for _,team in ipairs({'PARTY','MONSTER'})do
                for _,ranges in ipairs({{4,1},{1,4},{3,3}})do
                    local p=grid:Cell(team=='PARTY' and 17 or 24)
                    local q=grid:Cell(team=='PARTY' and 24 or 17)
                    local basic={id='BASIC',targetRule='NEAREST',effect={kind='DAMAGE'},tags={}}
                    local skill={id='SHORT_OR_LONG_SKILL',targetRule='NEAREST',windupTicks=1,recoveryTicks=1,
                        cooldownTicks=20,tags={},effect={kind='MONSTER_STRIKE',parameters={v2={range=ranges[2]}}}}
                    local source={id='SOURCE',team=team,isRivalCharacter=team=='MONSTER',alive=true,hp=100,maxHp=100,
                        cell=p.cell or (team=='PARTY' and 17 or 24),gridQ=p.q,gridR=p.r,rangeCells=ranges[1],
                        positionMilli=math.floor(p.x*10),basicSkill=basic,skills={skill},cooldownUntil={},
                        maxMp=3,mp=3,uniquePassive=true,state='IDLE',statuses={},modifiers={},nextDecisionTick=1}
                    local target={id='TARGET',team=team=='PARTY' and 'MONSTER' or 'PARTY',alive=true,hp=100,
                        cell=team=='PARTY' and 24 or 17,gridQ=q.q,gridR=q.r,rangeCells=1}
                    local cues={}
                    local ctx={units={source,target},tick=1,basisPoints=10000,stepMs=50,decisionIntervalTicks=1,
                        combatConsts={},rng={},cues=cues}
                    ctx.pushCue=function(cue)table.insert(cues,cue)end
                    ctx.setState=function(unit,state,untilTick)unit.state=state;unit.stateUntil=untilTick end
                    ctx.tryApproach=function(unit,enemy)return grid:Approach(ctx,unit,enemy)end
                    _HeadlessCombatActionLogic:StepUnitsBindSelectionHelpers(ctx)
                    assert(ctx.selectTarget(source,'NEAREST')==target,'distant enemy must be acquired')
                    local start=source.cell
                    for tick=1,30 do
                        ctx.tick=tick
                        _HeadlessCombatActionLogic:StepUnitsAdvanceUnitHandleDecision(ctx,source)
                        if source.state=='WINDUP' then break end
                    end
                    assert(source.cell~=start,'character must approach a distant stationary opponent')
                    assert(source.state=='WINDUP',team..' stalled before reaching selected skill range '..ranges[2])
                    assert(_CombatSkillRangePolicyLogic:Distance(source,target)==ranges[2],
                        'pathfinder must stop at skill range without closing to the basic attack range')
                    assert(source.rangeCells==ranges[1] and target.hp==100,'equipment reach and damage remain unchanged')
                    assert(source.pendingTargetId==target.id and source.pendingSkill.id==skill.id)
                    assert(source.mp==0,'MP is consumed only after approaching and committing windup')
                end
            end
        """)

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
            "FixedPointMathLogic", "UniqueSkillEvolutionCombatLogic", "MonsterSkillV2CombatLogic", "MonsterSkillV2PassiveLogic",
            "HeadlessCombatEngagementLogic",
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

    def test_distant_three_on_three_rivals_approach_and_finish_combat(self):
        self.lua.execute("""
            local units,cues={},{ }
            local starts={{'C01','PARTY',9},{'C02','PARTY',17},{'C03','PARTY',25},
                {'M01','MONSTER',16},{'M02','MONSTER',24},{'M03','MONSTER',32}}
            for index,row in ipairs(starts)do
                local unit=makeUnit(row[1],row[2],row[3],index,1000)
                unit.state='IDLE';unit.pendingSkill=nil;unit.pendingTargetId=''
                unit.rangeCells=4;unit.isRivalCharacter=row[2]=='MONSTER'
                unit.skills={{id='SHORT_SKILL',targetRule='NEAREST',cooldownTicks=20,windupTicks=1,recoveryTicks=1,
                    tags={},effect={kind='DAMAGE',damageType='PHYSICAL',coefficientBp=10000,
                    parameters={v2={range=1}}}}}
                table.insert(units,unit)
            end
            _PlacementCombatGridLogic:RegisterMoveEffectPort(function()end)
            _HeadlessCombatResultLogic:ResetCueBudget()
            local battle=_HeadlessCombatLogic
            battle.NormalMaxTicks=300;battle.BossMaxTicks=300
            local result=battle:RunBattleTickLoop({units=units,cues=cues,projectiles={},coverage={},
                rng={state=123,drawIndex=0},encounter={kind='RIVAL'}})
            assert(result.winner=='PARTY' or result.winner=='MONSTER','distant rivals must not stall to timeout')
            local moves,attacks={},{}
            for _,cue in ipairs(cues)do
                if cue.type=='CELL_MOVE' then moves[cue.unitId]=true end
                if cue.type=='WINDUP' then attacks[cue.sourceId]=true end
            end
            for _,row in ipairs(starts)do
                assert(moves[row[1]],row[1]..' never approached')
                assert(attacks[row[1]],row[1]..' never attacked')
            end
        """)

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
