"""Run-only crystals: authored bag, settlement, account migration and once writers.

Synthetic released-schema copies exercise real mLua methods with JSON/native ports.
Unrelated starter defaults, scroll/stone migration and equipment repair are narrow
ports. This does not connect to published DataStorage or prove Maker type checking.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DungeonOnlyCrystalRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        encode = self.h.lua.globals()._HttpService.JSONEncode
        self.h.lua.globals()._HttpService.JSONEncode = lambda owner, value: json.dumps(
            json.loads(encode(owner, value)), sort_keys=True, separators=(',', ':'), ensure_ascii=False)
        for name, methods in {
            'InventoryOperationCatalogLogic': {'IsDungeonOnlyItem', 'CanonicalEngravingScrollId',
                                               'IsRetiredUnusedMaterial', 'ContainsStackable'},
            'PlayerInventorySupportLogic': {'BuildMigrateToCurrent', 'SupportAddStackablesOnce'},
            'PlayerInventoryComponent': {'Hydrate', 'GetData', 'MigrateToCurrent', 'AddStackableOnce',
                                        'AddStackablesOnce', 'GetStackableAmount'},
            'ManualProgressionCargoSupportLogic': {'BuildOrderedBagRows', 'ApplyBagCommand',
                'BuildEmergencyBagSelection', 'FilterEmergencyBag', 'BuildSettlementItems'},
            'SettlementRewardSupportLogic': {'SupportGrantInventoryData'},
            'HiddenBossAltarDomainLogic': {'CountOffering'},
        }.items():
            self.h.load_class(name, methods)
        rows = list(csv.DictReader((ROOT / 'RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv')
                                   .read_text(encoding='utf-8-sig').splitlines()))
        self.h.lua.globals().catalogRows = self.h.lua.table_from(
            {r['itemId']: {'initialAmount': 0} for r in rows
             if r['enabled'] == 'true' and r['store'] == 'STACKABLE'}, recursive=True)
        self.h.lua.execute('''
            _InventoryOperationCatalogLogic.CatalogReady=true
            _InventoryOperationCatalogLogic.StackablesById=catalogRows
            _InventoryOperationCatalogLogic.StackableOrder={}
            _SkillCatalogCodecLogic={CopyValue=function(_,v)return copy(v)end}
            _AsyncSnapshotLogic={CopyValue=function(_,v)return copy(v)end}
            _InventoryDefaultDataDomainLogic={
                BuildDefaultStackables=function()return {schemaVersion=1,resentment_crystal=0}end,
                BuildDefaultData=function()return {capacity=10,items={schemaVersion=1},
                    equippedByCharacter={schemaVersion=1}}end,
                EnsureStarterEquipment=function()error('starter migration outside fixture')end}
            _SkillProjectionDomainLogic={NormalizeSkillStoneStackables=function()return false end,
                ConvertLegacyFragments=function()return false end,LegacyFragmentStoneRate=function()return 0 end}
            _PlayerInventorySupportLogic.ConsolidateEngravingScrolls=function()return {ok=true,changed=false}end
            _InventoryEquipmentBindingPolicyLogic.RepairEquipmentBindings=function()return false end
            _EquipmentCatalogLogic={EnsureLoaded=function()return true end,
                GetOwned=function()error('crystal fixture has no equipment to resolve')end}
            _ResourceLedgerDomainLogic.ReportMisfiledBalances=function()return 0 end
            _ResourceLedgerCatalogLogic={IsDynamicStackable=function()return false end,
                AcceptsIntoStore=function(_,store,id)return store=='STACKABLE' and catalogRows[id]~=nil end}
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function()return 10000 end}
            _RequestPayloadCodecLogic.DecodeRequestJson=function(_,arg)return _HttpService:JSONDecode(arg)end
            _ManualProgressionCargoSupportLogic.EmergencyBagLimit=2
            bag=_ManualProgressionCargoSupportLogic
            support=_PlayerInventorySupportLogic
            inventory=_PlayerInventoryComponent
            function fresh()
                return {schemaVersion=2,growthDataVersion=3,dataVersion=7,capacity=10,
                    stackables={schemaVersion=1,resentment_crystal=9,mastery_stone=4,treasure_key=3},
                    items={schemaVersion=1},equippedByCharacter={schemaVersion=1},
                    appliedOps={schemaVersion=1,old=true,equipment='weapon-id',payment={keep='receipt'}},
                    pendingEngravingChoice={schemaVersion=1,operationId='pending'},unknown={keep='yes'}}
            end
            function party()
                return {partyId='p',state='ACTIVE',recoveredResources={low_ore=2},
                    treasureKey={held=true,spent=false},
                    cargoOrder={'I:GATHERING_MATERIAL:resentment_crystal','R:treasure_key','R:low_ore'},
                    recoveredItems={schemaVersion=1,appliedDropKeys={old=true},rows={
                        {kind='GATHERING_MATERIAL',templateId='resentment_crystal',quantity=5},
                        {kind='MATERIAL',templateId='mastery_stone',quantity=6}}}}
            end
            function raw(d)return _HttpService:JSONEncode(d)end
        ''')

    def test_crystal_stays_available_inside_run_and_never_occupies_escape_slot(self):
        self.h.lua.execute('''
            local p=party();local before=raw(p)
            local rows=bag:BuildOrderedBagRows(p)
            assert(rows[1].templateId=='resentment_crystal' and rows[1].runScoped)
            assert(rows[1].escapeRank==nil and rows[2].escapeRank==nil)
            assert(rows[3].escapeRank==1 and rows[4].escapeRank==2)
            assert(_HiddenBossAltarDomainLogic:CountOffering(p,'resentment_crystal')==5)
            local selected=bag:BuildEmergencyBagSelection(p)
            assert(selected.receipt.keptTypeCount==2 and selected.receipt.discardedTypeCount==0)
            assert(not selected.selected['I:GATHERING_MATERIAL:resentment_crystal'])
            local filtered=bag:FilterEmergencyBag(p,selected.selected)
            assert(_HiddenBossAltarDomainLogic:CountOffering(filtered,'resentment_crystal')==0)
            assert(raw(p)==before,'queries cannot alter a saved live run')
        ''')

    def test_all_retention_rates_exclude_crystals_preserving_other_cargo(self):
        self.h.lua.execute('''
            local p=party();local before=raw(p)
            for _,rate in ipairs({0,3000,6000,10000}) do
                local items=bag:BuildSettlementItems({},p,rate)
                local expected=math.floor(6*rate/10000)
                if expected==0 then assert(#items==0)
                else assert(#items==1 and items[1].templateId=='mastery_stone' and items[1].quantity==expected)end
            end
            assert(raw(p)==before)
        ''')

    def test_all_five_altar_flowers_are_run_only_and_keep_altar_quantity(self):
        self.h.lua.execute('''
            local ids={'luminous_bloom_forest','luminous_bloom_lava','luminous_bloom_snow',
                'luminous_bloom_ruins','luminous_bloom_underwater'}
            for _,id in ipairs(ids)do
                local p=party();p.recoveredItems.rows[1].templateId=id;p.recoveredItems.rows[1].quantity=1
                p.cargoOrder={'I:GATHERING_MATERIAL:'..id,'R:treasure_key','R:low_ore'}
                local before=raw(p);local rows=bag:BuildOrderedBagRows(p)
                assert(rows[1].templateId==id and rows[1].runScoped and rows[1].escapeRank==nil)
                assert(_HiddenBossAltarDomainLogic:CountOffering(p,id)==1)
                local selected=bag:BuildEmergencyBagSelection(p)
                assert(selected.receipt.keptTypeCount==2 and not selected.selected['I:GATHERING_MATERIAL:'..id])
                for _,rate in ipairs({0,3000,6000,10000})do
                    for _,item in ipairs(bag:BuildSettlementItems({},p,rate))do assert(item.templateId~=id)end
                end
                assert(raw(p)==before,'ongoing Run and altar offering must remain untouched')
                local data=fresh();data.stackables.resentment_crystal=0;data.stackables[id]=0
                local cargo={items={{kind='GATHERING_MATERIAL',templateId=id,quantity=1},
                    {kind='MATERIAL',templateId='mastery_stone',quantity=2}}}
                local grant=_SettlementRewardSupportLogic:SupportGrantInventoryData(data,cargo,'old-flower-reward')
                assert(grant.ok and data.stackables[id]==0 and data.stackables.mastery_stone==6)
                assert(_SettlementRewardSupportLogic:SupportGrantInventoryData(data,cargo,'old-flower-reward').duplicate)
                inventory:Hydrate(raw(data))
                assert(inventory:AddStackableOnce('old-mail',id,1,data.dataVersion).ok)
                assert(inventory:GetStackableAmount(id)==0)
                assert(inventory:AddStackablesOnce('old-bundle',{[id]=2,mastery_stone=1}).ok)
                assert(inventory:GetStackableAmount(id)==0 and inventory:GetStackableAmount('mastery_stone')==7)
            end
            assert(not _InventoryOperationCatalogLogic:IsDungeonOnlyItem('dimension_crystal'))
            assert(not _InventoryOperationCatalogLogic:IsDungeonOnlyItem('luminous_bloom_future'))
        ''')

    def test_flower_descriptions_keep_all_languages_and_existing_ids(self):
        def rows(file):
            return list(csv.DictReader((ROOT/'RootDesk/MyDesk/Data/Catalogs'/file)
                                      .read_text(encoding='utf-8-sig').splitlines()))
        ids={f'luminous_bloom_{theme}' for theme in ['forest','lava','snow','ruins','underwater']}
        catalog={r['itemId']:r for r in rows('GrowthItemCatalogData.csv')}
        uses={r['itemId']:r for r in rows('ItemUseData.csv')}
        locales={r['Key']:r for r in rows('LocaleCharacterData.csv')}
        for item_id in ids:
            self.assertEqual(catalog[item_id]['enabled'],'true')
            self.assertEqual(uses[item_id]['useKind'],'NONE')
            row=locales[f'ui.growthitem.{item_id}.desc']
            self.assertNotIn(None,row)
            self.assertEqual(row['Source'],row['ko'])
            for language,phrase in {'ko':'던전 밖으로 가져갈 수 없습니다','en':'cannot be taken outside',
                'zh-cn':'无法带出副本','zh-tw':'無法帶出地下城','ja':'外へ持ち出すことはできません',
                'es':'no puede llevarse fuera'}.items():
                self.assertIn(phrase,row[language])
            self.assertIn('채집하면 일반 보스가 강화',row['ko'])
            self.assertIn('히든 보스를 소환',row['ko'])

    def test_discard_crystal_does_not_discard_treasure_key(self):
        self.h.lua.execute('''
            local p=party();local run={playerPartyId='p',parties={p=p}}
            assert(bag:ApplyBagCommand(run,'BAG_DISCARD',raw({sourceKey='I:GATHERING_MATERIAL:resentment_crystal'})).ok)
            assert(p.treasureKey.held and _HiddenBossAltarDomainLogic:CountOffering(p,'resentment_crystal')==0)
            assert(bag:ApplyBagCommand(run,'BAG_DISCARD',raw({sourceKey='R:treasure_key'})).ok)
            assert(not p.treasureKey.held and p.recoveredItems.rows[1].templateId=='mastery_stone')
        ''')

    def test_frozen_old_settlement_and_replay_do_not_export_crystals(self):
        self.h.lua.execute('''
            local data=fresh();data.stackables.resentment_crystal=0;data.capacity=0
            local cargo={items={{kind='GATHERING_MATERIAL',templateId='resentment_crystal',quantity=8},
                {kind='MATERIAL',templateId='mastery_stone',quantity=2}}}
            local original=raw(cargo)
            local result=_SettlementRewardSupportLogic:SupportGrantInventoryData(data,cargo,'old-settlement')
            assert(result.ok and result.materialCount==2 and data.stackables.resentment_crystal==0)
            assert(data.stackables.mastery_stone==6 and data.appliedOps['old-settlement']==true)
            local before=raw(data)
            assert(_SettlementRewardSupportLogic:SupportGrantInventoryData(data,cargo,'old-settlement').duplicate)
            assert(raw(data)==before and raw(cargo)==original)
        ''')

    def test_load_zero_save_reload_is_repeat_safe_and_preserves_other_state(self):
        self.h.lua.execute('''
            for _,schema in ipairs({1,2}) do
                local data=fresh();data.schemaVersion=schema
                inventory:Hydrate(raw(data))
                assert(inventory:MigrateToCurrent().ok)
                local saved=inventory.PayloadJson;local cold=_HttpService:JSONDecode(saved)
                assert(cold.stackables.resentment_crystal==0 and cold.stackables.mastery_stone==4)
                assert(cold.stackables.treasure_key==3,'only crystal balance cleanup authorized')
                assert(cold.dungeonOnlyItemCleanup.stackables.resentment_crystal==9)
                assert(cold.appliedOps.old==true and cold.appliedOps.equipment=='weapon-id')
                assert(cold.appliedOps.payment.keep=='receipt' and cold.unknown.keep=='yes')
                assert(cold.pendingEngravingChoice.operationId=='pending')
                inventory:Hydrate(saved)
                local repeated=inventory:MigrateToCurrent()
                assert(repeated.ok and not repeated.changed and inventory.PayloadJson==saved)
            end
        ''')

    def test_legacy_material_instances_are_backed_up_before_stack_conversion(self):
        self.h.lua.execute('''
            local data=fresh();data.growthDataVersion=1
            data.items.oldCrystal={kind='GATHERING_MATERIAL',templateId='resentment_crystal',
                quantity=3,locked=true,extra={original='keep'}}
            data.items.other={kind='MATERIAL',templateId='mastery_stone',quantity=2}
            inventory:Hydrate(raw(data));assert(inventory:MigrateToCurrent().ok)
            local d=inventory:GetData()
            assert(d.items.oldCrystal==nil and d.stackables.resentment_crystal==0)
            assert(d.dungeonOnlyItemCleanup.items.oldCrystal.quantity==3)
            assert(d.dungeonOnlyItemCleanup.items.oldCrystal.locked and
                d.dungeonOnlyItemCleanup.items.oldCrystal.extra.original=='keep')
            assert(d.stackables.mastery_stone==6 and d.growthDataVersion==3 and d.soulStoneDataVersion==1)
            assert(not inventory:MigrateToCurrent().changed)
        ''')

    def test_old_server_reintroduced_stock_is_cleaned_once_after_upgrade(self):
        self.h.lua.execute('''
            inventory:Hydrate(raw(fresh()));assert(inventory:MigrateToCurrent().ok)
            local oldServer=inventory:CreateWorkingCopy()
            oldServer.stackables.resentment_crystal=2
            oldServer.appliedOps['old-server-settlement']=true
            inventory:Hydrate(raw(oldServer));local result=inventory:MigrateToCurrent()
            assert(result.ok and result.changed)
            local d=inventory:GetData()
            assert(d.stackables.resentment_crystal==0 and d.dungeonOnlyItemCleanup.stackables.resentment_crystal==11)
            assert(d.appliedOps['old-server-settlement']==true)
            assert(not inventory:MigrateToCurrent().changed)
            assert(inventory:GetData().dungeonOnlyItemCleanup.stackables.resentment_crystal==11)
        ''')

    def test_legacy_flower_balances_and_instances_are_cleared_without_losing_receipts(self):
        self.h.lua.execute('''
            local ids={'luminous_bloom_forest','luminous_bloom_lava','luminous_bloom_snow',
                'luminous_bloom_ruins','luminous_bloom_underwater'}
            for _,schema in ipairs({1,2})do
                local data=fresh();data.schemaVersion=schema;data.growthDataVersion=1
                data.dungeonOnlyItemCleanup={schemaVersion=1,stackables={schemaVersion=1,resentment_crystal=3},
                    items={schemaVersion=1}}
                for index,id in ipairs(ids)do
                    data.stackables[id]=index
                    data.items['old-'..id]={templateId=id,kind='GATHERING_MATERIAL',quantity=index+1,
                        locked=true,extra={original='keep'}}
                end
                inventory:Hydrate(raw(data));local result=inventory:MigrateToCurrent()
                assert(result.ok and result.changed)
                local saved=inventory.PayloadJson;local cold=inventory:GetData()
                assert(cold.dungeonOnlyItemCleanup.stackables.resentment_crystal==12)
                for index,id in ipairs(ids)do
                    assert(cold.stackables[id]==0 and cold.items['old-'..id]==nil)
                    assert(cold.dungeonOnlyItemCleanup.stackables[id]==index)
                    local original=cold.dungeonOnlyItemCleanup.items['old-'..id]
                    assert(original.quantity==index+1 and original.locked and original.extra.original=='keep')
                end
                assert(cold.stackables.mastery_stone==4 and cold.stackables.treasure_key==3)
                assert(cold.appliedOps.payment.keep=='receipt' and cold.pendingEngravingChoice.operationId=='pending')
                inventory:Hydrate(saved);assert(not inventory:MigrateToCurrent().changed)
                assert(inventory.PayloadJson==saved)
            end
        ''')

    def test_bad_flower_balance_rejects_the_entire_cleanup_draft(self):
        self.h.lua.execute('''
            local data=fresh();data.stackables.luminous_bloom_forest=4
            data.stackables.luminous_bloom_lava='invalid'
            inventory:Hydrate(raw(data));local before=inventory.PayloadJson
            local result=inventory:MigrateToCurrent()
            assert(not result.ok and result.code=='DUNGEON_ONLY_BALANCE_INVALID')
            assert(result.payloadJson==nil and inventory.PayloadJson==before)
            assert(inventory:GetData().stackables.resentment_crystal==9)
            assert(inventory:GetData().stackables.luminous_bloom_forest==4)
        ''')

    def test_msw_json_rejects_empty_backup_maps_but_migration_is_serializable(self):
        self.h.lua.execute('''
            -- Maker reproduced UnknownType for {items={}}, and accepted a schemaVersion header.
            local encode=_HttpService.JSONEncode
            local function inspect(value)
                if type(value)~='table' then return end
                assert(next(value)~=nil,'LuaTableToJsonType.UnknownType: empty Lua table')
                for _,child in pairs(value)do inspect(child)end
            end
            _HttpService.JSONEncode=function(owner,value)inspect(value);return encode(owner,value)end
            assert(not pcall(function()raw({schemaVersion=1,stackables={resentment_crystal=9},items={}})end))
            for _,mode in ipairs({'STACK','INSTANCE'})do
                local data=fresh()
                if mode=='INSTANCE' then
                    data.stackables.resentment_crystal=0
                    data.items.old={templateId='resentment_crystal',quantity=2}
                end
                inventory:Hydrate(raw(data));local result=inventory:MigrateToCurrent()
                assert(result.ok and result.changed)
                local backup=inventory:GetData().dungeonOnlyItemCleanup
                assert(backup.stackables.schemaVersion==1 and backup.items.schemaVersion==1)
                assert(not inventory:MigrateToCurrent().changed)
            end
            -- Read externally written empty maps without publishing another unencodable draft.
            local data=fresh();data.stackables.resentment_crystal=0
            data.dungeonOnlyItemCleanup={schemaVersion=1,stackables={},items={}}
            inventory:Hydrate(encode(_HttpService,data))
            assert(inventory:MigrateToCurrent().ok)
            assert(inventory:GetData().dungeonOnlyItemCleanup.items.schemaVersion==1)
        ''')

    def test_rejects_malformed_future_or_conflicting_cleanup_without_publishing(self):
        self.h.lua.execute('''
            local cases={
                function(d)d.schemaVersion=3 end,
                function(d)d.stackables.resentment_crystal='9' end,
                function(d)d.stackables.resentment_crystal=-1 end,
                function(d)d.stackables.resentment_crystal=0.5 end,
                function(d)d.dungeonOnlyItemCleanup={schemaVersion=2,stackables={},items={}}end,
                function(d)d.dungeonOnlyItemCleanup={schemaVersion=1,stackables={},items=false}end,
                function(d)d.dungeonOnlyItemCleanup={schemaVersion=1,stackables={resentment_crystal=9007199254740991},items={}}end,
                function(d)d.items.c={templateId='resentment_crystal',quantity=1}
                    d.dungeonOnlyItemCleanup={schemaVersion=1,stackables={},items={c={original='keep'}}}end}
            for _,change in ipairs(cases) do
                local d=fresh();change(d);local original=raw(d)
                inventory:Hydrate(original)
                local result=inventory:MigrateToCurrent()
                assert(not result.ok and result.payloadJson==nil and inventory.PayloadJson==original)
                assert(raw(inventory:GetData())==original,'failed draft cannot mutate cache')
            end
        ''')

    def test_last_headerless_legacy_item_serializes_after_cleanup_and_reloads_once(self):
        self.h.load_class('InventoryEquipmentBindingPolicyLogic', {'RepairEquipmentBindings'})
        self.h.lua.execute('''
            local encode=_HttpService.JSONEncode
            local function inspect(value,path)
                if type(value)~='table' then return end
                assert(next(value)~=nil,'LuaTableToJsonType.UnknownType at '..path)
                for key,child in pairs(value)do inspect(child,path..'.'..tostring(key))end
            end
            _HttpService.JSONEncode=function(owner,value)
                inspect(value,'Inventory');return encode(owner,value)
            end
            local ids={'resentment_crystal','luminous_bloom_forest','luminous_bloom_lava',
                'luminous_bloom_snow','luminous_bloom_ruins','luminous_bloom_underwater'}
            for _,schema in ipairs({1,2})do
                for _,id in ipairs(ids)do
                    for _,keepMetadata in ipairs({false,true})do
                        local data=fresh();data.schemaVersion=schema
                        data.stackables.resentment_crystal=0
                        data.items={old={templateId=id,kind='GATHERING_MATERIAL',quantity=2,
                            locked=true,extra={original='keep'}}}
                        if keepMetadata then data.items.extra={future='preserved'}end
                        assert(support:GetPayloadCompatibilityCode(data)=='OK')
                        inventory:Hydrate(raw(data));local result=inventory:MigrateToCurrent()
                        assert(result.ok and result.changed)
                        local saved=inventory.PayloadJson;local cold=_HttpService:JSONDecode(saved)
                        assert(cold.items.old==nil)
                        if keepMetadata then
                            assert(cold.items.extra.future=='preserved' and cold.items.schemaVersion==nil)
                        else assert(cold.items.schemaVersion==1)end
                        local original=cold.dungeonOnlyItemCleanup.items.old
                        assert(original.templateId==id and original.quantity==2 and original.locked)
                        assert(original.extra.original=='keep')
                        assert(cold.stackables.mastery_stone==4 and cold.stackables.treasure_key==3)
                        assert(cold.appliedOps.payment.keep=='receipt' and cold.pendingEngravingChoice.operationId=='pending')
                        inventory:Hydrate(saved);assert(not inventory:MigrateToCurrent().changed)
                        assert(inventory.PayloadJson==saved)
                    end
                end
            end
        ''')

    def test_old_single_and_plural_rewards_record_receipts_without_restoring_balance(self):
        self.h.lua.execute('''
            local data=fresh();data.stackables.resentment_crystal=0
            inventory:Hydrate(raw(data))
            local single=inventory:AddStackableOnce('single','resentment_crystal',10,7)
            assert(single.ok and inventory:GetStackableAmount('resentment_crystal')==0)
            local before=inventory.PayloadJson
            assert(not inventory:AddStackableOnce('single','resentment_crystal',10,7).mutated)
            assert(inventory.PayloadJson==before)
            local d=inventory:GetData();local result=inventory:AddStackablesOnce('plural',
                {resentment_crystal=20,mastery_stone=2})
            assert(result.ok and inventory:GetData().stackables.mastery_stone==6)
            assert(inventory:GetData().stackables.resentment_crystal==0)
            assert(inventory:GetData().appliedOps.single and inventory:GetData().appliedOps.plural)
            before=inventory.PayloadJson
            assert(not inventory:AddStackablesOnce('plural',{resentment_crystal=20,mastery_stone=2}).mutated)
            assert(inventory.PayloadJson==before)
        ''')

    def test_localized_description_and_identity_remain_compatible(self):
        def rows(file):
            return list(csv.DictReader((ROOT / 'RootDesk/MyDesk/Data/Catalogs' / file)
                                      .read_text(encoding='utf-8-sig').splitlines()))
        row, = [r for r in rows('GrowthItemCatalogData.csv') if r['itemId']=='resentment_crystal']
        self.assertEqual(row['enabled'], 'true')
        locale, = [r for r in rows('LocaleCharacterData.csv') if 'ui.growthitem.resentment_crystal.desc' in r.values()]
        self.assertNotIn(None, locale, 'CSV delimiters must preserve each language column')
        self.assertEqual(locale['Source'], locale['ko'])
        for language, phrase in {'ko': '던전 밖으로 가져갈 수 없습니다', 'en': 'cannot be taken outside',
            'zh-cn': '无法带出副本', 'zh-tw': '無法帶出地下城', 'ja': '外へ持ち出すことはできません',
            'es': 'no puede llevarse fuera'}.items():
            self.assertIn(phrase, locale[language])


if __name__ == '__main__':
    unittest.main(verbosity=2)
