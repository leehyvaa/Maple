"""Exercise both live EXECUTE books against combat-produced target classifications.

The party append port supplies simple snapshots; BuildUnits and AppendMonsterUnits
remain authored mLua. This is a host fixture, not Maker play verification.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from mlua_test_harness import create_harness


ROOT = Path(__file__).resolve().parents[4]
BOOKS = {
    "skill_monster_mon_forest_evil_eye_elite": (200, False),
    "skill_monster_mon_ruins_thanatos_elite": (800, True),
}


class ExecuteRivalRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            cls.rows = list(csv.DictReader(stream))
        cls.csv_books = {row["skillId"]: row for row in cls.rows
                         if row["skillId"] in BOOKS}

    def setUp(self):
        # Read the checked-out catalog directly; no master-data rebuild or scalar fixture.
        self.h = h = create_harness()
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/CombatSpatialRuleData.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            spatial_rows = list(csv.DictReader(stream))
        def data(_, name):
            rows = (self.rows if name == "MonsterSkillData" else spatial_rows
                    if name == "CombatSpatialRuleData" else [
                        {"monsterId": row["monsterId"]} for row in self.rows])
            return h.lua.table_from({
                "GetRowCount": lambda _: len(rows),
                "GetCell": lambda _, index, key: rows[index - 1].get(key, ""),
            })
        h.lua.globals()._DataService = h.lua.table_from({"GetTable": data})
        for name in ["MonsterSkillCatalogLogic", "MonsterSkillV2CombatLogic",
                     "MonsterSkillV2EffectLogic", "MonsterSkillV2SpatialLogic", "MonsterSkillV2PassiveLogic",
                     "CombatSkillCatalogLogic", "PlacementCombatManaLogic", "PlacementCombatGridLogic",
                     "HeadlessCombatEffectLogic", "HeadlessCombatDamageResolutionLogic", "HeadlessCombatHitPipelineLogic",
                     "HeadlessCombatVitalEffectLogic", "CombatManaStateLogic", "CombatFormulaLogic",
                     "FixedPointMathLogic", "CombatElementKeyLogic", "HeadlessCombatResultLogic", "HeadlessCombatEngagementLogic",
                     "UniqueSkillEffectPolicyLogic", "UniqueSkillEvolutionRuntimeDomainLogic", "UniqueSkillEvolutionCombatLogic",
                     "CombatColliderLogic"]:
            h.load_class(name)
        tag_catalog = h.load_class("SkillDefinitionCatalogLogic", only={"HasNormalizedTag"})
        h.load_class("SkillLoadoutPolicyLogic", only={"PlacementGrade"})
        h.load_class("HeadlessCombatUnitTargetLogic", only={
            "BuildUnits", "AppendMonsterUnits", "GetUnitById", "CountAlive"})
        spatial_catalog = h.load_class("CombatSpatialCatalogLogic", only={
            "LoadSpatialRules", "BuildDeploymentRules", "GetDeploymentRules"})
        # Preserve the fixture's unrelated scalar port; use live geometry rules.
        spatial_catalog["GetInteger"] = h.lua.eval("function() return 1 end")
        h.lua.globals().tagCatalog = tag_catalog
        h.lua.execute("""
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            values={BASIS_POINTS=10000,MAX_EFFECT_DEPTH=12,DEFAULT_HEADLESS_TICK_MS=100,STEP_MS=100,
                SHIELD_MAX_HP_BP=3000,TEMP_STATUS_MIN_BP=-8000,TEMP_STATUS_MAX_BP=8000,
                PERCENTAGE_POINT_BP=100,MILLISECONDS_PER_SECOND=1000,DAMAGE_DODGE_CAP_BP=8000,
                DAMAGE_VARIANCE_MIN_BP=10000,DAMAGE_VARIANCE_MAX_BP=10000,
                DAMAGE_REDUCTION_CAP_BP=8000,BASE_CRITICAL_BP=0,CRITICAL_CAP_BP=10000,
                DEFAULT_CRITICAL_DAMAGE_BP=15000,HALF_UP_OFFSET=5000,STATUS_REDUCTION_CAP_BP=8000,
                ELEMENT_RESIST_CAP_BP=8000,DEFAULT_HEAL_INT_SCALE=0,MANA_MAX_MP=3,
                MANA_DAMAGE_DEALT_GAIN_MILLI=1000,MANA_DAMAGE_TAKEN_GAIN_MILLI=500}
            _CombatRuntimeCatalogLogic={GetInteger=function(self,key) return values[key] or 1 end}
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(self,key) return values[key] or 1 end}
            _SkillDefinitionCatalogLogic={GetSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                -- a68c9f651: owned slot reads resolve the same current definition as GetSkill.
                GetOwnedSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                HasNormalizedTag=tagCatalog.HasNormalizedTag}
            _SkillGrowthRuleCatalogLogic={GetDefaults=function()
                return {active_cast_sec=.2,active_recovery_sec=.3} end}
            _HeadlessCombatResultLogic.PushCue=function(self,cues,cue) table.insert(cues,cue) end
            _HeadlessCombatResultLogic.IsBossPatternImpact=function() return false end
            function actor(id,team,cell)
                local pt=_PlacementCombatGridLogic:Cell(cell)
                local unit={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,intStat=0,
                    physicalReductionBp=0,magicReductionBp=0,positionMilli=math.floor(pt.x*10),
                    cell=cell,gridQ=pt.q,gridR=pt.r,rangeCells=3,rangeMilli=3000,bodyWidthMilli=10,
                    stableIndex=1,statuses={},shieldStacks={},modifiers={},stats={},threat=0,criticalBp=0,
                    basicSkill={id='BASIC'},resolvingSkill={id='BASIC'},hitIFrameTicks=0,cooldownUntil={},
                    skills={},mp=0,maxMp=3,naturalManaLastTick=0,state='IDLE',nextActionTick=0}
                _MonsterSkillV2CombatLogic:Initialize(unit)
                return unit
            end
            _PersonalityPolicyLogic={BuildPartyAdjustedSnapshots=function(self,roster) return roster end}
            _MasterDataValueLogic={CopyValue=function(self,value) return value end}
            _HeadlessCombatLoadoutCatalogLogic={BuildMonsterBasicSkill=function()
                return {id='BASIC',effect={kind='DAMAGE',coefficientBp=10000}}
            end}
            _HeadlessCombatUnitTargetLogic.ResolveMonsterBookLoadout=function()
                return {skills={},modifiers={}}
            end
            _HeadlessCombatUnitTargetLogic.AppendPartyUnits=function(self,target,roster)
                for i,snapshot in ipairs(roster) do
                    local unit=actor(snapshot.characterId,'PARTY',i==1 and 19 or 20)
                    unit.stableIndex=i
                    table.insert(target,unit)
                end
            end
            function produced(category)
                local encounter={kind='NORMAL',monsters={}}
                local roster={{characterId='P01'}}
                if category=='PARTY' then
                    roster[2]={characterId='P02'}
                elseif category=='RIVAL' or category=='CHAMPIONS' then
                    encounter.kind='RIVAL'
                    encounter.championshipSharedRound=category=='CHAMPIONS'
                    encounter.rivalCombatants={{characterId='P02'}}
                    encounter.monsters={{id='M01'}}
                else
                    encounter.monsters={{id='M01',monsterId='mon_orange_mushroom',
                        maxHp=10000,attack=100,magic=100,elite=category=='ELITE',boss=category=='BOSS'}}
                end
                local built=_HeadlessCombatUnitTargetLogic:BuildUnits(roster,encounter)
                assert(built and #built==2,category)
                local source,target=built[1],built[2]
                if category=='PARTY' then
                    source=actor('M_SOURCE','MONSTER',19)
                    built={source,target}
                end
                assert(target.team==(category=='PARTY' and 'PARTY' or 'MONSTER'),category)
                assert((target.isRivalCharacter==true)==(category=='RIVAL' or category=='CHAMPIONS'),category)
                assert((target.elite==true)==(category=='ELITE'),category)
                assert((target.boss==true)==(category=='BOSS'),category)
                _MonsterSkillV2CombatLogic:Initialize(target)
                return source,target,built
            end
            function executeCase(skillId,category,startHp)
                a,b,units=produced(category)
                cues,rng={},{state=1,drawIndex=0}
                b.maxHp=10000;b.hp=startHp
                local skill=_CombatSkillCatalogLogic:GetHeadlessSkill(skillId)
                assert(skill and skill.effect and skill.effect.parameters.v2,skillId)
                a.resolvingSkill=skill
                observedCoefficient=nil
                _MonsterSkillV2CombatLogic:Strike({source=a,target=b,effect=skill.effect,
                    units=units,cues=cues,tick=1,rng=rng})
                return startHp-b.hp,b.hp,observedCoefficient
            end
            local actualDamage=_CombatSkillPrimitiveLogic.Damage
            _CombatSkillPrimitiveLogic.Damage=function(self,ctx,target,coefficient,extra)
                if observedCoefficient==nil then observedCoefficient=coefficient end
                return actualDamage(self,ctx,target,coefficient,extra)
            end
        """)

    def assert_existing_book_readable_but_closed(self, skill_id):
        # Retirement closes acquisition; combat still resolves already owned book IDs.
        self.h.lua.globals().ownedBookId = skill_id
        self.h.lua.execute("""
            assert(_MonsterSkillCatalogLogic:Get(ownedBookId)~=nil)
            assert(_CombatSkillCatalogLogic:GetHeadlessSkill(ownedBookId)~=nil)
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
                assert(id~=ownedBookId,'retired book leaked into acquisition')
            end
        """)

    def test_execute_boundaries_and_fallback_for_both_books(self):
        self.assertEqual(set(self.csv_books), set(BOOKS))
        for skill_id, (threshold, includes_elite) in BOOKS.items():
            row = self.csv_books[skill_id]
            self.assertEqual(row["kind"], "ACTIVE")
            self.assertEqual(row["acquisitionEnabled"], "false")
            self.assert_existing_book_readable_but_closed(skill_id)
            v2 = json.loads(row["parametersJson"])["v2"]
            op = next(op for op in v2["ops"]
                      if op["op"] == "EXECUTE")
            self.assertEqual((op["hpBp"], op["elite"]), (threshold, includes_elite))
            self.assertGreater(op["fallbackBp"], 0)
            self.h.lua.globals().executeSkillId = skill_id
            self.h.lua.globals().executeThreshold = threshold
            self.h.lua.globals().executeElite = includes_elite
            self.h.lua.globals().executeFallback = op["fallbackBp"]
            self.h.lua.globals().executeCoefficient = v2["coefficientBp"]
            self.h.lua.execute("""
                local categories={'NORMAL','ELITE','BOSS','PARTY','RIVAL','CHAMPIONS'}
                local baseline=executeCase(executeSkillId,'NORMAL',5000)
                assert(baseline>0 and baseline<5000,executeSkillId)
                for _,category in ipairs(categories) do
                    local eligible=category=='NORMAL' or (category=='ELITE' and executeElite)
                    local firstHit,_,usedCoefficient=executeCase(executeSkillId,category,5000)
                    assert(firstHit>0 and firstHit<5000,category)
                    assert(usedCoefficient==executeCoefficient+(eligible and 0 or executeFallback),
                        executeSkillId..':'..category..' coefficient='..tostring(usedCoefficient))
                    if eligible then assert(firstHit==baseline,category)
                    else assert(firstHit>baseline,category) end
                    for delta=-1,1 do
                        local _,remaining=executeCase(executeSkillId,category,
                            firstHit+executeThreshold+delta)
                        local expected=eligible and delta<=0 and 0 or executeThreshold+delta
                        assert(remaining==expected,
                            executeSkillId..':'..category..':'..delta..' hp='..tostring(remaining))
                    end
                end
            """)

    def test_wild_boar_interrupt_excludes_players(self):
        row = next(row for row in self.rows
                   if row["skillId"] == "skill_monster_mon_wild_boar")
        self.assertEqual((row["kind"], row["acquisitionEnabled"]), ("ACTIVE", "false"))
        self.assert_existing_book_readable_but_closed(row["skillId"])
        op = next(op for op in json.loads(row["parametersJson"])["v2"]["ops"]
                  if op["op"] == "INTERRUPT")
        self.assertTrue(op["normalOnly"])
        self.assertGreater(op["chanceBp"], 0)
        self.h.lua.globals().interruptChance = op["chanceBp"]
        self.h.lua.execute("""
            local rule=_MonsterSkillCatalogLogic:Get('skill_monster_mon_wild_boar')
            local interrupt=nil
            for _,op in ipairs(rule.parameters.v2.ops) do
                if op.op=='INTERRUPT' then interrupt=op end
            end
            assert(interrupt and interrupt.normalOnly and interrupt.chanceBp==interruptChance)
            local originalRandom=_HeadlessCombatResultLogic.NextRandom
            _HeadlessCombatResultLogic.NextRandom=function() return 0 end
            for _,category in ipairs({'NORMAL','ELITE','BOSS','PARTY','RIVAL','CHAMPIONS'}) do
                local _,target=produced(category)
                target.state='WINDUP'
                target.pendingSkill={id='casting',grade='COMMON'}
                target.pendingTargetId='P01'
                _MonsterSkillV2EffectLogic:ApplyInterrupt({rng={state=1},tick=1},target,interrupt)
                if category=='NORMAL' then
                    assert(target.state=='IDLE' and target.pendingSkill==nil,category)
                else
                    assert(target.state=='WINDUP' and target.pendingSkill~=nil,category)
                end
            end
            _HeadlessCombatResultLogic.NextRandom=originalRandom
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
