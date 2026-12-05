"""45 boss skills: real mLua effects, catalog ownership and battle-loop rotation.

Native data services are CSV-backed ports. This suite is not Maker compilation/play.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import monster_skill_v2_effect_regression as effects
import gameplay_domain_review_combat_range_regression as battle

ROOT = Path(__file__).resolve().parents[4]
ADDITIONS = json.loads((ROOT / 'master/boss_skills.json').read_text(encoding='utf-8'))


class BossEffects(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rules = json.loads((ROOT / 'master/monster_skills.json').read_text(encoding='utf-8'))

    def setUp(self):
        effects.V2Effects.setUp(self)
        # a68c9f651: combat reads saved slot skills through GetOwnedSkill (a GetSkill wrapper).
        self.h.lua.execute('_SkillDefinitionCatalogLogic.GetOwnedSkill=function(self,id) return self:GetSkill(id) end')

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
                        or a.physicalReductionBp~=1000 or (a.v2MoveSpeedBp or 0)~=0 or #a.shieldStacks>0,newSkillId)
                    local matched=false
                    for _,cue in ipairs(cues) do if cue.skillId=='skill_monster_'..newSkillId then matched=true end end
                    assert(matched,'missing replay identity '..newSkillId)
                    for tick=2,101 do advance(tick) end
                    assert(#a.v2Jobs==0,'leaked delayed job '..newSkillId)
                    assert(math.abs(a.attack-100)<1e-9 and math.abs(a.magic-100)<1e-9
                        and math.abs(a.physicalReductionBp-1000)<1e-9,'buff did not expire')
                    assert(#security_error_logs==0,table.concat(security_error_logs,' / '))
                ''')

    def test_hidden_healing_mana_and_debuff_values(self):
        self.h.lua.execute('''
            fresh();a.hp=500;cast('boss_hidden_stumpy__sap_barrier');assert(a.hp==500);assert(a.shieldStacks[1].amount==43 and a.shieldStacks[1].expireTick==41) -- hpBp 439 of 1000
            fresh();cast('boss_hidden_faust__seal_bolt');assert(b.naturalManaRateBp==-1508)
            advance(31);assert(b.naturalManaRateBp==0)
            fresh();cast('boss_hidden_faust__curse_mark');local hp=b.hp
            _CombatSkillPrimitiveLogic:Heal({source=b,units=units,cues=cues,tick=2},b,50)
            assert(b.hp-hp==35,'29.76% healing reduction')
            advance(41);assert(b.v2HealingReductionBp==0)
            fresh();cast('boss_dimensional_snow__war_roar')
            assert(math.abs(a.attack-135.15)<1e-9 and a.naturalManaRateBp==3515)
            advance(41);assert(a.attack==100 and a.naturalManaRateBp==0)
        ''')

    def test_stun_push_and_boss_immunity(self):
        self.h.lua.execute('''
            fresh();cast('boss_hidden_stumpy__root_crush');assert(b.statuses.STUN.expireTick==6)
            fresh();b.boss=true;cast('boss_hidden_stumpy__root_crush');assert(b.statuses.STUN==nil)
            fresh();local cell=b.cell;cast('boss_hidden_griffey__wing_gale');assert(b.cell~=cell)
            fresh();b.boss=true;local cell=b.cell;cast('boss_hidden_griffey__wing_gale');assert(b.cell==cell)
        ''')

    def test_sap_barrier_expires_without_restoring_boss_hp(self):
        self.h.lua.execute('''
            fresh();a.hp=500;a.boss=true;cast('boss_hidden_stumpy__sap_barrier')
            _HeadlessCombatEffectLogic:TickShields(units,cues,40)
            assert(#a.shieldStacks==1 and a.hp==500)
            _HeadlessCombatEffectLogic:TickShields(units,cues,41)
            assert(#a.shieldStacks==0 and a.hp==500)
            local expired=false
            for _,cue in ipairs(cues) do
                if cue.type=='SHIELD_EXPIRE' and cue.targetId==a.id then expired=true end
            end
            assert(expired)
        ''')

    def test_top_boss_pulse_damage_timing_and_source_death(self):
        self.h.lua.execute('''
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__death_pulse')
            assert(b.hp==4995);advance(10);assert(b.hp==4995)
            advance(11);assert(b.hp==4955);advance(21);assert(b.hp==4915)
            advance(31);assert(b.hp==4875 and #a.v2Jobs==0)
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__death_pulse')
            a.hp=0;a.alive=false;advance(11);advance(21);advance(31)
            assert(b.hp==4995 and #a.v2Jobs==0)
        ''')

    def test_top_boss_bomb_and_defense_penetration(self):
        self.h.lua.execute('''
            fresh();b.hp=5000;b.maxHp=5000;cast('boss_dimensional_ruins__world_sunder')
            assert(b.hp==4965);advance(25);assert(b.hp==4965)
            advance(26);assert(b.hp==4897 and #a.v2Jobs==0)
            fresh();b.physicalReductionBp=5000;cast('boss_dimensional_ruins__zero_cut')
            assert(b.hp==895,b.hp)
        ''')

    def test_catalog_ownership_and_group_completeness(self):
        self.h.lua.execute('''
            local ids=_MonsterSkillCatalogLogic:GetMonsterIds('boss_dimensional_ruins')
            assert(#ids==5 and ids[1]=='skill_monster_boss_dimensional_ruins__death_pulse')
            local grades={'COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'}
            for i=1,5 do
                local rule=_MonsterSkillCatalogLogic:Get(ids[i])
                assert(rule.parameters.bossSkillOrder==i and rule.grade==grades[i],ids[i])
            end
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


class BossDataContracts(unittest.TestCase):
    def rows(self,name):
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs'/f'{name}.csv').open(encoding='utf-8-sig',newline='') as f:
            return list(csv.DictReader(f))

    def test_normal_hidden_and_dimensional_pools_remain_separate(self):
        normal={r['dungeonId']:r['monsterId'] for r in self.rows('DungeonMonsterPoolData') if r['monsterRole']=='BOSS'}
        hidden={r['dungeonId']:r['monsterId'] for r in self.rows('DungeonHiddenBossPoolData')}
        dimensional={r['dungeonId']:r['monsterId'] for r in self.rows('DungeonDimensionalBossPoolData')}
        normal_by_theme={
            'FOREST':['mano','stumpy','mushmom','blue_mushmom'],
            'RUINS':['deo','faust','nine_tailed_fox','chimera'],
            'SNOW':['seruf','timer','zombie_mushmom','griffey'],
            'LAVA':['king_clang','dyle','riche','inferno_kyrin'],
            'UNDERWATER':['pachu','opachu','red_wyvern','blue_wyvern'],
        }
        hidden_by_theme=dict(zip(normal_by_theme,['stumpy','faust','snow_witch','manon','griffey']))
        self.assertEqual((len(normal),len(hidden),len(dimensional)),(20,20,20))
        for i,grade in enumerate(['LOW','MID','UP','TOP']):
            for theme,bosses in normal_by_theme.items():
                dungeon=f'DUN_{grade}_{theme}'
                self.assertEqual(normal[dungeon],'boss_normal_'+bosses[i])
                self.assertEqual(hidden[dungeon],'boss_hidden_'+hidden_by_theme[theme])
                self.assertEqual(dimensional[dungeon],'boss_dimensional_'+['forest','snow','lava','ruins'][i])
                self.assertEqual(len({normal[dungeon],hidden[dungeon],dimensional[dungeon]}),3)

    def test_boss_grades_names_and_visuals_match_runtime(self):
        monsters={r['monsterId']:r for r in self.rows('MonsterFullData')}
        visuals={r['monsterId']:r for r in self.rows('MonsterVisualData')}
        for monster in dict.fromkeys(r['monsterId'] for r in ADDITIONS):
            rows=[r for r in ADDITIONS if r['monsterId']==monster]
            self.assertEqual(len(rows),5)
            self.assertIn(monster,monsters)
            self.assertIn(monster,visuals)
            # 2026-10-03: every hidden/dimensional boss owns exactly one skill per grade, slot N = grade N.
            by_slot=sorted(rows,key=lambda r:r['parameters']['bossSkillOrder'])
            self.assertEqual([r['parameters']['bossSkillOrder'] for r in by_slot],[1,2,3,4,5])
            self.assertEqual([r['grade'] for r in by_slot],['COMMON','RARE','EPIC','LEGENDARY','ULTIMATE'])
        for suffix,name in zip(['forest','snow','lava','ruins'],['스우','데미안','루시드','윌']):
            self.assertEqual({r['monsterName'] for r in ADDITIONS if r['monsterId']=='boss_dimensional_'+suffix},{name})
        self.assertEqual(json.loads(monsters['boss_hidden_griffey']['basicAttackJson'])['element'],'wind')


class BossBattleLoop(unittest.TestCase):
    def setUp(self):
        battle.GameplayDomainReviewCombatLivenessRegression.setUp(self)
        h=self.h
        for name in ['MonsterSkillCatalogLogic','MonsterSkillV2CombatLogic',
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
            _SkillDefinitionCatalogLogic.GetOwnedSkill=function(self,id) return self:GetSkill(id) end
            _SkillGrowthRuleCatalogLogic={GetDefaults=function() return {active_cast_sec=.2,active_recovery_sec=.3} end}
            function runBoss(id)
                setupDuel('MONSTER',1000000)
                first.boss=true;first.skills=_DungeonCombatCatalogLogic:BuildCanonicalMonsterSkills({monsterId=id})
                assert(#first.skills==5,id)
                first.skill=first.skills[1]
                for _,u in ipairs(units) do
                    u.state='IDLE';u.pendingSkill=nil;u.intStat=0;u.uniquePassive=true;u.skills=u.skills or {}
                    _MonsterSkillV2CombatLogic:Initialize(u)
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

    def test_hidden_boss_tier_loadout_does_not_require_representative_skill(self):
        self.h.lua.execute('''
            for _, monster in ipairs({'boss_hidden_stumpy', 'boss_hidden_faust',
                'boss_hidden_snow_witch', 'boss_hidden_manon', 'boss_hidden_griffey'}) do
                local ids = _MonsterSkillCatalogLogic:GetMonsterIds(monster)
                assert(#ids == 5 and _MonsterSkillCatalogLogic:Get('skill_monster_' .. monster) == nil)
                local loadout = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                    monsterId=monster, bookSkillId='skill_monster_' .. monster,
                    bossSkillIds=ids, modifiers={}})
                assert(loadout ~= nil and #loadout.skills == 5 and loadout.skill.id == ids[1], monster)
            end
            local normal = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                monsterId='boss_mix_golem', bookSkillId='skill_monster_boss_mix_golem', modifiers={}})
            assert(normal ~= nil and #normal.skills == 1)
            local dimensionalId = 'boss_dimensional_forest'
            local dimensional = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                monsterId=dimensionalId, bookSkillId='skill_monster_' .. dimensionalId,
                bossSkillIds=_MonsterSkillCatalogLogic:GetMonsterIds(dimensionalId), modifiers={}})
            assert(dimensional ~= nil and #dimensional.skills == 5)
            local forged = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                monsterId='boss_hidden_stumpy', bookSkillId='skill_monster_boss_hidden_faust',
                bossSkillIds=_MonsterSkillCatalogLogic:GetMonsterIds('boss_hidden_stumpy')})
            assert(forged == nil)
            local foreignTier = _HeadlessCombatUnitTargetLogic:ResolveMonsterBookLoadout({
                monsterId='boss_hidden_stumpy', bookSkillId='skill_monster_boss_hidden_stumpy',
                bossSkillIds=_MonsterSkillCatalogLogic:GetMonsterIds('boss_hidden_faust')})
            assert(foreignTier == nil)
        ''')

    def test_all_nine_bosses_cast_all_five_additions_deterministically(self):
        for monster in dict.fromkeys(s['monsterId'] for s in ADDITIONS):
            with self.subTest(monster=monster):
                first=self.lua.globals().runBoss(monster)
                second=self.lua.globals().runBoss(monster)
                self.assertEqual(first,second)


if __name__=='__main__':
    unittest.main(verbosity=2)
