"""Recycled reward slots must release their old row and tooltip ownership."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class RewardGridStateRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('RewardSummaryUILogic', {
            'UpdateRewardCell', 'HideTooltip', 'ItemTooltip',
            'ShowCellTooltip', 'ScheduleTooltipHide',
        })
        self.h.lua.execute('''
            function isvalid(e) return type(e)=='table' and not e.destroyed end
            function entity(children)
                local e={Enable=true,EnabledInHierarchy=true,children=children or {},
                    UITransformComponent={anchoredPosition={x=0,y=0}},TextGUIRendererComponent={}}
                function e:GetChildByName(name) return self.children[name] end
                return e
            end
            cell=entity({Quantity=entity()})
            tip=entity({Icon=entity()})
            v=_RewardSummaryUILogic
            v.RewardWindow=entity({ItemTooltip=tip})
            v.BindResourceIcon=function() end
            v.BindCellHover=function() end
            _ItemGradePresentationLogic={ApplyItemStripe=function() end}
            hides=0;timers={}
            _MonsterInfoTooltipPresenterLogic={Hide=function(_,t) hides=hides+1;t.Enable=false end,
                Apply=function() end,Show=function(_,t) t.Enable=true end}
            _RewardRowPresenterLogic={DetailCard=function(_,r) return {title=r.resourceId} end}
            _SkillStoneIconPresentationLogic={Apply=function() end}
            _TimerService={SetTimerOnce=function(_,cb) table.insert(timers,cb);return #timers end}
            v.CurrentSummary={rows={{kind='RESOURCE_ITEM',resourceId='A',quantity=1},
                {kind='RESOURCE_ITEM',resourceId='B',quantity=2}}}
            v:UpdateRewardCell(1,cell)
        ''')

    def test_recycled_slot_releases_old_row_and_resource_mappings(self):
        self.h.lua.execute('''
            v:UpdateRewardCell(2,cell)
            assert(v.RowEntityByIndex[1]==nil,'old index points at another item after recycling')
            assert(v.RowEntityByResourceId.A==nil,'old resource points at another item after recycling')
            assert(v.RowEntityByIndex[2]==cell and v.RowEntityByResourceId.B==cell)
        ''')

    def test_recycling_the_hovered_slot_closes_the_old_item_card(self):
        self.h.lua.execute('''
            v:ShowCellTooltip(cell)
            assert(v.HoveredRowIndex==1 and tip.Enable)
            v:UpdateRewardCell(2,cell)
            assert(v.HoveredRowIndex==0 and not tip.Enable,'recycled slot left its previous item tooltip visible')
        ''')

    def test_invalid_row_clears_ownership_and_an_old_hide_cannot_close_a_new_card(self):
        self.h.lua.execute('''
            v:ShowCellTooltip(cell)
            v:ScheduleTooltipHide()
            v:UpdateRewardCell(3,cell)
            assert(v.RowEntityByIndex[1]==nil and v.RowEntityByResourceId.A==nil)
            assert(v.HoveredRowIndex==0 and not tip.Enable)
            v:UpdateRewardCell(2,cell);v:ShowCellTooltip(cell)
            timers[1]()
            assert(v.HoveredRowIndex==2 and tip.Enable)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
