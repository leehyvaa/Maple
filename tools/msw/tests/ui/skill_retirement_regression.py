"""Run production migration methods against all retired definitions and slot metadata."""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'RootDesk/MyDesk/Data/Catalogs'

def rows(name):
    with (DATA / (name + '.csv')).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

class Retirement(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SkillDefinitionCatalogLogic', only={
            'ResolveRetiredSlotSkill', 'GetSkillIdsByGrade', 'GetSlotSkillIds', 'GetUniqueSkillIds',
            'CanonicalOwnedSkillId', 'GetOwnedUniqueSkill'})
        self.h.load_class('CharacterDomainLogic', only={'MigrateRetiredSlotSkills',
            'BackfillCharacterSkills', 'ResolveDefaultUniqueSkillId'})
        self.h.load_class('CombatSkillCatalogLogic', only={'SelectUniqueSkillId'})
        self.h.load_class('UniqueSkillEvolutionCatalogLogic', only={'GetUnlockedLevel','GetEquipped','NormalizeSelection','GetUnlockedSkills','ValidateOwnership'})
        self.h.load_class('SkillSelectionPolicyLogic', only={'MigratePendingLevelUpSkills','ResolveLevelUpSkillId','ResolveInheritedSkillId'})
        skills = {r['skillId']: {'id': r['skillId'], 'kind': r['kind'], 'grade': r['grade']}
                  for r in rows('SkillCatalogData') if r['skillClass'] == 'SLOT'}
        monsters = {r['skillId']: {'id': r['skillId'], 'kind': r['kind'], 'grade': r['grade']}
                    for r in rows('MonsterSkillData')}
        self.old = skills.copy()
        skills.update(monsters)
        g = self.h.lua.globals()
        g.definitions = self.h.lua.table_from(skills, recursive=True)
        g.monsters = self.h.lua.table_from(monsters, recursive=True)
        g.monsterIds = self.h.lua.table_from(list(monsters))
        self.h.lua.execute('''
            c = _SkillDefinitionCatalogLogic
            c.Skills = definitions
            c.SlotAliasToSkillId = {}
            c.EnsureLoaded = function() return true end
            c.CanonicalSkillId = function(self,id) return definitions[id] and id or "" end
            _MonsterSkillCatalogLogic = {
                GetIds=function() return monsterIds end,
                GetAcquisitionIds=function() return monsterIds end,
                EnsureLoaded=function() return true end,
                Get=function(self,id) return monsters[id] end,
                -- a68c9f651: migrations read the current owned catalog; production GetOwned delegates to Get.
                GetOwned=function(self,id) return self:Get(id) end }
            _SkillCompatibilityCatalogLogic = {
                EnsureLoaded=function() return true end,
                IsKnownLegacySlot=function(self,id) return id~="" and definitions[id]~=nil and monsters[id]==nil end,
                IsKnownLegacyUnique=function(self,id) return id~="" and id~=nil end,
                GetLegacySlotCandidates=function()
                    local rows={}
                    for _, id in ipairs(monsterIds) do
                        local monster=monsters[id]
                        table.insert(rows,{candidateId=id, kind=monster.kind, grade=monster.grade})
                    end
                    return rows
                end,
                ResolveLegacyUnique=function(self, character)
                    local seed=_CharacterGenerationCatalogLogic:StableHash("unique-first-job-backfill:"
                        ..(character.characterId or "")..":"..(character.templateId or "")
                        ..":"..(character.baseName or character.displayName or ""))
                    local index=seed % #families
                    if index<0 then index=index+#families end
                    return families[index+1]
                end
            }
            _CharacterGenerationCatalogLogic = {StableHash=function(self,s)
                local n=0 for i=1,#s do n=(n*31+s:byte(i))%100000 end return n end}
            families={"unique_v2_vitality","unique_v2_bulwark","unique_v2_flurry","unique_v2_ignition",
                "unique_v2_frost","unique_v2_lightning","unique_v2_venom","unique_v2_shadow",
                "unique_v2_gravity","unique_v2_resonance"}
            _UniqueSkillEvolutionCatalogLogic.GetIds=function() return families end
            -- a68c9f651: the production GetOwned guard (loaded catalog, stage 1..max) wraps the Get port below.
            _UniqueSkillEvolutionCatalogLogic.EnsureLoaded=function() return true end
            _UniqueSkillEvolutionCatalogLogic.MaximumStage=5
            _UniqueSkillEvolutionCatalogLogic.Get=function(self,id,level)
                for _,v in ipairs(families) do
                    local stage=string.match(id, "^"..v.."_s([1-5])$")
                    if v==id or stage then
                        stage=tonumber(stage) or level or 1
                        return {id=v,stage=stage,stageSkillId=v.."_s"..stage}
                    end
                end
            end
            c.GetUniqueSkill=function(self,id) return _UniqueSkillEvolutionCatalogLogic:Get(id) end
            _CombatSkillCatalogLogic.EnsureLoaded=function() return true end
            _SkillGrowthRuleCatalogLogic={GetMaximumPowerScoreLevel=function() return 5 end}
            _CharacterDomainLogic.BackfillSlotSkillMastery=function() return false end
            _CharacterDomainLogic.ReconcileSkillSlotUnlocks=function() return false end
        ''')

    def test_all_old_unique_ids_convert_once_and_preserve_level(self):
        old = ['unique_first_job_' + r['sourceSkillId'] for r in rows('SkillSourceData')
               if r['sourceSkillId']]
        old += [r['skillId'] for r in rows('SkillCatalogData') if r['skillClass'] == 'UNIQUE']
        check = self.h.lua.eval('''function(id)
            local ch={characterId="owned-1",templateId="legacy",uniqueSkillId=id,
                uniqueSkillLevel=5,skillSlots={slot1="",slot2="",slot3="",slot4="",slot5=""}}
            assert(_CharacterDomainLogic:BackfillCharacterSkills(ch))
            assert(_UniqueSkillEvolutionCatalogLogic:Get(ch.uniqueSkillId)~=nil)
            assert(ch.uniqueSkillLevel==5)
            local selected=ch.uniqueSkillId
            assert(not _CharacterDomainLogic:BackfillCharacterSkills(ch))
            assert(ch.uniqueSkillId==selected)
        end''')
        for id in old:
            check(id)

    def test_every_retired_slot_converts_and_keeps_kind(self):
        for old, definition in self.old.items():
            result = self.h.lua.eval('function(id) return c:ResolveRetiredSlotSkill(id,{}) end')(old)
            self.assertTrue(result.startswith('skill_monster_'), old)
            target = self.h.lua.globals().monsters[result]
            self.assertEqual(target['kind'], definition['kind'])
            self.assertEqual(target['grade'] == 'ULTIMATE', definition['grade'] == 'ULTIMATE' and definition['kind'] == 'ACTIVE')

    def test_existing_monster_and_mastery_survive_and_second_pass_is_noop(self):
        self.h.lua.execute('''
            first=c:ResolveRetiredSlotSkill("skill_power_strike",{})
            character={skillSlots={slot1=first,slot2="skill_power_strike",slot3="skill_guard",slot4="",slot5=""},
                skillSlotMetadata={slot2={skillId="skill_power_strike",masteryLevel=4,masteryExp=77}}}
            assert(_CharacterDomainLogic:MigrateRetiredSlotSkills(character))
            assert(character.skillSlots.slot1==first)
            assert(character.skillSlots.slot2~=first)
            assert(character.skillSlots.slot4=="")
            assert(character.skillSlotMetadata.slot2.skillId==character.skillSlots.slot2)
            assert(character.skillSlotMetadata.slot2.masteryLevel==4)
            assert(character.skillSlotMetadata.slot2.masteryExp==77)
            assert(not _CharacterDomainLogic:MigrateRetiredSlotSkills(character))
        ''')

    def test_every_offer_band_is_monster_only(self):
        for grade in ['COMMON','RARE','EPIC','LEGENDARY','ULTIMATE']:
            result = self.h.lua.eval('function(g) return c:GetSkillIdsByGrade(g) end')(grade)
            self.assertGreater(len(result), 0)
            self.assertTrue(all(v.startswith('skill_monster_') for v in result.values()))
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/MonsterSkillData.csv').open(encoding='utf-8-sig', newline='') as stream:
            catalog_count = sum(1 for _ in csv.DictReader(stream))
        self.assertEqual(len(self.h.lua.eval('c:GetSlotSkillIds()')), catalog_count)

    def test_inherited_unique_slot_and_metadata_are_preserved(self):
        self.h.lua.execute('''
            local ch={skillSlots={slot1='unique_v2_vitality'},
                skillSlotMetadata={slot1={skillId='unique_v2_vitality',source='INHERITED',
                    inheritedLevel=4,masteryLevel=5,masteryExp=77,originInstructorId='teacher'}}}
            assert(not _CharacterDomainLogic:MigrateRetiredSlotSkills(ch))
            assert(ch.skillSlots.slot1=='unique_v2_vitality')
            assert(ch.skillSlotMetadata.slot1.inheritedLevel==4)
            assert(ch.skillSlotMetadata.slot1.masteryLevel==5 and ch.skillSlotMetadata.slot1.masteryExp==77)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
