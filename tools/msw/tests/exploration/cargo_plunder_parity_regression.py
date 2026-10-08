"""Carried progression loot is materialized before the real rival-plunder plan applies.

The tests use the authored progression materializer, rival plan builder and transfer
implementation. Combat outcome/HP/defeat persistence are narrow ports so the fixture
can focus on cargo ownership, transaction rollback and legacy checkpoint recovery.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL_DEPS = ROOT / ".builder-work" / "ui-review-deps"
if LOCAL_DEPS.is_dir():
    sys.path.insert(0, str(LOCAL_DEPS))
sys.path.insert(0, str(ROOT / "tools/msw"))



class CargoVocabularyOwnershipRegression(unittest.TestCase):
    def test_empower_event_reward_uses_server_loot_path_without_translation_or_duplicate_grant(self):
        sys.path.insert(0, str(ROOT))
        from tools.msw.balance.power_host import PowerHost
        h = PowerHost(ROOT, gates={})
        h.lua.execute('''
            _ManualExplorationBossDomainLogic={EmpowerMainBoss=function(self)
                local duplicate=self.applied==true;self.applied=true
                return {ok=true,duplicate=duplicate}end}
            local party={partyId='P01'}
            local run={turn=3,partyOrder={'P01'},parties={P01=party}}
            local activity={eventId='evt_empower',activityToken='token'}
            local operation={item_id='dimension_crystal',quantity=2}
            local result={}
            assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp(run,party,activity,operation,result,'salt',10000,'EMPOWER_BOSS'))
            assert(result.grantedItemId=='dimension_crystal' and result.quantity==2)
            assert(party.recoveredItems.rows[1].quantity==2 and party.recoveredItems.rows[1].displayName=='')
            assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp(run,party,activity,operation,{},'salt',10000,'EMPOWER_BOSS'))
            assert(#party.recoveredItems.rows==1 and party.recoveredItems.rows[1].quantity==2)
            for _,id in ipairs({'luminous_bloom_forest','luminous_bloom_lava','luminous_bloom_snow',
                'luminous_bloom_ruins','luminous_bloom_underwater'})do
                _ManualExplorationBossDomainLogic.applied=false
                local flowerParty={partyId='P01'}
                local flowerRun={turn=3,partyOrder={'P01'},parties={P01=flowerParty}}
                local flowerActivity={eventId='evt_'..id,activityToken='flower-token'}
                local flowerResult={}
                local op={item_id=id,quantity=1}
                assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp(flowerRun,flowerParty,flowerActivity,
                    op,flowerResult,'salt',10000,'EMPOWER_BOSS'))
                assert(_ManualExplorationBossDomainLogic.applied and flowerResult.grantedItemId==id)
                assert(#flowerParty.recoveredItems.rows==1 and flowerParty.recoveredItems.rows[1].quantity==1)
                assert(_DungeonEventLogic:SupportApplyCanonicalEncounterOp(flowerRun,flowerParty,flowerActivity,
                    op,{},'salt',10000,'EMPOWER_BOSS'))
                assert(#flowerParty.recoveredItems.rows==1 and flowerParty.recoveredItems.rows[1].quantity==1)
            end
        ''')
        h.verify()

    def test_server_material_rewards_keep_compact_rows_and_legacy_labels_without_client_translation(self):
        sys.path.insert(0, str(ROOT))
        from tools.msw.balance.power_host import PowerHost
        h = PowerHost(ROOT, gates={})
        h.lua.globals()._LocalizationService = None
        party = h.table({})
        result = h.call('ManualProgressionCargoSupportLogic', 'StoreCarriedProgressionItems',
                        party, [dict(kind='GATHERING_MATERIAL', templateId='dimension_crystal', quantity=2)], 'loot')
        self.assertTrue(result.ok)
        self.assertEqual(result.added, 2)
        rows = h.call('ManualProgressionCargoSupportLogic', 'BuildOrderedBagRows', party)
        self.assertEqual(rows[1].templateId, 'dimension_crystal')
        self.assertEqual(rows[1].quantity, 2)
        self.assertEqual(rows[1].displayName, '')
        party.recoveredItems.rows[1].displayName = 'Legacy material'
        repeated = h.call('ManualProgressionCargoSupportLogic', 'StoreCarriedProgressionItems',
                          party, [dict(kind='GATHERING_MATERIAL', templateId='dimension_crystal', quantity=2)], 'next-loot')
        self.assertTrue(repeated.ok)
        self.assertEqual(party.recoveredItems.rows[1].quantity, 4)
        self.assertEqual(party.recoveredItems.rows[1].displayName, 'Legacy material')
        self.assertTrue(party.recoveredItems.appliedDropKeys['loot:1'])
        h.verify()

    def test_bag_and_summary_share_detached_order_without_reverse_summary_dependency(self):
        from mlua_test_harness import create_harness, ROOT
        h = create_harness()
        h.load_class('ManualProgressionCargoSupportLogic', {
            'GetEmergencyBagLimit', 'GetOrderedResourceIds', 'BuildOrderedBagRows', 'BuildRecoveredItemKey', 'FilterEmergencyBag',
            'EnsureRecoveredItems', 'CreateRecoveredItems'})
        h.load_class('PlayerInventorySupportLogic', {'CanonicalEngravingScrollId', 'IsRetiredUnusedMaterial'})
        h.load_class('ManualRewardSummaryDomainLogic', {'GetOrderedResourceIds'})
        h.lua.execute('''
            _TreasureChestDomainLogic={HasKey=function() return false end}
            _AsyncSnapshotLogic={CopyValue=function(_,value) return copy(value) end}
            local cargo=_ManualProgressionCargoSupportLogic
            local summary=_ManualRewardSummaryDomainLogic
            local expected={'low_mana_stone','mid_mana_stone','high_mana_stone','low_ore',
                'high_ore','rare_resource','dimension_crystal_fragment','dimension_crystal'}
            local party={recoveredResources={schemaVersion=2},recoveredItems={schemaVersion=1}}
            for i,id in ipairs(expected) do party.recoveredResources[id]=i end
            local ordered=summary:GetOrderedResourceIds()
            for i,id in ipairs(expected) do assert(ordered[i]==id) end
            assert(#ordered==8)
            ordered[1]='caller-only'
            assert(cargo:GetOrderedResourceIds()[1]==expected[1])
            assert(summary:GetOrderedResourceIds()[1]==expected[1])
            _ManualRewardSummaryDomainLogic=nil
            local rows=cargo:BuildOrderedBagRows(party)
            for i,id in ipairs(expected) do
                assert(rows[i].resourceId==id and rows[i].quantity==i and rows[i].escapeRank==i)
            end
            party.cargoOrder={'R:dimension_crystal','R:low_mana_stone'}
            local reordered=cargo:BuildOrderedBagRows(party)
            assert(reordered[1].resourceId=='dimension_crystal' and reordered[2].resourceId=='low_mana_stone')
            local filtered=cargo:FilterEmergencyBag(party,{['R:dimension_crystal']=true})
            for i,id in ipairs(expected) do
                assert(filtered.recoveredResources[id]==(id=='dimension_crystal' and i or 0))
                assert(party.recoveredResources[id]==i)
            end
        ''')
        source = (ROOT / 'RootDesk/MyDesk/Exploration/Domain/ManualProgressionCargoSupportLogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('_ManualRewardSummaryDomainLogic', source)


if __name__ == "__main__":
    unittest.main(verbosity=2)
