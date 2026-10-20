"""Production stage pools, acquisition history, migration and promotion; host Lua only."""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class GeneralUniqueAcquisition(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.catalog = self.h.load_class("UniqueSkillEvolutionCatalogLogic")
        self.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe"})
        self.h.load_class("FacilityJobDomainLogic", {"ClaimJob_HandlePromote"})
        self.h.load_class("CharacterGenerationCatalogLogic", {"StableHash"})
        self.h.load_class("DeterministicRandomLogic", {"LegacyCharacterHashV1", "Djb2HashV1", "Djb2HashFromSeedV1"})
        self.h.load_class("CombatSkillCatalogLogic", {"SelectUniqueSkillId"})
        self.h.load_class("SkillInheritancePolicyLogic")
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/UniqueSkillEvolutionData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            self.rows = list(csv.DictReader(stream))
        self.bind(self.rows)
        self.lua.execute("""
            catalog = _UniqueSkillEvolutionCatalogLogic
            _CombatSkillCatalogLogic.EnsureLoaded = function() return true end
            _CharacterLifecycleCatalogLogic = {GetLifecycleRule=function() return {promotionPotentialCap=100} end,
                GetLevelCap=function(_,promotion) return 10*(promotion+1) end, GetMaxPromotion=function() return 4 end}
            _CharacterProgressionRepositoryLogic = {GetMaxLevel=function() return 50 end}
            _SkillGrowthRuleCatalogLogic = {GetMaximumPowerScoreLevel=function() return 5 end,
                GetMasteryMaxLevel=function() return 10 end}
            _FacilityTrainingPolicyLogic = {GetPotentialGain=function() return 0 end, RollPotentialGain=function() return 0 end}
            _FacilityScoutPolicyLogic = {RollPersonalityTag=function() return 'TEST' end}
            _DeterministicRandomLogic.LegacyFacilityPersonalitySeedV1 = function() return 1 end
            _SkillInheritanceCatalogLogic = {EnsureLoaded=function() return true end,
                IsAllowedLevel=function(_,level) return level<=4 end, GetUnlockedSlots=function() return 0 end}
            _PresentationCopyCatalogLogic = {Text=function(_,key) return key end}
            function newborn(seed)
                local id = _CombatSkillCatalogLogic:SelectUniqueSkillId('COMMON',seed)
                return {characterId='ordinary-test',promotion=0,potential=0,level=1,exp=0,overflowExp=0,
                    uniqueSkillId=id,uniqueSkillLevel=1,uniqueSkillsByStage={stage1=id},
                    equippedUniqueSkillId=id,runLockId='',retired=false,skillSlots={}}
            end
        """)

    def bind(self, rows):
        dataset = self.lua.table_from({"GetRowCount": lambda _: len(rows),
                                      "GetCell": lambda _, index, key: rows[index-1].get(key, "")})
        previous = self.lua.globals()._DataService.GetTable
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv").open(encoding="utf-8-sig", newline="") as stream:
            manifest_rows = list(csv.DictReader(stream))
        next(row for row in manifest_rows if row["dataSetName"] == "UniqueSkillEvolutionData")["minRows"] = str(len(rows))
        manifest = self.lua.table_from({"GetRowCount": lambda _: len(manifest_rows),
            "GetCell": lambda _, index, key: manifest_rows[index-1].get(key, "")})
        self.lua.globals()._DataService = self.lua.table_from({
            "GetTable": lambda owner, name: dataset if name == "UniqueSkillEvolutionData"
                else manifest if name == "DataSetManifestData" else previous(owner, name)})
        self.catalog.Families = None

    def test_birth_and_every_stage_roll_all_candidates_equally_without_family_filter(self):
        self.lua.execute("""
            for stage=1,5 do
                local pool=catalog:GetGenerationIdsForStage(stage)
                assert(#pool==10)
                for seed=0,#pool-1 do
                    assert(catalog:RollGeneralUniqueSkill(stage,seed)==pool[seed+1])
                    assert(catalog:Get(pool[seed+1],1).stage==stage)
                    if stage==1 then assert(newborn(seed).uniqueSkillId==pool[seed+1]) end
                end
            end
            assert(#catalog:GetSkillIds()==50)
        """)

    def test_client_stage_projection_never_reads_server_progression_or_manifest(self):
        self.catalog.IsClient = lambda _: True
        self.catalog.MaximumStage = 0
        dataset = self.lua.globals()._DataService.GetTable(None, "UniqueSkillEvolutionData")
        def public_table(_, name):
            self.assertEqual(name, "UniqueSkillEvolutionData")
            return dataset
        self.lua.globals()._DataService = self.lua.table_from({"GetTable": public_table})
        self.assertTrue(self.catalog.EnsureLoaded(self.catalog))
        self.assertEqual(self.catalog.GetMaximumStage(self.catalog), 5)
        self.assertEqual(len(self.catalog.GetSkillIds(self.catalog)), 50)

    def test_mixed_history_preserves_selection_and_rejects_unowned_same_stage(self):
        self.lua.execute("""
            local ch=newborn(0)
            local first=ch.uniqueSkillId
            for stage=2,5 do
                local result=catalog:GrantPromotionSkill(ch,stage,stage-1)
                assert(result.ok and not result.duplicate)
                ch.promotion=stage-1
                assert(catalog:ValidateOwnership(ch)=='OK')
                assert(ch.equippedUniqueSkillId==first)
                assert(#catalog:GetUnlockedSkills(ch)==stage)
                assert(catalog:ValidateSelection(ch,result.skillId,false)=='OK')
                assert(catalog:ValidateSelection(ch,catalog:GetGenerationIdsForStage(stage)[1],false)=='UNIQUE_SKILL_INVALID')
            end
            assert(ch.uniqueSkillsByStage.stage1=='unique_v2_vitality_s1')
            assert(ch.uniqueSkillsByStage.stage2=='unique_v2_bulwark_s2')
            ch.equippedUniqueSkillId=ch.uniqueSkillsByStage.stage3
            assert(catalog:GetEquipped(ch).stageSkillId=='unique_v2_flurry_s3')
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(ch))
            assert(not catalog:NormalizeSelection(restored))
            assert(catalog:ValidateOwnership(restored)=='OK')
            assert(catalog:GetEquipped(restored).stageSkillId==ch.equippedUniqueSkillId)
            local candidates=_SkillInheritancePolicyLogic:BuildCandidates(restored)
            assert(#candidates==5 and candidates[1].allowed and not candidates[5].allowed)
            assert(not _SkillInheritancePolicyLogic:SelectCandidate(restored,'unique_v2_vitality_s2').ok)
        """)

    def test_promotion_uses_real_job_hash_and_never_grants_an_entire_family(self):
        self.lua.execute("""
            local ch=newborn(0)
            for promotion=1,4 do
                local job={jobId='job-'..promotion,seed=promotion}
                local seed=_CharacterGenerationCatalogLogic:StableHash('general-unique-promotion:'
                    ..job.jobId..':'..job.seed..':'..ch.characterId)
                local expected=catalog:RollGeneralUniqueSkill(promotion+1,seed)
                local result=_FacilityJobDomainLogic:ClaimJob_HandlePromote({},ch,job)
                assert(result.ok and ch.promotion==promotion and ch.uniqueSkillLevel==promotion+1)
                assert(ch.uniqueSkillsByStage['stage'..(promotion+1)]==expected)
                assert(job.result.generalUniqueSkillId==expected)
                assert(ch.equippedUniqueSkillId==ch.uniqueSkillsByStage.stage1)
            end
        """)

    def test_repeated_grant_does_not_reroll_or_duplicate(self):
        self.lua.execute("""
            local ch=newborn(0)
            local first=catalog:GrantPromotionSkill(ch,2,3)
            ch.promotion=1
            local repeated=catalog:GrantPromotionSkill(ch,2,8)
            assert(first.ok and repeated.ok and repeated.duplicate and first.skillId==repeated.skillId)
            assert(#catalog:GetUnlockedSkills(ch)==2)
        """)

    def test_existing_earned_legacy_skills_migrate_once_and_future_roll_is_independent(self):
        self.lua.execute("""
            local ch={characterId='legacy',uniqueSkillId='unique_v2_vitality',uniqueSkillLevel=3,promotion=2,
                equippedUniqueSkillId='unique_v2_vitality_s1'}
            assert(catalog:NormalizeSelection(ch))
            assert(ch.uniqueSkillId=='unique_v2_vitality_s1' and ch.uniqueSkillsByStage.stage3=='unique_v2_vitality_s3')
            assert(not catalog:NormalizeSelection(ch))
            assert(catalog:GrantPromotionSkill(ch,4,1).skillId=='unique_v2_bulwark_s4')
            ch.promotion=3
            assert(catalog:ValidateOwnership(ch)=='OK')
        """)

    def test_single_stage_addition_and_generation_toggle_are_independent(self):
        clone = dict(self.rows[2])
        clone.update(familyId="extra_single", stageSkillId="unique_v2_extra_single_s3",
                     stage="3", sortOrder="101", behaviorKey="vitality")
        self.bind(self.rows + [clone])
        self.assertTrue(self.catalog.EnsureLoaded(self.catalog))
        self.assertEqual(len(self.catalog.GetSkillIds(self.catalog)), 51)
        self.assertEqual(len(self.catalog.GetGenerationIdsForStage(self.catalog, 3)), 11)
        self.assertEqual(len(self.catalog.GetGenerationIdsForStage(self.catalog, 1)), 10)
        self.assertEqual(self.catalog.RollGeneralUniqueSkill(self.catalog, 3, 10), clone["stageSkillId"])
        clone["generationEnabled"] = "false"
        self.bind(self.rows + [clone])
        self.assertTrue(self.catalog.EnsureLoaded(self.catalog))
        self.assertEqual(len(self.catalog.GetGenerationIdsForStage(self.catalog, 3)), 10)
        self.assertIsNotNone(self.catalog.Get(self.catalog, clone["stageSkillId"], 1))

    def test_corrupt_unresolved_and_unearned_history_fail_closed(self):
        self.lua.execute("""
            local ch=newborn(0)
            ch.uniqueSkillsByStage.stage1='unique_v2_unknown_s1'
            assert(catalog:ValidateOwnership(ch)=='CONTENT_REFERENCE_UNRESOLVED')
            ch=newborn(0); ch.uniqueSkillsByStage.stage3='unique_v2_vitality_s3'
            assert(catalog:ValidateOwnership(ch)=='UNIQUE_SKILL_HISTORY_INVALID')
            ch=newborn(0); ch.equippedUniqueSkillId='unique_v2_bulwark_s1'
            assert(catalog:ValidateOwnership(ch)=='UNIQUE_SKILL_HISTORY_INVALID')
            ch=newborn(0); ch.uniqueSkillsByStage.stage1='unique_v2_vitality'
            assert(catalog:ValidateOwnership(ch)=='UNIQUE_SKILL_HISTORY_INVALID')
        """)

    def test_empty_next_stage_pool_blocks_promotion_without_progress_mutation(self):
        self.lua.execute("""
            local ch=newborn(0)
            local before=_HttpService:JSONEncode(ch)
            catalog.GenerationByStage[2]={}
            local result=_FacilityJobDomainLogic:ClaimJob_HandlePromote({},ch,{jobId='empty',seed=1})
            assert(not result.ok and result.code=='GENERAL_UNIQUE_POOL_EMPTY')
            assert(_HttpService:JSONEncode(ch)==before)
        """)

    def test_empty_authored_stage_rejects_the_whole_catalog(self):
        rows = [dict(row, generationEnabled="false") if row["stage"] == "2" else row for row in self.rows]
        self.bind(rows)
        self.assertFalse(self.catalog.EnsureLoaded(self.catalog))
        self.assertIsNone(self.catalog.Families)
        self.assertTrue(any('STAGE_POOL_EMPTY stage=2' in str(line)
            for line in self.lua.globals().security_error_logs.values()))

    def test_legacy_missing_earned_definition_and_unknown_selection_fail_closed(self):
        self.h.load_class('CharacterDomainLogic', {'PreflightCharacterSkills', 'ResolveDefaultUniqueSkillId'})
        self.bind([row for row in self.rows if row['stageSkillId'] != 'unique_v2_vitality_s2'])
        self.lua.execute("""
            _SkillCompatibilityCatalogLogic={EnsureLoaded=function() return true end,
                IsKnownLegacyUnique=function() return false end}
            _MonsterSkillCatalogLogic={EnsureLoaded=function() return true end}
            _SkillDefinitionCatalogLogic={EnsureLoaded=function() return true end}
            local ch={uniqueSkillId='unique_v2_vitality',uniqueSkillLevel=3,promotion=2,
                equippedUniqueSkillId='unique_v2_vitality_s3'}
            local before=_HttpService:JSONEncode(ch)
            assert(catalog:ValidateOwnership(ch)=='CONTENT_REFERENCE_UNRESOLVED')
            local preflight=_CharacterDomainLogic:PreflightCharacterSkills(ch)
            assert(not preflight.ok and preflight.code=='CONTENT_REFERENCE_UNRESOLVED')
            assert(_HttpService:JSONEncode(ch)==before)
        """)
        self.bind(self.rows)
        self.lua.execute("""
            local ch={uniqueSkillId='unique_v2_vitality',uniqueSkillLevel=3,promotion=2,
                equippedUniqueSkillId='unique_v2_unknown_s2'}
            assert(catalog:ValidateOwnership(ch)=='CONTENT_REFERENCE_UNRESOLVED')
        """)

    def test_row_47_owned_unique_metadata_rejects_wrong_slot_without_changing_selection(self):
        self.h.load_class('CharacterDomainLogic', {'PreflightCharacterSkills', 'ResolveDefaultUniqueSkillId'})
        self.lua.execute("""
            _SkillCompatibilityCatalogLogic={EnsureLoaded=function()return true end,
                IsKnownLegacyUnique=function()return false end}
            _MonsterSkillCatalogLogic={EnsureLoaded=function()return true end}
            _SkillDefinitionCatalogLogic={EnsureLoaded=function()return true end}
            local ch=newborn(0)
            ch.skillSlots={slot1=ch.uniqueSkillId}
            ch.skillSlotMetadata={slot1={source='OWNED_UNIQUE'}}
            local before=_HttpService:JSONEncode(ch)
            local result=_CharacterDomainLogic:PreflightCharacterSkills(ch)
            assert(not result.ok and result.code=='SKILL_SLOT_INVALID')
            assert(_HttpService:JSONEncode(ch)==before)
            local other=''
            for _,id in ipairs(catalog:GetGenerationIdsForStage(1))do
                if id~=ch.uniqueSkillId then other=id;break end
            end
            assert(other~='')
            ch.skillSlots={slot5=other};ch.skillSlotMetadata={slot5={source='OWNED_UNIQUE'}}
            before=_HttpService:JSONEncode(ch)
            result=_CharacterDomainLogic:PreflightCharacterSkills(ch)
            assert(not result.ok and result.code=='UNIQUE_SKILL_INVALID')
            assert(_HttpService:JSONEncode(ch)==before)
        """)

    def test_promoted_market_generation_has_complete_independently_rolled_history(self):
        self.h.load_class('TransferMarketLogic', {'BuildDailyCharacter'})
        self.lua.execute("""
            local market=_TransferMarketLogic
            market.Rule=function(_,key)
                local values={DAILY_SEED_DAY_FACTOR=1009,DAILY_SEED_SLOT_FACTOR=13,
                    DAILY_SEED_MODULUS=100000,DAILY_LEVEL_SALT=1,DAILY_PROMOTION_SALT=2,
                    DAILY_POTENTIAL_SALT=3,DAILY_VARIANCE_SALT=4,WEAPON_RANGE_DIVISOR=1000}
                return assert(values[key],key)
            end
            market.PickMarketNpcArchetype=function() return {templateId='market-fixture',roleTag='GUARD',
                attackType='PHYSICAL',weaponRangeMilli=1000,levelMin=31,levelMax=40,promotionMin=3,promotionMax=3,
                potentialMin=80,potentialMax=80,abilityVarianceMax=0,abilityBase=30,abilityPerLevel=1,
                abilityPerPromotion=1,uniqueGradeByPromotion={['3']='COMMON'},uniqueLevelByPromotion={['3']=4},
                growthPolicyId='BALANCED'} end
            market.RollMarketNpcRange=function(_,seed,salt,low) return low end
            market.BuildMarketNpcStats=function() return {str=10,agi=10,int=10,vit=10,sense=5,luck=5} end
            _CharacterGenerationCatalogLogic.GetNameBySeed=function() return 'market-fixture' end
            _CharacterGenerationCatalogLogic.BuildAppearance=function() return {} end
            _CharacterDomainLogic = _CharacterDomainLogic or {ContinuousLevelVersion=2}
            local ch=market:BuildDailyCharacter(7,1)
            -- Fresh promotion 3 members occupy Lv31~40 and never receive general slot skills.
            assert(ch.level==31 and ch.promotion==3 and ch.levelVersion==2, tostring(ch.level))
            for slot=1,5 do assert(ch.skillSlots['slot'..slot]=='') end
            assert(ch~=nil and ch.uniqueSkillsByStage~=nil, 'market bypassed acquisition history')
            assert(catalog:ValidateOwnership(ch)=='OK' and #catalog:GetUnlockedSkills(ch)==4)
            assert(catalog:GetEquipped(ch).stage==4)
            local restored=_HttpService:JSONDecode(_HttpService:JSONEncode(ch))
            assert(not catalog:NormalizeSelection(restored))
            local first=catalog:Get(ch.uniqueSkillsByStage.stage1,1).family
            local mixed=false
            for stage=2,4 do if catalog:Get(ch.uniqueSkillsByStage['stage'..stage],1).family~=first then mixed=true end end
            assert(mixed, 'market still generated one lineage')
        """)

    def test_legacy_inherited_family_checks_the_actual_inherited_stage(self):
        self.h.load_class('CharacterDomainLogic', {'PreflightCharacterSkills', 'ResolveDefaultUniqueSkillId'})
        self.bind([row for row in self.rows if row['stageSkillId'] != 'unique_v2_vitality_s3'])
        self.lua.execute("""
            _SkillCompatibilityCatalogLogic={EnsureLoaded=function() return true end,
                IsKnownLegacyUnique=function() return false end}
            _MonsterSkillCatalogLogic={EnsureLoaded=function() return true end}
            _SkillDefinitionCatalogLogic={EnsureLoaded=function() return true end,
                CanonicalOwnedSkillId=function() return '' end,
                GetOwnedUniqueSkill=function(_,id) return catalog:GetOwned(id,1) end}
            local ch=newborn(0)
            ch.skillSlots={slot1='unique_v2_vitality'}
            ch.skillSlotMetadata={slot1={source='INHERITED',inheritedLevel=3}}
            local before=_HttpService:JSONEncode(ch)
            local result=_CharacterDomainLogic:PreflightCharacterSkills(ch)
            assert(not result.ok and result.code=='CONTENT_REFERENCE_UNRESOLVED')
            assert(_HttpService:JSONEncode(ch)==before)
        """)

    def test_maker_generation_fixture_accepts_independent_stages_and_expanded_catalog(self):
        """Run the native fixture body; infrastructure ports provide detached recruits and storage."""
        self.h.load_class('TestingFixtureRunnerLogic', {'RunFirstJobUniqueSkillFixture'})
        extra = dict(self.rows[2], familyId='review_extra', stageSkillId='unique_v2_review_extra_s3',
                     stage='3', sortOrder='101', behaviorKey='vitality')
        self.bind(self.rows + [extra])
        self.lua.execute("""
            Environment={IsMakerPlay=function() return true end,IsPublishedPlay=function() return false end}
            local errors, summaries = {}, {}
            log_error=function(message) table.insert(errors,message) end
            log=function(message) table.insert(summaries,message) end
            _CombatSkillCatalogLogic.GetSkillAtLevel=function(_,id) return catalog:Get(id,1) end
            _CombatSkillCatalogLogic.NormalizeUniqueSkillId=function(_,id) return id end
            function detachedRecruit(seed)
                local character=newborn(seed)
                character.skillFailStreak,character.skillFragments=0,0
                return character
            end
            _CharacterDataSupportLogic={BuildStarterRoster=function()
                return {ok=true,characters={detachedRecruit(0),detachedRecruit(1),detachedRecruit(2)}} end}
            _FacilityLogic={CreateState=function() return {} end}
            _FacilityScoutPolicyLogic.BuildScoutCharacter=function() return detachedRecruit(3) end
            _CharacterDomainLogic={BackfillCharacterSkills=function(_,character)
                if catalog:Get(character.uniqueSkillId or '',1)==nil then
                    character.uniqueSkillId=catalog:GetGenerationIdsForStage(1)[1]
                end
                return catalog:NormalizeSelection(character)
            end}
            _FacilityTrainingPolicyLogic.BuildRetirementCandidate=function(_,character,id)
                return _SkillInheritancePolicyLogic:SelectCandidate(character,id)
            end
            local validator={ValidateCharacter=function(_,character)
                return catalog:ValidateOwnership(character)=='OK' and character.skillFailStreak~=nil
                    and character.skillFragments~=nil
            end}
            _UserService={UserEntities={Values={{GetComponent=function(_,name)
                assert(name=='script.CharacterDataComponent')
                return validator
            end}}}}
            _PersistenceDomainRegistryLogic={GetDescriptor=function() return {} end}
            _PersistencePayloadCodecLogic={EncodePayload=function(_,raw) return {ok=true,storedJson=raw} end,
                DecodePayload=function(_,raw) return {ok=true,logicalJson=raw} end}
            _SkillProjectionDomainLogic={BuildClientRuleSnapshot=function()
                return {uniqueSkillOptions=catalog:GetSkillIds()} end}
            _TestingFixtureRunnerLogic:RunFirstJobUniqueSkillFixture()
            assert(#errors==0,table.concat(errors,'; '))
            local completed=false
            for _,message in ipairs(summaries) do
                if string.find(message,'FIRST_JOB_UNIQUE failed=0',1,true) then completed=true end
            end
            assert(completed,'fixture did not complete')
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
