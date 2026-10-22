"""Authored carried-bag queries and mutations with isolated catalog/copy ports; no Maker or DB."""
import json
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class CarriedBagQueryPurityRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        obj = self.lua.table()
        self.lua.globals()._ManualProgressionCargoSupportLogic = obj
        source = ROOT / 'RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua'
        selected = {'GetOrderedResourceIds', 'GetEmergencyBagLimit', 'BuildOrderedBagRows',
            'BuildCarriedBagView', 'EnsureRecoveredItems', 'CreateRecoveredItems', 'BuildRecoveredItemKey',
            'AddRecoveredItem', 'ApplyBagCommand', 'ApplyBagSort', 'BagKindPriority',
            'BuildEmergencyBagSelection', 'FilterEmergencyBag', 'BuildSettlementItems'}
        selected.update({'StoreCarriedProgressionItems', 'MaterializePendingRewards'})
        selected.update({'AppendAuthoredMonsterDrops', 'AppendAuthoredMonsterDropsForBattle',
            'ResolveRunThemeId', 'MaterializeCombatRewards', 'ApplyMutationDropRateBonusBp'})
        for name, params, body in method_bodies(source.read_text(encoding='utf-8-sig')):
            if name in selected:
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            function log() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            _ManualProgressionCargoSupportLogic.EmergencyBagLimit=2
            _AsyncSnapshotLogic={CopyValue=function(_,value)return copy(value)end}
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function()return 10000 end}
            _GrowthItemCatalogLogic={ResolveItemGrade=function()return 'LOW'end,GradeOrder=function()return 1 end,
                GetSnapshot=function()return {}end,ItemName=function(_,_,id)return 'name:'..id end}
            _InventoryOperationCatalogLogic={CanonicalEngravingScrollId=function(_,id)
                return id=='legacy_scroll' and 'engraving_scroll_chaos' or id end,
                IsRetiredUnusedMaterial=function(_,id)return id=='retired-material'end}
            _RequestPayloadCodecLogic={DecodeRequestJson=function()return request end}
            party={partyId='p',state='ACTIVE',snapshots={{characterId='c1',savedStat=88}},
                recoveredResources={low_ore=5},cargoOrder={'I:CONSUMABLE:legacy_scroll','R:low_ore'},
                recoveredItems={schemaVersion=1,marker='keep',appliedDropKeys={schemaVersion=1,['old-drop']=true},rows={
                    {kind='CONSUMABLE',templateId='legacy_scroll',itemKey='CONSUMABLE:legacy_scroll',quantity=3},
                    {kind='CONSUMABLE',templateId='engraving_scroll_chaos',itemKey='CONSUMABLE:engraving_scroll_chaos',quantity=4},
                    {kind='MATERIAL',templateId='retired-material',itemKey='MATERIAL:retired-material',quantity=2}}}}
            manual={turn=7,playerPartyId='p',parties={p=party}}
            bag=_ManualProgressionCargoSupportLogic
        ''')
        catalog = ROOT / 'RootDesk/MyDesk/Inventory/Catalog/InventoryOperationCatalogLogic.mlua'
        for name, _, body in method_bodies(catalog.read_text(encoding='utf-8-sig')):
            if name in {'IsDungeonOnlyItem', 'IsDungeonOnlyFlower'}:
                self.lua.globals()._InventoryOperationCatalogLogic[name] = self.lua.eval(
                    'function(self,itemId)\n' + body + '\nend')

    def snapshot(self):
        def decode(value):
            if lua_type(value) != 'table':
                return value
            return {str(k): decode(v) for k, v in value.items()}
        return json.dumps(decode(self.lua.globals().party), sort_keys=True)

    def test_queries_normalize_projection_without_writing_source_or_receipts(self):
        before = self.snapshot()
        self.lua.execute('''
            local original=party.recoveredItems;local rows=original.rows
            for i=1,2 do
                local visible=bag:BuildOrderedBagRows(party)
                assert(visible[1].templateId=='engraving_scroll_chaos' and visible[1].quantity==7)
                assert(visible[2].resourceId=='low_ore' and #visible==2)
                assert(party.recoveredItems==original and party.recoveredItems.rows==rows)
            end
        ''')
        self.assertEqual(before, self.snapshot())

    def test_emergency_selection_and_cargo_use_same_canonical_view_without_write(self):
        before = self.snapshot()
        self.lua.execute('''
            bag.EmergencyBagLimit=1
            local selected=bag:BuildEmergencyBagSelection(party)
            local filtered=bag:FilterEmergencyBag(party,selected.selected)
            local cargo=bag:BuildSettlementItems({},filtered,10000)
            assert(#cargo==1 and cargo[1].templateId=='engraving_scroll_chaos' and cargo[1].quantity==7)
            assert(filtered.recoveredItems.appliedDropKeys['old-drop'])
            assert(filtered.recoveredItems.retiredUnusedMaterialRows[1].quantity==2)
        ''')
        self.assertEqual(before, self.snapshot())

    def test_explicit_discard_normalizes_once_and_preserves_migration_evidence(self):
        self.lua.execute('''
            request={sourceKey='I:CONSUMABLE:engraving_scroll_chaos'}
            assert(bag:ApplyBagCommand(manual,'BAG_DISCARD','fixture').ok)
            assert(party.recoveredItems.rows==nil and party.recoveredItems.appliedDropKeys['old-drop'])
            assert(#party.recoveredItems.legacyEngravingRows==1 and #party.recoveredItems.retiredUnusedMaterialRows==1)
            assert(bag:ApplyBagCommand(manual,'BAG_SORT','').ok)
            assert(#party.recoveredItems.legacyEngravingRows==1 and #party.recoveredItems.retiredUnusedMaterialRows==1)
            assert(party.recoveredResources.low_ore==5)
        ''')

    def test_absent_legacy_bag_defaults_are_local_until_a_mutation(self):
        self.lua.execute('party.recoveredItems=nil;party.cargoOrder=nil')
        before = self.snapshot()
        self.lua.execute('assert(#bag:BuildOrderedBagRows(party)==1 and party.recoveredItems==nil)')
        self.assertEqual(before, self.snapshot())
        self.lua.execute('''
            assert(bag:AddRecoveredItem(party,{kind='MATERIAL',templateId='new-item',quantity=2},'new-drop').ok)
            assert(party.recoveredItems.schemaVersion==1 and party.recoveredItems.rows[1].quantity==2)
        ''')

    def test_unsupported_or_corrupt_bags_are_preserved_at_every_boundary(self):
        for change in ("party.recoveredItems.schemaVersion=2", 'party.recoveredItems.schemaVersion=nil',
                       "party.recoveredItems='corrupt'", 'party.recoveredItems=false',
                       'party.recoveredItems.rows=false', 'party.recoveredItems.appliedDropKeys.schemaVersion=2'):
            with self.subTest(change=change):
                self.setUp()
                self.lua.execute(change)
                before = self.snapshot()
                self.lua.execute('''
                    assert(not bag:EnsureRecoveredItems(party).ok)
                    assert(not bag:AddRecoveredItem(party,{kind='MATERIAL',templateId='new-item',quantity=1},'new-drop').ok)
                    assert(not bag:ApplyBagSort(manual,party).ok)
                    assert(not pcall(function()bag:BuildOrderedBagRows(party)end))
                    assert(not pcall(function()bag:BuildSettlementItems({},party,10000)end))
                ''')
                self.assertEqual(before, self.snapshot())

    def test_reward_batch_failure_keeps_original_bag_inputs_and_receipts_then_retries_once(self):
        before = self.snapshot()
        self.lua.execute('''
            inputs={{kind='MATERIAL',templateId='first',quantity=3,displayName='original',dropKey='batch:first'},
                {kind='MATERIAL',templateId='second',quantity=0,displayName='original',dropKey='batch:second'}}
            local result=bag:StoreCarriedProgressionItems(party,inputs,'batch')
            assert(not result.ok and result.code=='RECOVERED_ITEM_INVALID' and result.added==0)
            assert(inputs[1].displayName=='original' and inputs[2].displayName=='original')
        ''')
        self.assertEqual(before, self.snapshot())
        self.lua.execute('''
            inputs[2].quantity=2
            local result=bag:StoreCarriedProgressionItems(party,inputs,'batch')
            assert(result.ok and result.added==5)
            assert(bag:StoreCarriedProgressionItems(party,inputs,'batch').added==0)
            assert(party.recoveredItems.appliedDropKeys['old-drop'])
            assert(party.recoveredItems.appliedDropKeys['batch:first'] and party.recoveredItems.appliedDropKeys['batch:second'])
            assert(#party.recoveredItems.legacyEngravingRows==1 and #party.recoveredItems.retiredUnusedMaterialRows==1)
            local amounts={}
            for _,row in ipairs(party.recoveredItems.rows)do amounts[row.templateId]=row.quantity end
            assert(amounts.first==3 and amounts.second==2 and amounts.engraving_scroll_chaos==7)
            assert(inputs[1].displayName=='original' and inputs[2].displayName=='original')
        ''')

    def test_catalog_exception_during_reward_batch_keeps_source_and_pending_promises(self):
        self.lua.execute('''
            party.pendingSkillStoneRewards=2;party.pendingEquipmentRewardRolls=1
            bag.BuildPendingRewardItems=function()return {ok=true,items={
                {kind='MATERIAL',templateId='first',quantity=3,dropKey='batch:first'},
                {kind='EQUIPMENT',templateId='second',quantity=2,dropKey='batch:second'}}}end
            -- Material names now resolve on the client. Fail the actual equipment read
            -- after the first item has been added to the detached reward batch.
            _EquipmentCatalogLogic={GetOwned=function(_,id)
                assert(id=='second');error('injected catalog read failure')end}
        ''')
        before = self.snapshot()
        self.lua.execute('''
            local result=bag:MaterializePendingRewards({manual={carriedItemRuleVersion='manual-carried-items-v1'}},party,'batch')
            assert(not result.ok and result.code=='PENDING_REWARD_STORAGE_FAILED')
        ''')
        self.assertEqual(before, self.snapshot())
        self.lua.execute('''
            _EquipmentCatalogLogic.GetOwned=function()return {name='second'}end
            local result=bag:MaterializePendingRewards({manual={carriedItemRuleVersion='manual-carried-items-v1'}},party,'batch')
            assert(result.ok and result.added==5)
            assert(party.pendingSkillStoneRewards==0 and party.pendingEquipmentRewardRolls==0)
            assert(party.recoveredItems.appliedDropKeys['old-drop'])
            assert(party.recoveredItems.appliedDropKeys['batch:first'] and party.recoveredItems.appliedDropKeys['batch:second'])
            assert(bag:MaterializePendingRewards({manual={carriedItemRuleVersion='manual-carried-items-v1'}},party,'batch').added==0)
        ''')

    def prepare_shared_drop(self):
        self.lua.execute('''
            _DungeonCatalogLogic={GetDungeon=function()return {gradeOrder=1,themeId='FOREST'}end}
            _ExplorationRuleCatalogLogic={GetInteger=function()return 10000 end}
            _ResourceEconomyCatalogLogic.GetSettlementGrade=function()return {normalEquipmentChanceBp=0}end
            _DungeonExplorationRulesLogic={GetRareRewardChanceBp=function()return 0 end}
            _SettlementRewardPolicyLogic={NormalizeProgressionGrade=function(_,grade)return grade end,
                ApplyThemeDropRateBp=function(_,chance)return chance end}
            bag.SharedDropClaimPort=function()error('already allocated receipt must not reroll')end
            sharedItem={battleKey='shared-boss:boss-1',dropKey='boss-item-1',kind='MATERIAL',
                templateId='shared-material',quantity=2,displayName='frozen name'}
            sharedRun={runId='shared-run',seed=7,dungeonGrade='LOW',manual={carriedItemRuleVersion='manual-carried-items-v1',
                rules={bossCombatMode='SHARED_INCREMENTAL_V1'},environment={bossEncounters={
                    boss={settlementReceipt={schemaVersion=1},sharedDropItems={p={sharedItem}}}}}}}
        ''')

    def test_drop_projection_does_not_consume_shared_claim_receipt(self):
        self.prepare_shared_drop()
        before = self.snapshot()
        self.lua.execute('''
            for i=1,2 do
                local items={}
                bag:AppendAuthoredMonsterDropsForBattle(items,sharedRun,party,10000,10000,'shared-boss:boss-1')
                assert(#items==1 and items[1].quantity==2)
            end
        ''')
        self.assertEqual(before, self.snapshot())

    def test_shared_claim_is_published_only_after_successful_cargo_storage(self):
        self.prepare_shared_drop()
        self.lua.execute('party.recoveredItems.schemaVersion=2')
        before = self.snapshot()
        self.lua.execute('''
            local result=bag:MaterializeCombatRewards(sharedRun,party)
            assert(not result.ok and result.code=='RECOVERED_ITEM_SCHEMA_INVALID')
        ''')

        self.assertEqual(before, self.snapshot())
        self.lua.execute('''
            party.recoveredItems.schemaVersion=1
            local first=bag:MaterializeCombatRewards(sharedRun,party)
            assert(first.ok and first.added==2)
            assert(party.sharedBossDropClaimed['shared-boss:boss-1:boss-item-1'])
            assert(party.recoveredItems.appliedDropKeys['boss-item-1'] and party.recoveredItems.appliedDropKeys['old-drop'])
            assert(bag:MaterializeCombatRewards(sharedRun,party).added==0)
            assert(sharedItem.displayName=='frozen name')
            local amount=0
            for _,row in ipairs(party.recoveredItems.rows)do
                if row.templateId=='shared-material'then amount=amount+row.quantity end
            end
            assert(amount==2)
        ''')

    def test_empty_or_skill_only_batches_do_not_read_growth_item_catalog(self):
        self.lua.execute('''
            _GrowthItemCatalogLogic.GetSnapshot=function()error('unrelated growth catalog read')end
            _SkillDefinitionCatalogLogic={GetOwnedSkill=function()return {name='retained skill'}end}
            assert(bag:StoreCarriedProgressionItems(party,{},'empty').added==0)
            local item={kind='SKILL_STONE',templateId='skill_stone.known',grade='RARE',quantity=2}
            local result=bag:StoreCarriedProgressionItems(party,{item},'skill-only')
            assert(result.ok and result.added==2 and item.displayName==nil)
            assert(party.recoveredItems.appliedDropKeys['skill-only:1'])
            assert(bag:StoreCarriedProgressionItems(party,{item},'skill-only').added==0)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
