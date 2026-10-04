"""Actual mLua mana integration and type policy; native cue/catalog ports are mocked."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class V2Mana(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatManaLogic')
        self.h.load_class('CombatManaStateLogic')
        self.h.load_class('SkillLoadoutPolicyLogic', only={'PlacementGrade'})
        self.h.lua.execute('''
            _CombatRuntimeCatalogLogic={GetInteger=function(self,key)
                if key=='MANA_MAX_MP' then return 3 end
                if key=='MANA_NATURAL_RECOVERY_GAIN_MILLI' then return 300 end
                return 100
            end}
            _HeadlessCombatResultLogic={PushCue=function(self,cues,cue) table.insert(cues,cue) end}
            function fresh()
                u={id='caster',cell=1,alive=true,hp=100,maxHp=100,mp=0,maxMp=3,
                    skills={{effect={kind='MONSTER_STRIKE'}}},uniquePassive=true}
                cues={};_PlacementCombatManaLogic:InitializeNaturalRecovery(u)
            end
            fresh()
        ''')

    def runlua(self, code):
        self.h.lua.execute(code)

    def test_ten_seconds_fills_exactly_and_never_overflows(self):
        self.runlua('''
            for tick=1,99 do _PlacementCombatManaLogic:TickPassives({u},cues,tick) end
            assert(u.mp==2.97,u.mp)
            _PlacementCombatManaLogic:TickPassives({u},cues,100);assert(u.mp==3,u.mp)
            _PlacementCombatManaLogic:TickPassives({u},cues,200);assert(u.mp==3)
        ''')

    def test_scheduler_skips_match_every_tick(self):
        self.runlua('''
            for tick=1,67 do _PlacementCombatManaLogic:TickPassives({u},cues,tick) end
            local expected=u.mp;fresh()
            for _,tick in ipairs({10,20,30,40,50,60,67}) do _PlacementCombatManaLogic:TickPassives({u},cues,tick) end
            assert(u.mp==expected,u.mp)
        ''')

    def test_half_second_stop_loses_point_fifteen_and_keeps_hit_gain(self):
        self.runlua('''
            _PlacementCombatManaLogic:TickPassives({u},cues,5)
            u.naturalManaStopUntil=10
            _PlacementCombatManaLogic:Gain(u,1,cues,7)
            _PlacementCombatManaLogic:TickPassives({u},cues,15)
            assert(u.mp==1.3,u.mp)
        ''')

    def test_rate_bonus_expires_without_changing_instant_mana(self):
        self.runlua('''
            _PlacementCombatManaLogic:ApplyTimedBonus(u,'regen',{naturalManaRateBp=2000},20)
            _PlacementCombatManaLogic:TickPassives({u},cues,20);assert(u.mp==.72,u.mp)
            assert(u.naturalManaRateBp==0)
            _PlacementCombatManaLogic:TickPassives({u},cues,30);assert(u.mp==1.02,u.mp)
        ''')

    def test_dead_or_mp_free_passive_does_not_recover(self):
        self.runlua('''
            u.hp=0;_PlacementCombatManaLogic:TickPassives({u},cues,100);assert(u.mp==0)
            fresh();u.skills={};u.maxMp=0;_PlacementCombatManaLogic:InitializeNaturalRecovery(u)
            _PlacementCombatManaLogic:TickPassives({u},cues,100);assert(u.mp==0)
        ''')

    def test_ultimate_band_is_grade_owned(self):
        # 2026-10-04 user rule: only ULTIMATE grade is ultimate, regardless of skillType or kind.
        self.runlua('''
            assert(_SkillLoadoutPolicyLogic:PlacementGrade({skillType='ULTIMATE',grade='RARE'})=='COMMON')
            assert(_SkillLoadoutPolicyLogic:PlacementGrade({skillType='ACTIVE',grade='ULTIMATE'})=='ULTIMATE')
            assert(_SkillLoadoutPolicyLogic:PlacementGrade({kind='PASSIVE',skillType='PASSIVE',grade='ULTIMATE'})=='ULTIMATE')
            assert(_SkillLoadoutPolicyLogic:PlacementGrade({grade='ULTIMATE'})=='ULTIMATE')
            assert(_SkillLoadoutPolicyLogic:PlacementGrade({grade='LEGENDARY'})=='COMMON')
        ''')

    def test_full_mana_requires_target_range_and_legal_action(self):
        self.h.load_class('HeadlessCombatActionLogic')
        self.runlua('''
            local enemy={id='enemy',alive=true,hp=100,team='MONSTER'}
            local skill={id='v2',effect={kind='MONSTER_STRIKE'},targetRule='NEAREST',windupTicks=2,recoveryTicks=3}
            u.basicSkill={id='BASIC'};u.statuses={};u.state='IDLE';u.nextActionTick=0;u.cooldownUntil={}
            u.mp=2.99;local inRange=true;local hasTarget=true
            _CombatColliderLogic={IsTargetInAttackBox=function() return inRange end,ResolveHitType=function() return 'MELEE' end}
            local ctx={tick=10,units={u,enemy},cues=cues,rng={},decisionIntervalTicks=5,stepMs=100,
                findUnitById=function(id) return id=='enemy' and enemy or nil end,
                selectAction=function() return skill end,selectTarget=function() return hasTarget and enemy or nil end,
                pushCue=function(cue) table.insert(cues,cue) end,tryApproach=function() end,
                setState=function(unit,state,untilTick) unit.state=state;unit.stateUntil=untilTick end}
            local action=_HeadlessCombatActionLogic
            action:StepUnitsAdvanceUnitHandleDecision(ctx,u);assert(u.mp==2.99 and u.pendingSkill==nil)
            u.mp=3;hasTarget=false
            action:StepUnitsAdvanceUnitHandleDecision(ctx,u);assert(u.mp==3 and u.pendingSkill==nil)
            hasTarget=true;u.decisionSkill=nil;inRange=false
            action:StepUnitsAdvanceUnitHandleDecision(ctx,u);assert(u.mp==3 and u.pendingSkill==nil)
            inRange=true;u.statuses.STUN={};action:StepUnitsAdvanceUnit(ctx,u)
            assert(u.mp==3 and u.state=='STUNNED')
            u.statuses={};u.state='IDLE';action:StepUnitsAdvanceUnitHandleDecision(ctx,u)
            assert(u.mp==0 and u.state=='WINDUP' and u.pendingSkill==skill)
            ctx.tick=11;u.mp=.3;action:StepUnitsAdvanceUnit(ctx,u)
            assert(u.mp==.3 and u.state=='WINDUP')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
