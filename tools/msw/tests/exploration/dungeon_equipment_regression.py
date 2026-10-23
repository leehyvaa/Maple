"""Dungeon equipment (2026-10-22): entry record, EQUIP/UNEQUIP swaps, rout drop of worn pieces and the
settlement account reconciliation over a copied inventory payload; no Maker or DB."""
import json
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue

CARGO = {'GetOrderedResourceIds', 'GetEmergencyBagLimit', 'BuildOrderedBagRows', 'BuildCarriedBagView',
    'EnsureRecoveredItems', 'CreateRecoveredItems', 'BuildRecoveredItemKey', 'AddRecoveredItem', 'BagKindPriority',
    'BuildSettlementItems'}
SETTLEMENT = {'SupportGrantInventoryData', 'BuildDungeonEquipmentPlan', 'ClearEquippedReferences',
    'ApplyDungeonEquipmentPlan'}


class DungeonEquipmentRegression(unittest.TestCase):
    def load(self, relative, global_name, selected=None):
        obj = self.lua.table()
        self.lua.globals()[global_name] = obj
        for name, params, body in method_bodies((ROOT / relative).read_text(encoding='utf-8-sig')):
            if selected is None or name in selected:
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.load('RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua',
            '_ManualProgressionCargoSupportLogic', CARGO)
        self.load('RootDesk/MyDesk/Exploration/Domain/NodeLootDomainLogic.mlua', '_NodeLootDomainLogic')
        self.load('RootDesk/MyDesk/Exploration/Domain/DungeonEquipmentDomainLogic.mlua', '_DungeonEquipmentDomainLogic')
        self.load('RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua', '_SettlementRewardSupportLogic', SETTLEMENT)
        self.lua.execute('''
            function log() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            bag=_ManualProgressionCargoSupportLogic; loot=_NodeLootDomainLogic; equip=_DungeonEquipmentDomainLogic
            loot.SupplyKey='S:supply'  -- property default (the loader reads methods only)
            settle=_SettlementRewardSupportLogic
            bag.EmergencyBagLimit=10
            _AsyncSnapshotLogic={CopyValue=function(_,value)return copy(value)end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,id)return 12 end}
            _ResourceEconomyCatalogLogic={GetSettlementNumber=function()return 10000 end}
            _GrowthItemCatalogLogic={ResolveItemGrade=function()return 'COMMON' end,GradeOrder=function()return 1 end}
            _InventoryOperationCatalogLogic={CanonicalEngravingScrollId=function(_,id)return id end,
                IsRetiredUnusedMaterial=function()return false end,IsDungeonOnlyItem=function()return false end,
                ContainsStackable=function()return true end}
            templates={SWORD_A={slot='WEAPON',minLevel=1},SWORD_B={slot='WEAPON',minLevel=1},
                SWORD_HIGH={slot='WEAPON',minLevel=50},ARMOR_A={slot='ARMOR',minLevel=1}}
            _EquipmentCatalogLogic={Get=function(_,id)return templates[id] end,GetOwned=function(_,id)return templates[id] end,
                BuildInventoryItem=function(_,id,templateId)
                    local t=templates[templateId] if t==nil then return nil end
                    return {itemInstanceId=id,templateId=templateId,kind='EQUIPMENT',slot=t.slot,minLevel=t.minLevel,
                        boundCharacterId='',equipmentLevel=1}
                end}
            _RequestPayloadCodecLogic={DecodeRequestJson=function()return request end}
            party={partyId='P01',state='ACTIVE',nodeId='N1',recoveredResources={},
                snapshots={{characterId='c1',level=10,currentHpBp=4000,attack=10,injurySeverity='LIGHT'},
                    {characterId='c2',level=10,currentHpBp=10000,attack=12}}}
            manual={turn=3,playerPartyId='P01',partyOrder={'P01'},parties={P01=party},
                carriedItemRuleVersion='manual-carried-items-v1',nodeLootRuleVersion=1}
            equip:InitPartyEquipment(manual,party,{
                c1={WEAPON={templateId='SWORD_A',itemLevel=3,sourceItemId='item-a',optimizedCharacterId='c1'},
                    ARMOR={templateId='ARMOR_A',itemLevel=2,sourceItemId='item-armor'}},
                c2={}})
            rebuilt={}
            port={rebuild=function(characterId,pieces)
                table.insert(rebuilt,{characterId=characterId,weapon=pieces.WEAPON and pieces.WEAPON.templateId or ''})
                return {characterId=characterId,attack=pieces.WEAPON and 99 or 1,currentHpBp=10000,injurySeverity='NONE'}
            end}
            function keys(holder)
                local out={} for _,row in ipairs(bag:BuildOrderedBagRows(holder)) do table.insert(out,row.bagKey) end
                return table.concat(out,',')
            end
        ''')

    def test_entry_record_lists_owned_instances(self):
        self.lua.execute('''
            assert(party.memberEquipment.members.c1.WEAPON.sourceItemId=='item-a')
            assert(#party.memberEquipment.startItemIds==2)
            manual.nodeLootRuleVersion=nil
            local other={partyId='X'}
            equip:InitPartyEquipment(manual,other,{c1={WEAPON={templateId='SWORD_A',sourceItemId='z'}}})
            assert(other.memberEquipment==nil)
        ''')

    def test_equip_swaps_the_bag_piece_and_rebuilds_only_equipment_values(self):
        self.lua.execute('''
            assert(bag:AddRecoveredItem(party,{kind='EQUIPMENT',templateId='SWORD_B',quantity=2,itemLevel=4},'drop-1').ok)
            request={characterId='c1',sourceKey='I:EQUIPMENT:SWORD_B'}
            local result=equip:ApplyCommand(manual,'EQUIP_ITEM','x',port)
            assert(result.ok, result.code)
            local worn=party.memberEquipment.members.c1.WEAPON
            assert(worn.templateId=='SWORD_B' and worn.sourceItemId=='' and worn.itemLevel==4)
            assert(keys(party)=='I:EQUIPMENT:SWORD_B,I:EQUIPMENT_ITEM:item-a', keys(party))
            local owned=nil for _,row in ipairs(bag:BuildOrderedBagRows(party)) do if row.sourceItemId=='item-a' then owned=row end end
            assert(owned.optimizedCharacterId=='c1' and owned.templateId=='SWORD_A' and owned.quantity==1)
            local snapshot=party.snapshots[1]
            assert(snapshot.attack==99 and snapshot.currentHpBp==4000 and snapshot.injurySeverity=='LIGHT')
            -- The owned instance goes back on: it is matched by its own bag kind.
            request={characterId='c1',sourceKey='I:EQUIPMENT_ITEM:item-a'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).ok)
            assert(party.memberEquipment.members.c1.WEAPON.sourceItemId=='item-a')
            assert(keys(party)=='I:EQUIPMENT:SWORD_B', keys(party))
            local total=0 for _,row in ipairs(bag:BuildOrderedBagRows(party)) do total=total+row.quantity end
            assert(total==2)
        ''')

    def test_equip_rejections_leave_everything_untouched(self):
        self.lua.execute('''
            assert(bag:AddRecoveredItem(party,{kind='EQUIPMENT',templateId='SWORD_HIGH',quantity=1},'d1').ok)
            assert(bag:AddRecoveredItem(party,{kind='EQUIPMENT',templateId='SWORD_A',quantity=1,sourceItemId='item-z',
                optimizedCharacterId='c1'},'').ok)
        ''')
        def snap():
            def decode(value):
                if lua_type(value) != 'table':
                    return value
                return {str(k): decode(v) for k, v in value.items()}
            return json.dumps(decode(self.lua.globals().manual), sort_keys=True)
        before = snap()
        self.lua.execute('''
            request={characterId='c1',sourceKey='I:EQUIPMENT:SWORD_HIGH'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).code=='EQUIPMENT_LEVEL_TOO_LOW')
            request={characterId='c2',sourceKey='I:EQUIPMENT_ITEM:item-z'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).code=='EQUIPMENT_OPTIMIZED_FOR_OTHER')
            request={characterId='c2',slot='WEAPON'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).code=='EQUIP_SLOT_EMPTY')
            -- The worn table's own schemaVersion field is not a slot.
            request={characterId='c1',slot='schemaVersion'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).code=='EQUIP_SLOT_INVALID')
            request={characterId='c1',slot=7}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).code=='EQUIP_SLOT_INVALID')
            request={characterId='c1',sourceKey='I:EQUIPMENT:SWORD_HIGH'}
            party.pendingActivity={kind='MINING'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).code=='BAG_STATE_INVALID')
            party.pendingActivity=nil
            local failing={rebuild=function()return nil end}
            request={characterId='c2',sourceKey='I:EQUIPMENT_ITEM:item-z'}
            request={characterId='c1',slot='ARMOR'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',failing).code=='EQUIP_SNAPSHOT_FAILED')
        ''')
        self.assertEqual(before, snap())

    def test_unequip_needs_a_bag_cell(self):
        self.lua.execute('''
            for index=1,12 do
                assert(bag:AddRecoveredItem(party,{kind='MATERIAL',templateId='M'..index,quantity=1},'').ok)
            end
            request={characterId='c1',slot='ARMOR'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).code=='BAG_FULL')
            party.recoveredItems.rows[12]=nil
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).ok)
            assert(party.memberEquipment.members.c1.ARMOR==nil)
        ''')

    def test_equipping_from_a_stack_needs_a_cell_for_the_piece_taken_off(self):
        self.lua.execute('''
            assert(bag:AddRecoveredItem(party,{kind='EQUIPMENT',templateId='SWORD_B',quantity=2},'d1').ok)
            for index=1,11 do
                assert(bag:AddRecoveredItem(party,{kind='MATERIAL',templateId='M'..index,quantity=1},'').ok)
            end
            request={characterId='c1',sourceKey='I:EQUIPMENT:SWORD_B'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).code=='BAG_FULL')
            assert(party.memberEquipment.members.c1.WEAPON.sourceItemId=='item-a')
            -- A single piece leaves its cell to the piece taken off.
            party.recoveredItems.rows[1].quantity=1
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).ok)
            assert(#bag:BuildOrderedBagRows(party)==12)
        ''')

    def test_entry_saved_without_its_empty_members_table_still_works(self):
        self.inventory()
        self.lua.execute('''
            party.memberEquipment.members=nil
            request={characterId='c1',slot='ARMOR'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).code=='EQUIP_MEMBER_INVALID')
            local dropped=equip:DropWorn(manual,party,'N1')
            assert(dropped.ok and dropped.dropped==0)
            local before=copy(inv.items)
            local result=settle:SupportGrantInventoryData(inv,{dungeonEquipment={schemaVersion=1}},'s5:inventory')
            assert(result.ok and result.wornLost==0 and result.wornCreated==0, result.code)
            assert(inv.items['item-a']~=nil and inv.equippedByCharacter.c1.weapon=='item-a')
            assert(not settle:SupportGrantInventoryData(inv,{dungeonEquipment={schemaVersion=1,members=3}},'s6:inventory').ok)
        ''')

    def test_rout_leaves_worn_pieces_on_the_node(self):
        self.lua.execute('''
            local dropped=equip:DropWorn(manual,party,'N1')
            assert(dropped.ok and dropped.dropped==2)
            assert(keys(manual.nodeLoot.N1)=='I:EQUIPMENT_ITEM:item-a,I:EQUIPMENT_ITEM:item-armor', keys(manual.nodeLoot.N1))
            assert(party.memberEquipment.members.c1.WEAPON==nil)
            assert(equip:DropWorn(manual,party,'N1').dropped==0)
        ''')

    def test_npc_rout_drops_the_snapshot_pieces_as_new_items(self):
        self.lua.execute('''
            local npc={partyId='P02',state='ACTIVE',nodeId='N2',recoveredResources={},
                snapshots={{characterId='n1',equipmentBonuses={equipmentEntries={
                    {templateId='SWORD_A',slot='WEAPON',level=5},{templateId='ARMOR_A',slot='ARMOR',level=2}}}},
                    {characterId='n2',equipmentBonuses={weaponTemplateId='SWORD_A',equipmentEntries={{slot='WEAPON',level=5}}}}}}
            manual.parties.P02=npc
            local dropped=equip:DropWorn(manual,npc,'N2')
            assert(dropped.ok and dropped.dropped==3, tostring(dropped.dropped))
            local rows=bag:BuildOrderedBagRows(manual.nodeLoot.N2)
            local swords=0 for _,row in ipairs(rows) do
                assert((row.sourceItemId or '')=='')
                if row.templateId=='SWORD_A' then swords=swords+row.quantity end
            end
            assert(swords==2)
            assert(equip:DropWorn(manual,npc,'N2').dropped==0)
            -- The player party never derives pieces from its snapshot, and old runs drop nothing.
            local old={partyId='P03',snapshots=npc.snapshots}
            manual.nodeLootRuleVersion=nil
            assert(equip:DropWorn(manual,old,'N2').dropped==0 and old.memberEquipment==nil)
        ''')

    def inventory(self):
        self.lua.execute('''
            inv={schemaVersion=2,capacity=50,dataVersion=4,stackables={},appliedOps={},
                items={['item-a']={itemInstanceId='item-a',templateId='SWORD_A',kind='EQUIPMENT',boundCharacterId='c1',optimizedCharacterId='c1'},
                    ['item-armor']={itemInstanceId='item-armor',templateId='ARMOR_A',kind='EQUIPMENT',boundCharacterId='c1'},
                    ['other']={itemInstanceId='other',templateId='SWORD_A',kind='EQUIPMENT',boundCharacterId='c9'}},
                equippedByCharacter={c1={weapon='item-a',armor='item-armor',accessory=''},c2={weapon='',armor='',accessory=''},
                    c9={weapon='other',armor='',accessory=''}}}
        ''')

    def test_settlement_reconciles_worn_kept_and_lost_pieces_once(self):
        self.inventory()
        self.lua.execute('''
            assert(bag:AddRecoveredItem(party,{kind='EQUIPMENT',templateId='SWORD_B',quantity=1,itemLevel=4},'d1').ok)
            request={characterId='c1',sourceKey='I:EQUIPMENT:SWORD_B'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).ok)
            -- c2 takes the owned sword (it stays in the account, now on c2).
            request={characterId='c2',sourceKey='I:EQUIPMENT_ITEM:item-a'}
            assert(equip:ApplyCommand(manual,'EQUIP_ITEM','x',port).code=='EQUIPMENT_OPTIMIZED_FOR_OTHER')
            -- The armor goes to the bag and is discarded on the node: it is lost.
            request={characterId='c1',slot='ARMOR'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).ok)
            request={sourceKey='I:EQUIPMENT_ITEM:item-armor'}
            assert(loot:ApplyLootCommand(manual,'BAG_DISCARD','x').ok)
            cargo={items=bag:BuildSettlementItems({},party,10000),dungeonEquipment=equip:BuildSettlementReceipt(party)}
            local result=settle:SupportGrantInventoryData(inv,cargo,'s1:inventory')
            assert(result.ok, result.code)
            assert(result.wornCreated==1 and result.wornLost==1)
            assert(inv.items['item-armor']==nil and inv.equippedByCharacter.c1.armor=='')
            local weaponId=inv.equippedByCharacter.c1.weapon
            assert(weaponId=='s1:inventory:worn:c1:WEAPON' and inv.items[weaponId].templateId=='SWORD_B')
            assert(inv.items[weaponId].boundCharacterId=='c1')
            -- The owned sword came home in the bag: still owned, unequipped, optimization kept.
            assert(inv.items['item-a'].boundCharacterId=='' and inv.items['item-a'].optimizedCharacterId=='c1')
            -- Another member's item is never touched.
            assert(inv.items.other.boundCharacterId=='c9' and inv.equippedByCharacter.c9.weapon=='other')
            local count=0 for _ in pairs(inv.items) do count=count+1 end
            assert(count==3, count)
            local again=settle:SupportGrantInventoryData(inv,cargo,'s1:inventory')
            assert(again.duplicate)
        ''')

    def test_failed_exit_without_the_owned_piece_loses_it_but_unchanged_gear_is_kept(self):
        self.inventory()
        self.lua.execute('''
            request={characterId='c1',slot='WEAPON'}
            assert(equip:ApplyCommand(manual,'UNEQUIP_ITEM','x',port).ok)
            -- Nothing taken home (empty cargo items): the bagged sword is lost, the worn armor stays.
            cargo={dungeonEquipment=equip:BuildSettlementReceipt(party)}
            assert(settle:SupportGrantInventoryData(inv,cargo,'s2:inventory').ok)
            assert(inv.items['item-a']==nil and inv.equippedByCharacter.c1.weapon=='')
            assert(inv.items['item-armor'].boundCharacterId=='c1' and inv.equippedByCharacter.c1.armor=='item-armor')
        ''')

    def test_legacy_cargo_without_receipt_changes_no_equipment(self):
        self.inventory()
        self.lua.execute('''
            local before=copy(inv.equippedByCharacter)
            assert(settle:SupportGrantInventoryData(inv,{items={}},'s3:inventory').ok)
            assert(inv.items['item-a']~=nil and inv.equippedByCharacter.c1.weapon==before.c1.weapon)
            assert(not settle:SupportGrantInventoryData(inv,{dungeonEquipment={schemaVersion=9}},'s4:inventory').ok)
            assert(inv.appliedOps['s4:inventory']==nil)
        ''')


    def test_every_end_but_a_successful_exit_drops_everything_but_the_top_cell(self):
        # 2026-10-23: rout, supply exhaustion, abandon and an eroded node all count as dying on the node.
        cases = (("party.state='ROUTED'", True), ("party.state='FORCED_ROUTED'", True),
                 ("party.state='DEFEATED'", True),
                 ("party.state='FINISHED_ESCAPE';party.exitCause='ABANDON_RUN'", True),
                 ("party.state='FINISHED_PORT'", False), ("party.state='FINISHED_CENTRAL_GATE'", False),
                 ("party.state='ACTIVE'", False))
        for change, dies in cases:
            with self.subTest(change=change):
                self.setUp()
                self.lua.execute('''
                    _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) p.supply=v end}
                    party.supply=25
                    party.recoveredResources={low_ore=2,high_ore=1}
                    party.cargoOrder={'R:high_ore','R:low_ore'}
                    ally={partyId='R01',state='ACTIVE',nodeId='N1',supply=0,maxSupply=10,recoveredResources={}}
                    manual.parties.R01=ally; manual.partyOrder={'P01','R01'}
                ''' + change + '''
                    local died=equip:DropDeadParties(manual)
                    assert(died.ok, died.code)
                    first=died.dropped
                ''')
                if dies:
                    self.lua.execute('''
                        assert(keys(party)=='R:high_ore', keys(party))
                        assert(party.supply==0 and first>0)
                        assert(party.memberEquipment.members.c1.WEAPON==nil and party.memberEquipment.members.c1.ARMOR==nil)
                        -- The AI expedition on the node picked up at once (supply up to its gauge).
                        assert(ally.supply==10 and ally.recoveredResources.low_ore==2)
                        assert(manual.nodeLoot.N1.supply==15)
                        local held={} for _,row in ipairs(bag:BuildOrderedBagRows(ally)) do held[row.bagKey]=true end
                        assert(held['I:EQUIPMENT_ITEM:item-a'] and held['I:EQUIPMENT_ITEM:item-armor'])
                        local again=equip:DropDeadParties(manual)
                        assert(again.ok and again.dropped==0, 'rerun is a no-op')
                    ''')
                else:
                    self.lua.execute('''
                        assert(first==0 and manual.nodeLoot==nil and party.supply==25)
                        assert(party.memberEquipment.members.c1.WEAPON.templateId=='SWORD_A')
                    ''')

    def test_legacy_runs_drop_nothing_at_the_end(self):
        self.lua.execute('''
            manual.nodeLootRuleVersion=nil
            party.state='ROUTED'; party.supply=25
            local died=equip:DropDeadParties(manual)
            assert(died.ok and died.dropped==0 and manual.nodeLoot==nil and party.supply==25)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
