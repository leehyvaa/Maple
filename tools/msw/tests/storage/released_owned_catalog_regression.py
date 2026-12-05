"""Current catalog ownership protection and a23 codec compatibility after retained definitions were removed."""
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
    def test_current_definitions_and_aliases_match_without_historical_fallback(self):
        host, rows, _ = catalog_case()
        self.assertNotIn('ReleasedOwnedDefinitionData', rows)
        host.lua.execute('''
            local equipment=_EquipmentCatalogLogic
            local id=equipment.TemplateOrder[1]
            assert(equipment:GetOwned(id).id==equipment:Get(id).id)
            assert(equipment:GetOwned('not-current')==nil)
            local unique=_UniqueSkillEvolutionCatalogLogic
            local uid=unique:GetGenerationIdsForStage(1)[1]
            assert(unique:GetOwned(uid,1).stageSkillId==unique:Get(uid,1).stageSkillId)
            assert(unique:GetReadMaximumStage()==unique:GetMaximumStage())
            assert(_SkillDefinitionCatalogLogic:GetOwnedSkill('not-current')==nil)
            assert(_ReleasedOwnedCatalogLogic==nil and _ReleasedOwnedReadRecoveryLogic==nil)
        ''')

    def test_unknown_skill_and_above_current_mastery_preserve_raw_before_migration(self):
        host, _, load = catalog_case()
        load('CharacterDataComponent')
        host.lua.execute('''
            local unique=_UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]
            local character={characterId='fixture',promotion=0,uniqueSkillId=unique,uniqueSkillLevel=1,
                uniqueSkillsByStage={stage1=unique},skillSlots={slot1='not_current'}}
            local target=_CharacterDataComponent
            local raw=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,characters={character}})
            target:Hydrate(raw)
            local result=target:MigrateToCurrent()
            assert(not result.ok and result.code=='CONTENT_REFERENCE_UNRESOLVED')
            assert(target.PayloadJson==raw)
            character.skillSlots.slot1='';character.skillSlotMetadata={slot1={masteryLevel=11,masteryExp=17}}
            raw=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,characters={character}})
            target:Hydrate(raw);result=target:MigrateToCurrent()
            assert(not result.ok and result.code=='CHAR_RETAINED_MASTERY_UNAVAILABLE')
            assert(target.PayloadJson==raw)
        ''')

    def test_removed_monster_skill_has_no_execution_definition_and_preserves_owned_record(self):
        removed={}
        def transform(rows):
            row=next(row for row in rows['MonsterSkillData'] if row['kind']=='ACTIVE'
                     and sum(other['monsterId']==row['monsterId'] for other in rows['MonsterSkillData'])>1
                     and not json.loads(row['parametersJson']).get('bossSkillOrder'))
            removed['id']=row['skillId']; rows['MonsterSkillData'].remove(row)
        host, _, load=catalog_case(transform)
        load('CharacterDomainLogic')
        host.lua.globals().removed_skill=removed['id']
        host.lua.execute('''
            assert(_SkillDefinitionCatalogLogic:GetOwnedSkill(removed_skill)==nil)
            assert(_MonsterSkillCatalogLogic:GetOwned(removed_skill)==nil)
            assert(_CombatSkillCatalogLogic:GetHeadlessSkill(removed_skill)==nil)
            local unique=_UniqueSkillEvolutionCatalogLogic:GetGenerationIdsForStage(1)[1]
            local character={characterId='fixture',promotion=0,uniqueSkillId=unique,uniqueSkillLevel=1,
                uniqueSkillsByStage={stage1=unique},skillSlots={slot1=removed_skill}}
            local raw=_HttpService:JSONEncode(character)
            assert(not _CharacterDomainLogic:PreflightCharacterSkills(character).ok)
            assert(_HttpService:JSONEncode(character)==raw)
            for _,id in ipairs(_MonsterSkillCatalogLogic:GetAcquisitionIds())do assert(id~=removed_skill)end
        ''')

    def test_removed_equipment_preserves_raw_bindings_and_never_executes_stored_effects(self):
        removed={}
        def transform(rows):
            row=next(row for row in rows['EquipmentCatalogData'] if row['slot']=='WEAPON' and row['level']=='3')
            removed.update(id=row['templateId'],alias=row['legacyAlias'])
            rows['EquipmentCatalogData'].remove(row)
            rows['EquipmentAliasData']=[r for r in rows['EquipmentAliasData'] if r['templateId']!=removed['id']]
            rows['EquipmentData']=[r for r in rows['EquipmentData'] if r['equipmentId']!=removed['alias']]
        host, _, load=catalog_case(transform)
        load('PlayerInventorySupportLogic');load('PlayerInventoryComponent')
        host.lua.globals().removed_item=removed['id']
        host.lua.execute('''
            local item={kind='EQUIPMENT',itemInstanceId='owned-1',templateId=removed_item,
                equipmentLevel=3,powerScore=42,locked=true,accountBound=true,bonuses={attack=77},future='preserved'}
            local data={schemaVersion=2,growthDataVersion=3,dataVersion=8,capacity=100,
                items={schemaVersion=1,['owned-1']=item},equippedByCharacter={schemaVersion=1,c={weapon='owned-1'}},
                stackables={schemaVersion=1},appliedOps={schemaVersion=1,receipt=true}}
            local raw=_HttpService:JSONEncode(data)
            local result=_PlayerInventorySupportLogic:BuildMigrateToCurrent(data)
            assert(not result.ok and result.code=='INVENTORY_CONTENT_REFERENCE_UNRESOLVED')
            assert(_HttpService:JSONEncode(data)==raw)
            _PlayerInventoryComponent:Hydrate(raw)
            assert(not _PlayerInventoryComponent:ValidatePayload() and _PlayerInventoryComponent.PayloadJson==raw)
            assert(_EquipmentCatalogLogic:GetOwned(removed_item)==nil)
            assert(_EquipmentCatalogLogic:ProjectCurrentItem(item)==nil)
            assert(_EquipmentCatalogLogic:BuildInventoryItem('new',removed_item,false)==nil)
        ''')

    def test_removed_unique_family_preserves_stages_without_generating_replacement(self):
        removed={}
        def transform(rows):
            family=rows['UniqueSkillEvolutionData'][0]['familyId']
            removed['ids']=[r['stageSkillId'] for r in rows['UniqueSkillEvolutionData'] if r['familyId']==family]
            rows['UniqueSkillEvolutionData']=[r for r in rows['UniqueSkillEvolutionData'] if r['familyId']!=family]
        host, _, load=catalog_case(transform)
        load('CharacterDataComponent')
        host.lua.globals().removed_ids=host.lua.table_from(removed['ids'])
        host.lua.execute('''
            local character={characterId='fixture',promotion=4,uniqueSkillLevel=5,uniqueSkillsByStage={},skillSlots={}}
            for i,id in ipairs(removed_ids)do character.uniqueSkillsByStage['stage'..i]=id end
            character.uniqueSkillId=removed_ids[1];character.equippedUniqueSkillId=removed_ids[5]
            local raw=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,characters={character}})
            _CharacterDataComponent:Hydrate(raw)
            local result=_CharacterDataComponent:MigrateToCurrent()
            assert(not result.ok and _CharacterDataComponent.PayloadJson==raw)
            assert(_UniqueSkillEvolutionCatalogLogic:GetOwned(removed_ids[1],1)==nil)
            assert(_UniqueSkillEvolutionCatalogLogic:GetOwned(removed_ids[5],5)==nil)
        ''')

    def test_lower_mastery_rejects_load_without_clamp_or_invented_refund(self):
        def transform(rows):
            next(row for row in rows['SkillSystemRuleData'] if row['ruleId']=='MASTERY_MAX_LEVEL')['numberValue']='5'
            rows['SkillMasteryRuleData']=[r for r in rows['SkillMasteryRuleData'] if int(r['masteryLevel'])<=5]
            rows['SkillMasteryRuleData'][-1]['requiredExp']='0'
        host, _, load=catalog_case(transform)
        load('SkillMasteryProgressPolicyLogic');load('CharacterDomainLogic')
        host.lua.execute('''
            local catalog=_SkillGrowthRuleCatalogLogic
            assert(catalog:GetMasteryMaxLevel()==5 and catalog:GetOwnedMasteryLevel(8)==nil)
            local character={skillSlotMetadata={slot1={masteryLevel=8,masteryExp=11}}}
            local raw=_HttpService:JSONEncode(character)
            assert(_CharacterDomainLogic:PreflightCharacterSkills(character).code=='CHAR_RETAINED_MASTERY_UNAVAILABLE')
            assert(_HttpService:JSONEncode(character)==raw)
            local result=_SkillMasteryProgressPolicyLogic:AdvanceMastery(8,11,123)
            assert(result.level==8 and result.exp==11 and result.levelsGained==0)
            assert(not pcall(function()catalog:GetMasteryInvestedExp(8,11)end))
            assert(catalog:GetMasteryInvestedExp(2,11)>11)
        ''')

    def test_lower_potential_rejects_before_backfill_without_changing_raw(self):
        def transform(rows): rows['CharacterLifecycleRuleData'][0]['promotionPotentialCap']='50'
        host, _, load=catalog_case(transform)
        load('CharacterDataComponent')
        host.lua.execute('''
            local raw=_HttpService:JSONEncode({schemaVersion=2,dataVersion=7,
                characters={{characterId='fixture',potential=70}}})
            local target=_CharacterDataComponent;target:Hydrate(raw)
            local result=target:MigrateToCurrent()
            assert(not result.ok and result.code=='CHAR_POTENTIAL_UNAVAILABLE')
            assert(target.PayloadJson==raw)
        ''')

    def test_lower_squad_limit_rejects_without_truncating_members_or_receipts(self):
        def transform(rows):
            for row in rows['SquadRuleData']:
                if row['ruleId'] in ('REGULAR_MEMBER_MAX','REGULAR_MEMBER_REQUIRED','CHAMPIONS_SOURCE_MEMBER_REQUIRED','LEAGUE_MEMBER_REQUIRED'): row['integerValue']='2'
                elif row['ruleId']=='SPECIAL_MEMBER_REQUIRED': row['integerValue']='3'
        host, _, load=catalog_case(transform)
        load('SpecialFormationRulesLogic');load('SquadDataComponent')
        host.lua.execute('''
            local target=_SquadDataComponent
            local data={schemaVersion=1,dataVersion=7,activeSquadId='squad-01',appliedOps={receipt=true},
                squads={{squadId='squad-01',version=1,memberIds={'one','two','three'}}},specialFormations={schemaVersion=2}}
            for _,kind in ipairs({'RAID','LEAGUE','CHAMPIONS_A','CHAMPIONS_B'})do data.specialFormations[kind]=_SpecialFormationRulesLogic:NewFormation(kind)end
            local raw=_HttpService:JSONEncode(data);target:Hydrate(raw)
            assert(not target:ValidatePayload())
            local result=target:MigrateToCurrent()
            assert(not result.ok and target.PayloadJson==raw)
        ''')

    def test_representative_a23_save_new_save_and_a23_reload_preserves_ownership(self):
        import presentation_repair_rollback_regression as rollback
        private = os.environ.get('DE_RELEASED_SNAPSHOT')
        if not private:
            self.skipTest('DE_RELEASED_SNAPSHOT names an already-local representative copy')
        documents = [json.loads(line)['document'] for line in Path(private).read_text(encoding='utf-8-sig').splitlines()]
        domains = next(document['domains'] for document in documents if document['kind']=='DE_ACCOUNT_RESET_BACKUP')
        rollback.PresentationRepairRollbackRegression.setUpClass()
        try:
            old, _, old_load = catalog_case(source=rollback.PresentationRepairRollbackRegression.old_root)
            old_load('PersistenceDomainRegistryLogic');old_load('CharacterDataComponent');old_load('PlayerInventoryComponent')
            old.lua.globals().physical = old.lua.table_from(domains)
            old.lua.execute('''
                local registry=_PersistenceDomainRegistryLogic
                local expanded=_PersistenceAccountLayoutLogic:Expand(physical,registry:GetStorageKeys())
                assert(expanded.ok)
                local decoded=registry:DecodePayloads(expanded.values);assert(decoded.ok)
                _PlayerInventoryComponent:Hydrate(decoded.values.Inventory)
                assert(_PlayerInventoryComponent:MigrateToCurrent().ok and _PlayerInventoryComponent:ValidatePayload())
                released_inventory_logical=_PlayerInventoryComponent.PayloadJson
                local inventoryWire=registry:EncodePayloads({Inventory=released_inventory_logical},{'Inventory'})
                assert(inventoryWire.ok);released_inventory_stored=inventoryWire.values.Inventory
                _CharacterDataComponent:Hydrate(decoded.values.Characters)
                assert(_CharacterDataComponent:MigrateToCurrent().ok)
                local data=_CharacterDataComponent:CreateWorkingCopy()
                assert(#data.characters>0)
                _CharacterDataComponent:RestorePayload(_HttpService:JSONEncode(data))
                assert(_CharacterDataComponent:ValidatePayload())
                released_logical=_CharacterDataComponent.PayloadJson
                local encoded=registry:EncodePayloads({Characters=released_logical},{'Characters'})
                assert(encoded.ok);released_stored=encoded.values.Characters
            ''')
            current, _, current_load = catalog_case()
            current_load('PersistenceDomainRegistryLogic');current_load('CharacterDataComponent');current_load('PlayerInventoryComponent')
            current.lua.globals().released_stored = old.lua.globals().released_stored
            current.lua.globals().released_inventory_stored = old.lua.globals().released_inventory_stored
            current.lua.execute('''
                local registry=_PersistenceDomainRegistryLogic
                local inventoryRead=registry:DecodePayloads({Inventory=released_inventory_stored},{'Inventory'})
                assert(inventoryRead.ok);_PlayerInventoryComponent:Hydrate(inventoryRead.values.Inventory)
                assert(_PlayerInventoryComponent:MigrateToCurrent().ok and _PlayerInventoryComponent:ValidatePayload())
                local inventoryDraft=_PlayerInventoryComponent:CreateWorkingCopy()
                inventoryDraft.dataVersion=inventoryDraft.dataVersion+1
                _PlayerInventoryComponent:RestorePayload(_HttpService:JSONEncode(inventoryDraft))
                local inventoryWire=registry:EncodePayloads({Inventory=_PlayerInventoryComponent.PayloadJson},{'Inventory'})
                assert(inventoryWire.ok);new_inventory_stored=inventoryWire.values.Inventory
                local decoded=registry:DecodePayloads({Characters=released_stored},{'Characters'});assert(decoded.ok)
                local target=_CharacterDataComponent
                target:Hydrate(decoded.values.Characters)
                assert(target:MigrateToCurrent().ok and target:ValidatePayload())
                local before=target.PayloadJson
                local changed=target:CreateWorkingCopy();changed.dataVersion=changed.dataVersion+1
                changed.lastActionId='owned-roundtrip'
                target:RestorePayload(_HttpService:JSONEncode(changed))
                assert(_ReleasedOwnedWritePolicyLogic:ValidateRawChange('Characters',before,target.PayloadJson)=='OK')
                local encoded=registry:EncodePayloads({Characters=target.PayloadJson},{'Characters'});assert(encoded.ok)
                new_stored=encoded.values.Characters
                owned_enabled=false
                local off=registry:DecodePayloads({Characters=new_stored},{'Characters'});assert(off.ok)
                target:Hydrate(off.values.Characters)
                assert(target:MigrateToCurrent().ok and target:ValidatePayload())
                new_logical=target.PayloadJson
            ''')
            old.lua.globals().new_stored = current.lua.globals().new_stored
            old.lua.globals().new_inventory_stored = current.lua.globals().new_inventory_stored
            old.lua.execute('''
                local decoded=_PersistenceDomainRegistryLogic:DecodePayloads({Characters=new_stored},{'Characters'})
                assert(decoded.ok);_CharacterDataComponent:Hydrate(decoded.values.Characters)
                assert(_CharacterDataComponent:MigrateToCurrent().ok and _CharacterDataComponent:ValidatePayload())
                old_roundtrip=_CharacterDataComponent.PayloadJson
                local read=_PersistenceDomainRegistryLogic:DecodePayloads({Inventory=new_inventory_stored},{'Inventory'})
                assert(read.ok);_PlayerInventoryComponent:Hydrate(read.values.Inventory)
                assert(_PlayerInventoryComponent:MigrateToCurrent().ok and _PlayerInventoryComponent:ValidatePayload())
                old_inventory_roundtrip=_PlayerInventoryComponent.PayloadJson
                local encoded=_PersistenceDomainRegistryLogic:EncodePayloads({Inventory=old_inventory_roundtrip},{'Inventory'})
                assert(encoded.ok);old_inventory_resaved=encoded.values.Inventory
            ''')
            current.lua.globals().old_inventory_resaved=old.lua.globals().old_inventory_resaved
            current.lua.execute('''
                local read=_PersistenceDomainRegistryLogic:DecodePayloads({Inventory=old_inventory_resaved},{'Inventory'})
                assert(read.ok);_PlayerInventoryComponent:Hydrate(read.values.Inventory)
                assert(_PlayerInventoryComponent:MigrateToCurrent().ok and _PlayerInventoryComponent:ValidatePayload())
                final_inventory_roundtrip=_PlayerInventoryComponent.PayloadJson
            ''')
            before=json.loads(old.lua.globals().released_logical)
            after=json.loads(old.lua.globals().old_roundtrip)
            self.assertTrue(before['characters']==after['characters'],'representative characters changed')
            for field in ('appliedOps','appliedOpOrder','resolvedOfferOrder','marketAcquisitionReceipts'):
                self.assertTrue(before.get(field)==after.get(field),field+' changed')
            before_inventory=json.loads(old.lua.globals().released_inventory_logical)
            after_inventory=json.loads(current.lua.globals().final_inventory_roundtrip)
            self.assertGreater(len(before_inventory.get('items',{})),1)
            for field in ('items','equippedByCharacter','stackables','appliedOps','pendingEngravingChoice','itemUseBindings'):
                self.assertTrue(before_inventory.get(field)==after_inventory.get(field),field+' changed in inventory roundtrip')
        finally:
            rollback.PresentationRepairRollbackRegression.tearDownClass()


if __name__ == '__main__': unittest.main()
