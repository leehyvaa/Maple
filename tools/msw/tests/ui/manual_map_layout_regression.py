"""Map re-entry and escape-card alignment execute authored methods with affine UI ports.

Authored viewport reflow and shell ports are covered; native rendering and Maker type checking are not.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class ManualMapLayoutRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.lua.execute('''
            Vector2=function(x,y)return {x=x,y=y}end
            Vector3=function(x,y,z)return {x=x,y=y,z=z}end
            function entity(parent,w,h,x,y,ax,ay,px,py,sx,sy)
                local e={Parent=parent,Enable=true,EnabledInHierarchy=true,
                    Destroy=function(self)self.destroyed=true end}
                local t={Entity=e,RectSize=Vector2(w,h),anchoredPosition=Vector2(x,y),
                    AnchorsMin=Vector2(ax,ay),AnchorsMax=Vector2(ax,ay),Pivot=Vector2(px,py),
                    UIScale=Vector3(sx,sy,1)}
                e.UITransformComponent=t
                -- Native transform ports: independent parent-chain composition, no placement policy.
                function t:ToWorldPoint(point)
                    local localPoint=Vector3(point.x*self.UIScale.x+self.anchoredPosition.x,
                        point.y*self.UIScale.y+self.anchoredPosition.y,point.z)
                    if e.Parent then
                        local p=e.Parent.UITransformComponent
                        localPoint.x=localPoint.x+(self.AnchorsMin.x-p.Pivot.x)*p.RectSize.x
                        localPoint.y=localPoint.y+(self.AnchorsMin.y-p.Pivot.y)*p.RectSize.y
                        return p:ToWorldPoint(localPoint)
                    end
                    return localPoint
                end
                function t:ToLocalPoint(point)
                    local q=point
                    if e.Parent then
                        local p=e.Parent.UITransformComponent
                        q=p:ToLocalPoint(point)
                        q=Vector3(q.x-(self.AnchorsMin.x-p.Pivot.x)*p.RectSize.x,
                            q.y-(self.AnchorsMin.y-p.Pivot.y)*p.RectSize.y,q.z)
                    end
                    return Vector3((q.x-self.anchoredPosition.x)/self.UIScale.x,
                        (q.y-self.anchoredPosition.y)/self.UIScale.y,q.z)
                end
                return e
            end
            function near(a,b)assert(math.abs(a-b)<0.001,tostring(a)..' ~= '..tostring(b))end
            function named(e,name,path,children)
                e.Name=name;e.Id=path;e.Path=path;e.Children={ToTable=function()return children or {}end}
                e.GetChildByName=function(_,n)
                    for _,child in ipairs(children or {})do if child.Name==n then return child end end
                end
                return e
            end
        ''')

    def test_landmark_toggles_restore_home_on_repeated_auto_reentry(self):
        self.h.load_class('ManualExplorationLandmarkPresenterLogic', {'Bind','PlaceToggles','Release','OnEndPlay'})
        self.h.lua.execute('''
            local template={Enable=false}
            local layer={GetChildByName=function()return template end}
            toggle=entity(nil,300,60,540,340,.5,.5,.5,.5,1,1)
            toggle.GetChildByName=function()return nil end
            local auto={Enable=true}
            local map='/ui/ManualExplorationUI/ScreenRoot/Window/MapPanel'
            local paths={[map..'/GraphClip/GraphHost/LandmarkLayer']=layer,
                [map..'/GraphClip/LandmarkEdgeLayer']=layer,[map..'/LandmarkToggles']=toggle,
                ['/ui/ManualExplorationUI/ScreenRoot/Window/AutoProgress']=auto}
            _EntityService={GetEntityByPath=function(_,p)return paths[p]end}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key)
                assert(key=='MAP_LANDMARK_TOGGLE_AUTO_DROP');return 120 end}
            -- Port of ClientDisplaySettingsLogic: the account's saved toggle choice outlives every rebind.
            local saved={BOSS=false,TREASURE=false,ALTAR=false}
            _ClientDisplaySettingsLogic={GetMapLandmarks=function() return saved end}
            local view=_ManualExplorationLandmarkPresenterLogic
            for i=1,8 do
                assert(view:Bind());view.Shown.BOSS=true;view:PlaceToggles()
                near(toggle.UITransformComponent.anchoredPosition.y,220)
                view:Release()
                near(toggle.UITransformComponent.anchoredPosition.y,340)
                assert(view.Shown.BOSS,'screen reset preserves toggle selection')
            end
            auto.Enable=false;assert(view:Bind());view:PlaceToggles()
            near(toggle.UITransformComponent.anchoredPosition.y,340)
            auto.Enable=true;view:PlaceToggles();view:OnEndPlay()
            near(toggle.UITransformComponent.anchoredPosition.y,340)
            -- A new layout can supply a different home after release.
            toggle.UITransformComponent.anchoredPosition=Vector2(620,390)
            assert(view:Bind());view:PlaceToggles()
            near(toggle.UITransformComponent.anchoredPosition.x,620)
            near(toggle.UITransformComponent.anchoredPosition.y,270)
            view:Release();view:Release()
            near(toggle.UITransformComponent.anchoredPosition.y,390)
        ''')

    def test_escape_card_aligns_across_scaled_shifted_parent_chains(self):
        self.h.load_class('ManualExplorationUILogic', {'PlaceEscapeUnderPartyRail'})
        self.h.lua.execute('''
            for _,case in ipairs({
                {1920,1,0,0,.5,.5,1,1},
                {1440,.75,0,0,.5,.5,1,1},
                {1080,.5625,40,-20,.2,.8,.65,.8},
                {2560,1,65,12,.8,.2,1.25,.9}
            }) do
                local width,scale=case[1],case[2]
                local hud=entity(nil,width,1080,0,0,.5,.5,.5,.5,1,1)
                local rail=entity(hud,344,488,44,-128,0,1,0,1,1,1)
                rail.SpriteGUIRendererComponent={Enable=true}
                local root=entity(nil,width,1080,0,0,.5,.5,.5,.5,1,1)
                local window=entity(root,1920,1080,case[3],case[4],.5,.5,.5,.5,scale,scale)
                local command=entity(window,1800,960,21,-37,.5,.5,case[5],case[6],1.1,.9)
                local escape=entity(command,328,156,-752,-178,.5,.5,.5,.5,case[7],case[8])
                _PartyStatusHudUILogic={PlayerPartyRoot=rail,ScreenRoot=hud}
                local view=_ManualExplorationUILogic
                view.EscapeButton={Entity=escape}
                for i=1,4 do
                    view:PlaceEscapeUnderPartyRail()
                    local topLeft=escape.UITransformComponent:ToWorldPoint(Vector3(-164,78,0))
                    near(topLeft.x,-width/2+44)
                    near(topLeft.y,540-128-488-24)
                end
                -- The same UI remains aligned after a viewport scale change.
                window.UITransformComponent.UIScale=Vector3(scale*.8,scale*.8,1)
                view:PlaceEscapeUnderPartyRail()
                local topLeft=escape.UITransformComponent:ToWorldPoint(Vector3(-164,78,0))
                near(topLeft.x,-width/2+44);near(topLeft.y,-100)
            end
        ''')

    def test_escape_card_ignores_missing_or_non_map_rail(self):
        self.h.load_class('ManualExplorationUILogic', {'PlaceEscapeUnderPartyRail'})
        self.h.lua.execute('''
            local view=_ManualExplorationUILogic
            _PartyStatusHudUILogic={}
            view.EscapeButton=nil;view:PlaceEscapeUnderPartyRail()
            local escape=entity(nil,328,144,20,30,.5,.5,.5,.5,1,1)
            view.EscapeButton={Entity=escape};view:PlaceEscapeUnderPartyRail()
            local rail=entity(nil,344,488,44,-128,0,1,0,1,1,1)
            rail.SpriteGUIRendererComponent={Enable=false}
            _PartyStatusHudUILogic={PlayerPartyRoot=rail,ScreenRoot=rail}
            view:PlaceEscapeUnderPartyRail()
            rail.SpriteGUIRendererComponent.Enable=true
            rail.UITransformComponent.AnchorsMin=Vector2(.5,.5)
            view:PlaceEscapeUnderPartyRail()
            near(escape.UITransformComponent.anchoredPosition.x,20)
            near(escape.UITransformComponent.anchoredPosition.y,30)
        ''')

    def test_viewport_reflow_updates_idle_map_through_actual_registered_ports(self):
        for name, methods in {
            'ManualExplorationUILogic': {'RefreshMapLayout'},
            'ManualExplorationLandmarkPresenterLogic': {'RefreshLayout','Release'},
            'ManualExplorationMapPresenterLogic': {'RefreshTerrainLayout'},
            'UISafeContentLayoutLogic': {'PrepareCurrent'},
            'UILargeScreenLayoutLogic': {'ApplyViewportChange','PrepareCurrentLayout'},
            'UIScreenShellPortsLogic': {'RegisterLayoutPorts'},
        }.items():
            self.h.load_class(name, methods)
        self.h.lua.execute('''
            local prefix='/ui/ManualExplorationUI';local base=prefix..'/ScreenRoot/Window'
            local root=entity(nil,1920,1080,0,0,.5,.5,.5,.5,1,1)
            local hud=entity(nil,1920,1080,0,0,.5,.5,.5,.5,1,1)
            local rail=entity(hud,344,488,44,-128,0,1,0,1,1,1)
            rail.SpriteGUIRendererComponent={Enable=true}
            local window=entity(root,1920,1080,0,0,.5,.5,.5,.5,1,1)
            local command=entity(window,1920,1080,0,0,.5,.5,.5,.5,1,1)
            local escape=entity(command,328,144,-752,-172,.5,.5,.5,.5,1,1)
            local panel=entity(window,1416,776,-228,128,.5,.5,.5,.5,1,1)
            local clip=entity(panel,1384,744,0,0,.5,.5,.5,.5,1,1)
            local edge=entity(clip,1384,744,0,0,.5,.5,.5,.5,1,1)
            local toggle=entity(panel,300,60,540,340,.5,.5,.5,.5,1,1)
            local arrow=entity(nil,30,30,34,0,.5,.5,.5,.5,1,1)
            local indicator=entity(edge,72,72,0,0,.5,.5,.5,.5,1,1)
            arrow.Parent=indicator
            named(escape,'EscapeButton',base..'/CommandPanel/EscapeButton')
            named(command,'CommandPanel',base..'/CommandPanel',{escape})
            named(toggle,'LandmarkToggles',base..'/MapPanel/LandmarkToggles')
            named(arrow,'Arrow',base..'/MapPanel/GraphClip/LandmarkEdgeLayer/Marker/Arrow')
            named(indicator,'Marker',base..'/MapPanel/GraphClip/LandmarkEdgeLayer/Marker',{arrow})
            named(edge,'LandmarkEdgeLayer',base..'/MapPanel/GraphClip/LandmarkEdgeLayer',{indicator})
            named(clip,'GraphClip',base..'/MapPanel/GraphClip',{edge})
            named(panel,'MapPanel',base..'/MapPanel',{clip,toggle})
            named(window,'Window',base,{panel,command})
            local auto={Enable=true}
            local paths={[prefix]=root,[prefix..'/ScreenRoot']=root,[base]=window,[base..'/AutoProgress']=auto,
                [base..'/CommandPanel/EscapeButton']=escape,
                ['/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot']=rail}
            _EntityService={GetEntityByPath=function(_,p)return paths[p]end}
            _PartyStatusHudUILogic={ScreenRoot=hud,PlayerPartyRoot=rail,RegisterMobilityTextPort=function()end}
            _IllustratedLoadingLogic={RegisterLoadingPort=function()end}
            _WarehousePresentationLogic={Context=nil}
            _UIPresentationRuleCatalogLogic={GetNumber=function()return 120 end}
            _UIScreenStateLogic={CurrentScreen='MANUAL_DUNGEON',CurrentLayer='MODAL'}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function()return prefix..'/ScreenRoot'end}
            _SlicedButtonPresentationLogic={States={},FrozenEntities={},IsTransitionRetained=function()return false end,
                RestoreAll=function()end,NormalizeVisible=function()end}
            local width,height=1920,1080
            _UIViewportLayoutLogic={LayoutFrozen=true,GetSafeSize=function()return Vector2(width,height)end,
                CommitViewport=function(_,m)
                    width,height=m.safeWidth,m.safeHeight
                    root.UITransformComponent.RectSize=Vector2(width,height)
                    hud.UITransformComponent.RectSize=Vector2(width,height)
                    return true
                end}
            local safe=_UISafeContentLayoutLogic
            safe.Geometry={};safe.Profiles={{screen='MANUAL_DUNGEON|AUTO_REPLAY|MINIGAME_TEST_RUN',group='ManualExplorationUI',
                root='ScreenRoot/Window',width=1872,names='MapPanel|CommandPanel',fixedFactor=1}}
            local large=_UILargeScreenLayoutLogic
            large.Entries={}
            -- Window fitting/text chrome are native ports. Keep the authored Window fit formula here.
            large.PrepareCurrent=function()
                local s=math.min(1,width/1920,height/1080);window.UITransformComponent.UIScale=Vector3(s,s,1)
            end
            large.PrepareChrome=function()end;large.CurrentLayoutKey=function()return tostring(width)..':'..tostring(height)end
            _UIScreenShellPortsLogic:RegisterLayoutPorts()
            local view=_ManualExplorationUILogic;view.EscapeButton={Entity=escape}
            local landmarks=_ManualExplorationLandmarkPresenterLogic
            landmarks.EdgeLayer=edge;landmarks.Toggles=toggle;landmarks.TogglesHome=Vector2(540,340)
            landmarks.HasFocus=true;landmarks.Focus=Vector2(0,0);landmarks.BottomControls={};landmarks.Indicators={T=indicator}
            landmarks.Rows={{key='T',visual='TREASURE',position=Vector2(2000,1000),edge=true}}
            _ManualExplorationMapPresenterLogic.TerrainRepeatEnabled=false
            safe:PrepareCurrent('MANUAL_DUNGEON');view:RefreshMapLayout()
            for _,screen in ipairs({'MANUAL_DUNGEON','AUTO_REPLAY','MINIGAME_TEST_RUN'})do
                _UIScreenStateLogic.CurrentScreen=screen
                for _,size in ipairs({{2560,1080},{1080,1080},{1920,1440},{1440,900},{1920,1080}})do
                    assert(large:ApplyViewportChange({safeWidth=size[1],safeHeight=size[2]}))
                    -- No explicit map Render or movement between viewport change and these assertions.
                    local topLeft=escape.UITransformComponent:ToWorldPoint(Vector3(-164,72,0))
                    near(topLeft.x,-width/2+44);near(topLeft.y,height/2-128-488-24)
                    near(toggle.UITransformComponent.anchoredPosition.x,540*safe.Profiles[1].fixedFactor)
                    near(toggle.UITransformComponent.anchoredPosition.y,220)
                    near(escape.UITransformComponent.RectSize.x,328)
                    near(indicator.UITransformComponent.RectSize.x,72)
                    local p=indicator.UITransformComponent.anchoredPosition
                    assert(p.x==p.x and p.y==p.y)
                    landmarks:RefreshLayout()
                    near(toggle.UITransformComponent.anchoredPosition.x,540*safe.Profiles[1].fixedFactor)
                end
            end
            auto.Enable=false;landmarks:RefreshLayout()
            near(toggle.UITransformComponent.anchoredPosition.y,340)
            -- Release must restore only our vertical offset, including a reflow immediately before release.
            safe:ResizeTree(toggle,1.2,{},false)
            local finalX=toggle.UITransformComponent.anchoredPosition.x
            landmarks:Release();near(toggle.UITransformComponent.anchoredPosition.x,finalX)
        ''')

    def test_landmark_bounds_and_arrows_stay_finite_in_narrow_scaled_views(self):
        self.h.load_class('ManualExplorationLandmarkPresenterLogic', {'UpdateEdges'})
        self.h.lua.execute('''
            _EntityService={GetEntityByPath=function()return nil end}
            local view=_ManualExplorationLandmarkPresenterLogic
            for _,width in ipairs({1080,1440,1920,2560})do
                local scale=math.min(1,width/1920)
                local factor=(width-48)/(scale*1872)
                local root=entity(nil,width,1080,0,0,.5,.5,.5,.5,1,1)
                local window=entity(root,1920,1080,0,0,.5,.5,.5,.5,scale,scale)
                local panel=entity(window,1416*factor,776,-228*factor,128,.5,.5,.5,.5,1,1)
                local clip=entity(panel,1384*factor,744,0,0,.5,.5,.5,.5,1,1)
                local edge=entity(clip,1384*factor,744,0,0,.5,.5,.5,.5,1,1)
                local hud=entity(nil,width,1080,0,0,.5,.5,.5,.5,1,1)
                local rail=entity(hud,344,488,44,-128,0,1,0,1,1,1)
                local arrow=entity(nil,30,30,34,0,.5,.5,.5,.5,1,1)
                local indicator=entity(edge,72,72,0,0,.5,.5,.5,.5,1,1)
                indicator.GetChildByName=function(_,n)return n=='Arrow' and arrow or nil end
                local icon=entity(nil,44,44,-34,30,.5,.5,.5,.5,1,1)
                view.EdgeLayer=edge;view.HasFocus=true;view.PartyRail=rail;view.BottomControls={}
                view.Focus=Vector2(0,0);view.Indicators={B=indicator}
                view.Markers={B={GetChildByName=function()return icon end}}
                local expectedLeft=(-width/2+44+344)/scale+228*factor
                near(view:LayerRect(rail).right,expectedLeft)
                if width==1080 then assert(view:VisibleArea().left<0,'camera centre must not be falsely occluded')end
                for _,zoom in ipairs({1,.625})do
                    view.Zoom=zoom
                    for _,dx in ipairs({-3000,-300,0,.000001,300,3000})do
                        for _,dy in ipairs({-3000,-300,0,.000001,300,3000})do
                            indicator.Enable=true
                            view.Rows={{key='B',visual='BOSS',edge=true,position=Vector2(dx,dy)}}
                            view:UpdateEdges()
                            if indicator.Enable then
                                local area=view:ClearArea()
                                local p=indicator.UITransformComponent.anchoredPosition
                                local a=arrow.UITransformComponent.anchoredPosition
                                assert(p.x==p.x and p.y==p.y and a.x==a.x and a.y==a.y,'NaN')
                                assert(math.abs(p.x)<math.huge and math.abs(p.y)<math.huge,'infinite position')
                                assert(p.x>=area.left-.001 and p.x<=area.right+.001 and p.y>=area.bottom-.001 and p.y<=area.top+.001)
                            end
                            if math.abs(dx)+math.abs(dy)<.001 then assert(not indicator.Enable,'zero direction has no arrow')end
                        end
                    end
                end
                -- A screen with no usable strip hides existing indicators instead of retaining stale geometry.
                rail.UITransformComponent.RectSize=Vector2(10000,488)
                indicator.Enable=true;view:UpdateEdges();assert(not indicator.Enable)
            end
            -- The lower-left notch and an origin outside the clear rectangle still produce usable border spots.
            for _,area in ipairs({
                {left=-600,right=600,top=260,bottom=-330,notchRight=150,notchTop=-100},
                {left=20,right=600,top=140,bottom=-330,notchRight=150,notchTop=-100}
            })do
                for _,d in ipairs({{-3000,-3000},{-300,-3000},{3000,-3000},{-3000,0},{0,-3000},{0,0},{20,0}})do
                    local hit=view:BorderHit(area,d[1],d[2])
                    assert(view:InClearArea(area,hit.x,hit.y),'indicator must avoid the bottom controls')
                end
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
