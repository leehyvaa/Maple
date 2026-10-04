"""Placement board moves units only by drag: tap opens skills, drop on an ally swaps, cells never place."""
import re
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

VIEW = ROOT / 'RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua'
DRAG = ROOT / 'RootDesk/MyDesk/Replay/Presentation/PlacementCombatDragLogic.mlua'


class PlacementSelectionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionPresentationUILogic', {'OpenPlacementUnitSkills'})
        self.h.load_class('PlacementCombatDragLogic', {'EndDrag', 'TargetCell'})
        self.lua = self.h.lua
        self.lua.execute('''
            f=_ExpeditionPresentationUILogic; d=_PlacementCombatDragLogic
            f.SelectedPlacementUnit=0; d.Drag=nil; navigations=0; placed=0; refreshed=0
            cells={[1]=19,[2]=27,[3]=35}
            _UIScreenStateLogic={Navigate=function(_,action) if action=='OPEN_CHARACTER_SKILLS' then navigations=navigations+1 end end}
            _HttpService={JSONEncode=function() return '{}' end}
            function d:CanInteract() return true end
            function d:PlaceUnit(index,cell) placed=cell; moved=index end
            function d:MoveDrag() end
            function d:HideMarkers() end
            function d:QueueSettle() end
            function d:FinishSettle() end
            function d:FindCell() return 10 end
            actorUnderPointer=0
            function d:FindActorAt(_,ignore) if actorUnderPointer==ignore then return 0 end return actorUnderPointer end
            function d:GetFacade() return {
                GetSelectedPlacementUnit=function() return f.SelectedPlacementUnit end,
                SetSelectedPlacementUnit=function(value) f.SelectedPlacementUnit=value end,
                GetPlacementCell=function(i) return cells[i] end,
                RefreshPlacementBoard=function() refreshed=refreshed+1 end,
                OpenPlacementUnitSkills=function(index) f:OpenPlacementUnitSkills(index) end
            } end
        ''')

    def test_single_tap_opens_skills_and_leaves_nothing_selected(self):
        self.lua.execute('''
            f.SelectedPlacementUnit=1
            d.Drag={index=1,touchId=1,origin=19,moved=false,order=1,ground={}}
            d:EndDrag(1,{x=0,y=0})
            assert(d.Drag==nil and navigations==1 and placed==0,'tap opens skills without placing')
            assert(f.SelectedPlacementUnit==0,'no unit stays armed for a later cell click')
        ''')

    def test_drag_to_empty_cell_moves_without_skill_popup(self):
        self.lua.execute('''
            d.Drag={index=1,touchId=1,origin=19,moved=true,order=1,ground={}}
            d:EndDrag(1,{x=0,y=0})
            assert(placed==10 and moved==1 and navigations==0 and d.Drag==nil)
        ''')

    def test_drop_on_another_ally_swaps_with_that_ally(self):
        self.lua.execute('''
            actorUnderPointer=2
            d.Drag={index=1,touchId=1,origin=19,moved=true,order=1,ground={}}
            d:EndDrag(1,{x=0,y=0})
            assert(placed==27 and moved==1,'drop target is the other ally cell (PlaceUnit swaps occupants)')
        ''')

    def test_other_touch_ids_do_not_release_the_held_unit(self):
        self.lua.execute('''
            d.Drag={index=1,touchId=1,origin=19,moved=true,order=1,ground={}}
            d:EndDrag(2,{x=0,y=0})
            assert(d.Drag~=nil and placed==0)
        ''')

    def test_click_to_move_path_is_removed(self):
        view = VIEW.read_text(encoding='utf-8')
        drag = DRAG.read_text(encoding='utf-8')
        self.assertNotIn('PlaceSelectedUnit', view)
        self.assertNotIn('SelectPlacementUnit', view)
        bind = re.search(r'method void BindPlacementBoard\(\)(.*?)\n\tend', view, re.S).group(1)
        self.assertNotIn('/Cell', bind, 'cells must not get a click handler')
        for event in ('ScreenTouchEvent', 'ScreenTouchHoldEvent', 'ScreenTouchReleaseEvent'):
            self.assertRegex(drag, r'@EventSender\("Service", "InputService"\)\s+handler \w+\(' + event + r' event\)')
        self.assertNotIn('UITouchDownEvent', drag, 'transparent UI receivers must not be able to swallow the grab')


if __name__ == '__main__':
    unittest.main(verbosity=2)
