"""Regression for character selection keeping the placement board interactive."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

class PlacementSelectionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionPresentationUILogic', {'SelectPlacementUnit', 'PlaceSelectedUnit'})
        self.h.load_class('PlacementCombatDragLogic', {'EndDrag'})
        self.lua = self.h.lua
        self.lua.execute('''
            f=_ExpeditionPresentationUILogic; d=_PlacementCombatDragLogic
            f.SelectedPlacementUnit=0; d.Drag=nil; navigations=0; placed=0
            _UIScreenStateLogic={Navigate=function() navigations=navigations+1 end}
            _HttpService={JSONEncode=function() return '{}' end}
            function f:PlayClick() end
            function f:RefreshPlacementBoard() end
            function d:CanInteract() return true end
            function d:PlaceUnit(index,cell) placed=cell; selected=index end
            function d:MoveDrag() end
            function d:HideMarkers() end
            function d:QueueSettle() end
            function d:FinishSettle() end
            function d:GetFacade() return {
                GetSelectedPlacementUnit=function() return f.SelectedPlacementUnit end,
                SetSelectedPlacementUnit=function(value) f.SelectedPlacementUnit=value end,
                SelectPlacementUnit=function(index) f:SelectPlacementUnit(index) end
            } end
            function d:GetContext() return {RefreshPlacementHighlights=function() end} end
        ''')

    def test_first_click_can_place_then_second_click_opens_skills(self):
        self.lua.execute('''
            f:SelectPlacementUnit(1)
            assert(f.SelectedPlacementUnit==1 and navigations==0)
            f:PlaceSelectedUnit(2); assert(placed==2 and selected==1)
            f:SelectPlacementUnit(1); assert(navigations==1)
        ''')

    def test_touch_capture_selection_does_not_count_as_second_click(self):
        self.lua.execute('''
            f.SelectedPlacementUnit=1
            d.Drag={index=1,touchId=-1,origin=19,previousSelection=0,moved=false,order=1}
            d:EndDrag(-1,{x=0,y=0})
            assert(d.Drag==nil and f.SelectedPlacementUnit==1 and navigations==0)
            d:EndDrag(-1,{x=0,y=0}); assert(navigations==0)
            d.Drag={index=1,touchId=-1,origin=19,previousSelection=1,moved=false,order=1}
            d:EndDrag(-1,{x=0,y=0}); assert(navigations==1)
        ''')

    def test_drag_drop_commits_without_opening_skill_popup(self):
        self.lua.execute('''
            function d:FindCell() return 10 end
            d.Drag={index=1,touchId=-1,origin=19,previousSelection=1,moved=true,order=1,ground={}}
            d:EndDrag(-1,{x=0,y=0})
            assert(placed==10 and navigations==0 and d.Drag==nil)
        ''')

if __name__ == '__main__':
    unittest.main()
