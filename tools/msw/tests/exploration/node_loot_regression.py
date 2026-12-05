"""Node loot (2026-10-22): bag kind cap, monster-rout drops, discards, LOOT_TAKE and AI pickup; no Maker or DB."""
import json
import sys
import unittest
from pathlib import Path
from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue

CARGO = {'GetOrderedResourceIds', 'GetEmergencyBagLimit', 'BuildOrderedBagRows', 'BuildCarriedBagView',
    'EnsureRecoveredItems', 'CreateRecoveredItems', 'BuildRecoveredItemKey', 'AddRecoveredItem', 'BagKindPriority'}


class NodeLootRegression(unittest.TestCase):
    def load(self, relative, global_name, selected=None):
        obj = self.lua.table()
        self.lua.globals()[global_name] = obj
        for name, params, body in method_bodies((ROOT / relative).read_text(encoding='utf-8-sig')):
            if selected is None or name in selected:
                names = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
                obj[name] = self.lua.eval('function(self' + (', ' + ', '.join(names) if names else '') + ')\n'
                    + lower_continue(lower_compound_assignments(body)) + '\nend')
        return obj

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        self.load('RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua',
            '_ManualProgressionCargoSupportLogic', CARGO)
        self.load('RootDesk/MyDesk/Exploration/Domain/NodeLootDomainLogic.mlua', '_NodeLootDomainLogic')
        self.lua.execute('''
            function log() end
            function copy(value)
                if type(value)~='table' then return value end
                local result={} for key,item in pairs(value) do result[key]=copy(item) end return result
            end
            bag=_ManualProgressionCargoSupportLogic; loot=_NodeLootDomainLogic
            loot.SupplyKey='S:supply'  -- property default (the loader reads methods only)
            bag.EmergencyBagLimit=10
            _AsyncSnapshotLogic={CopyValue=function(_,value)return copy(value)end}
            _ExplorationRuleCatalogLogic={GetInteger=function(_,id)
                assert(id=='MANUAL_BAG_SLOT_LIMIT', id) return 4 end}
            _ExplorationResourceDeltaDomainLogic={SetSupply=function(_,p,v) assert(v>=0) p.supply=v end}
            grades={['EQ_RARE']='RARE',['EQ_COMMON']='COMMON'}
            _GrowthItemCatalogLogic={ResolveItemGrade=function(_,id)return grades[id] or 'COMMON' end,
                GradeOrder=function(_,grade)return grade=='RARE' and 3 or 1 end}
            _InventoryOperationCatalogLogic={CanonicalEngravingScrollId=function(_,id)return id end,
                IsRetiredUnusedMaterial=function()return false end,IsDungeonOnlyItem=function()return false end}
            _RequestPayloadCodecLogic={DecodeRequestJson=function()return request end}
            function makeParty(id, nodeId)
                return {partyId=id,state='ACTIVE',nodeId=nodeId,recoveredResources={low_ore=3,mid_mana_stone=2},
                    recoveredItems={schemaVersion=1,appliedDropKeys={schemaVersion=1,['old-drop']=true},rows={
                        {kind='MATERIAL',templateId='M1',itemKey='MATERIAL:M1',quantity=1},
                        {kind='EQUIPMENT',templateId='EQ_COMMON',itemKey='EQUIPMENT:EQ_COMMON',quantity=1,itemLevel=2}}}}
            end
            player=makeParty('P01','N1')
            rival=makeParty('R01','N2')
            manual={turn=5,playerPartyId='P01',partyOrder={'P01','R01'},parties={P01=player,R01=rival},
                carriedItemRuleVersion='manual-carried-items-v1',nodeLootRuleVersion=1}
            function keys(holder)
                local out={} for _,row in ipairs(bag:BuildOrderedBagRows(holder)) do table.insert(out,row.bagKey) end
                return table.concat(out,',')
            end
        ''')

    def snapshot(self, name):
        def decode(value):
            if lua_type(value) != 'table':
                return value
            return {str(k): decode(v) for k, v in value.items()}
        return json.dumps(decode(self.lua.globals()[name]), sort_keys=True)

    def test_squad_sees_a_pouch_only_by_standing_on_it_and_remembers_it_until_it_returns(self):
        # 2026-10-25: an unvisited neighbor's pouch used to show; a remembered pouch now stays drawn (not tappable)
        # after leaving or after someone else empties it, and is forgotten only on standing there again.
        self.load('RootDesk/MyDesk/Exploration/State/PlayerRunStateClientProjectionSupportLogic.mlua',
            '_Projection', {'ProjectClientNodeLoot'})
        self.lua.execute('''
            local P=_Projection
            local function project() return P:ProjectClientNodeLoot(manual, player, {}) end
            rival.recoveredResources.high_ore=1
            assert(loot:DropRows(manual,rival,'N2',bag:BuildOrderedBagRows(rival),'ROUTED').ok)
            assert(loot:EnforceAllBags(manual).ok)
            assert(player.lootSighted==nil and project().N2==nil, 'a pouch on an unvisited node must stay hidden')
            player.nodeId='N2'
            assert(loot:EnforceAllBags(manual).ok)
            assert(player.lootSighted.N2==true)
            local here=project().N2
            assert(here~=nil and here.remembered==nil and #here.rows>0, 'the pouch underfoot carries its rows')
            player.nodeId='N1'
            assert(loot:EnforceAllBags(manual).ok)
            local away=project().N2
            assert(away~=nil and away.remembered==true and away.rows==nil, 'a left pouch stays as a remembered mark')
            rival.nodeId='N2'; rival.recoveredResources={}; rival.recoveredItems=bag:CreateRecoveredItems()
            loot.SlotLimit=function() return 20 end
            assert(loot:AutoCollect(manual,rival).ok)
            assert(manual.nodeLoot.N2==nil, 'the rival emptied the node')
            assert(loot:EnforceAllBags(manual).ok)
            assert(project().N2.remembered==true, 'an emptied pouch is still remembered until the squad returns')
            player.nodeId='N2'
            assert(project().N2==nil, 'standing on the emptied node shows no pouch')
            assert(loot:EnforceAllBags(manual).ok)
            assert(player.lootSighted==nil, 'the emptied memory is removed rather than kept as an empty table')
        ''')

    def test_legacy_runs_keep_uncapped_bags(self):
        self.lua.execute('manual.nodeLootRuleVersion=nil;player.recoveredResources.high_ore=1')
        before = self.snapshot('manual')
        self.lua.execute('assert(loot:EnforceAllBags(manual).dropped==0)')
        self.lua.execute('assert(loot:DropRoutedBag(manual,player,"N1").dropped==0)')
        self.lua.execute('assert(not loot:ApplyLootCommand(manual,"LOOT_TAKE","x").ok)')
        self.assertEqual(before, self.snapshot('manual'))

    def test_overflow_kinds_fall_on_the_node_and_rerun_is_a_no_op(self):
        self.lua.execute('''
            player.recoveredResources.high_ore=4
            player.treasureKey={held=true}
            player.cargoOrder={'R:low_ore','R:mid_mana_stone','R:treasure_key','I:MATERIAL:M1','I:EQUIPMENT:EQ_COMMON','R:high_ore'}
            local capped=loot:EnforceAllBags(manual)
            assert(capped.ok and capped.dropped==2+0, capped.dropped)
            assert(keys(player)=='R:low_ore,R:mid_mana_stone,R:treasure_key,I:MATERIAL:M1', keys(player))
            assert(keys(manual.nodeLoot.N1)=='R:high_ore,I:EQUIPMENT:EQ_COMMON', keys(manual.nodeLoot.N1))
            assert(manual.nodeLoot.N1.recoveredResources.high_ore==4 and player.recoveredResources.high_ore==0)
            assert(manual.nodeLoot.N1.recoveredItems.rows[1].itemLevel==2)
            assert(player.recoveredItems.appliedDropKeys['old-drop'])
            assert(player.lastBagOverflow.kinds==2 and player.lastBagOverflow.nodeId=='N1')
        ''')
        before = self.snapshot('manual')
        self.lua.execute('assert(loot:EnforceAllBags(manual).dropped==0)')
        self.assertEqual(before, self.snapshot('manual'))

    def test_monster_rout_keeps_only_the_take_home_kind_and_merges_into_existing_loot(self):
        self.lua.execute('''
            player.treasureKey={held=true}
            player.cargoOrder={'I:EQUIPMENT:EQ_COMMON','R:low_ore'}
            local store=loot:GetStore(manual,'N1',true); store.recoveredResources.low_ore=7
            player.state='FORCED_ROUTED'
            local dropped=loot:DropRoutedBag(manual,player,'N1')
            assert(dropped.ok and dropped.dropped==3, dropped.dropped)
            assert(keys(player)=='I:EQUIPMENT:EQ_COMMON,R:treasure_key', keys(player))
            assert(manual.nodeLoot.N1.recoveredResources.low_ore==10)
            assert(manual.nodeLoot.N1.recoveredResources.mid_mana_stone==2)
            -- A routed party is no longer capped (its bag is the settlement input now).
            assert(loot:EnforceBagCapacity(manual,player).dropped==0)
        ''')

    def test_rout_with_a_dungeon_only_top_cell_keeps_nothing_like_the_failed_exit(self):
        self.lua.execute('''
            _InventoryOperationCatalogLogic.IsDungeonOnlyItem=function(_,id) return id=='M1' end
            player.cargoOrder={'I:MATERIAL:M1','R:low_ore'}
            local dropped=loot:DropRoutedBag(manual,player,'N1')
            assert(dropped.ok and dropped.dropped==4, dropped.dropped)
            assert(keys(player)=='', keys(player))
        ''')

    def test_taken_kind_goes_after_the_bag_never_into_the_top_cell(self):
        self.lua.execute('''
            player.recoveredResources.mid_mana_stone=0
            local store=loot:GetStore(manual,'N1',true)
            assert(bag:AddRecoveredItem(store,{kind='EQUIPMENT',templateId='EQ_RARE',quantity=1,itemLevel=9},'').ok)
            local before=keys(player)
            request={nodeId='N1',sourceKey='I:EQUIPMENT:EQ_RARE'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(keys(player)==before..',I:EQUIPMENT:EQ_RARE', keys(player))
        ''')

    def test_newest_gain_overflows_after_the_order_is_pinned(self):
        self.lua.execute('''
            player.recoveredResources.mid_mana_stone=0
            assert(loot:EnforceAllBags(manual).dropped==0)
            assert(keys(player)=='R:low_ore,I:MATERIAL:M1,I:EQUIPMENT:EQ_COMMON', keys(player))
            -- A resource gain would sort ahead of the items in an unpinned bag.
            player.recoveredResources.high_ore=1
            assert(bag:AddRecoveredItem(player,{kind='EQUIPMENT',templateId='EQ_RARE',quantity=1,itemLevel=9},'').ok)
            local capped=loot:EnforceAllBags(manual)
            assert(capped.ok and capped.dropped==1, capped.dropped)
            assert(keys(player)=='R:low_ore,I:MATERIAL:M1,I:EQUIPMENT:EQ_COMMON,R:high_ore', keys(player))
            assert(keys(manual.nodeLoot.N1)=='I:EQUIPMENT:EQ_RARE', keys(manual.nodeLoot.N1))
        ''')

    def test_loot_take_merges_fills_and_exchanges(self):
        self.lua.execute('''
            local store=loot:GetStore(manual,'N1',true)
            store.recoveredResources.low_ore=5; store.recoveredResources.high_ore=1
            assert(bag:AddRecoveredItem(store,{kind='EQUIPMENT',templateId='EQ_RARE',quantity=1,itemLevel=9},'').ok)
            request={nodeId='N2',sourceKey='R:high_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='LOOT_NOT_HERE')
            request={nodeId='N1',sourceKey='R:low_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(player.recoveredResources.low_ore==8 and #bag:BuildOrderedBagRows(player)==4)
            request={nodeId='N1',sourceKey='I:EQUIPMENT:EQ_RARE'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='BAG_FULL')
            request={nodeId='N1',sourceKey='I:EQUIPMENT:EQ_RARE',targetKey='R:mid_mana_stone'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            -- The merge kept the bag order (mid_mana_stone sorts first); the rare piece took the exchanged cell.
            assert(keys(player)=='I:EQUIPMENT:EQ_RARE,R:low_ore,I:MATERIAL:M1,I:EQUIPMENT:EQ_COMMON', keys(player))
            assert(manual.nodeLoot.N1.recoveredResources.mid_mana_stone==2)
            request={nodeId='N1',sourceKey='I:EQUIPMENT:EQ_RARE'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='LOOT_ITEM_STALE')
            request={nodeId='N1',sourceKey='R:high_ore',targetKey='R:low_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            request={nodeId='N1',sourceKey='R:mid_mana_stone',targetKey='R:high_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            request={nodeId='N1',sourceKey='R:low_ore',targetKey='R:mid_mana_stone'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(manual.nodeLoot.N1.recoveredResources.mid_mana_stone==2)
            request={nodeId='N1',sourceKey='R:mid_mana_stone',targetKey='R:low_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            request={nodeId='N1',sourceKey='R:low_ore',targetKey='R:mid_mana_stone'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(player.recoveredResources.low_ore==8)
        ''')

    def test_last_kind_taken_prunes_the_node(self):
        self.lua.execute('''
            player.recoveredResources.mid_mana_stone=0
            local store=loot:GetStore(manual,'N1',true); store.recoveredResources.high_ore=2
            request={nodeId='N1',sourceKey='R:high_ore'}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(manual.nodeLoot.N1==nil and player.recoveredResources.high_ore==2)
        ''')

    def test_busy_or_auto_squad_cannot_take(self):
        for change in ('manual.autoMode=true', "player.pendingActivity={kind='MINING'}", 'player.bossEngaged=true',
                       "player.state='FORCED_ROUTED'"):
            with self.subTest(change=change):
                self.setUp()
                self.lua.execute(change + '''
                    local store=loot:GetStore(manual,'N1',true); store.recoveredResources.high_ore=2
                    request={nodeId='N1',sourceKey='R:high_ore'}
                    assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='BAG_STATE_INVALID')
                ''')

    def test_discard_puts_the_kind_on_the_node_and_key_is_given_up(self):
        self.lua.execute('''
            player.treasureKey={held=true}
            request={sourceKey='I:MATERIAL:M1'}
            assert(loot:ApplyLootCommand(manual,'BAG_DISCARD','x').ok)
            assert(keys(manual.nodeLoot.N1)=='I:MATERIAL:M1')
            request={sourceKey='R:treasure_key'}
            assert(loot:ApplyLootCommand(manual,'BAG_DISCARD','x').ok)
            assert(player.treasureKey.held==false and keys(manual.nodeLoot.N1)=='I:MATERIAL:M1')
        ''')

    def test_ai_pickup_keeps_the_most_valuable_kinds(self):
        self.lua.execute('''
            local store=loot:GetStore(manual,'N2',true)
            store.recoveredResources.low_ore=4
            assert(bag:AddRecoveredItem(store,{kind='EQUIPMENT',templateId='EQ_RARE',quantity=1,itemLevel=9},'').ok)
            local collected=loot:AutoCollect(manual,rival)
            assert(collected.ok)
            local held={} for _,row in ipairs(bag:BuildOrderedBagRows(rival)) do held[row.bagKey]=true end
            assert(held['I:EQUIPMENT:EQ_RARE'] and #bag:BuildOrderedBagRows(rival)==4)
            -- A lowest-value kind (a plain resource; the later cell on a tie) was put down for the rare
            -- equipment, as the whole stack that merged the node's ore into the bag's ore.
            assert(keys(manual.nodeLoot.N2)=='R:low_ore', keys(manual.nodeLoot.N2))
            assert(manual.nodeLoot.N2.recoveredResources.low_ore==7 and (rival.recoveredResources.low_ore or 0)==0)
        ''')


    def test_dropped_supply_is_one_node_cell_that_fills_the_gauge_not_the_bag(self):
        self.lua.execute('''
            rival.supply=30
            player.supply=90; player.maxSupply=100
            local dropped=loot:DropRoutedBag(manual,rival,'N1')
            assert(dropped.ok and dropped.supplyDropped==30 and rival.supply==0)
            local rows=loot:StoreRows(manual,'N1')
            local last=rows[#rows]
            assert(last.bagKey==loot.SupplyKey and last.kind=='SUPPLY' and last.quantity==30)
            local cells=#bag:BuildOrderedBagRows(player)
            request={nodeId='N1',sourceKey=loot.SupplyKey}
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(player.supply==100 and manual.nodeLoot.N1.supply==20, 'takes only what fits')
            assert(#bag:BuildOrderedBagRows(player)==cells, 'no bag cell used')
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='SUPPLY_FULL')
            -- With every kind taken the store stays while supply still lies there.
            for _,row in ipairs(bag:BuildOrderedBagRows(manual.nodeLoot.N1)) do
                assert(loot:MoveRow(manual.nodeLoot.N1,rival,row).ok)
            end
            loot:PruneStore(manual,'N1')
            assert(manual.nodeLoot.N1~=nil and #loot:StoreRows(manual,'N1')==1)
            player.supply=0
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').ok)
            assert(player.supply==20 and manual.nodeLoot.N1==nil)
            assert(loot:ApplyLootCommand(manual,'LOOT_TAKE','x').code=='LOOT_ITEM_STALE')
        ''')

    def test_ai_pickup_also_takes_supply_up_to_its_gauge(self):
        self.lua.execute('''
            local store=loot:GetStore(manual,'N2',true)
            store.supply=50
            rival.supply=10; rival.maxSupply=40
            assert(loot:AutoCollect(manual,rival).ok)
            assert(rival.supply==40 and manual.nodeLoot.N2.supply==20)
        ''')

    def test_failed_ends_keep_the_top_cell_and_erosion_no_longer_wipes_the_bag(self):
        # 2026-10-23: abandon keeps the top-left cell too, and an eroded node settles like any other node.
        self.load('RootDesk/MyDesk/Settlement/SettlementLogic.mlua', '_SettlementLogic',
            {'UsesTopSlotFailureCargo', 'IsCarriedItemRun'})
        self.load('RootDesk/MyDesk/Exploration/Domain/DimensionalInvasionDomainLogic.mlua',
            '_DimensionalInvasionDomainLogic', {'ApplyFailureLoss', 'IsEroded'})
        self.lua.execute('''
            local settle=_SettlementLogic; local invasion=_DimensionalInvasionDomainLogic
            manual.combatDefeatPolicy={failureCargoMode='TOP_SLOT'}
            manual.environment={erodedNodes={N1=true}}
            local run={manual=manual}
            player.state='FINISHED_ESCAPE'; player.exitCause='ABANDON_RUN'; player.retainedRewardBp=0
            invasion:ApplyFailureLoss(manual,player)
            assert(player.invasionCargoLost==nil, 'erosion keeps no special loss')
            assert(settle:UsesTopSlotFailureCargo(run,manual,player), 'abandon keeps the top-left cell')
            player.state='ROUTED'; player.exitCause=nil
            assert(settle:UsesTopSlotFailureCargo(run,manual,player))
            player.state='FINISHED_PORT'
            assert(not settle:UsesTopSlotFailureCargo(run,manual,player))
            -- Older runs keep the erosion wipe and the empty-handed abandon.
            manual.nodeLootRuleVersion=nil
            player.state='FINISHED_ESCAPE'; player.exitCause='ABANDON_RUN'
            assert(not settle:UsesTopSlotFailureCargo(run,manual,player))
            invasion:ApplyFailureLoss(manual,player)
            assert(player.invasionCargoLost==true and player.retainedRewardBp==0)
            assert(not settle:UsesTopSlotFailureCargo(run,manual,player))
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
