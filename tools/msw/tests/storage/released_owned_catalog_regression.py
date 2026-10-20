"""Owned reads versus acquisition using real catalog parsers and frozen a23 definitions."""
import copy
import csv
import json
import os
import re
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
import mlua_test_harness as harness_module


def catalog_case(transform=None, source=ROOT):
    with patch.object(harness_module, 'ROOT', source):
        host = create_harness()
    lua = host.lua
    rows = {}
    for path in (source / 'RootDesk/MyDesk/Data').rglob('*.csv'):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            rows[path.stem] = list(csv.DictReader(stream))
    if transform:
        transform(rows)
    for declaration in rows['DataSetManifestData']:
        name = declaration['dataSetName']
        if name in rows and not name.startswith('RLS_') and name != 'CatalogReleaseIndexData':
            declaration['minRows'] = str(len(rows[name]))
    tables = {}
    for name, records in rows.items():
        def find(_, column, value, records=records):
            found = next((entry for entry in records if entry.get(column) == value), None)
            return None if found is None else lua.table_from({'GetItem': lambda _, key, entry=found: entry.get(key, '')})
        tables[name] = lua.table_from({'GetRowCount': lambda _, records=records: len(records),
                                      'GetCell': lambda _, row, column, records=records: records[int(row)-1].get(column, ''),
                                      'FindRow': find})
    lua.globals()._DataService = lua.table_from({'GetTable': lambda _, name: tables.get(name)})
    inventory = {path.stem: path for path in (source / 'RootDesk/MyDesk').rglob('*.mlua')}
    loaded = set()
    def load(name):
        if name in loaded or name not in inventory:
            return
        loaded.add(name)
        for child in re.findall(r'\b_([A-Z]\w*)\s*[:.]', inventory[name].read_text(encoding='utf-8-sig')):
            load(child)
        host.load_class(name)
    for name in ['SkillDefinitionCatalogLogic', 'EquipmentCatalogLogic', 'CharacterLifecycleCatalogLogic',
                 'SquadRuleCatalogLogic', 'CombatSkillCatalogLogic']:
        load(name)
    lua.execute('''
        owned_enabled=true
        if _CatalogResiliencePortLogic then _CatalogResiliencePortLogic:RegisterPolicyPort(function(flag)return owned_enabled end) end
        _DataStorageService=setmetatable({},{__index=function()error('owned catalog account IO')end})
        assert(_SkillDefinitionCatalogLogic:EnsureLoaded(),table.concat(security_error_logs,'|'))
        assert(_EquipmentCatalogLogic:EnsureLoaded())
        assert(_CharacterLifecycleCatalogLogic:EnsureLoaded())
        assert(_SquadRuleCatalogLogic:EnsureLoaded())
    ''')
    return host, rows, load


class ReleasedOwnedCatalog(unittest.TestCase):
    def test_corrupt_history_never_substitutes_unknown_definitions(self):
        def transform(rows):
            rows['ReleasedOwnedDefinitionData'][0]['definitionJson']='{}'
        host, _, _=catalog_case(transform)
        host.lua.execute('''
            assert(not _ReleasedOwnedCatalogLogic:EnsureHistory())
            assert(_ReleasedOwnedCatalogLogic:Get('EQUIPMENT','made_up_item')==nil)
            assert(_ReleasedOwnedCatalogLogic:ReadLimit('promotionPotentialCap',50)==50)
            local current=_EquipmentCatalogLogic.TemplateOrder[1]
            assert(_EquipmentCatalogLogic:GetOwned(current)~=nil)
        ''')

    def test_unknown_slot_and_above_released_mastery_fail_before_any_normalization(self):
        host, _, load=catalog_case()
        load('CharacterDomainLogic')
        host.lua.execute('''
            local unique=_UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]
            local character={characterId='fixture',promotion=0,uniqueSkillId=unique,uniqueSkillLevel=1,
                uniqueSkillsByStage={stage1=unique},skillSlots={slot1='not_a_released_skill'}}
            local raw=_HttpService:JSONEncode(character)
            assert(_CharacterDomainLogic:PreflightCharacterSkills(character).code=='CONTENT_REFERENCE_UNRESOLVED')
            assert(_HttpService:JSONEncode(character)==raw)
            character.skillSlots.slot1='';character.skillSlotMetadata={slot1={masteryLevel=11,masteryExp=0}}
            raw=_HttpService:JSONEncode(character)
            assert(_CharacterDomainLogic:PreflightCharacterSkills(character).code=='CHAR_RETAINED_MASTERY_UNAVAILABLE')
            assert(_HttpService:JSONEncode(character)==raw)
        ''')

    def test_direct_pipeline_rejects_retained_formation_increase_without_io(self):
        def transform(rows):
            for row in rows['SquadRuleData']:
                if row['ruleId'] in ('REGULAR_MEMBER_MAX','REGULAR_MEMBER_REQUIRED','CHAMPIONS_SOURCE_MEMBER_REQUIRED','LEAGUE_MEMBER_REQUIRED'):
                    row['integerValue']='2'
                elif row['ruleId']=='SPECIAL_MEMBER_REQUIRED':row['integerValue']='3'
        host, _, load = catalog_case(transform)
        load('PersistenceDomainRegistryLogic');load('SpecialFormationRulesLogic')
        host.load_class('SquadDataComponent')
        host.lua.execute('''
            local target=_SquadDataComponent
            local data={schemaVersion=1,dataVersion=7,activeSquadId='squad-01',
                squads={{squadId='squad-01',version=1,memberIds={'one','two','three'}}},specialFormations={schemaVersion=2}}
            for _,kind in ipairs({'RAID','LEAGUE','CHAMPIONS_A','CHAMPIONS_B'})do
                data.specialFormations[kind]=_SpecialFormationRulesLogic:NewFormation(kind)
            end
            local raw=_HttpService:JSONEncode(data)
            local context={owner={GetComponent=function(_,name)if name=='script.SquadDataComponent'then return target end end},
                memory={accountLayout={confirmed={Squads=raw}}},byteReport=function()return {overLimitKey='',warningKeys={}}end}
            data.squads[1].memberIds[3]='new';target:Hydrate(_HttpService:JSONEncode(data))
            assert(target:ValidatePayload())
            local result=_PersistenceWritePipelineLogic:CollectWritePayloads(context,{'Squads'},'TEST')
            assert(not result.ok and result.code=='CURRENT_CATALOG_WRITE_LIMIT')
            data.squads[1].memberIds[3]='three';data.dataVersion=8;target:Hydrate(_HttpService:JSONEncode(data))
            local allowed=_PersistenceWritePipelineLogic:CollectWritePayloads(context,{'Squads'},'TEST')
            assert(allowed.ok and allowed.values.Squads~=nil and context.memory.accountLayout.confirmed.Squads==raw)
        ''')

    def test_lower_mastery_curve_does_not_reduce_earned_level_or_grow_it(self):
        def transform(rows):
            row=next(row for row in rows['SkillSystemRuleData'] if row['ruleId']=='MASTERY_MAX_LEVEL')
            row['numberValue']='5'
            rows['SkillMasteryRuleData']=[row for row in rows['SkillMasteryRuleData'] if int(row['masteryLevel'])<=5]
            rows['SkillMasteryRuleData'][-1]['requiredExp']='0'
        host, _, load = catalog_case(transform)
        load('SkillMasteryProgressPolicyLogic')
        host.lua.execute('''
            local catalog=_SkillGrowthRuleCatalogLogic
            assert(catalog:GetMasteryMaxLevel()==5)
            assert(catalog:GetOwnedMasteryLevel(10).powerBp>catalog:GetMasteryLevel(10).powerBp)
            local result=_SkillMasteryProgressPolicyLogic:AdvanceMastery(8,11,123)
            assert(result.level==8 and result.exp==11 and result.levelsGained==0 and result.wasted==123)
            local raw=_HttpService:JSONEncode({characters={{characterId='c',potential=1,uniqueSkillId='same',uniqueSkillLevel=1,
                skillSlotMetadata={slot1={skillId='owned',masteryLevel=8,masteryExp=11}}}}})
            local after=_HttpService:JSONDecode(raw);after.dataVersion=2
            assert(_ReleasedOwnedWritePolicyLogic:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='OK')
            after.characters[1].skillSlotMetadata.slot1.masteryLevel=9
            assert(_ReleasedOwnedWritePolicyLogic:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='CURRENT_CATALOG_WRITE_LIMIT')
        ''')

    def test_representative_a23_save_new_on_save_off_read_and_a23_reload(self):
        import presentation_repair_rollback_regression as rollback
        private = os.environ.get('DE_RELEASED_SNAPSHOT')
        if not private:
            self.skipTest('DE_RELEASED_SNAPSHOT names an already-local representative copy')
        documents = [json.loads(line)['document'] for line in Path(private).read_text(encoding='utf-8-sig').splitlines()]
        domains = next(document['domains'] for document in documents if document['kind']=='DE_ACCOUNT_RESET_BACKUP')
        rollback.PresentationRepairRollbackRegression.setUpClass()
        try:
            old, _, old_load = catalog_case(source=rollback.PresentationRepairRollbackRegression.old_root)
            old_load('PersistenceDomainRegistryLogic');old_load('CharacterDataComponent')
            old.lua.globals().physical = old.lua.table_from(domains)
            old.lua.execute('''
                local registry=_PersistenceDomainRegistryLogic
                local expanded=_PersistenceAccountLayoutLogic:Expand(physical,registry:GetStorageKeys())
                assert(expanded.ok)
                local decoded=registry:DecodePayloads(expanded.values);assert(decoded.ok)
                _CharacterDataComponent:Hydrate(decoded.values.Characters)
                assert(_CharacterDataComponent:MigrateToCurrent().ok)
                local data=_CharacterDataComponent:CreateWorkingCopy()
                assert(#data.characters>0)
                data.characters[1].potential=70
                _CharacterDataComponent:RestorePayload(_HttpService:JSONEncode(data))
                assert(_CharacterDataComponent:ValidatePayload())
                released_logical=_CharacterDataComponent.PayloadJson
                local encoded=registry:EncodePayloads({Characters=released_logical},{'Characters'})
                assert(encoded.ok);released_stored=encoded.values.Characters
            ''')
            def transform(rows):
                rows['CharacterLifecycleRuleData'][0]['promotionPotentialCap']='50'
            current, _, current_load = catalog_case(transform)
            current_load('PersistenceDomainRegistryLogic');current_load('CharacterDataComponent')
            current.lua.globals().released_stored = old.lua.globals().released_stored
            current.lua.execute('''
                local registry=_PersistenceDomainRegistryLogic
                local decoded=registry:DecodePayloads({Characters=released_stored},{'Characters'});assert(decoded.ok)
                local target=_CharacterDataComponent
                target:Hydrate(decoded.values.Characters)
                assert(target:MigrateToCurrent().ok and target:ValidatePayload())
                local before=target.PayloadJson
                local changed=target:CreateWorkingCopy();changed.dataVersion=changed.dataVersion+1
                changed.lastActionId='owned-roundtrip'
                target:RestorePayload(_HttpService:JSONEncode(changed))
                assert(_ReleasedOwnedWritePolicyLogic:ValidateRawChange('Characters',before,target.PayloadJson)=='OK')
                assert(target:GetData().characters[1].potential==70)
                local encoded=registry:EncodePayloads({Characters=target.PayloadJson},{'Characters'});assert(encoded.ok)
                new_stored=encoded.values.Characters
                owned_enabled=false
                local off=registry:DecodePayloads({Characters=new_stored},{'Characters'});assert(off.ok)
                target:Hydrate(off.values.Characters)
                assert(target:MigrateToCurrent().ok and target:ValidatePayload())
                assert(target:GetData().characters[1].potential==70)
                new_logical=target.PayloadJson
            ''')
            old.lua.globals().new_stored = current.lua.globals().new_stored
            old.lua.execute('''
                local decoded=_PersistenceDomainRegistryLogic:DecodePayloads({Characters=new_stored},{'Characters'})
                assert(decoded.ok);_CharacterDataComponent:Hydrate(decoded.values.Characters)
                assert(_CharacterDataComponent:MigrateToCurrent().ok and _CharacterDataComponent:ValidatePayload())
                assert(_CharacterDataComponent:GetData().characters[1].potential==70)
                old_roundtrip=_CharacterDataComponent.PayloadJson
            ''')
            before=json.loads(old.lua.globals().released_logical)
            after=json.loads(old.lua.globals().old_roundtrip)
            self.assertTrue(before['characters']==after['characters'],'representative characters changed')
            for field in ('appliedOps','appliedOpOrder','resolvedOfferOrder','marketAcquisitionReceipts'):
                self.assertTrue(before.get(field)==after.get(field),field+' changed')
        finally:
            rollback.PresentationRepairRollbackRegression.tearDownClass()

    def test_memory_recovery_is_flagged_zero_io_and_rolls_back_partial_hydration(self):
        host, _, load = catalog_case()
        load('SpecialFormationRulesLogic')
        load('PersistenceDomainRegistryLogic')
        host.load_class('SquadDataComponent')
        host.lua.execute('''
            _ResiliencePolicyLogic={IsEnabled=function(_,flag)return owned_enabled end}
            _UtilLogic.ElapsedSeconds=100
            local target=_SquadDataComponent
            local data={schemaVersion=1,dataVersion=7,activeSquadId='squad-01',
                squads={{squadId='squad-01',version=1,memberIds={'one','two','three'}}},specialFormations={schemaVersion=2}}
            for _,kind in ipairs({'RAID','LEAGUE','CHAMPIONS_A','CHAMPIONS_B'})do
                data.specialFormations[kind]=_SpecialFormationRulesLogic:NewFormation(kind)
            end
            local raw=_HttpService:JSONEncode(data)
            target:Hydrate(raw);target._T.loadIsolation=true;target._T.loadIsolationRevision=4
            local manager={RequestReady=true,LoadComplete=true,LoadSucceeded=true,IsLoading=false,_T={loadIsolatedDomains={Squads='VALIDATION_FAILED'}}}
            local save={_T={accountLayout={confirmed={Squads=raw}},isolatedDomains={}},
                DomainGenerations={Squads=3,Resources=9},SavedDomainGenerations={Squads=3,Resources=8}}
            for _,key in ipairs(_PersistenceDomainRegistryLogic:LoadIsolationBlockedDomains('Squads'))do
                save._T.isolatedDomains[key]='VALIDATION_FAILED'
            end
            local owner={GetComponent=function(_,name)
                if name=='script.PlayerDBManagerComponent'then return manager end
                if name=='script.PlayerSaveCoordinatorComponent'then return save end
                if name=='script.SquadDataComponent'then return target end
            end}
            owned_enabled=false
            assert(_ReleasedOwnedReadRecoveryLogic:TryRecover(owner).code=='FEATURE_DISABLED')
            owned_enabled=true;save._T.pendingWriteRecovery={}
            assert(_ReleasedOwnedReadRecoveryLogic:TryRecover(owner).code=='REPAIR_BUSY')
            save._T.pendingWriteRecovery=nil
            local hydrate=target.Hydrate
            target.Hydrate=function(self,payload)hydrate(self,payload);self.PayloadJson='partial';error('inject')end
            assert(_ReleasedOwnedReadRecoveryLogic:TryRecover(owner).code=='OWNED_INSTALL_FAILED')
            assert(target.PayloadJson==raw and target._T.loadIsolation and manager._T.loadIsolatedDomains.Squads)
            target.Hydrate=hydrate
            local recovered=_ReleasedOwnedReadRecoveryLogic:TryRecover(owner)
            assert(recovered.ok and recovered.recoveredCount==1)
            assert(target:GetData().dataVersion==7 and target.PayloadJson==raw)
            assert(manager._T.loadIsolatedDomains.Squads==nil and next(save._T.isolatedDomains)==nil)
            assert(save.DomainGenerations.Resources==9 and save.SavedDomainGenerations.Resources==8)
            assert(save._T.accountLayout.confirmed.Squads==raw and save.DomainGenerations.Squads==3)
            assert(not _ReleasedOwnedReadRecoveryLogic:TryRecover(owner).ok)
            target._T.loadIsolation=true;target._T.loadIsolationRevision=5
            manager._T.loadIsolatedDomains.Squads='VALIDATION_FAILED'
            save._T.isolatedDomains.Squads='VALIDATION_FAILED'
            local context={owner=owner,memory=save._T,operationBusy=function()return false end,writeBusy=function()return false end}
            owned_enabled=false;_PersistenceRecoverySupportLogic:ScheduleScopedRepair(context)
            assert(context.memory.scopedRepairProbe==nil)
            owned_enabled=true;_PersistenceRecoverySupportLogic:ScheduleScopedRepair(context)
            assert(context.memory.scopedRepairProbe~=nil)
            _PersistenceRecoverySupportLogic:TryScopedRepair(context)
            assert(target:GetData()~=nil and manager._T.loadIsolatedDomains.Squads==nil)
        ''')

    def test_uow_rejects_increase_before_dirty_defer_or_native_submission(self):
        def transform(rows):
            rows['CharacterLifecycleRuleData'][0]['promotionPotentialCap']='50'
        host, _, _ = catalog_case(transform)
        host.load_class('PersistenceUnitOfWorkLogic')
        host.lua.execute('''
            local old=_HttpService:JSONEncode({characters={{characterId='owned',potential=70,uniqueSkillLevel=1,uniqueSkillId='same'}}})
            local target={PayloadJson=_HttpService:JSONEncode({characters={{characterId='owned',potential=71,uniqueSkillLevel=1,uniqueSkillId='same'}}}),
                RestorePayload=function(self,raw)self.PayloadJson=raw end}
            local manager={MarkDomainsDirty=function()error('must reject before dirty')end,
                SaveDomainsAtomicAndWait=function()error('must not submit')end}
            local unit={ok=true,manager=manager,entries={{target=target,domainKey='Characters',payloadJson=old}}}
            local result=_PersistenceUnitOfWorkLogic:Commit(unit,{reason='TEST',deferKeys={'Characters'}})
            assert(not result.ok and result.code=='CURRENT_CATALOG_WRITE_LIMIT' and target.PayloadJson==old)
            assert(not unit.committed)
        ''')

    def test_lower_squad_member_limit_keeps_raw_members_and_strict_write_limit(self):
        def transform(rows):
            for row in rows['SquadRuleData']:
                if row['ruleId'] in ('REGULAR_MEMBER_MAX','REGULAR_MEMBER_REQUIRED','CHAMPIONS_SOURCE_MEMBER_REQUIRED','LEAGUE_MEMBER_REQUIRED'):
                    row['integerValue']='2'
                elif row['ruleId']=='SPECIAL_MEMBER_REQUIRED':
                    row['integerValue']='3'
        host, _, load = catalog_case(transform)
        load('SpecialFormationRulesLogic')
        host.load_class('SquadDataComponent')
        host.lua.execute('''
            local component=_SquadDataComponent
            local data={schemaVersion=1,dataVersion=7,activeSquadId='SQUAD:1',squads={},specialFormations={schemaVersion=2}}
            data.squads[1]={squadId='SQUAD:1',version=1,memberIds={'one','two','three'}}
            for _,kind in ipairs({'RAID','LEAGUE','CHAMPIONS_A','CHAMPIONS_B'})do
                data.specialFormations[kind]=_SpecialFormationRulesLogic:NewFormation(kind)
            end
            local raw=_HttpService:JSONEncode(data)
            component:Hydrate(raw)
            assert(component:ValidatePayload())
            local migrated=component:MigrateToCurrent()
            assert(migrated.ok and #component:GetData().squads[1].memberIds==3)
            local policy=_ReleasedOwnedWritePolicyLogic
            local before=_HttpService:JSONEncode(component:GetData())
            local changed=_MasterDataValueLogic:CopyValue(component:GetData())
            changed.dataVersion=8
            assert(policy:ValidateRawChange('Squads',before,_HttpService:JSONEncode(changed))=='OK')
            changed.squads[1].memberIds[3]='new'
            assert(policy:ValidateRawChange('Squads',before,_HttpService:JSONEncode(changed))=='CURRENT_CATALOG_WRITE_LIMIT')
            table.remove(changed.squads[1].memberIds)
            assert(policy:ValidateRawChange('Squads',before,_HttpService:JSONEncode(changed))=='OK')
            owned_enabled=false
            component:Hydrate(before);assert(component:ValidatePayload() and #component:GetData().squads[1].memberIds==3)
        ''')

    def test_lower_potential_keeps_existing_value_but_rejects_new_increase(self):
        def transform(rows):
            rows['CharacterLifecycleRuleData'][0]['promotionPotentialCap']='50'
        host, _, _ = catalog_case(transform)
        host.lua.execute('''
            local policy=_ReleasedOwnedWritePolicyLogic
            local before={characters={{characterId='owned',potential=70,uniqueSkillId='same',uniqueSkillLevel=1}}}
            local after=_MasterDataValueLogic:CopyValue(before)
            local raw=_HttpService:JSONEncode(before)
            assert(_ReleasedOwnedCatalogLogic:ReadLimit('promotionPotentialCap',50)>=70)
            after.dataVersion=2
            assert(policy:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='OK')
            after.characters[1].potential=71
            assert(policy:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='CURRENT_CATALOG_WRITE_LIMIT')
            after.characters[1].potential=65
            assert(policy:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='OK')
            after.characters[1].characterId='new'
            assert(policy:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='CURRENT_CATALOG_WRITE_LIMIT')
            owned_enabled=false;after.characters[1].characterId='owned'
            assert(policy:ValidateRawChange('Characters',raw,_HttpService:JSONEncode(after))=='OK')
        ''')

    def test_native_fingerprint_aliases_flag_and_unknown_boundaries(self):
        host, _, _ = catalog_case()
        host.lua.execute('''
            local history=_ReleasedOwnedCatalogLogic
            assert(history:EnsureHistory() and history.ExpectedRows==466)
            assert(history:Get('LIMITS','a23').uniqueStages==5)
            assert(history:Get('SLOT','made_up_skill')==nil)
            assert(history:Get('EQUIPMENT','made_up_item')==nil)
            owned_enabled=false
            assert(history:Get('LIMITS','a23')~=nil and history:ReadLimit('uniqueStages',2)==5)
        ''')

    def test_removed_monster_skill_is_readable_and_executes_but_is_not_new_acquisition(self):
        removed = {}
        def transform(rows):
            row = next(row for row in rows['MonsterSkillData'] if row['kind'] == 'ACTIVE'
                       and sum(other['monsterId'] == row['monsterId'] for other in rows['MonsterSkillData']) > 1
                       and not json.loads(row['parametersJson']).get('bossSkillOrder'))
            removed['id'] = row['skillId']
            rows['MonsterSkillData'].remove(row)
        host, _, _ = catalog_case(transform)
        host.lua.globals().removed_skill = removed['id']
        host.lua.execute('''
            local definitions=_SkillDefinitionCatalogLogic
            assert(definitions:GetSkill(removed_skill)==nil)
            local owned=definitions:GetOwnedSkill(removed_skill)
            assert(owned and owned.id==removed_skill and owned.kind=='ACTIVE')
            assert(_MonsterSkillCatalogLogic:Get(removed_skill)==nil)
            assert(_MonsterSkillCatalogLogic:GetOwned(removed_skill).id==removed_skill)
            assert(_CombatSkillCatalogLogic:GetHeadlessSkill(removed_skill).effect~=nil)
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds())do assert(id~=removed_skill)end
            for _,id in ipairs(definitions:GetSkillIdsByGrade(owned.grade))do assert(id~=removed_skill)end
            owned_enabled=false;assert(definitions:GetOwnedSkill(removed_skill).id==removed_skill)
        ''')

    def test_removed_equipment_preserves_owned_projection_and_rejects_mint(self):
        removed = {}
        def transform(rows):
            row = next(row for row in rows['EquipmentCatalogData'] if row['slot'] == 'WEAPON' and row['level'] == '3')
            removed.update(id=row['templateId'], alias=row['legacyAlias'])
            rows['EquipmentCatalogData'].remove(row)
            rows['EquipmentAliasData'] = [r for r in rows['EquipmentAliasData'] if r['templateId'] != removed['id']]
            rows['EquipmentData'] = [r for r in rows['EquipmentData'] if r['equipmentId'] != removed['alias']]
        host, _, _ = catalog_case(transform)
        host.lua.globals().removed_item = removed['id']
        host.lua.execute('''
            local catalog=_EquipmentCatalogLogic
            assert(catalog:Get(removed_item)==nil and catalog:GetOwned(removed_item).id==removed_item)
            local item={kind='EQUIPMENT',itemInstanceId='owned-1',templateId=removed_item,
                equipmentLevel=3,powerScore=42,locked=true,accountBound=true,bonuses={attack=77},future='preserved'}
            local projected=catalog:ProjectCurrentItem(item)
            assert(projected.bonuses.attack==77 and projected.future=='preserved' and projected.locked)
            assert(item.templateId==removed_item and item.bonuses.attack==77)
            assert(catalog:BuildInventoryItem('new-1',removed_item,false)==nil)
        ''')

    def test_removed_unique_family_retains_recorded_stages_without_reroll(self):
        removed = {}
        def transform(rows):
            removed['family'] = rows['UniqueSkillEvolutionData'][0]['familyId']
            rows['UniqueSkillEvolutionData'] = [r for r in rows['UniqueSkillEvolutionData'] if r['familyId'] != removed['family']]
        host, _, _ = catalog_case(transform)
        host.lua.globals().removed_family = 'unique_v2_' + removed['family']
        host.lua.execute('''
            local catalog=_UniqueSkillEvolutionCatalogLogic
            assert(catalog:Get(removed_family,1)==nil)
            local character={promotion=4,uniqueSkillLevel=5,uniqueSkillsByStage={}}
            for stage=1,5 do
                local rule=catalog:GetOwned(removed_family,stage);assert(rule and rule.stage==stage)
                character.uniqueSkillsByStage['stage'..stage]=rule.stageSkillId
            end
            character.uniqueSkillId=character.uniqueSkillsByStage.stage1
            character.equippedUniqueSkillId=character.uniqueSkillsByStage.stage5
            local before=_HttpService:JSONEncode(character)
            assert(catalog:ValidateOwnership(character)=='OK')
            assert(not catalog:NormalizeSelection(character))
            assert(_HttpService:JSONEncode(character)==before and catalog:GetEquipped(character).stage==5)
            for _,id in ipairs(catalog:GetGenerationIdsForStage(1))do assert(id~=character.uniqueSkillId)end
        ''')


if __name__ == '__main__':
    unittest.main()
