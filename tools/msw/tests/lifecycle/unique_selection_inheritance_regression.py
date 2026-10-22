"""Production legacy migration, owned-skill selection, retirement and persistence.

CSV-backed catalogs and production Lua run in the host harness. Native storage/UI
are separate Maker checks; these tests do not claim engine coverage.
"""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class UniqueSelectionInheritance(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ('UniqueSkillEvolutionCatalogLogic', 'SkillInheritancePolicyLogic', 'GrowthChoiceLogic'):
            self.h.load_class(name)
        self.h.load_class('MasterDataValueLogic', {'CopyValue'})
        self.h.load_class('CharacterDataComponent', {'EquipUniqueSkill'})
        support = self.h.load_class('CharacterDataSupportLogic', {'BuildCombatantSnapshotCore'})
        # The generic host loader only lowers single-line +=. This production
        # method contains a multiline ternary; preserve its entire RHS as one expression.
        source = (ROOT / 'RootDesk/MyDesk/Character/Domain/CharacterDataSupportLogic.mlua').read_text(encoding='utf-8-sig')
        body = re.search(r'method table BuildCombatSkillSlotContext\(table character\)\n(.*?)\n\tend', source, re.S).group(1)
        body, lowered = re.subn(r'slotSkillScore \+= (.*?)(?=\n\t{4}(?:else|end))',
                               lambda m: 'slotSkillScore = slotSkillScore + (' + m[1] + ')', body, flags=re.S)
        self.assertEqual(lowered, 2)
        support.BuildCombatSkillSlotContext = self.lua.eval('function(self, character)\n' + body + '\nend')
        self.h.load_class('AsyncSnapshotLogic', {'CopyValue', 'ProjectPublicCombatant'})
        self.h.load_class('FacilityJobDomainLogic', {'GetMinimumActiveRoster', 'ClaimJob_HandlePromote', 'ClaimJob_HandleRetire', 'CountActiveMembers'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv').open(encoding='utf-8-sig', newline='') as f:
            rows = list(csv.DictReader(f))
        data = self.lua.table_from({'GetRowCount': lambda _: len(rows),
                                   'GetCell': lambda _, i, key: rows[i - 1][key]})
        previous = self.lua.globals()._DataService.GetTable
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda owner, name: data if name == 'UniqueSkillEvolutionData' else previous(owner, name)})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as f:
            monsters = {r['skillId']: {'id': r['skillId'], 'name': r['displayName'], 'grade': r['grade']} for r in csv.DictReader(f)}
        self.lua.globals().monsters = self.lua.table_from(monsters, recursive=True)
        # Text is a native presentation port, not an inheritance decision stub.
        # Read the actual localized reasons; unknown keys fail rather than turning
        # a rejected fifth-grade candidate into a generic success fixture.
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/LocaleCharacterData.csv').open(
                encoding='utf-8-sig', newline='') as f:
            reasons = {r['Key']: r['ko'] for r in csv.DictReader(f)
                       if r['Key'].startswith('skill.inheritance.reason.')}
        self.lua.globals()._PresentationCopyCatalogLogic = self.lua.table_from({
            'Text': lambda _, key: reasons[key]})
        self.lua.execute('''
            catalog = _UniqueSkillEvolutionCatalogLogic
            assert(catalog:EnsureLoaded())
            _MonsterSkillCatalogLogic = {Get=function(self,id) return monsters[id] end}
            function character(promotion)
                return {characterId='test-character', uniqueSkillId='unique_v2_vitality',
                    uniqueSkillLevel=promotion+1, promotion=promotion, runLockId='', retired=false,
                    equipmentVersion=0, injury={severity=0}, skillSlots={}, skillSlotMetadata={}}
            end
            function monster(grade)
                for id, row in pairs(monsters) do if row.grade==grade then return id end end
            end
            function allowed(ch)
                local ids={}
                for _,c in ipairs(_SkillInheritancePolicyLogic:BuildCandidates(ch)) do
                    if c.allowed then table.insert(ids,c.skillId) end
                end
                return ids
            end
            _SkillGrowthRuleCatalogLogic = {GetMaximumPowerScoreLevel=function() return 5 end,
                GetUnlockedSlotCount=function(self,p) return p+1 end}
        ''')

    def test_all_ten_lineages_keep_selection_and_unlock_history(self):
        self.lua.execute('''
            assert(#catalog:GetIds()==10)
            for _,id in ipairs(catalog:GetIds()) do
                for p=0,4 do
                    local ch=character(p) ch.uniqueSkillId=id
                    assert(catalog:NormalizeSelection(ch))
                    assert(ch.equippedUniqueSkillId==id..'_s'..tostring(p+1))
                    assert(#catalog:GetUnlockedSkills(ch)==p+1)
                    for stage=1,p+1 do
                        ch.equippedUniqueSkillId=id..'_s'..tostring(stage)
                        assert(catalog:ValidateSelection(ch,ch.equippedUniqueSkillId,false)=='OK')
                        assert(not catalog:NormalizeSelection(ch))
                        local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(ch))
                        assert(catalog:GetEquipped(restored).stage==stage)
                        assert(restored.uniqueSkillLevel==p+1)
                    end
                end
            end
        ''')

    def test_selection_rejects_wrong_lineage_locked_stage_and_busy_characters(self):
        self.lua.execute('''
            local ch=character(2)
            assert(catalog:ValidateSelection(ch,'unique_v2_vitality_s4',false)=='UNIQUE_SKILL_LOCKED')
            assert(catalog:ValidateSelection(ch,'unique_v2_frost_s1',false)=='UNIQUE_SKILL_INVALID')
            assert(catalog:ValidateSelection(ch,'unique_v2_vitality',false)=='UNIQUE_SKILL_INVALID')
            assert(catalog:ValidateSelection(ch,'unique_v2_vitality_s1',true)=='CHARACTER_JOB_LOCKED')
            ch.runLockId='run'
            assert(catalog:ValidateSelection(ch,'unique_v2_vitality_s1',false)=='CHARACTER_RUN_LOCKED')
            ch.runLockId='' ch.retired=true
            assert(catalog:ValidateSelection(ch,'unique_v2_vitality_s1',false)=='CHARACTER_RETIRED')
        ''')

    def test_versioned_selection_is_idempotent_and_combat_uses_selected_stage(self):
        self.lua.execute('''
            local component=_CharacterDataComponent
            persisted={dataVersion=7,characters={character(2)}}
            component.CreateWorkingCopy=function() return _MasterDataValueLogic:CopyValue(persisted) end
            component.RestorePayload=function(self,raw) persisted=_HttpService:JSONDecode(raw) end
            local result=component:EquipUniqueSkill('test-character','unique_v2_vitality_s1',7,'select-1',false)
            assert(result.ok and result.mutated and result.version==8)
            assert(persisted.characters[1].uniqueSkillLevel==3)
            assert(component:EquipUniqueSkill('test-character','unique_v2_vitality_s1',7,'select-1',false).ok)
            assert(component:EquipUniqueSkill('test-character','unique_v2_vitality_s2',7,'stale',false).code=='VERSION_CONFLICT')
            local snapshot=_CharacterDataSupportLogic:BuildCombatantSnapshotCore(persisted.characters[1],{},
                {skillSlots={},skillMastery={},generalSkillIds={},unlockedSlots=3},10000)
            assert(snapshot.uniqueSkillId=='unique_v2_vitality_s1' and snapshot.uniqueSkillLevel==1)
            assert(persisted.dataVersion==8 and persisted.characters[1].equipmentVersion==1)
        ''')

    def test_promotion_unlocks_next_skill_without_replacing_selection(self):
        self.h.load_class('CharacterGenerationCatalogLogic', {'StableHash'})
        self.h.load_class('DeterministicRandomLogic', {'LegacyCharacterHashV1', 'Djb2HashV1', 'Djb2HashFromSeedV1'})
        self.lua.execute('''
            _CharacterLifecycleCatalogLogic={GetLifecycleRule=function() return {promotionPotentialCap=100} end,
                GetLevelCap=function(_,promotion) return 10*(promotion+1) end}
            _CharacterProgressionRepositoryLogic={GetMaxLevel=function() return 50 end}
            _FacilityTrainingPolicyLogic={GetPotentialGain=function() return 0 end,RollPotentialGain=function() return 0 end}
            _FacilityScoutPolicyLogic={RollPersonalityTag=function() return 'TEST' end}
            local ch=character(2) ch.potential=0 ch.overflowExp=0
            ch.equippedUniqueSkillId='unique_v2_vitality_s1'
            assert(_FacilityJobDomainLogic:ClaimJob_HandlePromote({},ch,{jobId='job',seed=1}).ok)
            assert(ch.promotion==3 and ch.uniqueSkillLevel==4)
            assert(ch.equippedUniqueSkillId=='unique_v2_vitality_s1')
            _SettlementRewardPolicyLogic={ApplyExperienceToCharacter=function(self,c)
                catalog:NormalizeSelection(c)
            end}
            ch.overflowExp=100
            assert(_FacilityJobDomainLogic:ClaimJob_HandlePromote({},ch,{jobId='overflow',seed=2}).ok)
            assert(ch.promotion==4 and ch.uniqueSkillLevel==5)
            ch=character(0) ch.potential=0 ch.overflowExp=100
            assert(_FacilityJobDomainLogic:ClaimJob_HandlePromote({},ch,{jobId='early-overflow',seed=3}).ok)
            assert(ch.promotion==1 and ch.uniqueSkillLevel==2)
        ''')

    def test_inherited_stages_survive_combat_and_public_snapshot_without_locked_slots(self):
        self.lua.execute('''
            _CharacterDomainLogic={GetUnlockedSkillSlotCount=function(self,p) return p+1 end}
            _SkillGrowthRuleCatalogLogic.GetMasteryMaxLevel=function() return 5 end
            _SkillGrowthRuleCatalogLogic.GetPowerScore=function() return 0 end
            _SkillGrowthRuleCatalogLogic.GetOwnedPowerScore=function() return 0 end
            _SkillDefinitionCatalogLogic={GetSkill=function() return nil end,
                GetOwnedSkill=function() return nil end}
            _SnapshotMatchCatalogLogic={GetRuleInteger=function() return 10000 end}
            _AppearanceCodeLogic={EnsureCode=function() return {} end}
            local ch=character(3)
            ch.equippedUniqueSkillId='unique_v2_vitality_s1'
            ch.skillSlots={slot1='unique_v2_gravity_s3', slot2=monster('COMMON'),
                slot3='unique_v2_flurry', slot4='unique_v2_frost_s5', slot5='unique_v2_shadow_s4'}
            for i=1,5 do ch.skillSlotMetadata['slot'..i]={source='INHERITED', inheritedLevel=2} end
            local ctx=_CharacterDataSupportLogic:BuildCombatSkillSlotContext(ch)
            assert(ctx.unlockedSlots==4 and ctx.skillSlots.slot5=='')
            assert(#ctx.inheritedUniqueSkillIds==2)
            assert(ctx.inheritedUniqueSkillIds[1]=='unique_v2_gravity_s3')
            assert(ctx.inheritedUniqueSkillIds[2]=='unique_v2_flurry_s2')
            local snapshot=_CharacterDataSupportLogic:BuildCombatantSnapshotCore(ch,{},ctx,10000)
            local public=_AsyncSnapshotLogic:ProjectPublicCombatant(snapshot,1)
            assert(public.uniqueSkillId=='unique_v2_vitality_s1' and public.uniqueSkillLevel==1)
            assert(#public.inheritedUniqueSkillIds==2)
            ctx.inheritedUniqueSkillIds[1]='changed-after-freeze'
            assert(public.inheritedUniqueSkillIds[1]=='unique_v2_gravity_s3')
            assert(public.inheritedUniqueSkillIds[2]=='unique_v2_flurry_s2')
        ''')

    def test_retirement_lists_all_unlocked_skills_and_four_general_slots(self):
        self.lua.execute('''
            local ch=character(3)
            ch.equippedUniqueSkillId='unique_v2_vitality_s1'
            for i,grade in ipairs({'COMMON','RARE','EPIC','LEGENDARY'}) do ch.skillSlots['slot'..i]=monster(grade) end
            ch.skillSlots.slot5=monster('COMMON')
            assert(#allowed(ch)==8)
            for stage=1,4 do
                local c=_SkillInheritancePolicyLogic:SelectCandidate(ch,'unique_v2_vitality_s'..stage)
                assert(c.ok and c.legacyLevel==stage)
            end
            ch.promotion=4 ch.uniqueSkillLevel=5 ch.skillSlots.slot5=monster('ULTIMATE')
            assert(#allowed(ch)==8 and #_SkillInheritancePolicyLogic:BuildCandidates(ch)==10)
            assert(_SkillInheritancePolicyLogic:SelectCandidate(ch,'unique_v2_vitality_s5').code=='LEGACY_TOP_GRADE_FORBIDDEN')
            assert(_SkillInheritancePolicyLogic:SelectCandidate(ch,ch.skillSlots.slot5).code=='LEGACY_TOP_GRADE_FORBIDDEN')
            assert(not _SkillInheritancePolicyLogic:SelectCandidate(ch,'unique_v2_frost_s1').ok)
        ''')

    def test_inherited_unique_keeps_exact_stage_when_equipped_and_reinherited(self):
        self.h.load_class('SkillLoadoutPolicyLogic')
        self.h.load_class('SkillDefinitionCatalogLogic', {'CanonicalUniqueSkillIdAtLevel'})
        with (ROOT/'RootDesk/MyDesk/Data/Catalogs/SkillSlotUnlockData.csv').open(encoding='utf-8-sig',newline='') as f:
            permissions={int(r['slotCount']): {'activeAllowed': r['activeAllowed']=='true',
                'topAllowed':r['topAllowed']=='true'} for r in csv.DictReader(f)}
        self.lua.globals().permissions=self.lua.table_from(permissions,recursive=True)
        self.lua.execute('''
            _FacilityTrainingDomainLogic={NormalizeCharacter=function(self,ch) return ch end}
            local canonicalAtLevel=_SkillDefinitionCatalogLogic.CanonicalUniqueSkillIdAtLevel
            _SkillDefinitionCatalogLogic={CanonicalSkillId=function() return '' end,
                GetUniqueSkill=function(self,id) return catalog:Get(id,1) end,
                CanonicalUniqueSkillId=function(self,id) return id end,GetSkill=function() return nil end,
                GetOwnedSkill=function() return nil end,
                EnsureLoaded=function() return true end,CanonicalUniqueSkillIdAtLevel=canonicalAtLevel}
            _SkillGrowthRuleCatalogLogic.EnsureLoaded=function() return true end
            _SkillGrowthRuleCatalogLogic.GetMaximumSlotCount=function() return 5 end
            _SkillGrowthRuleCatalogLogic.GetSlotPermission=function(_,i) return permissions[i] end
            _SkillGrowthRuleCatalogLogic.GetSystemNumber=function() return 3 end
            _SkillEconomyCatalogLogic={GetMaximumRetirementLegacyLevel=function() return 4 end}
            local ch=character(3)
            ch.pendingLevelUps={count=1,offersById={offer={state='SKILL_CHOICE',result={
                inheritedSkillId='unique_v2_frost_s4',inheritedSkillLevel=4,inheritedOriginInstructorId='teacher'}}}}
            local blocked=_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer','unique_v2_frost_s4','slot4',true)
            assert(not blocked.ok and blocked.code=='ACTIVE_SLOT_RESTRICTED')
            local result=_GrowthChoiceLogic:ResolveSkillChoice(ch,'offer','unique_v2_frost_s4','slot3',true)
            assert(result.ok and ch.skillSlots.slot3=='unique_v2_frost_s4')
            assert(ch.skillSlotMetadata.slot3.inheritedLevel==4)
            local c=_SkillInheritancePolicyLogic:SelectCandidate(ch,'unique_v2_frost_s4')
            assert(c.ok and c.legacyLevel==4 and c.originInstructorId=='teacher')
        ''')

    def test_retirement_claim_stores_selected_stage_as_instructor_without_downgrade(self):
        self.lua.execute('''
            _CharacterLifecycleCatalogLogic={NormalizeRetirementRewardKind=function() return 'INSTRUCTOR' end}
            _FacilityTrainingPolicyLogic={BuildRetirementReward=function() return {ok=true,facilityPoints=10,growthScore=20,kind='INSTRUCTOR',schemaVersion=1} end,
                FindInstructorTendencies=function() return {'str'} end,GetInstructorGrade=function() return 'COMMON' end}
            for stage=1,4 do
                local ch=character(4)
                local c=_SkillInheritancePolicyLogic:SelectCandidate(ch,'unique_v2_vitality_s'..stage)
                local state={assignments={},instructors={},retired={},retirementRewardTotals={instructorClaims=0}}
                local characters={['test-character']=ch,a={},b={},c={}}
                local job={retirementRewardKind='INSTRUCTOR',legacySkillId=c.skillId,legacySkillLevel=c.legacyLevel}
                assert(_FacilityJobDomainLogic:ClaimJob_HandleRetire(state,characters,ch,job,100).ok)
                local teacher=state.instructors['INST_test-character']
                assert(teacher.inheritedSkillId==c.skillId and teacher.inheritedSkillLevel==stage)
                assert(characters['test-character']==nil and ch.retired)
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
