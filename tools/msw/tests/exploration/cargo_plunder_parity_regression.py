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
