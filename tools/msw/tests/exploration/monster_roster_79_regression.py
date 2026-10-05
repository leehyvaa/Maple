"""Roster, grade, compatibility and actual mLua policy tests. Native CSV/logging are host ports."""
import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from tests.storage import content_identity_id02_id04_regression as identity
from tests.exploration import monster_skill_regression as legacy
read_rows=identity.read_rows

class Roster(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h=identity.IdentityResolution().load()
        cls.h.load_class('BossSkillLoadoutPolicyLogic')
        pools=read_rows('DungeonMonsterPoolData')
        hidden=read_rows('DungeonHiddenBossPoolData')
        dimensional=read_rows('DungeonDimensionalBossPoolData')
        tier={r['monsterId'] for r in hidden+dimensional}
        strings={r['ruleId']:r['stringValue'] for r in read_rows('CombatRuntimeRuleData')}
        integers={r['ruleId']:int(r['integerValue']) for r in read_rows('CombatRuntimeRuleData') if r['integerValue']}
        by_pool={(d,role):[r for r in pools if r['dungeonId']==d and r['monsterRole']==role]
                 for d in {r['dungeonId'] for r in pools} for role in ['NORMAL','ELITE','BOSS']}
        cls.h.lua.globals()._DungeonContentRepositoryLogic=cls.h.lua.table_from({
            'IsTierBossMonster':lambda _,mid:mid in tier,
            'GetDungeonMonsterPool':lambda _,did,role:cls.h.lua.table_from(by_pool.get((did,role),[]),recursive=True)})
        cls.h.lua.globals()._CombatRuntimeCatalogLogic.GetString=lambda _,key:strings[key]
        cls.h.lua.globals()._CombatRuntimeCatalogLogic.GetInteger=lambda _,key:integers[key]
        cls.pools=pools

    def test_all_tier_bosses_own_five_but_field_only_the_approved_grade_cap(self):
        h=self.h
        ids={r['monsterId'] for r in read_rows('DungeonHiddenBossPoolData')+read_rows('DungeonDimensionalBossPoolData')}
        for mid in ids:
            h.lua.globals().rosterTierBoss=mid
            h.lua.execute('''
                assert(#_MonsterSkillCatalogLogic:GetMonsterIds(rosterTierBoss)==5)
                for grade,cap in ipairs({3,4,4,5}) do
                    local skills=_BossSkillLoadoutPolicyLogic:ResolveTierSkills(rosterTierBoss,grade)
                    assert(#skills==cap,rosterTierBoss..' grade '..grade)
                    for slot,entry in ipairs(skills) do assert(entry.gradeOrder==slot) end
                end
            ''')

    def test_phase_two_extra_skill_is_blocked_above_fifty_and_allowed_at_fifty(self):
        h=self.h
        h.load_class('HeadlessCombatActionLogic',{'StepUnitsBindSelectionHelpers'})
        h.lua.execute('''
            local ctx={basisPoints=10000,tick=1,combatConsts={}}
            _HeadlessCombatActionLogic:StepUnitsBindSelectionHelpers(ctx)
            local unit={maxHp=10000,hp=5001}
            local skill={bossPhaseTwoHpBp=_CombatRuntimeCatalogLogic:GetInteger('BOSS_PHASE_TWO_HP_BP')}
            assert(not ctx.conditionMet(unit,skill))
            unit.hp=5000;assert(ctx.conditionMet(unit,skill))
            unit.hp=4999;assert(ctx.conditionMet(unit,skill))
        ''')

    def test_generator_rejects_conflicting_phase_threshold_or_tier_caps(self):
        # Run the real generator validator against detached inputs; never mutate workspace data.
        with tempfile.TemporaryDirectory() as scratch:
            temp=Path(scratch)
            for name in ['dungeon_monster_pools.json','monster_skills.json']:
                target=temp/'master'/name;target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes((ROOT/'master'/name).read_bytes())
            data=temp/'RootDesk/MyDesk/Data/Catalogs';data.mkdir(parents=True)
            for name in ['DungeonHiddenBossPoolData','DungeonDimensionalBossPoolData']:
                (data/(name+'.csv')).write_bytes((ROOT/'RootDesk/MyDesk/Data/Catalogs'/(name+'.csv')).read_bytes())
            original=read_rows('CombatRuntimeRuleData')
            for key,value in [('BOSS_PHASE_TWO_HP_BP','4999'),('BOSS_TIER_SKILL_MAX_GRADE_1','5'),
                              ('BOSS_TIER_SKILL_MAX_GRADE_2','5'),('BOSS_TIER_SKILL_MAX_GRADE_3','3'),
                              ('BOSS_TIER_SKILL_MAX_GRADE_4','4')]:
                rows=[dict(r) for r in original]
                next(r for r in rows if r['ruleId']==key)['integerValue']=value
                with (data/'CombatRuntimeRuleData.csv').open('w',encoding='utf-8',newline='') as f:
                    writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
                result=subprocess.run(['node','-e',"require('./tools/msw/builders/lib/dungeon_monster_roster.cjs').validateDungeonMonsterRoster(process.argv[1]);",str(temp)],cwd=ROOT,capture_output=True,text=True)
                self.assertNotEqual(result.returncode,0,key)
                self.assertIn('Dungeon roster:',result.stderr)

    def test_authored_roster_contract(self):
        result=subprocess.check_output(['node','-e',"const {validateDungeonMonsterRoster}=require('./tools/msw/builders/lib/dungeon_monster_roster.cjs');console.log(JSON.stringify(validateDungeonMonsterRoster(process.cwd())));"],cwd=ROOT,text=True)
        self.assertEqual(json.loads(result),{'ordinary':50,'bosses':20,'hidden':5,'dimensional':4,'ultimate':9,'poolRows':100})

    def test_top_extra_is_deterministic_distinct_legendary_for_every_boss(self):
        h=self.h
        for did in [r['dungeonId'] for r in self.pools if r['monsterRole']=='BOSS' and '_TOP_' in r['dungeonId']]:
            own=next(r['monsterId'] for r in self.pools if r['dungeonId']==did and r['monsterRole']=='BOSS')
            h.lua.globals().rosterDungeon=did;h.lua.globals().rosterOwn='skill_monster_'+own
            h.lua.execute('''
                local excluded={[rosterOwn]=true}
                for seed=1,40 do
                    local id=_BossSkillLoadoutPolicyLogic:ResolveExtraSkillId(rosterDungeon,4,seed,excluded)
                    local rule=_MonsterSkillCatalogLogic:Get(id)
                    assert(id~=rosterOwn and rule.grade=='LEGENDARY' and rule.kind=='ACTIVE')
                    assert(not _DungeonContentRepositoryLogic:IsTierBossMonster(rule.monsterId))
                    assert(id==_BossSkillLoadoutPolicyLogic:ResolveExtraSkillId(rosterDungeon,4,seed,excluded))
                end
            ''')

    def test_no_ordinary_or_compatibility_ultimate_and_inactive_drops_are_zero(self):
        skills={r['skillId']:r for r in read_rows('MonsterSkillData')}
        self.assertEqual(sum(s['grade']=='ULTIMATE' for s in skills.values()),9)
        self.assertFalse(any(r['grade']=='ULTIMATE' for r in read_rows('SkillCatalogData')))
        for r in read_rows('MonsterDropData'):
            if r['itemKind']=='SKILL_STONE':
                skill=skills[r['itemTemplateId'][12:]]
                if skill['acquisitionEnabled']=='false':self.assertEqual(int(r['chanceBp']),0)

    def test_runtime_loader_rejects_an_ordinary_ultimate_and_wrong_boss_slot_grade(self):
        case=legacy.CatalogFailureDiagnostics()
        case.setUp()
        case.reject('MonsterSkillData','MonsterSkillCatalogLogic',
                    lambda rows: rows[0].update(grade='ULTIMATE'),
                    'BOSS_GRADE_SOURCE_INVALID',('Rules','Order'))
        def wrong_boss_grade(rows):
            next(r for r in rows if json.loads(r['parametersJson']).get('bossSkillOrder')==1)['grade']='RARE'
        case.reject('MonsterSkillData','MonsterSkillCatalogLogic',wrong_boss_grade,
                    'BOSS_GRADE_SOURCE_INVALID',('Rules','Order'))

    def test_prior_elite_effects_remain_readable_while_next_ordinary_is_shared(self):
        h=self.h
        for name in ['mon_forest_wild_kargo','mon_forest_jr_balrog','mon_lava_fire_dog','mon_lava_pianus']:
            old=h.lua.globals()._MonsterSkillCatalogLogic.Get(h.lua.globals()._MonsterSkillCatalogLogic,'skill_monster_'+name+'_elite')
            new=h.lua.globals()._MonsterSkillCatalogLogic.Get(h.lua.globals()._MonsterSkillCatalogLogic,'skill_monster_'+name+'_roster')
            self.assertIs(old.acquisitionEnabled,False);self.assertIsNotNone(old.parameters.v2)
            self.assertIs(new.acquisitionEnabled,True);self.assertEqual(new.grade,'LEGENDARY')
            self.assertEqual({r['monsterRole'] for r in self.pools if r['monsterId']==name+'_roster'},{'NORMAL','ELITE'})

    def test_restored_ordinary_effects_damage_or_apply_the_authored_guard(self):
        case=legacy.MonsterSkills('test_every_catalog_skill_has_executable_effects_and_visuals')
        case.setUp()
        ids=[r['monsterId'] for r in read_rows('MonsterSkillData')
             if r['monsterId'].endswith('_roster') or r['monsterId'].startswith('boss_normal_')]
        self.assertEqual(len(ids),38)
        case.h.lua.globals().rosterIds=case.h.lua.table_from(ids)
        case.h.lua.execute('''
            for _,id in ipairs(rosterIds) do
                setup();cast(id)
                assert(b.hp<1000 or next(a.statuses)~=nil,id..' had no authored effect')
            end
        ''')

if __name__=='__main__':unittest.main()
