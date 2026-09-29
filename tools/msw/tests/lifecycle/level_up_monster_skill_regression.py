"""Production mLua/CSV checks; native data port only is mocked. Maker is verified separately."""
import csv
import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness, ROOT


class LevelUpMonsterSkills(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        self.rows = {}

        def table(_, name):
            if name not in self.rows:
                path = ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (name + '.csv')
                if not path.exists():
                    return None
                with path.open(encoding='utf-8-sig', newline='') as stream:
                    self.rows[name] = list(csv.DictReader(stream))
            rows = self.rows[name]
            return h.lua.table_from({'GetRowCount': lambda _: len(rows),
                'GetCell': lambda _, i, k: rows[i-1].get(k, '')})

        h.lua.globals()._DataService = h.lua.table_from({'GetTable': table})
        for name in ['ValidationResultLogic', 'SkillCatalogCodecLogic', 'MasterDataValueLogic',
                     'MonsterSkillCatalogLogic', 'UniqueSkillEvolutionCatalogLogic',
                     'SkillCompatibilityCatalogLogic',
                     'SkillDefinitionCatalogLogic', 'SkillGrowthRuleCatalogLogic',
                     'SkillLoadoutPolicyLogic', 'SkillSelectionPolicyLogic',
                     'DeterministicRandomLogic', 'GrowthLogic', 'GrowthChoiceLogic', 'SkillEconomyCatalogLogic']:
            h.load_class(name)
        h.load_class('CharacterGenerationCatalogLogic', only={'StableHash'})
        # Hidden/dimensional boss skills are drop-only; the repository answers from the two boss pool CSVs.
        tier_bosses = set()
        for pool_name in ('DungeonHiddenBossPoolData', 'DungeonDimensionalBossPoolData'):
            with (ROOT / 'RootDesk/MyDesk/Data/Catalogs' / (pool_name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
                tier_bosses.update(r['monsterId'] for r in csv.DictReader(stream))
        h.lua.globals()._DungeonContentRepositoryLogic = h.lua.table_from(
            {'IsTierBossMonster': lambda _, monster_id: monster_id in tier_bosses})
        h.lua.execute('''
            _MonsterSkillCatalogLogic.IsServer=function() return true end
            _SkillSourceCatalogLogic={EnsureFirstJobUniqueSkills=function() return true end,
                GetFirstJobUnique=function() return nil end,GetFirstJobUniqueIds=function() return {} end}
            assert(_SkillCompatibilityCatalogLogic:EnsureLoaded())
            assert(_SkillDefinitionCatalogLogic:EnsureLoaded())
            assert(_SkillGrowthRuleCatalogLogic:EnsureLoaded())
            function levelUpPool(grade)
                local ids={}
                for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
                    local s=_MonsterSkillCatalogLogic:Get(id)
                    if s.grade==grade and s.tierGrade==nil and _SkillLoadoutPolicyLogic:PlacementGrade(s)~='ULTIMATE'
                        and not _DungeonContentRepositoryLogic:IsTierBossMonster(s.monsterId or '') then
                        table.insert(ids,id)
                    end
                end
                return ids
            end
            function character(promotion)
                return {promotion=promotion,skillSlots={slot1='',slot2='',slot3='',slot4='',slot5=''},
                    stats={},weaponRange=1,weaponDamageType='physical',skillFailStreak=0,growthPolicy={}}
            end
        ''')

    def runlua(self, source):
        return self.h.lua.execute(source)

    def test_every_percentile_matches_all_five_promotion_bands(self):
        expected = [{'COMMON':64,'RARE':26,'EPIC':10}, {'COMMON':28,'RARE':47,'EPIC':18,'LEGENDARY':7},
                    {'RARE':30,'EPIC':50,'LEGENDARY':20}, {'EPIC':38,'LEGENDARY':62}, {'LEGENDARY':100}]
        resolve = self.h.lua.eval('function(p,r) return _SkillGrowthRuleCatalogLogic:ResolveGeneralSkillGrade(p,r) end')
        for promotion, counts in enumerate(expected):
            self.assertEqual(Counter(resolve(promotion, roll) for roll in range(100)), counts)

    def test_all_general_skills_have_one_grade_and_a_monster_drop(self):
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MonsterDropData.csv').open(encoding='utf-8-sig',newline='') as stream:
            drops = {r['itemTemplateId'] for r in csv.DictReader(stream) if r['itemKind']=='SKILL_STONE'}
        rows = [r for r in self.rows['MonsterSkillData'] if r.get('acquisitionEnabled') != 'false']
        self.assertEqual(Counter(r['grade'] for r in rows),
                         {'COMMON':35,'RARE':43,'EPIC':38,'LEGENDARY':27,'ULTIMATE':8})
        for row in rows:
            if row['monsterId'].startswith('boss_dimensional_') and '__' not in row['skillId']:
                continue  # Previous representatives remain readable; only the new five drop.
            # Graded hidden/dimensional boss skills (_g<N>) drop through synthesized tier entries, not rows.
            if row['skillId'][-3:-1] == '_g' and row['skillId'][-1].isdigit():
                continue
            self.assertIn('skill_stone.'+row['skillId'], drops)
        self.runlua('''
            local total=0
            for _,id in ipairs(_UniqueSkillEvolutionCatalogLogic:GetIds()) do
                for level=1,5 do assert(_UniqueSkillEvolutionCatalogLogic:Get(id,level));total=total+1 end
            end
            assert(total==50)
        ''')

    def test_exact_grade_unique_draws_owned_exclusion_and_no_fallback(self):
        self.runlua('''
            local ch=character(4)
            local pool=_SkillDefinitionCatalogLogic:GetSkillIdsByGrade('LEGENDARY')
            local ids=_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'LEGENDARY',{},42,99)
            local expected=levelUpPool('LEGENDARY')
            assert(#expected>0 and #ids==#expected, tostring(#ids)..' vs '..tostring(#expected))
            for _,id in ipairs(ids) do
                local s=_MonsterSkillCatalogLogic:Get(id)
                assert(s.tierGrade==nil and not _DungeonContentRepositoryLogic:IsTierBossMonster(s.monsterId), id)
            end
            local seen={}
            for _,id in ipairs(ids) do
                assert(not seen[id]);seen[id]=true
                assert(_MonsterSkillCatalogLogic:Get(id).grade=='LEGENDARY')
            end
            ch.skillSlots.slot1=ids[1]
            for _,id in ipairs(_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'LEGENDARY',{},42,99)) do
                assert(id~=ids[1])
            end
            assert(#_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'ULTIMATE',{},42,2)==0)
            local saved=_MonsterSkillCatalogLogic.Rules
            _MonsterSkillCatalogLogic.GetIds=function() return {} end
            _MonsterSkillCatalogLogic.GetAcquisitionIds=function() return {} end
            assert(#_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'LEGENDARY',{},42,2)==0)
        ''')

    def test_grade_roll_is_not_biased_by_success_roll(self):
        # Exercise the actual two RNG streams under the unchanged 45% success gate.
        counts = self.runlua('''
            local counts={COMMON=0,RARE=0,EPIC=0,total=0}
            for seed=1,30000 do
                if _GrowthLogic:Roll(seed,100)<45 then
                    local grade=_GrowthLogic:ResolveGeneralSkillGrade(character(0),seed)
                    counts[grade]=counts[grade]+1;counts.total=counts.total+1
                end
            end
            return counts
        ''')
        for grade, probability in [('COMMON',.64),('RARE',.26),('EPIC',.10)]:
            self.assertAlmostEqual(counts[grade]/counts['total'], probability, delta=.015)

    def test_uniform_candidates_ignore_weapon_and_growth_affinity(self):
        self.runlua('''
            local ch=character(4)
            local counts={};local n=2100
            for seed=1,n do
                local a=_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'LEGENDARY',
                    {weaponDamageType='physical',primaryStats={'str'}},seed,1)[1]
                local b=_SkillSelectionPolicyLogic:BuildLevelUpCandidates(ch,'LEGENDARY',
                    {weaponDamageType='magic',primaryStats={'int'}},seed,1)[1]
                assert(a==b,'affinity changed a uniform draw')
                counts[a]=(counts[a] or 0)+1
            end
            local pool=levelUpPool('LEGENDARY')
            for _,id in ipairs(pool) do
                assert(math.abs((counts[id] or 0)-n/#pool)<90,id)
            end
        ''')

    def test_old_pending_candidates_migrate_once_without_changing_resolved_history(self):
        self.runlua('''
            local top=_SkillDefinitionCatalogLogic:GetSkillIdsByGrade('ULTIMATE')[1]
            local ch=character(4)
            ch.pendingLevelUps={count=1,offersById={
                old={state='SKILL_CHOICE',result={generalSkillId='skill_guard',generalSkillId2=top,
                    generalSkillCandidates={'skill_guard',top},inheritedSkillId='unique_v2_vitality'}},
                done={state='RESOLVED',result={generalSkillId=top}}}}
            assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
            local r=ch.pendingLevelUps.offersById.old.result
            for _,id in ipairs({r.generalSkillId,r.generalSkillId2}) do
                assert(_MonsterSkillCatalogLogic:Get(id).grade~='ULTIMATE')
            end
            assert(r.inheritedSkillId=='unique_v2_vitality','unique inheritance must remain an exception')
            assert(r.generalSkillCandidates[1]==r.generalSkillId and r.generalSkillCandidates[2]==r.generalSkillId2)
            assert(ch.pendingLevelUps.offersById.done.result.generalSkillId==top)
            assert(ch.pendingLevelUps.count==1)
            assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
        ''')

    def test_instructor_preserves_unique_and_monster_skills_but_forbids_top_grade(self):
        self.runlua('''
            _GrowthLogic.RollGeneralSkillCandidatesAtLevel=function() return {} end
            _GrowthLogic.InheritedSkillChance=function() return 10000 end
            local top=_SkillDefinitionCatalogLogic:GetSkillIdsByGrade('ULTIMATE')[1]
            for _,old in ipairs({'unique_v2_vitality','skill_guard',top}) do
                local ch=character(4);ch.instructorId='i'
                local result={}
                _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(ch,
                    {instructors={i={inheritedSkillId=old,inheritedSkillLevel=4,grade='LEGENDARY'}}},
                    {level=2},result,'BALANCED',123,0)
                if old=='unique_v2_vitality' then
                    assert(result.inheritedSkillId==old)
                elseif old==top then
                    assert(result.inheritedSkillId==nil)
                else
                    local skill=_MonsterSkillCatalogLogic:Get(result.inheritedSkillId)
                    assert(skill and skill.grade~='ULTIMATE')
                end
            end
        ''')

    def test_unique_inheritance_equips_and_cannot_be_learned_twice(self):
        self.runlua('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(self,ch) return ch end}
            local ch=character(0)
            ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={
                inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=4,inheritedOriginInstructorId='i'}}}}
            local locked=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_vitality','slot5',false)
            assert(not locked.ok and locked.code=='SKILL_SLOT_LOCKED')
            local result=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_vitality','slot1',false)
            assert(result.ok)
            assert(ch.skillSlots.slot1=='unique_v2_vitality')
            assert(ch.skillSlotMetadata.slot1.source=='INHERITED' and ch.skillSlotMetadata.slot1.inheritedLevel==4)
            assert(_GrowthLogic:HasGeneralSkill(ch,'unique_v2_vitality'))
            assert(ch.pendingLevelUps.count==0)
        ''')

    def test_top_grade_config_and_invalid_final_choices_are_rejected(self):
        self.rows['SkillGradeRollData'][0]['grade']='ULTIMATE'
        self.runlua('''
            local parsed=_SkillGrowthRuleCatalogLogic:ParseSkillGradeRollData(
                _DataService:GetTable('SkillGradeRollData'),{PROBABILITY_PERCENT_SCALE=100})
            assert(parsed==false)
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(self,ch) return ch end}
            local top=_SkillDefinitionCatalogLogic:GetSkillIdsByGrade('ULTIMATE')[1]
            for _,id in ipairs({top,'skill_guard','unique_v2_vitality'}) do
                local ch=character(4)
                ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={generalSkillId=id}}}}
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o',id,'slot5',false)
                assert(not r.ok and r.code=='SKILL_CANDIDATE_INVALID')
                assert(ch.skillSlots.slot5=='')
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
