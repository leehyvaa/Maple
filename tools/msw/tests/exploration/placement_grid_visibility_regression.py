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


class PublishedPresentationRecovery(unittest.TestCase):
    def test_server_geometry_works_without_client_dataset(self):
        h = create_harness()
        h.load_class('CombatSpatialCatalogLogic', {'GetDeploymentRules'})
        h.lua.execute('''
            c=_CombatSpatialCatalogLogic
            function c:IsClient() return true end
            c.DeploymentRules=nil;c.DeploymentRulesJson='server-projection'
            local projected={geometry={originX=-350,columnStep=100,oddRowX=50,originY=180,rowStep=60},PARTY={1,9,17},MONSTER={8,16,24}}
            _HttpService={JSONDecode=function(_,s) assert(s=='server-projection');return projected end}
            _DataService={GetTable=function() error('published client dataset unavailable') end}
            assert(c:GetDeploymentRules()==projected)
            assert(c:GetDeploymentRules().geometry.columnStep==100)
        ''')

    def test_failed_binding_remains_retryable_and_success_binds_once(self):
        h = create_harness()
        h.load_class('ExpeditionPresentationUILogic', {'BindPlacementBoard'})
        h.lua.execute('''
            v=_ExpeditionPresentationUILogic;v.PlacementBoardBound=false
            local ready=false;local connected=0
            _PlacementCombatDragLogic={Bind=function() assert(ready,'geometry unavailable') end}
            _PlacementCombatPresenterLogic={Find=function() return {ButtonComponent={}} end}
            function v:ConnectButton() connected=connected+1 end
            function v:RefreshPlacementBoard() end
            assert(not pcall(function() v:BindPlacementBoard() end))
            assert(not v.PlacementBoardBound and connected==0)
            ready=true;v:BindPlacementBoard();v:BindPlacementBoard()
            -- Start and the infinite tower retreat button (2026-10-23) are each wired once.
            assert(v.PlacementBoardBound and connected==2)
        ''')

    def test_header_uses_server_mark_and_never_blanks_existing_art(self):
        h = create_harness()
        h.load_class('ExpeditionHeaderUILogic', {'Apply'})
        h.lua.execute('''
            v=_ExpeditionHeaderUILogic
            Vector2=function(x,y) return {x=x,y=y} end;DataRef=function(x) return x end
            -- ae92273ef: Apply re-enables the experience ring entity after the readable-PlayerCore gate.
            _AccountAvailabilityPresentationLogic={IsReadable=function(_,domain) return domain=='PlayerCore' end}
            v.LevelText={};v.ExperienceFill={Entity={}};v.NameText={Entity={UITransformComponent={}},GetPreferredWidth=function() return 80 end}
            v.ProfileButton={Entity={UITransformComponent={}}};v.Emblem={ImageRUID='authored'}
            function v:UpdateExperienceRing() end
            _DiagnosticLogLogic={ShouldLogClient=function() return false end}
            _LeagueEmblemCatalogLogic={GetEmblemRuid=function() error('client catalog must not be needed') end}
            v:Apply({name='team',emblemId='chosen',emblemRuid='server-mark'})
            assert(v.Emblem.ImageRUID=='server-mark')
            _LeagueEmblemCatalogLogic.GetEmblemRuid=function() return '' end
            v:Apply({name='team',emblemId='chosen'})
            assert(v.Emblem.ImageRUID=='server-mark')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
