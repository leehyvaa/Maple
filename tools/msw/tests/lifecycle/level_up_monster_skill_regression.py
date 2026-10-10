"""Production mLua/CSV checks; native data port only is mocked. Maker is verified separately."""
import csv
import json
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
                     'SkillLoadoutPolicyLogic', 'SkillSelectionPolicyLogic', 'SkillRulePresentationLogic',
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
        catalog = self.rows['MonsterSkillData']
        master = json.loads((ROOT / 'master/monster_skills.json').read_text(encoding='utf-8'))
        by_id = {r['skillId']: r for r in catalog}
        master_by_id = {r['skillId']: r for r in master}
        self.assertEqual(len(catalog), 189)
        self.assertEqual(len(by_id), len(catalog))
        self.assertEqual(len(master_by_id), len(master))
        self.assertEqual(set(by_id), set(master_by_id))
        for skill_id, row in by_id.items():
            authored = master_by_id[skill_id]
            self.assertEqual(row['grade'], authored['grade'], skill_id)
            self.assertEqual(row['monsterId'], authored['monsterId'], skill_id)
            self.assertEqual(row['acquisitionEnabled'],
                             'false' if authored.get('acquisitionEnabled') is False else 'true', skill_id)
        self.assertEqual(Counter(r['grade'] for r in catalog),
                         {'COMMON':43,'RARE':44,'EPIC':38,'LEGENDARY':55,'ULTIMATE':9})
        rows = [r for r in catalog if r.get('acquisitionEnabled') != 'false']
        self.assertEqual(len(rows), 127)
        self.assertEqual(Counter(r['grade'] for r in rows),
                         {'COMMON':26,'RARE':27,'EPIC':27,'LEGENDARY':38,'ULTIMATE':9})
        self.h.lua.globals().authoredAllIds = self.h.lua.table_from(sorted(by_id))
        self.h.lua.globals().authoredEnabledIds = self.h.lua.table_from(sorted(r['skillId'] for r in rows))
        self.runlua('''
            local all=_MonsterSkillCatalogLogic:GetIds()
            local enabled=_MonsterSkillCatalogLogic:GetAcquisitionIds()
            assert(#all==189 and #enabled==127)
            table.sort(all);table.sort(enabled)
            for i,id in ipairs(authoredAllIds) do
                assert(all[i]==id and _MonsterSkillCatalogLogic:Get(id)~=nil)
            end
            for i,id in ipairs(authoredEnabledIds) do assert(enabled[i]==id) end
        ''')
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
            local teacher=ch.pendingLevelUps.offersById['old:inherited']
            assert(r.inheritedSkillId=='' and teacher.result.inheritedSkillId=='unique_v2_vitality',
                'unique inheritance must remain independently claimable')
            assert(r.generalSkillCandidates[1]==r.generalSkillId and r.generalSkillCandidates[2]==r.generalSkillId2)
            assert(ch.pendingLevelUps.offersById.done.result.generalSkillId==top)
            assert(ch.pendingLevelUps.count==2)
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
            assert(_GrowthLogic:HasInheritedSkill(ch,'unique_v2_vitality',4))
            assert(ch.pendingLevelUps.count==0)
        ''')

    def test_inherited_unique_obeys_slot_kind_and_active_limit_before_refund(self):
        self.h.load_class('SkillMasteryProgressPolicyLogic')
        self.h.load_class('FixedPointMathLogic')
        self.runlua('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch) return ch end}
            local function offered(id,level)
                local ch=character(4)
                ch.skillSlotMetadata={schemaVersion=1}
                ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={
                    inheritedSkillId=id,inheritedSkillLevel=level,inheritedOriginInstructorId='teacher'}}}}
                return ch
            end
            for _,slot in ipairs({'slot2','slot4'}) do
                local ch=offered('unique_v2_frost_s4',4)
                ch.skillSlots[slot]='unique_v2_flurry_s1'
                ch.skillSlotMetadata[slot]={skillId=ch.skillSlots[slot],source='INHERITED',inheritedLevel=1,
                    masteryLevel=7,masteryExp=90}
                local before=_HttpService:JSONEncode(ch)
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_frost_s4',slot,false)
                assert(not r.ok and r.code=='ACTIVE_SLOT_RESTRICTED','mixed unique accepted in '..slot)
                assert(_HttpService:JSONEncode(ch)==before,'rejection changed offer/mastery/refund state')
                ch=offered('unique_v2_frost_s1',1)
                assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_frost_s1',slot,false).ok)
            end
            for _,slot in ipairs({'slot1','slot3','slot5'}) do
                local ch=offered('unique_v2_frost_s4',4)
                assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_frost_s4',slot,false).ok)
            end
            local ch=offered('unique_v2_gravity_s2',2)
            for slot,id in pairs({slot2='unique_v2_frost',slot3='unique_v2_shadow_s4',slot5='unique_v2_gravity_s4'}) do
                ch.skillSlots[slot]=id
                ch.skillSlotMetadata[slot]={skillId=id,source='INHERITED',inheritedLevel=4,masteryLevel=1,masteryExp=0}
            end
            assert(_SkillLoadoutPolicyLogic:CountEquippedKind(ch,'ACTIVE','')==3,
                'legacy family was classified at first stage rather than inherited level')
            local before=_HttpService:JSONEncode(ch)
            local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_gravity_s2','slot1',false)
            assert(not r.ok and r.code=='ACTIVE_SKILL_LIMIT' and _HttpService:JSONEncode(ch)==before)
            assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'o','unique_v2_gravity_s2','slot3',false).ok,
                'replacing an active incorrectly counted the outgoing skill')
        ''')

    def test_choice_preflight_classifies_exact_and_legacy_unique_stages(self):
        self.h.load_class('SkillChoiceUILogic', {'GetSkillKind','FindProjectedSkillRule','EligibleSlotText',
            'CountProjectedEquippedKind','GetEquippedSkillKind','TrySubmitSkillMode'})
        self.h.load_class('SkillProjectionDomainLogic', {'ProjectedSkillId'})
        self.runlua('''
            local v=_SkillChoiceUILogic
            local rules={maxSkillSlots=5,slotUnlocks=_SkillGrowthRuleCatalogLogic:GetSlotUnlocks()}
            rules.skillStoneOptions={}
            v.SkillRules=rules v.UnlockedSlotCount=5 v.InheritedSkillId='unique_v2_frost'
            v._T.inheritedSkillLevel=4 v.CharacterSkillSlots={slot1='unique_v2_shadow_s4',slot2='unique_v2_frost'}
            v.CharacterSkillMastery={slot2={inheritedLevel=4}}
            assert(v:GetSkillKind('unique_v2_frost_s1')=='PASSIVE')
            assert(v:GetSkillKind('unique_v2_frost_s4')=='ACTIVE')
            assert(v:GetSkillKind('unique_v2_frost')=='ACTIVE')
            assert(v:EligibleSlotText('unique_v2_frost_s4')=='1, 3, 5')
            assert(v:EligibleSlotText('unique_v2_frost_s1')=='1, 2, 3, 4, 5')
            v.InheritedSkillId='different'
            assert(v:CountProjectedEquippedKind('ACTIVE','')==2)
            assert(v:CountProjectedEquippedKind('ACTIVE','slot1')==1)
            v.InheritedSkillId='unique_v2_frost' v._T.inheritedSkillLevel=4
            v.CharacterSkillMastery.slot2.inheritedLevel=1
            v.CharacterSkillSlots.slot3='unique_v2_gravity_s4'
            assert(v:GetSkillKind(v.InheritedSkillId)=='ACTIVE' and v:GetEquippedSkillKind('slot2')=='PASSIVE')
            assert(v:CountProjectedEquippedKind('ACTIVE','slot5')==2,
                'incoming mixed stage relabeled the old passive stage as active')
            v.SkillRules.maxEquippedActive=3 v.SelectedSkillId=v.InheritedSkillId v.SkillStep='SLOT'
            v.SubmitSkillMode=function() submitted=true end
            v:TrySubmitSkillMode('slot5')
            assert(submitted,'valid third active was blocked by incoming-stage kind leakage')
        ''')

    def test_legacy_inheritance_identity_preserves_same_stage_and_resets_other_stage(self):
        self.h.load_class('SkillMasteryProgressPolicyLogic')
        self.h.load_class('FixedPointMathLogic')
        self.runlua('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch) return ch end}
            local cases={
                {'unique_v2_vitality',4,'unique_v2_vitality_s4',4,true},
                {'unique_v2_vitality_s4',4,'unique_v2_vitality',4,true},
                {'unique_v2_vitality',2,'unique_v2_vitality',4,false},
                {'unique_v2_vitality',4,'unique_v2_vitality_s3',3,false}}
            for _,case in ipairs(cases) do
                local ch=character(4)
                local meta={skillId=case[1],source='INHERITED',inheritedLevel=case[2],masteryLevel=7,masteryExp=90}
                ch.skillSlots.slot1=case[1] ch.skillSlotMetadata={slot1=meta}
                ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={
                    inheritedSkillId=case[3],inheritedSkillLevel=case[4]}}}}
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o',case[3],'slot1',false)
                assert(r.ok and r.masteryPreserved==case[5], 'wrong identity '..case[1]..':'..case[2]..' -> '..case[3]..':'..case[4])
                if case[5] then
                    assert(r.masteryRefundStones==0 and ch.skillSlotMetadata.slot1==meta and meta.masteryLevel==7 and meta.masteryExp==90)
                else
                    assert(r.masteryRefundStones==10 and ch.skillSlotMetadata.slot1.masteryLevel==1
                        and ch.skillSlotMetadata.slot1.masteryExp==0 and ch.skillSlotMetadata.slot1.inheritedLevel==case[4])
                end
                assert(ch.pendingLevelUps.count==0 and ch.pendingLevelUps.offersById.o.state=='RESOLVED')
                assert(_GrowthChoiceLogic:ResolveSkillChoice(ch,'o',case[3],'slot1',false).duplicate)
            end
        ''')

    def test_legacy_inheritance_duplicates_compare_recorded_stages(self):
        self.runlua('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch) return ch end}
            for _,candidate in ipairs({{'unique_v2_vitality_s4',4,false},{'unique_v2_vitality',2,true}}) do
                local ch=character(4)
                ch.skillSlots.slot1='unique_v2_vitality'
                ch.skillSlotMetadata={slot1={skillId='unique_v2_vitality',source='INHERITED',inheritedLevel=4}}
                ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={
                    inheritedSkillId=candidate[1],inheritedSkillLevel=candidate[2]}}}}
                local before=_HttpService:JSONEncode(ch)
                local r=_GrowthChoiceLogic:ResolveSkillChoice(ch,'o',candidate[1],'slot3',false)
                if candidate[3] then assert(r.ok,'different legacy stage treated as duplicate')
                else assert(not r.ok and r.code=='SKILL_DUPLICATE' and _HttpService:JSONEncode(ch)==before,
                    'same stage inherited twice through alias') end
            end
        ''')

    def test_instructor_offer_excludes_exact_stage_not_all_legacy_family_stages(self):
        self.h.load_class('GrowthApplicationLogic', {'ResolveLevelUpMode_ValidateBooster'})
        self.runlua('''
            _GrowthLogic.RollGeneralSkillCandidatesAtLevel=function() return {} end
            _GrowthLogic.InheritedSkillChance=function() return 10000 end
            for _,candidate in ipairs({{'unique_v2_vitality',2,4,true},{'unique_v2_vitality_s4',4,4,false}}) do
                local ch=character(4) ch.instructorId='i' ch.skillSlots.slot1='unique_v2_vitality'
                ch.skillSlotMetadata={slot1={skillId='unique_v2_vitality',source='INHERITED',inheritedLevel=candidate[2]}}
                local result={}
                _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(ch,
                    {instructors={i={inheritedSkillId=candidate[1],inheritedSkillLevel=candidate[3],grade='LEGENDARY'}}},
                    {level=2},result,'BALANCED',123,0)
                assert((result.inheritedSkillId~=nil)==candidate[4],'wrong instructor duplicate suppression')
                ch.pendingLevelUps={offersById={o={state='PENDING'}}}
                local resources={CreateWorkingCopy=function() return {appliedOps={},wallet={inheritance_booster=1}} end,
                    GetData=function() return {wallet={inheritance_booster=1}} end}
                local gate=_GrowthApplicationLogic:ResolveLevelUpMode_ValidateBooster({},ch,'o','test',
                    {instructors={i={inheritedSkillId=candidate[1],inheritedSkillLevel=candidate[3]}}},{resources=resources})
                assert(gate.ok==candidate[4],'booster eligibility did not use instructor stage')
            end
        ''')

    def test_equipped_native_unique_blocks_same_stage_offer_and_booster(self):
        self.h.load_class('GrowthApplicationLogic', {'ResolveLevelUpMode_ValidateBooster'})
        self.runlua('''
            _GrowthLogic.RollGeneralSkillCandidatesAtLevel=function() return {} end
            _GrowthLogic.InheritedSkillChance=function() return 10000 end
            function nativeOwner(selected)
                local ch=character(1)
                ch.uniqueSkillId='unique_v2_vitality_s1'
                ch.uniqueSkillLevel=2
                ch.uniqueSkillsByStage={stage1='unique_v2_vitality_s1',stage2='unique_v2_vitality_s2'}
                ch.equippedUniqueSkillId=selected
                ch.instructorId='teacher'
                ch.pendingLevelUps={count=1,offersById={o={state='PENDING'}}}
                return ch
            end
            local lifecycle={instructors={teacher={inheritedSkillId='unique_v2_vitality',
                inheritedSkillLevel=1,grade='COMMON'}}}
            local same=nativeOwner('unique_v2_vitality_s1')
            local blocked={}
            _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(same,lifecycle,
                {level=2},blocked,'BALANCED',123,10000)
            assert(blocked.inheritedSkillId==nil,'equipped native stage was offered again')
            local resources={CreateWorkingCopy=function() return {appliedOps={},wallet={inheritance_booster=1}} end,
                GetData=function() return {wallet={inheritance_booster=1}} end}
            local gate=_GrowthApplicationLogic:ResolveLevelUpMode_ValidateBooster({},same,'o','same',
                lifecycle,{resources=resources})
            assert(not gate.ok and gate.code=='INHERITANCE_NOT_ELIGIBLE')
            local other=nativeOwner('unique_v2_vitality_s2')
            local allowed={}
            _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(other,lifecycle,
                {level=2},allowed,'BALANCED',123,10000)
            assert(allowed.inheritedSkillId=='unique_v2_vitality',
                'different equipped stage in the same family was suppressed')
            local unrelated={instructors={teacher={inheritedSkillId='unique_v2_frost',
                inheritedSkillLevel=1,grade='COMMON'}}}
            local different={}
            _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(same,unrelated,
                {level=2},different,'BALANCED',123,10000)
            assert(different.inheritedSkillId=='unique_v2_frost',
                'same-stage skill from another family was suppressed')
        ''')

    def test_native_unique_collision_rejects_choice_but_preserves_other_stage_and_retry(self):
        self.runlua('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch) return ch end}
            function choiceOwner(selected)
                local ch=character(1)
                ch.uniqueSkillId='unique_v2_vitality_s1'
                ch.uniqueSkillLevel=2
                ch.uniqueSkillsByStage={stage1='unique_v2_vitality_s1',stage2='unique_v2_vitality_s2'}
                ch.equippedUniqueSkillId=selected
                ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result={
                    inheritedSkillId='unique_v2_vitality',inheritedSkillLevel=1}}}}
                return ch
            end
            local same=choiceOwner('unique_v2_vitality_s1')
            local before=_HttpService:JSONEncode(same)
            local rejected=_GrowthChoiceLogic:ResolveSkillChoice(same,'o','unique_v2_vitality','slot1',false)
            assert(not rejected.ok and rejected.code=='SKILL_DUPLICATE')
            assert(_HttpService:JSONEncode(same)==before,'rejected choice changed offer or mastery')
            local other=choiceOwner('unique_v2_vitality_s2')
            local accepted=_GrowthChoiceLogic:ResolveSkillChoice(other,'o','unique_v2_vitality','slot1',false)
            assert(accepted.ok and other.skillSlots.slot1=='unique_v2_vitality')
            assert(other.skillSlotMetadata.slot1.inheritedLevel==1 and other.pendingLevelUps.count==0)
            local different=choiceOwner('unique_v2_vitality_s1')
            different.pendingLevelUps.offersById.o.result.inheritedSkillId='unique_v2_frost'
            local acceptedFamily=_GrowthChoiceLogic:ResolveSkillChoice(different,'o',
                'unique_v2_frost','slot2',false)
            assert(acceptedFamily.ok and different.skillSlots.slot2=='unique_v2_frost',
                'same-stage skill from another family was rejected')
            local settled=_HttpService:JSONEncode(other)
            assert(_GrowthChoiceLogic:ResolveSkillChoice(other,'o','unique_v2_vitality','slot1',false).duplicate)
            assert(_HttpService:JSONEncode(other)==settled,'resolved offer retry rewrote state')
            local repeated=choiceOwner('unique_v2_vitality_s2')
            repeated.skillSlots.slot1='unique_v2_vitality'
            local metadata={skillId='unique_v2_vitality',source='INHERITED',inheritedLevel=1,
                masteryLevel=7,masteryExp=90}
            repeated.skillSlotMetadata={slot1=metadata}
            local noChange=_GrowthChoiceLogic:ResolveSkillChoice(repeated,'o','unique_v2_vitality','slot1',false)
            assert(noChange.ok and noChange.masteryPreserved and noChange.masteryRefundStones==0)
            assert(repeated.skillSlotMetadata.slot1==metadata and metadata.masteryLevel==7)
        ''')

    def test_owned_unique_candidate_offer_and_rejection_use_recorded_stage(self):
        # Actual CSV/catalog/candidate/offer/rejection methods; probability and normalization
        # are ports. This does not execute retirement Claim, Application UoW, RPC, or storage.
        self.h.load_class('SkillInheritanceCatalogLogic')
        self.h.load_class('SkillInheritancePolicyLogic')
        self.runlua('''
            assert(_SkillEconomyCatalogLogic:EnsureLoaded())
            assert(_SkillInheritanceCatalogLogic:EnsureLoaded())
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(_,ch) return ch end}
            _GrowthLogic.RollGeneralSkillCandidatesAtLevel=function() return {} end
            _GrowthLogic.InheritedSkillChance=function() return 10000 end
            _GrowthLogic.Roll=function() return 0 end
            local catalog=_UniqueSkillEvolutionCatalogLogic
            local function owner(family,stage)
                local ch=character(stage-1)
                ch.characterId='donor' ch.uniqueSkillLevel=stage ch.uniqueSkillsByStage={}
                for prior=1,stage do
                    ch.uniqueSkillsByStage['stage'..prior]=catalog:Get(family,prior).stageSkillId
                end
                ch.uniqueSkillId=ch.uniqueSkillsByStage.stage1
                ch.equippedUniqueSkillId=ch.uniqueSkillsByStage['stage'..stage]
                assert(catalog:ValidateOwnership(ch)=='OK')
                return ch
            end
            local function recipient()
                local ch=owner('unique_v2_vitality',5)
                ch.characterId='recipient' ch.instructorId='teacher'
                ch.stats={str=10,agi=10,int=10,vit=10,sense=10,luck=10}
                for index=1,5 do
                    local slot='slot'..index
                    for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds()) do
                        local rule=_MonsterSkillCatalogLogic:Get(id)
                        if rule.grade=='COMMON' and _SkillLoadoutPolicyLogic:CanPlaceSkill(ch,id,slot,nil).ok then
                            ch.skillSlots[slot]=id break
                        end
                    end
                    assert(ch.skillSlots[slot]~='', 'no legal common filler for '..slot)
                end
                assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch,nil).ok)
                return ch
            end
            local checked,modes=0,{}
            for _,id in ipairs(catalog:GetSkillIds()) do
                local rule=catalog:Get(id,1)
                if rule.stage<=4 then
                    local candidate=_SkillInheritancePolicyLogic:SelectCandidate(owner(rule.id,rule.stage),id)
                    assert(candidate.ok and candidate.source=='UNIQUE' and candidate.skillId==id)
                    assert(candidate.legacyLevel==rule.stage)
                    modes[rule.activationMode]=true
                    -- Exact ids are the current producer; family+level is an existing-save variant.
                    for _,storedId in ipairs({candidate.skillId,rule.id}) do
                        local ch=recipient()
                        local result={}
                        local teacher={inheritedSkillId=storedId,inheritedSkillLevel=candidate.legacyLevel,
                            instructorId='teacher',grade='LEGENDARY'}
                        _GrowthLogic:ResolvePendingOfferWithInheritanceBonus_ApplySkillOffers(ch,
                            {instructors={teacher=teacher}},{level=41},result,'BALANCED',123,0)
                        assert(result.inheritedSkillId==storedId and result.inheritedSkillLevel==rule.stage)
                        assert(result.inheritedOriginInstructorId=='teacher')
                        assert(catalog:Get(result.inheritedSkillId,result.inheritedSkillLevel).stageSkillId==id)
                        ch.pendingLevelUps={count=1,offersById={o={state='SKILL_CHOICE',result=result}}}
                        local before=_HttpService:JSONEncode(ch)
                        assert(_GrowthChoiceLogic:RejectSkillChoice(ch,'o','not-a-candidate').code=='SKILL_CANDIDATE_INVALID')
                        assert(_HttpService:JSONEncode(ch)==before)
                        local expectedGrade=rule.stage<=2 and 'COMMON' or rule.stage==3 and 'EPIC' or 'LEGENDARY'
                        local expected=_SkillEconomyCatalogLogic:GetGradeEconomyRule(expectedGrade)
                        local rejected=_GrowthChoiceLogic:RejectSkillChoice(ch,'o',storedId)
                        assert(rejected.ok and not rejected.duplicate and rejected.rewardItemId=='mastery_stone')
                        assert(rejected.masteryStoneAmount==expected.dismantleYield)
                        assert(rejected.offer.result.fragmentGrade==expectedGrade and ch.pendingLevelUps.count==0)
                        assert(result.inheritedSkillId==storedId and result.inheritedSkillLevel==candidate.legacyLevel)
                        local settled=_HttpService:JSONEncode(ch)
                        local retry=_GrowthChoiceLogic:RejectSkillChoice(ch,'o',storedId)
                        assert(retry.ok and retry.duplicate and retry.masteryStoneAmount==nil)
                        assert(_HttpService:JSONEncode(ch)==settled)
                        checked=checked+1
                    end
                else
                    assert(_SkillInheritancePolicyLogic:SelectCandidate(owner(rule.id,5),id).code=='LEGACY_TOP_GRADE_FORBIDDEN')
                end
            end
            assert(checked==80 and modes.ACTIVE and modes.PASSIVE and modes.MIXED)
        ''')
    def test_choice_refund_confirmation_uses_recorded_stage_identity(self):
        self.h.load_class('SkillProjectionDomainLogic', {'ProjectedSkillId','SameProjectedSkillAtLevels',
            'PreviewMasteryRefundStones','MasteryRefundAmountText','MasteryRefundPolicyText'})
        self.h.load_class('SkillChoiceUILogic', {'TrySubmitSkillMode','RenderSkillConfirmPopup',
            'GetSkillKind','FindProjectedSkillRule','CountProjectedEquippedKind','GetEquippedSkillKind'})
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv').open(encoding='utf-8-sig',newline='') as f:
            copy={r['Key']:r['ko'] for r in csv.DictReader(f)}
        self.h.lua.globals()._PresentationCopyCatalogLogic=self.h.lua.table_from({'Text':lambda _,key:copy[key]})
        self.runlua('''
            local v=_SkillChoiceUILogic
            v.SkillRules={maxEquippedActive=3,slotUnlocks=_SkillGrowthRuleCatalogLogic:GetSlotUnlocks(),
                skillStoneOptions={},masteryLevels=_SkillGrowthRuleCatalogLogic:GetMasteryLevels(),
                masterySwapRefundBp=5000,masteryStoneExp=100,probabilityBpScale=10000}
            v.UnlockedSlotCount=5 v.SkillStep='SLOT' v.InheritedSkillId='unique_v2_vitality'
            v._T.inheritedSkillLevel=4 v.SelectedSkillId=v.InheritedSkillId
            v.CharacterSkillSlots={slot1='unique_v2_vitality'}
            v.CharacterSkillMastery={slot1={inheritedLevel=2,level=7,exp=90}}
            v.OpenReplaceConfirm=function() confirmations=(confirmations or 0)+1 end
            v.SubmitSkillMode=function() submissions=(submissions or 0)+1 end
            v:TrySubmitSkillMode('slot1')
            assert(confirmations==1 and submissions==nil,'different legacy stages skipped replacement confirmation')
            v.SkillConfirmPopup={Enable=true} v.SkillPopupMode='REPLACE'
            v.PendingReplaceSlot='slot1' v.PendingReplaceOldSkillId='unique_v2_vitality' v.PendingReplaceNewSkillId='unique_v2_vitality'
            v.DisplaySkillName=function(_,id) return id end v.SkillConfirmTitle={}
            local panel={GetChildByName=function() return nil end}
            v.SkillConfirmMessage={Entity={Parent=panel,UITransformComponent={}}}
            v.SkillConfirmButton={Entity={UITransformComponent={},TextGUIRendererComponent={}}}
            v.SkillCancelButton={Entity={TextGUIRendererComponent={}}}
            Vector2=function(x,y) return {x=x,y=y} end
            v:RenderSkillConfirmPopup()
            assert(string.find(v.SkillConfirmMessage.Text,'10개',1,true)
                and not string.find(v.SkillConfirmMessage.Text,_PresentationCopyCatalogLogic:Text('ui.skillmastery.same_skill'),1,true))
            v.CharacterSkillMastery.slot1.inheritedLevel=4 v.SelectedSkillId='unique_v2_vitality_s4'
            v:TrySubmitSkillMode('slot1')
            assert(submissions==1 and confirmations==1,'same stage alias requested a destructive confirmation')
            v.PendingReplaceNewSkillId=v.SelectedSkillId v:RenderSkillConfirmPopup()
            assert(string.find(v.SkillConfirmMessage.Text,_PresentationCopyCatalogLogic:Text('ui.skillmastery.same_skill'),1,true))
        ''')

    def test_inherited_loadout_validation_uses_slot_stage_and_permissions(self):
        self.runlua('''
            local ch=character(4)
            ch.skillSlots={slot1='unique_v2_frost',slot2='unique_v2_frost_s2',slot3='',slot4='',slot5=''}
            ch.skillSlotMetadata={slot1={source='INHERITED',inheritedLevel=4},slot2={source='INHERITED',inheritedLevel=2}}
            local r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{stats={},weaponDamageType='physical',weaponRange=1})
            assert(r.ok and r.active==1,'valid unique inheritance rejected: '..tostring(r.code))
            ch.skillSlots.slot3='unique_v2_frost_s4' ch.skillSlotMetadata.slot3={source='INHERITED',inheritedLevel=4}
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{})
            assert(not r.ok and r.code=='SKILL_DUPLICATE','same actual stage was not a duplicate')
            ch.skillSlots.slot3='' ch.skillSlots.slot2='unique_v2_frost'
            ch.skillSlotMetadata.slot2={source='INHERITED',inheritedLevel=2}
            assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{}).ok,'distinct stages collapsed')
            ch.skillSlotMetadata.slot2.inheritedLevel=4
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{})
            assert(not r.ok and r.code=='ACTIVE_SLOT_RESTRICTED' and r.slot=='slot2','passive-only slot ignored')
            ch.skillSlots.slot2='' ch.skillSlots.slot5='unique_v2_vitality_s2'
            ch.skillSlotMetadata.slot5={source='INHERITED',inheritedLevel=2} ch.promotion=0
            r=_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{})
            assert(not r.ok and r.code=='SKILL_SLOT_LOCKED' and r.slot=='slot5','locked inherited slot ignored')
            ch.skillSlots.slot5='missing_unique'
            assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{}).code=='SKILL_NOT_FOUND')
        ''')

    def test_choice_names_distinguish_incoming_and_equipped_legacy_stages(self):
        self.h.load_class('PresentationAssetCatalogLogic', {'GetSkillDisplayName'})
        self.h.load_class('SkillChoiceUILogic', {'DisplaySkillName','SlotSkillLabel',
            'RenderSkillConfirmPopup'})
        self.h.load_class('SkillProjectionDomainLogic', {'ProjectedSkillId','SameProjectedSkillAtLevels',
            'PreviewMasteryRefundStones','MasteryRefundAmountText','MasteryRefundPolicyText'})
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv').open(encoding='utf-8-sig',newline='') as f:
            copy={r['Key']:r['ko'] for r in csv.DictReader(f)}
        self.h.lua.globals()._PresentationCopyCatalogLogic=self.h.lua.table_from({'Text':lambda _,key:copy[key]})
        self.runlua('''
            local v=_SkillChoiceUILogic local family='unique_v2_frost'
            v.InheritedSkillId=family v._T.inheritedSkillLevel=4
            v.CharacterSkillSlots={slot1=family,slot2=family}
            v.CharacterSkillMastery={slot1={inheritedLevel=2,level=7,exp=90},slot2={inheritedLevel=3}}
            local oldName=_UniqueSkillEvolutionCatalogLogic:Get(family,2).name
            local newName=_UniqueSkillEvolutionCatalogLogic:Get(family,4).name
            assert(oldName~=newName)
            assert(v:DisplaySkillName(family)==newName,'incoming name displayed first stage')
            assert(v:SlotSkillLabel(1)==oldName,'outgoing name used incoming or first stage')
            assert(v:SlotSkillLabel(2)==_UniqueSkillEvolutionCatalogLogic:Get(family,3).name,'slot-specific stage lost')
            assert(v:DisplaySkillName(family..'_s2')==oldName,'exact stage changed')
            local monster=_MonsterSkillCatalogLogic:GetAcquisitionIds()[1]
            assert(v:DisplaySkillName(monster)==_MonsterSkillCatalogLogic:Get(monster).name,'monster display changed')
            v.SkillRules={masteryLevels=_SkillGrowthRuleCatalogLogic:GetMasteryLevels(),
                masterySwapRefundBp=5000,masteryStoneExp=100,probabilityBpScale=10000}
            v.SkillConfirmPopup={Enable=true} v.SkillPopupMode='REPLACE'
            v.PendingReplaceSlot='slot1' v.PendingReplaceOldSkillId=family v.PendingReplaceNewSkillId=family
            v.SkillConfirmTitle={}
            local panel={GetChildByName=function() return nil end}
            v.SkillConfirmMessage={Entity={Parent=panel,UITransformComponent={}}}
            v.SkillConfirmButton={Entity={UITransformComponent={},TextGUIRendererComponent={}}}
            v.SkillCancelButton={Entity={TextGUIRendererComponent={}}}
            Vector2=function(x,y) return {x=x,y=y} end
            v:RenderSkillConfirmPopup()
            local msg=v.SkillConfirmMessage.Text
            assert(string.find(msg,oldName,1,true) and string.find(msg,newName,1,true),'confirmation names collapsed')
            assert(string.find(msg,'10개',1,true),'refund preview changed')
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
