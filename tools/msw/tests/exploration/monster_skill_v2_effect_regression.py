"""Execute the v2 rules through authored mLua, including real formula, shields and scheduler jobs.

Catalog transport and native logging are explicit ports; this is not a Maker play result.
"""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).parent))
from mlua_test_harness import create_harness, ROOT
from skill_mechanics_scalar_cases import controlled_strengths


class V2Effects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        script = "const {buildRows}=require('./tools/msw/builders/lib/monster_skill_v2_rules.cjs');console.log(JSON.stringify(buildRows(require('./master/monster_skills.json'),require('./master/monster_skill_balance_v2.json'))));"
        cls.rules = [row for row in json.loads(subprocess.check_output(['node', '-e', script], cwd=ROOT, encoding='utf-8'))
                     if row['parameters'].get('v2') is not None]

    def setUp(self):
        self.h = h = create_harness()
        # Numeric examples stay fixed while the current live mechanic graph is exercised.
        # The complete-catalog smoke test deliberately uses actual live strengths.
        runtime_rules = self.rules if self._testMethodName in {
            'test_all_151_data_and_execution_branches',
            'test_all_active_cooldowns_match_live_clock_and_explicit_projection',
        } else controlled_strengths(self.rules)
        rows = [{**r, 'parametersJson': json.dumps(r['parameters'], ensure_ascii=False)} for r in runtime_rules]
        def data(_, name):
            values = rows if name == 'MonsterSkillData' else [{'monsterId': r['monsterId']} for r in rows]
            return h.lua.table_from({'GetRowCount': lambda _: len(values),
                                    'GetCell': lambda _, i, k: ('false' if values[i-1].get(k) is False else str(values[i-1].get(k, '')))})
        h.lua.globals()._DataService = h.lua.table_from({'GetTable': data})
        for name in ['MonsterSkillCatalogLogic', 'MonsterSkillV2CombatLogic',
                     'MonsterSkillV2EffectLogic', 'MonsterSkillV2SpatialLogic', 'MonsterSkillV2PassiveLogic',
                     'CombatSkillCatalogLogic', 'PlacementCombatManaLogic', 'PlacementCombatGridLogic',
                     'HeadlessCombatEffectLogic', 'HeadlessCombatDamageResolutionLogic', 'HeadlessCombatHitPipelineLogic',
                     'HeadlessCombatVitalEffectLogic', 'CombatManaStateLogic', 'CombatTimingPolicyLogic', 'CombatFormulaLogic',
                     'FixedPointMathLogic', 'CombatElementKeyLogic', 'HeadlessCombatResultLogic', 'HeadlessCombatEngagementLogic',
                     'UniqueSkillEffectPolicyLogic', 'UniqueSkillEvolutionRuntimeDomainLogic', 'UniqueSkillEvolutionCombatLogic']:
            h.load_class(name)
        h.load_class('CombatColliderLogic')
        h.load_class('SkillLoadoutPolicyLogic', only={'PlacementGrade'})
        h.load_class('HeadlessCombatUnitTargetLogic', only={'GetUnitById','CountAlive'})
        h.lua.globals().tagCatalog = h.load_class('SkillDefinitionCatalogLogic', only={'HasNormalizedTag'})
        h.lua.execute('''
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            values={BASIS_POINTS=10000,MAX_EFFECT_DEPTH=12,DEFAULT_HEADLESS_TICK_MS=100,STEP_MS=100,
                SHIELD_MAX_HP_BP=3000,TEMP_STATUS_MIN_BP=-8000,TEMP_STATUS_MAX_BP=8000,
                PERCENTAGE_POINT_BP=100,MILLISECONDS_PER_SECOND=1000,DAMAGE_DODGE_CAP_BP=8000,
                DAMAGE_VARIANCE_MIN_BP=10000,DAMAGE_VARIANCE_MAX_BP=10000,DAMAGE_REDUCTION_CAP_BP=8000,
                BASE_CRITICAL_BP=0,CRITICAL_CAP_BP=10000,DEFAULT_CRITICAL_DAMAGE_BP=15000,HALF_UP_OFFSET=5000,
                STATUS_REDUCTION_CAP_BP=8000,ELEMENT_RESIST_CAP_BP=8000,DEFAULT_HEAL_INT_SCALE=0,
                MANA_MAX_MP=3,MANA_DAMAGE_DEALT_GAIN_MILLI=1000,MANA_DAMAGE_TAKEN_GAIN_MILLI=500}
            _CombatRuntimeCatalogLogic={GetInteger=function(self,key) return values[key] or 1 end}
            _CombatDefinitionRepositoryLogic={GetCombatInteger=function(self,key) return values[key] or 1 end}
            _SkillDefinitionCatalogLogic={GetSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                -- a68c9f651: owned slot reads resolve the same current definition as GetSkill.
                GetOwnedSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end,
                HasNormalizedTag=tagCatalog.HasNormalizedTag}
            _SkillGrowthRuleCatalogLogic={GetDefaults=function() return {active_cast_sec=.2,active_recovery_sec=.3} end}
            _HeadlessCombatResultLogic.PushCue=function(self,cues,cue) table.insert(cues,cue) end
            _HeadlessCombatResultLogic.IsBossPatternImpact=function() return false end
            function actor(id,team,cell)
                local pt=_PlacementCombatGridLogic:Cell(cell)
                local u={id=id,team=team,alive=true,hp=1000,maxHp=1000,attack=100,magic=100,intStat=0,
                    physicalReductionBp=0,magicReductionBp=0,positionMilli=math.floor(pt.x*10),
                    cell=cell,gridQ=pt.q,gridR=pt.r,rangeCells=3,rangeMilli=3000,bodyWidthMilli=10,
                    stableIndex=1,statuses={},shieldStacks={},modifiers={},stats={},threat=0,criticalBp=0,
                    basicSkill={id='BASIC'},resolvingSkill={id='BASIC'},hitIFrameTicks=0,cooldownUntil={},
                    skills={},mp=0,maxMp=3,naturalManaLastTick=0,state='IDLE',nextActionTick=0}
                _MonsterSkillV2CombatLogic:Initialize(u)
                return u
            end
            function fresh(passive)
                a,b=actor('A','PARTY',19),actor('B','MONSTER',20)
                units,cues,rng={a,b},{},{state=1,drawIndex=0}
                if passive then
                    local rule=_MonsterSkillCatalogLogic:Get('skill_monster_'..passive)
                    _CombatSkillCatalogLogic:ApplyPassiveEffect(a,rule.effects[1]);_MonsterSkillV2CombatLogic:Initialize(a)
                end
                _MonsterSkillV2CombatLogic:Tick(units,{},cues,0,rng)
            end
            function cast(id,tick)
                local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_'..id)
                assert(skill,id)
                a.resolvingSkill=skill
                _HeadlessCombatEffectLogic:ApplyEffect({source=a,target=skill.targetRule=='SELF' and a or b,
                    effect=skill.effect,units=units,cues=cues,tick=tick or 1,rng=rng})
                return skill
            end
            function advance(tick)
                _PlacementCombatManaLogic:TickPassives(units,cues,tick)
                _MonsterSkillV2CombatLogic:Tick(units,{},cues,tick,rng)
            end
            function hit(source,target,amount,tick,extra)
                local effect={kind='DAMAGE',coefficientBp=amount,damageType='PHYSICAL',ignoreHitIFrame=true}
                for k,v in pairs(extra or {}) do effect[k]=v end
                _HeadlessCombatEffectLogic:ApplyDamageKindEffect(source,target,effect,units,{},cues,tick,rng,10000)
            end
            fresh()
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_all_151_data_and_execution_branches(self):
        self.runlua('''
            local grades,types={},{}
            local ids=_MonsterSkillCatalogLogic:GetIds();assert(#ids==151,#ids)
            for _,id in ipairs(ids) do
                fresh();local rule=_MonsterSkillCatalogLogic:Get(id)
                grades[rule.grade]=(grades[rule.grade] or 0)+1
                types[rule.skillType]=(types[rule.skillType] or 0)+1
                if rule.kind=='ACTIVE' then
                    a.mp=3;b.mp=3;cast(string.sub(id,15))
                    for tick=2,71 do advance(tick) end
                else fresh(rule.monsterId);hit(b,a,10000,1);hit(a,b,10000,2);advance(50) end
            end
            -- This suite exercises all 151 V2 definitions, including prior owners' reserve skills.
            -- Restored ordinary legacy effects have their own roster/runtime coverage.
            assert(grades.COMMON==38 and grades.RARE==37 and grades.EPIC==31 and grades.LEGENDARY==36 and grades.ULTIMATE==9)
            assert(types.PASSIVE==13 and types.ACTIVE==129 and types.ULTIMATE==9)
            for _,id in ipairs(ids) do
                local rule=_MonsterSkillCatalogLogic:Get(id)
                if rule.kind=='ACTIVE' then assert((rule.skillType=='ULTIMATE')==(rule.grade=='ULTIMATE'),id) end
            end
            assert(#security_error_logs==0,table.concat(security_error_logs,' / '))
        ''')

    def test_obstacle_hp_target_and_expiry(self):
        self.runlua('''
            a.maxHp=2000;cast('mon_forest_mix_golem_elite')
            assert(#units==3);local rock=units[3]
            assert(rock.hp==200 and rock.cell==20 and b.cell~=20)
            assert(_HeadlessCombatEngagementLogic:ResolveEnemyTarget(units,b,2)==rock)
            hit(b,rock,5000,2);assert(rock.hp==150)
            assert(_HeadlessCombatUnitTargetLogic:CountAlive(units,'PARTY')==1)
            advance(6);assert(not rock.alive and rock.hp==0)
            assert(_HeadlessCombatEngagementLogic:ResolveEnemyTarget(units,b,7)==a)
        ''')

    def test_obstacle_blocked_back_cell_and_boss(self):
        self.runlua('''
            _PlacementCombatGridLogic:EnsureGeometry()
            for _,cell in ipairs(_PlacementCombatGridLogic.Neighbors[b.cell]) do
                if cell~=a.cell then table.insert(units,actor('block'..cell,'MONSTER',cell)) end
            end
            local count=#units;cast('mon_forest_mix_golem_elite');assert(#units==count and b.cell==20)
            fresh();b.boss=true;cast('mon_forest_mix_golem_elite');assert(#units==2 and b.cell==20)
        ''')

    def test_forced_critical_uses_fixed_multiplier(self):
        self.runlua("a.criticalDamageBp=90000;cast('mon_horned_mushroom');assert(b.hp==925,b.hp)")

    def test_mana_transfer_never_creates_missing_mana(self):
        self.runlua('''
            b.mp=.4;cast('mon_forest_curse_eye_elite');assert(b.mp==0 and a.mp==1,a.mp)
            -- The successful hit grants the victim .5 MP before the impact drain: .4+.5=.9.
            fresh();b.mp=.4;cast('mon_dark_stone_golem');assert(b.mp==0 and a.mp==1.9,a.mp)
        ''')

    def test_last_stand_healing_and_single_use(self):
        self.runlua('''
            fresh('mon_fire_pyrope');a.hp=50;hit(b,a,20000,1);assert(a.hp==1,a.hp)
            hit(b,a,20000,2);assert(a.hp==1)
            _CombatSkillPrimitiveLogic:Heal({source=a,units=units,cues=cues,tick=3},a,50);assert(a.hp==51)
            advance(9);hit(b,a,20000,10);assert(a.hp==0)
        ''')

    def test_cooldown_changes_exclude_ultimate_grade_only(self):
        # Ultimate exemption follows grade (2026-10-04); a lower-grade ULTIMATE-typed skill is normal.
        self.runlua('''
            a.skills={{id='normal',skillType='ACTIVE'},{id='ultimate',grade='ULTIMATE',skillType='ACTIVE'},
                {id='formerType',grade='RARE',skillType='ULTIMATE'}}
            a.cooldownUntil={normal=100,ultimate=100,formerType=100};cast('mon_stige',10)
            assert(a.cooldownUntil.normal==96,a.cooldownUntil.normal)
            assert(a.cooldownUntil.ultimate==100)
            assert(a.cooldownUntil.formerType==96,a.cooldownUntil.formerType)
        ''')

    def test_dot_expiry_and_no_recursive_proc(self):
        self.runlua('''
            cast('mon_fire_boar');local hp=b.hp
            for tick=2,31 do advance(tick) end
            assert(b.hp==hp-10,b.hp)
            assert(#a.v2Jobs==0 and next(b.v2Marks)==nil)
        ''')

    def test_dot_last_pulse_is_independent_of_actor_array_order(self):
        self.runlua('''
            units={b,a};cast('mon_fire_boar');local hp=b.hp
            for tick=2,31 do advance(tick) end
            assert(b.hp==hp-10,b.hp)
            assert(#a.v2Jobs==0 and next(b.v2Marks)==nil)
        ''')

    def test_isolation_blocks_outside_damage_and_healing(self):
        self.runlua('''
            cast('boss_dimensional_lava');local c=actor('C','PARTY',11);table.insert(units,c)
            hit(c,b,10000,2);assert(b.hp==1000)
            a.hp=500;_CombatSkillPrimitiveLogic:Heal({source=c,units=units,cues=cues,tick=2},a,100);assert(a.hp==500)
            hit(a,b,10000,3);assert(b.hp==900,b.hp)
        ''')

    def test_projectile_guard_consumes_one_and_never_reflects_twice(self):
        self.runlua('''
            cast('mon_forest_jr_balrog_elite');a.mp=0
            local projectile={impact={kind='DAMAGE',coefficientBp=10000,damageType='PHYSICAL'}}
            assert(_MonsterSkillV2PassiveLogic:ReflectProjectile(b,a,projectile,units,cues,2,rng))
            assert(a.hp==1000 and b.hp==980,b.hp)
            assert(not _MonsterSkillV2PassiveLogic:ReflectProjectile(b,a,projectile,units,cues,3,rng))
            fresh();cast('mon_forest_jr_balrog_elite')
            assert(not _MonsterSkillV2PassiveLogic:ReflectProjectile(b,a,projectile,units,cues,11,rng))
        ''')

    def test_bleed_voluntary_movement_cap_and_expiry(self):
        self.runlua('''
            cast('mon_drake');local before=b.hp
            for tick=2,5 do _MonsterSkillV2EffectLogic:VoluntaryMove(b,units,cues,tick,rng) end
            assert(b.hp==before-10,b.hp)
            advance(21);local expired=b.hp
            _MonsterSkillV2EffectLogic:VoluntaryMove(b,units,cues,22,rng);assert(b.hp==expired)
        ''')

    def test_area_exit_removes_only_its_own_slow(self):
        self.runlua('''
            cast('mon_hector');assert(b.v2AttackSpeedBp==-1200)
            local pt=_PlacementCombatGridLogic:Cell(56);b.cell=56;b.gridQ=pt.q;b.gridR=pt.r
            advance(2);assert(b.v2AttackSpeedBp==0)
        ''')

    def test_area_retains_one_status_instance_until_exit_and_reapplies_on_reentry(self):
        self.runlua('''
            cast('mon_hector')
            local key,row
            for k,v in pairs(b.uniqueTimedBonuses) do
                if v.areaKey then key,row=k,v end
            end
            assert(row~=nil)
            local adds=0
            for _,cue in ipairs(cues) do if cue.type=='STATUS_ADD' and cue.statusId==key then adds=adds+1 end end
            assert(adds==1)
            local areaExpiry=a.v2Jobs[1].op.expireTick
            for tick=2,10 do
                advance(tick)
                assert(b.uniqueTimedBonuses[key]==row,'stationary area recreated its status')
                assert(b.v2AttackSpeedBp==-1200)
            end
            adds=0
            for _,cue in ipairs(cues) do if cue.type=='STATUS_ADD' and cue.statusId==key then adds=adds+1 end end
            assert(adds==1,'stationary area flooded replay cues')
            assert(row.expireTick==areaExpiry)
            _PlacementCombatManaLogic:ApplyTimedBonus(b,'OTHER',{v2AttackSpeedBp=-300},100)
            local pt=_PlacementCombatGridLogic:Cell(56);b.cell=56;b.gridQ=pt.q;b.gridR=pt.r
            advance(11);assert(b.uniqueTimedBonuses[key]==nil and b.v2AttackSpeedBp==-300)
            local ended=0
            for _,cue in ipairs(cues) do
                if cue.type=='STATUS_EXPIRE' and cue.statusId==key and cue.reason=='AREA_LEFT' then
                    ended=ended+1;assert(cue.tick==11 and cue.targetId==b.id)
                end
            end
            assert(ended==1,'area exit must clear its visible status exactly once')
            pt=_PlacementCombatGridLogic:Cell(20);b.cell=20;b.gridQ=pt.q;b.gridR=pt.r
            advance(12)
            assert(b.uniqueTimedBonuses[key]~=row and b.uniqueTimedBonuses[key].expireTick==areaExpiry)
            assert(b.v2AttackSpeedBp==-1500)
            _CombatStatusLogic:Remove(b,'BONUS',key,cues,13,'DISPELLED',true)
            advance(13);assert(b.uniqueTimedBonuses[key]~=nil and b.v2AttackSpeedBp==-1500)
            advance(areaExpiry);assert(b.uniqueTimedBonuses[key]==nil and b.v2AttackSpeedBp==-300)
        ''')

    def test_execute_bypasses_shield_but_excludes_boss_and_elite(self):
        self.runlua('''
            b.hp=1;b.shieldStacks={{amount=500,expireTick=100}}
            cast('mon_forest_evil_eye_elite');assert(b.hp==0,b.hp)
            fresh();b.hp=1;b.boss=true;b.shieldStacks={{amount=500,expireTick=100}}
            cast('mon_forest_evil_eye_elite');assert(b.hp==1)
            fresh();b.hp=1;b.elite=true;b.shieldStacks={{amount=500,expireTick=100}}
            cast('mon_forest_evil_eye_elite');assert(b.hp==1)
        ''')

    def test_smoke_keeps_existing_target_but_blocks_new_distant_acquisition(self):
        self.runlua('''
            b.v2Smoke={expireTick=20,center={cell=b.cell,gridQ=b.gridQ,gridR=b.gridR},radius=.5}
            local pt=_PlacementCombatGridLogic:Cell(17);a.cell=17;a.gridQ=pt.q;a.gridR=pt.r
            assert(_HeadlessCombatEngagementLogic:ResolveEnemyTarget(units,b,2)==nil)
            b.v2AcquiredTargetId=a.id
            assert(_HeadlessCombatEngagementLogic:ResolveEnemyTarget(units,b,3)==a)
            b.v2AcquiredTargetId=''
            assert(_HeadlessCombatEngagementLogic:ResolveEnemyTarget(units,b,20)==a)
        ''')

    def test_skill_reach_and_fractional_push_coordinates(self):
        self.runlua('''
            a.rangeCells=1
            local pt=_PlacementCombatGridLogic:Cell(22);b.cell=22;b.gridQ=pt.q;b.gridR=pt.r
            local skill=_CombatSkillCatalogLogic:GetHeadlessSkill('skill_monster_invader_g2_raider')
            assert(_CombatColliderLogic:IsTargetInAttackBox(a,b,skill))
            assert(not _CombatColliderLogic:IsTargetInAttackBox(a,b,a.basicSkill))
            fresh();local q,r=b.gridQ,b.gridR;cast('boss_water_spirit')
            -- Occupied adjacent caster blocks movement; no overlap or free teleport into an occupied hex.
            assert(b.cell~=a.cell)
        ''')

    def test_steal_refresh_does_not_multiply_and_restores_on_expiry(self):
        self.runlua('''
            a.physicalReductionBp=1000;a.v2Base.physicalReductionBp=1000
            b.physicalReductionBp=1000;b.v2Base.physicalReductionBp=1000
            local ctx={source=a,units=units,cues=cues,tick=1,id='steal',rule={},root='steal',rng=rng}
            local op={op='STEAL_DEFENSE',bp=500,capBp=1000,sec=3}
            _MonsterSkillV2EffectLogic:Apply(ctx,b,op)
            _MonsterSkillV2EffectLogic:Apply(ctx,b,op)
            assert(a.physicalReductionBp==1050 and b.physicalReductionBp==950)
            advance(31);assert(a.physicalReductionBp==1000 and b.physicalReductionBp==1000)
        ''')

    def test_projectile_zone_uses_strongest_penalty(self):
        self.runlua('''
            _PlacementCombatManaLogic:ApplyTimedBonus(a,'zone1',{v2ProjectileSpeedBp=-2000},20)
            _PlacementCombatManaLogic:ApplyTimedBonus(a,'zone2',{v2ProjectileSpeedBp=-1500},30)
            assert(_MonsterSkillV2SpatialLogic:ProjectileSpeedBp(a,1)==-2000)
            assert(_MonsterSkillV2SpatialLogic:ProjectileSpeedBp(a,20)==-1500)
            assert(_MonsterSkillV2SpatialLogic:ProjectileSpeedBp(a,30)==0)
        ''')

    def test_status_recipient_and_ordinary_buff_erosion(self):
        self.runlua('''
            cast('mon_stump')
            local found=false
            for _,cue in ipairs(cues) do if cue.type=='STATUS_ADD' then assert(cue.unitId==b.id);found=true end end
            assert(found)
            _PlacementCombatManaLogic:ApplyTimedBonus(b,'UNIQUE_BULWARK:test',{physicalReductionBp=100},100)
            _MonsterSkillV2EffectLogic:Erode(b,.5,true,2)
            assert(b.uniqueTimedBonuses['UNIQUE_BULWARK:test'].expireTick==95)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
