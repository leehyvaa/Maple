"""Showcase deployment and replay transitions using authored mLua methods (not Maker)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

class ShowcaseBoard(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.lua.execute('Vector2=function(x,y) return {x=x,y=y} end; Color=function(...) return {...} end')
        self.h.load_class('SkillShowcaseUILogic')
        self.h.lua.execute('''
            ui=_SkillShowcaseUILogic; ui.IsOpen=true
            nodes={}; labels={}; calls={reset=0,play=0}
            function entity() return {UITransformComponent={RectSize={x=122.4,y=159.8}},AvatarGUIRendererComponent={},PolygonGUIRendererComponent={}} end
            nodes['/Stage']=entity()
            for i=1,12 do nodes['/Stage/Cell'..i]=entity() end
            ui.Find=function(self,path) return nodes[path] end
            ui.Label=function(self,path,value) labels[path]=value end
            ui.Actor={entity=entity()}; ui.Target={entity=entity()}
            _UILogic={SetSiblingIndex=function() end,ScreenToLocalUIPosition=function(self,p) return p end}
            _PlacementCombatPresenterLogic={ReleasePassiveEffects=function() end,ResetSkillEffect=function() calls.reset=calls.reset+1 end,
                ReleaseMotion=function() end,UpdateSkillProjectile=function() end,UpdatePassiveEffects=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            MapleAvatarBodyActionState={Stand=0}
            ui:ResetPlacement()
        ''')
    def runlua(self,s): self.h.lua.execute(s)
    def test_all_twelve_cell_centers_round_trip(self):
        self.runlua('for i=1,12 do assert(ui:BoardCell(ui:BoardPoint(i))==i) end; assert(ui:BoardCell(Vector2(1000,1000))==0)')
    def test_team_boundaries_and_saved_positions(self):
        self.runlua('''
            assert(ui:PlaceOnBoard(false,1)); assert(ui:PlaceOnBoard(true,12))
            assert(not ui:PlaceOnBoard(false,3)); assert(not ui:PlaceOnBoard(true,2))
            assert(not ui:PlaceOnBoard(false,0)); assert(not ui:PlaceOnBoard(true,13))
            assert(ui.CasterCell==1 and ui.TargetCell==12)
            assert(ui.Actor.entity.UITransformComponent.anchoredPosition.x==ui:BoardPoint(1).x)
        ''')
    def test_drag_stops_playback_and_ignores_other_pointer_and_invalid_drop(self):
        self.runlua('''
            ui.CycleMode=2; ui._T.pending=true
            ui:BeginPlacement(-1,ui:BoardPoint(1))
            assert(ui.CycleMode==0 and not ui._T.pending and ui.CasterCell==1)
            ui:DragPlacement(2,ui:BoardPoint(2)); assert(ui.CasterCell==1)
            ui:DragPlacement(-1,ui:BoardPoint(2)); assert(ui.CasterCell==2)
            ui:DragPlacement(-1,ui:BoardPoint(3)); assert(ui.CasterCell==2)
            ui:EndPlacement(-1,Vector2(999,999)); assert(ui.CasterCell==2 and ui._T.boardDrag==nil)
        ''')
    def test_reset_restores_default_and_closed_board_rejects_input(self):
        self.runlua('''
            ui:PlaceOnBoard(false,1); ui:PlaceOnBoard(true,12); ui:ResetPlacement()
            assert(ui.CasterCell==6 and ui.TargetCell==7)
            ui.IsOpen=false; assert(not ui:PlaceOnBoard(false,1))
            ui:BeginPlacement(-1,ui:BoardPoint(1)); assert(ui._T.boardDrag==nil)
        ''')
    def test_avatar_grab_keeps_foot_offset(self):
        self.runlua('''
            local from=ui:BoardPoint(6);local to=ui:BoardPoint(5)
            ui:BeginPlacement(-1,Vector2(from.x+10,from.y+45))
            assert(ui.CasterCell==6 and not ui._T.boardDrag.enemy)
            ui:EndPlacement(-1,Vector2(to.x+10,to.y+45))
            assert(ui.CasterCell==5 and ui.TargetCell==7 and ui._T.boardDrag==nil)
        ''')
    def test_skill_selection_waits_and_cycle_explicitly_plays(self):
        self.runlua('''
            ui.Filtered={{displayName='A',sourceSkillKey='a',jobLine='1'}}
            ui.RenderList=function() end
            ui.Play=function() calls.play=calls.play+1 end
            ui:Select(1); assert(calls.play==0)
            ui._T.root={EnabledInHierarchy=true};ui.CycleMode=2
            ui:OnUpdate(5);assert(calls.play==1 and ui.Selected==1)
        ''')
    def test_empty_and_occupied_cells_stay_opaque(self):
        self.runlua('''
            ui:RenderPlacement()
            for i=1,12 do assert(nodes['/Stage/Cell'..i].PolygonGUIRendererComponent.Color[4]==1) end
            local occupied=nodes['/Stage/Cell6'].PolygonGUIRendererComponent.Color[2]
            ui:PlaceOnBoard(false,1)
            assert(nodes['/Stage/Cell6'].PolygonGUIRendererComponent.Color[2]<occupied)
            assert(nodes['/Stage/Cell1'].PolygonGUIRendererComponent.Color[2]==occupied)
        ''')
    def test_stop_cancels_drag_and_native_start(self):
        self.runlua('''
            ui:BeginPlacement(-1,ui:BoardPoint(1));ui._T.started=true;ui:StopPlayback()
            assert(ui._T.boardDrag==nil and not ui._T.started)
            ui:DragPlacement(-1,ui:BoardPoint(2));assert(ui.CasterCell==1)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
