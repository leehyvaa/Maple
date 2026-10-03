"""Placement grid is visible for the whole preparation screen and hidden during the battle replay."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class PlacementGridVisibility(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PlacementCombatPresenterLogic', {'RefreshPlacementHighlights'})
        self.lua = self.h.lua
        self.lua.execute('''
            p=_PlacementCombatPresenterLogic
            Color=function(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            nodes={}
            local function node() return {Enable=true,SpriteGUIRendererComponent={},TextGUIRendererComponent={}} end
            function p:Find(path) if not nodes[path] then nodes[path]=node() end return nodes[path] end
            _PlacementCombatGridLogic={CellCount=6,IsReserved=function(_,i) return i==6 end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
            selectedUnit=0;occupants={[1]=1,[2]=2,[3]=3}
            function p:GetFacadeContext() return {GetSelectedPlacementUnit=function() return selectedUnit end,
                GetPlacementCellOccupant=function(i) return occupants[i] or 0 end} end
            function hex(i) return p:Find('/GridSurface/Cell'..i..'/HexImage') end
            function overlay(i) return p:Find('/GridSurface/Cell'..i..'/PlacementHighlight') end
        ''')

    def test_grid_shows_before_lifting_and_hides_in_battle(self):
        self.lua.execute('''
            p.Preparing=true;p.StartPending=false
            p:RefreshPlacementHighlights()
            for i=1,5 do assert(hex(i).Enable and overlay(i).Enable,'grid visible before a unit is lifted') end
            assert(not overlay(6).Enable,'reserved cells never highlight')
            assert(overlay(4).SpriteGUIRendererComponent.Color.g>0.9,'empty cell uses the available colour')
            assert(overlay(1).SpriteGUIRendererComponent.Color.b==1,'occupied cell without selection is not marked lifted')
            selectedUnit=1;p:RefreshPlacementHighlights()
            assert(overlay(1).SpriteGUIRendererComponent.Color.r==1 and overlay(1).SpriteGUIRendererComponent.Color.b==0.3,'lifted unit cell')
            p.StartPending=true;p:RefreshPlacementHighlights()
            assert(hex(1).Enable and overlay(1).Enable,'still the preparation screen while the start request is pending')
            p.Preparing=false;p.StartPending=false;p:RefreshPlacementHighlights()
            for i=1,6 do assert(not hex(i).Enable and not overlay(i).Enable,'battle replay hides the grid') end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
