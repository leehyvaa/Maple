"""Showcase deployment and replay transitions using authored mLua methods (not Maker)."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

class ShowcaseBoard(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.lua.execute('Vector2=function(x,y) return {x=x,y=y} end; Color=function(...) return {...} end; LinePoint=function(p,c,w) return {Position=p,Color=c,Width=w} end')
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
            _PlacementCombatEffectsPresenterLogic={ReleasePassiveEffects=function() end,ResetSkillEffect=function() calls.reset=calls.reset+1 end,
                ReleaseMotion=function() end,UpdateSkillProjectile=function() end,UpdatePassiveEffects=function() end,UpdateSkillEffectLifetime=function() end}
            _AvatarMotionPresenterLogic={PlayBodyActionState=function() end}
            _SkillShowcaseFeedbackLogic={Clear=function() end,Prepare=function() end,Update=function() end,Ready=function() return true end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            MapleAvatarBodyActionState={Stand=0}
            ui:ResetPlacement()
        ''')
    def runlua(self,s): self.h.lua.execute(s)
    def test_all_twelve_cell_centers_round_trip(self):
        self.runlua('for i=1,12 do assert(ui:BoardCell(ui:BoardPoint(i))==i) end; assert(ui:BoardCell(Vector2(1000,1000))==0)')
    def test_hex_bounds_do_not_overlap_and_gaps_do_not_accept_drops(self):
        self.runlua('''
            local w,h=146.827*ui.BoardScale,120.35*ui.BoardScale
            for i=1,12 do
                local a=ui:BoardPoint(i)
                assert(math.abs(a.y)+h/2<=225)
                assert(a.y+159.8<=225)
                for j=i+1,12 do
                    local b=ui:BoardPoint(j)
                    local dx,dy=math.abs(a.x-b.x),math.abs(a.y-b.y)
                    assert(dx>w or dy>h or dx/(w/2)+2*dy/(h/2)>4)
                end
            end
            assert(ui:BoardPoint(5).x-ui:BoardPoint(1).x==66)
            assert(ui:BoardPoint(9).x==ui:BoardPoint(1).x)
            local a,b=ui:BoardPoint(1),ui:BoardPoint(2)
            assert(ui:BoardCell(Vector2((a.x+b.x)/2,a.y))==0)
            b=ui:BoardPoint(5)
            assert(ui:BoardCell(Vector2((a.x+b.x)/2,(a.y+b.y)/2))==0)
        ''')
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
            ui.Filtered={{displayName='A',sourceSkillKey='a',tier=1}}
            ui.RenderList=function() end
            ui.Play=function() calls.play=calls.play+1 end
            ui:Select(1); assert(calls.play==0)
            ui._T.root={EnabledInHierarchy=true};ui.CycleMode=2
            ui:OnUpdate(5);assert(calls.play==1 and ui.Selected==1)
        ''')
    def test_open_rebuilds_missing_native_geometry_and_orders_background_first(self):
        self.runlua('''
            local function list()
                return {Count=0,Clear=function(self) self.Count=0 end,
                    Add=function(self,p) self.Count=self.Count+1; self[self.Count]=p end}
            end
            nodes['/Stage/Background']=entity()
            local order={}
            _UILogic.SetSiblingIndex=function(self,tr,index) order[tr]=index end
            for i=1,12 do
                local tile=nodes['/Stage/Cell'..i]
                tile.PolygonGUIRendererComponent.Points=list()
                tile.PolygonGUIRendererComponent.IsDrawable=function(self) return self.Points.Count==6 end
                nodes['/Stage/Cell'..i..'/Border']={}
                for edge=1,6 do
                    nodes['/Stage/Cell'..i..'/Border/Edge'..edge]={PolygonGUIRendererComponent={Points=list(),
                        IsDrawable=function(self) return self.Points.Count==4 end}}
                end
            end
            ui:InitializeBoardVisuals(); ui:InitializeBoardVisuals(); ui:RenderPlacement()
            assert(order[nodes['/Stage/Background'].UITransformComponent]==1)
            for i=1,12 do
                local tile=nodes['/Stage/Cell'..i]
                local border=nodes['/Stage/Cell'..i..'/Border']
                assert(tile.Enable and border.Enable)
                assert(tile.PolygonGUIRendererComponent.Points.Count==6)
                for edge=1,6 do
                    local strip=nodes['/Stage/Cell'..i..'/Border/Edge'..edge]
                    local renderer=strip.PolygonGUIRendererComponent
                    assert(strip.Enable and renderer.Enable and renderer.Points.Count==4)
                    assert(renderer.Color[1]==1 and renderer.Color[4]==1)
                    local nextStrip=nodes['/Stage/Cell'..i..'/Border/Edge'..(edge%6+1)].PolygonGUIRendererComponent
                    assert(renderer.Points[2].x==nextStrip.Points[1].x and renderer.Points[2].y==nextStrip.Points[1].y)
                    assert(renderer.Points[3].x==nextStrip.Points[4].x and renderer.Points[3].y==nextStrip.Points[4].y)
                    local a,z=renderer.Points[1],renderer.Points[2]
                    local q=renderer.Points[4]
                    local thickness=math.abs((z.x-a.x)*(q.y-a.y)-(z.y-a.y)*(q.x-a.x))/math.sqrt((z.x-a.x)^2+(z.y-a.y)^2)
                    assert(thickness>=6)
                end
                assert(order[tile.UITransformComponent]==i+1)
                assert(order[ui.Actor.entity.UITransformComponent]>order[tile.UITransformComponent])
            end
        ''')
    def test_empty_and_occupied_cells_have_no_fill(self):
        self.runlua('''
            ui:RenderPlacement()
            ui:PlaceOnBoard(false,1); ui:PlaceOnBoard(true,12)
            for i=1,12 do
                local fill=nodes['/Stage/Cell'..i].PolygonGUIRendererComponent
                assert(fill.Color[4]==0 and fill.Enable==false)
            end
            ui:ResetPlacement()
            for i=1,12 do assert(nodes['/Stage/Cell'..i].PolygonGUIRendererComponent.Enable==false) end
        ''')
    def test_stop_cancels_drag_and_native_start(self):
        self.runlua('''
            ui:BeginPlacement(-1,ui:BoardPoint(1));ui._T.started=true;ui:StopPlayback()
            assert(ui._T.boardDrag==nil and not ui._T.started)
            ui:DragPlacement(-1,ui:BoardPoint(2));assert(ui.CasterCell==1)
        ''')

    def test_visual_end_keeps_status_until_expiry_but_stop_clears_it(self):
        self.runlua('''
            local clears=0
            _SkillShowcaseFeedbackLogic.Clear=function() clears=clears+1 end
            ui._T.root={EnabledInHierarchy=true};ui._T.started=true
            ui:OnUpdate(4.1);assert(clears==0 and not ui._T.started)
            ui:StopPlayback();assert(clears==1)
        ''')

    def test_slow_audio_load_does_not_cancel_or_advance_cycle(self):
        self.runlua('''
            _SkillShowcaseFeedbackLogic.Ready=function() return false end
            ui._T.root={EnabledInHierarchy=true};ui._T.pending=true;ui.CycleMode=2
            ui.StartReadyMotion=function() error('audio is not loaded') end
            ui.Play=function() error('cycle advanced while loading') end
            ui:OnUpdate(5.1);assert(ui._T.pending and ui.MotionAge==0)
            _SkillShowcaseFeedbackLogic.Ready=function() return true end
            ui.StartReadyMotion=function(self) self._T.pending=false; self._T.started=true; self.Elapsed=0 end
            ui:OnUpdate(.1);assert(ui._T.started and ui.Elapsed==0)
        ''')

if __name__=='__main__': unittest.main(verbosity=2)
