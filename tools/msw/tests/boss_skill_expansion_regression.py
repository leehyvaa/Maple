"""45 boss skills: real mLua effects, catalog ownership and battle-loop rotation.

Native data services are CSV-backed ports. This suite is not Maker compilation/play.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent / 'exploration'))
import monster_skill_v2_effect_regression as effects
import gameplay_domain_review_combat_range_regression as battle

ROOT = Path(__file__).resolve().parents[3]
ADDITIONS = json.loads((ROOT / 'master/boss_skills.json').read_text(encoding='utf-8'))


class BossEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = json.loads((ROOT / 'master/monster_skills.json').read_text(encoding='utf-8'))

    def setUp(self):
        effects.V2Effects.setUp(self)

    def test_45_distinct_skills_have_observable_effects(self):
        for row in ADDITIONS:
            with self.subTest(skill=row['skillId']):
                self.h.lua.globals().newSkillId = row['skillId'][14:]
                self.h.lua.execute('''
                    fresh();a.hp=500;b.hp=10000;b.maxHp=10000
                    a.physicalReductionBp=1000;a.magicReductionBp=1000
                    a.v2Base.physicalReductionBp=1000;a.v2Base.magicReductionBp=1000
                    cast(newSkillId)
                    assert(b.hp<10000 or a.attack~=100 or a.magic~=100
                        or a.physicalReductionBp~=1000 or (a.v2MoveSpeedBp or 0)~=0,newSkillId)
                    local matched=false
                    for _,cue in ipairs(cues) do if cue.skillId=='skill_monster_'..newSkillId then matched=true end end
                    assert(matched,'missing replay identity '..newSkillId)
                    for tick=2,101 do advance(tick) end
                    assert(#a.v2Jobs==0,'leaked delayed job '..newSkillId)
                    assert(a.attack==100 and a.magic==100 and a.physicalReductionBp==1000,'buff did not expire')
                    assert(#security_error_logs==0,table.concat(security_error_logs,' / '))
                ''')

    def test_hidden_healing_mana_and_debuff_values(self):
        self.h.lua.execute('''
            fresh();a.hp=500;cast('boss_mix_golem__sap_restore');assert(a.hp==530)
            fresh();cast('boss_papulatus__seal_bolt');assert(b.naturalManaRateBp==-1500)
            advance(31);assert(b.naturalManaRateBp==0)
            fresh();cast('boss_papulatus__curse_mark');local hp=b.hp
            _MonsterSkillV2CombatLogic:Heal({source=b,units=units,cues=cues,tick=2},b,50)
            assert(b.hp-hp==40,'20% healing reduction')
            advance(41);assert(b.v2HealingReductionBp==0)
            fresh();cast('boss_dimensional_snow__war_roar')
            assert(a.attack==130 and a.naturalManaRateBp==3000)
            advance(41);assert(a.attack==100 and a.naturalManaRateBp==0)
        ''')

    def test_stun_push_and_boss_immunity(self):
        self.h.lua.execute('''
            fresh();cast('boss_mix_golem__root_crush');assert(b.statuses.STUN.expireTick==6)
            fresh();b.boss=true;cast('boss_mix_golem__root_crush');assert(b.statuses.STUN==nil)
            fresh();local cell=b.cell;cast('boss_horntail__wing_gale');assert(b.cell~=cell)
            fresh();b.boss=true;local cell=b.cell;cast('boss_horntail__wing_gale');assert(b.cell==cell)
        ''')

    def test_top_boss_pulse_damage_timing_and_source_death(self):
        self.h.lua.execute('''
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__death_pulse')
            assert(b.hp==4880);advance(10);assert(b.hp==4880)
            advance(11);assert(b.hp==4760);advance(21);assert(b.hp==4640)
            advance(31);assert(b.hp==4520 and #a.v2Jobs==0)
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__death_pulse')
            a.hp=0;a.alive=false;advance(11);advance(21);advance(31)
            assert(b.hp==4880 and #a.v2Jobs==0)
        ''')

    def test_top_boss_bomb_and_defense_penetration(self):
        self.h.lua.execute('''
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__world_sunder')
            assert(b.hp==4750);advance(25);assert(b.hp==4750)
            advance(26);assert(b.hp==4500 and #a.v2Jobs==0)
            fresh();b.physicalReductionBp=5000;cast('boss_dimensional_ruins__zero_cut')
            assert(b.hp==706,b.hp)
        ''')

    def test_catalog_ownership_and_group_completeness(self):
        self.h.lua.execute('''
            local ids=_MonsterSkillCatalogLogic:GetMonsterIds('boss_dimensional_ruins')
            assert(#ids==6 and ids[1]=='skill_monster_boss_dimensional_ruins')
            for i=2,6 do assert(_MonsterSkillCatalogLogic:Get(ids[i]).parameters.bossSkillOrder==i-1) end
            assert(_MonsterSkillCatalogLogic:BelongsToMonster(ids[2],'boss_dimensional_ruins'))
            assert(not _MonsterSkillCatalogLogic:BelongsToMonster(ids[2],'boss_mix_golem'))
            assert(not _MonsterSkillCatalogLogic:BelongsToMonster(ids[2]..'_forged','boss_dimensional_ruins'))
        ''')

    def test_drop_rows_are_owned_gated_and_complete(self):
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv').open(encoding='utf-8-sig',newline='') as f:
            drops=list(csv.DictReader(f))
        for row in ADDITIONS:
            matches=[d for d in drops if d['itemTemplateId']=='skill_stone.'+row['skillId']]
            self.assertEqual(len(matches),1)
            d=matches[0]
            self.assertEqual(d['monsterId'],row['monsterId'])
            self.assertEqual(d['dropContext'],row['dropContext'])
            self.assertEqual(int(d['minGradeOrder']),row['dropMinGradeOrder'])
            self.assertEqual(int(d['chanceBp']),row['dropChanceBp'])
        self.assertEqual(len(ADDITIONS),45)
        self.assertEqual(len({s['monsterId'] for s in ADDITIONS}),9)


class BossBattleLoop(unittest.TestCase):
    def setUp(self):
        battle.GameplayDomainReviewCombatLivenessRegression.setUp(self)
        h=self.h
        for name in ['MonsterSkillCatalogLogic','MonsterSkillCombatLogic','MonsterSkillV2CombatLogic',
                     'MonsterSkillV2EffectLogic','MonsterSkillV2SpatialLogic','MonsterSkillV2PassiveLogic',
                     'CombatSkillCatalogLogic','HeadlessCombatEngagementLogic']:
            h.load_class(name)
        h.classes.pop('HeadlessCombatUnitTargetLogic',None)
        h.load_class('HeadlessCombatUnitTargetLogic')
        h.load_class('SkillLoadoutPolicyLogic',{'PlacementGrade'})
        h.load_class('DungeonCombatCatalogLogic',{'BuildCanonicalMonsterSkills'})
        data={}
        for name in ['MonsterSkillData','MonsterFullData']:
            with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:
                data[name]=list(csv.DictReader(f))
        def table(_,name):
            rows=data[name]
            return h.lua.table_from({'GetRowCount':lambda _:len(rows),'GetCell':lambda _,i,k:rows[i-1].get(k,'')})
        h.lua.globals()._DataService=h.lua.table_from({'GetTable':table})
        h.lua.execute('''
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            _CombatRuntimeCatalogLogic.EnsureLoaded=function() return true end
            _CombatRuntimeCatalogLogic.GetString=function(self,key) assert(key=='TIMEOUT_WINNER');return 'DEFENDER' end
            _SkillDefinitionCatalogLogic.GetSkill=function(self,id) return _MonsterSkillCatalogLogic:Get(id) end
            _SkillGrowthRuleCatalogLogic={GetDefaults=function() return {active_cast_sec=.2,active_recovery_sec=.3} end}
            function runBoss(id)
                setupDuel('MONSTER',1000000)
                first.boss=true;first.skills=_DungeonCombatCatalogLogic:BuildCanonicalMonsterSkills({monsterId=id})
                assert(#first.skills==6,id)
                first.skill=first.skills[1]
                for _,u in ipairs(units) do
                    u.state='IDLE';u.pendingSkill=nil;u.intStat=0;u.uniquePassive=true;u.skills=u.skills or {}
                    _MonsterSkillCombatLogic:Initialize(u)
                    _PlacementCombatManaLogic:InitializeNaturalRecovery(u)
                end
                first.mp=first.maxMp
                _HeadlessCombatLogic.BossMaxTicks=1800
                outcome=_HeadlessCombatLogic:RunBattleTickLoop({units=units,cues=cues,projectiles=projectiles,
                    rng=rng,coverage=coverage,encounter={kind='BOSS'}})
                local seen={}
                for _,cue in ipairs(cues) do
                    if cue.type=='UNIQUE_EFFECT' and cue.eventKind=='MONSTER_V2' and cue.sourceId==first.id then seen[cue.skillId]=true end
                end
                for _,skill in ipairs(first.skills) do assert(seen[skill.id],'never cast '..skill.id) end
                assert(#security_error_logs==0,table.concat(security_error_logs,' / '))
                return _HttpService:JSONEncode({hp=first.hp,targetHp=second.hp,cursor=first.bossSkillCursor,
                    rng=rng.drawIndex,cues=cues})
            end
        ''')

    def test_all_nine_bosses_cast_all_five_additions_deterministically(self):
        for monster in dict.fromkeys(s['monsterId'] for s in ADDITIONS):
            with self.subTest(monster=monster):
                first=self.lua.globals().runBoss(monster)
                second=self.lua.globals().runBoss(monster)
                self.assertEqual(first,second)


if __name__=='__main__':
    unittest.main(verbosity=2)
