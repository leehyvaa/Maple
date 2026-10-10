"""Exercise current catalog and saved ownership migration; native services are host ports."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests.storage import content_identity_id02_id04_regression as identity

ROOT = Path(__file__).resolve().parents[4]
REPLACEMENTS = json.loads((ROOT / 'tools/msw/fixtures/retired_monster_skill_replacements.json').read_text(encoding='utf-8'))


class Replacements(unittest.TestCase):
    def setUp(self):
        self.h = identity.IdentityResolution().load()
        self.h.load_class('SkillProjectionDomainLogic', only={'NormalizeSkillStoneStackables'})
        self.h.load_class('FacilityStatePolicyLogic', only={'MigrateRetiredMonsterSkills'})
        self.h.lua.globals().replacements = self.h.lua.table_from(REPLACEMENTS, recursive=True)
        tier_bosses = {r['monsterId'] for name in ('DungeonHiddenBossPoolData', 'DungeonDimensionalBossPoolData')
                       for r in identity.read_rows(name)}
        self.h.lua.globals()._DungeonContentRepositoryLogic = self.h.lua.table_from(
            {'IsTierBossMonster': lambda _, monster_id: monster_id in tier_bosses})

    def test_all_75_retired_ids_resolve_to_current_same_grade_and_slot_type(self):
        self.h.lua.execute('''
            assert(#replacements == 75)
            local catalog = _MonsterSkillCatalogLogic
            local ids = catalog:GetIds()
            assert(#ids == 189)
            for _, entry in ipairs(replacements) do
                assert(catalog.Rules[entry.sourceId] == nil)
                local skill = catalog:Get(entry.sourceId)
                assert(skill.id == entry.targetId and skill.grade == entry.grade and skill.kind == entry.kind)
                -- Ultimate is grade-owned (2026-10-04): every ULTIMATE-grade target needs the top slot.
                local placement = entry.grade == "ULTIMATE" and "ULTIMATE" or "COMMON"
                assert(_SkillLoadoutPolicyLogic:PlacementGrade(skill) == placement, entry.targetId)
                assert(skill.acquisitionEnabled == entry.acquisitionEnabled and skill.parameters.v2 ~= nil)
                assert(_SkillDefinitionCatalogLogic:CanonicalSkillId(entry.sourceId) == entry.targetId)
                local alias = string.gsub(entry.sourceId, "^skill_monster_", "MONSTER_")
                assert(_SkillDefinitionCatalogLogic:CanonicalSkillId(alias) == entry.targetId)
            end
            assert(catalog:Get("skill_monster_unknown_future") == nil)
        ''')

    def test_every_owned_skill_and_mastery_migrates_once(self):
        self.h.lua.execute('''
            for _, entry in ipairs(replacements) do
                local slot = entry.grade == "ULTIMATE" and "slot5" or "slot3"
                local ch = {characterId="migration", promotion=4, uniqueSkillId="unique_v2_vitality",
                    skillSlots={[slot]=entry.sourceId},
                    skillSlotMetadata={[slot]={skillId=entry.sourceId,masteryLevel=4,masteryExp=77,source="INHERITED"}}}
                assert(_CharacterDomainLogic:PreflightCharacterSkills(ch).ok)
                assert(_CharacterDomainLogic:MigrateRetiredSlotSkills(ch))
                assert(ch.skillSlots[slot] == entry.targetId)
                assert(ch.skillSlotMetadata[slot].skillId == entry.targetId)
                assert(ch.skillSlotMetadata[slot].masteryLevel == 4 and ch.skillSlotMetadata[slot].masteryExp == 77)
                assert(ch.skillSlotMetadata[slot].source == "INHERITED")
                assert(not _CharacterDomainLogic:MigrateRetiredSlotSkills(ch))
                assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch, {stats={},weaponDamageType="physical",weaponRange=1}).ok)
            end
        ''')

    def test_collision_preserves_current_slot_and_replaces_old_without_duplicate(self):
        self.h.lua.execute('''
            local old="skill_monster_boss_mix_golem_g2"
            local target=_MonsterSkillCatalogLogic:Get(old).id
            for _, oldSlot in ipairs({"slot1", "slot3"}) do
                local currentSlot=oldSlot=="slot1" and "slot3" or "slot1"
                local ch={promotion=4,skillSlots={[oldSlot]=old,[currentSlot]=target}}
                assert(_CharacterDomainLogic:MigrateRetiredSlotSkills(ch))
                assert(ch.skillSlots[currentSlot]==target and ch.skillSlots[oldSlot]~=target)
                local replacement=_MonsterSkillCatalogLogic:Get(ch.skillSlots[oldSlot])
                -- Same rarity as the converged target (root_crush, EPIC since the 2026-10-03 regrade).
                assert(replacement.grade=="EPIC" and replacement.skillType=="ACTIVE")
                assert(not _CharacterDomainLogic:MigrateRetiredSlotSkills(ch))
                assert(_SkillLoadoutPolicyLogic:ValidateLoadout(ch,{stats={}}).ok)
            end
        ''')

    def test_books_merge_quantities_once_and_preserve_unrelated_items(self):
        self.h.lua.execute('''
            local stackables={schemaVersion=1,material_wood=9}
            local expected={}
            for _, entry in ipairs(replacements) do
                stackables["skill_stone."..entry.sourceId]=2
                local alias=string.gsub(entry.sourceId,"^skill_monster_","MONSTER_")
                stackables["skill_stone."..alias]=3
                local key="skill_stone."..entry.targetId
                stackables[key]=1
                expected[key]=(expected[key] or 0)+5
            end
            assert(_SkillProjectionDomainLogic:NormalizeSkillStoneStackables(stackables))
            for key, quantity in pairs(expected) do assert(stackables[key]==quantity+1) end
            for _, entry in ipairs(replacements) do assert(stackables["skill_stone."..entry.sourceId]==nil) end
            assert(stackables.material_wood==9 and stackables.schemaVersion==1)
            assert(not _SkillProjectionDomainLogic:NormalizeSkillStoneStackables(stackables))
        ''')

    def test_instructors_pending_retirement_and_levelup_use_current_skills(self):
        self.h.lua.execute('''
            for _, entry in ipairs(replacements) do
                if entry.grade ~= "ULTIMATE" then
                    local state={instructors={teacher={inheritedSkillId=entry.sourceId,inheritedLevel=4},
                        unique={inheritedSkillId="unique_v2_vitality_s4"}},
                        jobs={pending={kind="RETIRE",state="READY",legacySkillId=entry.sourceId},
                            history={kind="RETIRE",state="CLAIMED",legacySkillId=entry.sourceId}}}
                    assert(_FacilityStatePolicyLogic:MigrateRetiredMonsterSkills(state))
                    assert(state.instructors.teacher.inheritedSkillId==entry.targetId)
                    assert(state.instructors.teacher.inheritedLevel==4)
                    assert(state.instructors.unique.inheritedSkillId=="unique_v2_vitality_s4")
                    assert(state.jobs.pending.legacySkillId==entry.targetId)
                    assert(state.jobs.history.legacySkillId==entry.sourceId)
                    assert(not _FacilityStatePolicyLogic:MigrateRetiredMonsterSkills(state))
                    local ch={pendingLevelUps={offersById={offer={state="SKILL_CHOICE",result={
                        generalSkillId=entry.sourceId,inheritedSkillId=entry.sourceId,
                        generalSkillCandidates={entry.sourceId}}}}}}
                    assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    local selected=_MonsterSkillCatalogLogic:Get(ch.pendingLevelUps.offersById.offer.result.generalSkillId)
                    assert(selected.grade==entry.grade and selected.skillType~="ULTIMATE")
                    assert(not _DungeonContentRepositoryLogic:IsTierBossMonster(selected.monsterId))
                    -- 1a187fe5: a mixed general+inherited offer is split; the teacher right moves to a
                    -- separate rollback-readable child offer and the parent keeps only the general choice.
                    local expectedInherited=entry.acquisitionEnabled and entry.targetId or entry.sourceId
                    local parent=ch.pendingLevelUps.offersById.offer
                    local child=ch.pendingLevelUps.offersById['offer:inherited']
                    assert(child and child.state=="SKILL_CHOICE" and child.parentOfferId=="offer"
                        and child.skillAcquisitionSource=="INHERITED")
                    assert(child.result.inheritedSkillId==expectedInherited)
                    assert(child.result.generalSkillId=="" and child.result.generalSkillCandidates==nil)
                    assert(parent.result.inheritedSkillId=="" and parent.inheritedOfferId=="offer:inherited")
                    assert(parent.skillChoiceSplitVersion==1
                        and parent.skillChoiceSplitOriginalResult.inheritedSkillId==expectedInherited)
                    assert(ch.pendingLevelUps.count==1)
                    assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
                    assert(ch.pendingLevelUps.count==1)
                end
            end
        ''')

    def test_pending_candidates_stay_distinct_and_match_their_projection(self):
        self.h.lua.execute('''
            local a="skill_monster_mon_lava_fire_dog"
            local b="skill_monster_mon_ruins_gatekeeper"
            local result={generalSkillId=a,generalSkillId2=b,generalSkillCandidates={a,b}}
            local ch={pendingLevelUps={offersById={offer={state="SKILL_CHOICE",result=result}}}}
            assert(_SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
            assert(result.generalSkillId~=result.generalSkillId2)
            assert(result.generalSkillCandidates[1]==result.generalSkillId)
            assert(result.generalSkillCandidates[2]==result.generalSkillId2)
            assert(not _SkillSelectionPolicyLogic:MigratePendingLevelUpSkills(ch))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
