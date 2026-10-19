"""Shared-boss reach against a distant ranged survivor (2026-10-11 forest boss playtest).

Host Lua executes the authored combat bodies (decision, approach, collider, hit pipeline,
shared-boss policy and the incremental AdvanceBattleTo loop). This is not a Maker build.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class SharedBossRangedReachRegression(unittest.TestCase):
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
            "HeadlessCombatEngagementLogic", "SharedBossCombatPolicyLogic",
        ):
            self.h.load_class(name)
        self.h.load_class("HeadlessCombatUnitTargetLogic", {"GetUnitById", "PickByRule"})
        self.h.load_class("SkillDefinitionCatalogLogic", {"HasNormalizedTag"})
        self.h.load_class("HeadlessCombatLogic", {
            "AdvanceBattleTo", "AdvanceBattleToBody", "IsBattleActionStepDue", "FindNextRelevantBattleTick",
        })
        # Catalog access is a host port backed by the authored CSV rows.
        catalogs = ROOT / "RootDesk/MyDesk/Data/Catalogs"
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
                values.update(formulas)
            self.lua.globals()["_" + name] = self.lua.table_from({
                method: lambda _, key, data=values: data[key],
            })
        self.lua.execute("""
            _CombatSpatialCatalogLogic.GetDeploymentRules=function() return authoredCombatDeployment end
            _PlacementCombatGridLogic:RegisterMoveEffectPort(function() end)
            resolver=function(cell) return _CombatGridGeometryLogic:Cell(cell) end
            function makeUnit(id, team, cell, index, hp)
                local point = _PlacementCombatGridLogic:Cell(cell)
                local basic = {id='BASIC', targetRule='NEAREST', cooldownTicks=20,
                    windupTicks=1, recoveryTicks=1, tags={},
                    effect={kind='DAMAGE', damageType='PHYSICAL', coefficientBp=10000}}
                return {id=id, team=team, cell=cell, gridQ=point.q, gridR=point.r,
                    rangeCells=1, rangeMilli=1000, positionMilli=math.floor(point.x*10), stableIndex=index,
                    alive=hp>0, hp=hp, maxHp=math.max(1,hp), attack=100, magic=100, criticalBp=0, dodgeBp=0,
                    accuracyBp=0, physicalReductionBp=0, magicReductionBp=0, threat=0,
                    statuses={}, shieldStacks={}, modifiers={}, stats={}, basicSkill=basic, pendingSkill=nil,
                    pendingTargetId='', state='IDLE', stateUntil=0, cooldownUntil={}, nextActionTick=1,
                    nextDecisionTick=1, nextCellMoveTick=1, maxMp=0, mp=0, hitIFrameTicks=0, speedPerTick=1}
            end
            function farthestCellFrom(origin)
                local best,bestDistance=origin,0
                for cell=1,_PlacementCombatGridLogic.CellCount do
                    local distance=_PlacementCombatGridLogic:Distance(origin,cell)
                    if distance>bestDistance then best,bestDistance=cell,distance end
                end
                return best,bestDistance
            end
            function member(id, cell, index, hp, partyId)
                local unit=makeUnit(id,'PARTY',cell,index,hp)
                unit.partyId,unit.ownerPartyId,unit.joinOrder=partyId or 'P01',partyId or 'P01',1
                unit.bossCombatMode='SHARED_BOSS'
                return unit
            end
            function sharedBattle(units)
                _HeadlessCombatResultLogic:ResetCueBudget()
                return {units=units, cues={}, projectiles={}, coverage={}, rng={state=123,drawIndex=0},
                    encounter={kind='BOSS',bossCombatMode='SHARED_BOSS'}, bossCombatMode='SHARED_BOSS',
                    maxTicks=2400, nextTickToProcess=1, currentTick=0, barrierTicks={}}
            end
            function bossHits(cues, bossId, targetId)
                local windups,damage=0,0
                for _,cue in ipairs(cues) do
                    if cue.type=='WINDUP' and cue.sourceId==bossId and cue.targetId==targetId then windups=windups+1 end
                    if cue.type=='DAMAGE' and cue.sourceId==bossId and cue.targetId==targetId then damage=damage+1 end
                end
                return windups,damage
            end
        """)

    def test_anchored_boss_attacks_distant_ranged_survivor(self):
        # The playtest: two members down, the archer shoots from far away and the boss never answers.
        self.lua.execute("""
            local policy=_SharedBossCombatPolicyLogic
            local anchor=policy:BossAnchorCell()
            boss=makeUnit('BOSS','MONSTER',anchor,1,1000000)
            boss.boss=true
            policy:PlaceUnit(boss,0,1,resolver)
            local farCell,distance=farthestCellFrom(anchor)
            assert(distance>boss.rangeCells+1,'fixture must place the archer beyond the boss reach')
            archer=member('P01:3',farCell,4,1000)
            archer.rangeCells=distance
            policy:PlaceUnit(archer,1,3,resolver)
            archer.cell,archer.gridQ,archer.gridR=farCell,resolver(farCell).q,resolver(farCell).r
            local downA=member('P01:1',policy:SlotAnchorCell(1,1),2,0)
            local downB=member('P01:2',policy:SlotAnchorCell(1,2),3,0)
            state=sharedBattle({boss,downA,downB,archer})
            _HeadlessCombatLogic:AdvanceBattleTo(state,200)
            local windups,damage=bossHits(state.cues,'BOSS','P01:3')
            assert(windups>0,'boss never wound up against the distant ranged survivor')
            assert(damage>0 and archer.hp<1000,'boss never damaged the distant ranged survivor')
            assert(boss.cell==anchor,'shared boss must keep its fixed center-top anchor')
            local archerShots=bossHits(state.cues,'P01:3','BOSS')
            assert(archerShots>0,'archer keeps attacking from its own range')
        """)

    def test_anchored_boss_short_range_mana_skill_does_not_stall(self):
        # A ready close-range v2 skill used to be re-selected forever against an unreachable target.
        self.lua.execute("""
            local policy=_SharedBossCombatPolicyLogic
            local anchor=policy:BossAnchorCell()
            boss=makeUnit('BOSS','MONSTER',anchor,1,1000000)
            boss.boss=true
            boss.maxMp,boss.mp=3,3
            boss.skills={{id='SLAM',targetRule='NEAREST',windupTicks=1,recoveryTicks=1,cooldownTicks=20,tags={},
                effect={kind='MONSTER_STRIKE',skillId='SLAM',parameters={v2={range=1,coefficientBp=10000}}}}}
            policy:PlaceUnit(boss,0,1,resolver)
            local farCell,distance=farthestCellFrom(anchor)
            archer=member('P01:3',farCell,2,100000)
            archer.rangeCells=distance
            state=sharedBattle({boss,archer})
            _HeadlessCombatLogic:AdvanceBattleTo(state,200)
            local slam=false
            for _,cue in ipairs(state.cues) do
                if cue.type=='WINDUP' and cue.sourceId=='BOSS' and cue.skillId=='SLAM' then slam=true end
            end
            local windups=bossHits(state.cues,'BOSS','P01:3')
            assert(slam,'ready boss skill never fired at the distant survivor')
            assert(windups>1 and archer.hp<100000,'boss stalled after its skill')
            assert(boss.cell==anchor)
        """)

    def test_anchored_boss_still_prefers_adjacent_member_and_ignores_other_party(self):
        self.lua.execute("""
            local policy=_SharedBossCombatPolicyLogic
            local anchor=policy:BossAnchorCell()
            boss=makeUnit('BOSS','MONSTER',anchor,1,1000000)
            boss.boss=true
            policy:PlaceUnit(boss,0,1,resolver)
            local farCell,distance=farthestCellFrom(anchor)
            local tank=member('P01:1',policy:SlotAnchorCell(1,1),2,1000000)
            archer=member('P01:3',farCell,3,1000)
            archer.rangeCells=distance
            -- Another expedition is neutral: never a target while P01 is committed.
            local other=member('P02:1',policy:SlotAnchorCell(2,1),4,1000,'P02')
            other.joinOrder=2
            state=sharedBattle({boss,tank,archer,other})
            _HeadlessCombatLogic:AdvanceBattleTo(state,200)
            local tankWindups=bossHits(state.cues,'BOSS','P01:1')
            local archerWindups,archerDamage=bossHits(state.cues,'BOSS','P01:3')
            local otherWindups,otherDamage=bossHits(state.cues,'BOSS','P02:1')
            assert(tankWindups>0,'boss must keep hitting the adjacent member')
            assert(archerWindups==0 and archerDamage==0 and archer.hp==1000,
                'reach extension must not pull a distant member into range while a nearer one lives')
            assert(otherWindups==0 and otherDamage==0 and other.hp==1000,'neutral expedition was hit')
            assert(boss.cell==anchor)
        """)

    def test_regular_boss_outside_shared_mode_chases_ranged_unit(self):
        # Non-shared bosses and monsters already approach; keep that path covered.
        self.lua.execute("""
            local monster=makeUnit('BOSS','MONSTER',24,1,1000000)
            monster.boss=true
            local archer=makeUnit('ARCHER','PARTY',1,2,1000)
            archer.rangeCells=_PlacementCombatGridLogic:Distance(1,24)
            _HeadlessCombatResultLogic:ResetCueBudget()
            local battle={units={monster,archer},cues={},projectiles={},coverage={},rng={state=5,drawIndex=0},
                encounter={kind='BOSS'},maxTicks=2400,nextTickToProcess=1,currentTick=0,barrierTicks={}}
            _HeadlessCombatLogic:AdvanceBattleTo(battle,400)
            local moved=false
            for _,cue in ipairs(battle.cues) do if cue.type=='CELL_MOVE' and cue.unitId=='BOSS' then moved=true end end
            local windups=bossHits(battle.cues,'BOSS','ARCHER')
            assert(moved,'regular boss never approached the ranged unit')
            assert(windups>0,'regular boss never attacked the ranged unit')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
