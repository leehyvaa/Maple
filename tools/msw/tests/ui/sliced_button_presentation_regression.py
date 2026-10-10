"""Sliced buttons retain screen geometry through compensation, layout writes and repeated routes."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class SlicedButtonPresentationRegression(unittest.TestCase):
    def test_warehouse_footer_never_unwinds_font_during_shared_layout_pass(self):
        self.h.load_class('WarehousePresentationLogic',only={'StabilizeBrowseFont'})
        self.h.lua.execute('''
            local b=makeButton();b.Id='warehouse-footer'
            b.UITransformComponent.RectSize=Vector2(112,44)
            b.TextGUIRendererComponent.FontSize=24
            policy:NormalizeEntity(b)
            _WarehousePresentationLogic:StabilizeBrowseFont(b)
            local size=b.UITransformComponent.RectSize.y
            local scale=b.UITransformComponent.UIScale.y
            for pass=1,30 do
                -- The yielding shared chrome calls RestoreAll before NormalizeVisible.
                policy:RestoreAll()
                assert(b.UITransformComponent.RectSize.y==size and b.UITransformComponent.UIScale.y==scale)
                assert(math.abs(b.TextGUIRendererComponent.FontSize*scale-24)<0.001,'intermediate tiny font')
                policy:NormalizeEntity(b)
                _WarehousePresentationLogic:StabilizeBrowseFont(b)
                assert(math.abs(b.TextGUIRendererComponent.FontSize*scale-24)<0.001)
            end
        ''')

    def test_member_detail_tabs_keep_safe_skin_and_geometry_when_skill_route_restores_all(self):
        self.h.load_class('MaintenanceDetailLayoutLogic', only={'SetDetailButton'})
        self.h.lua.execute('''
          Color={white={},FromHexCode=function(value)return value end}
          DataRef=function(value)return{DataId=value}end
          TransitionType={None=0,ColorTint=1}
          local selected=_PresentationAssetCatalogLogic:GetRuid('UI.BLUE_BUTTON_SAFE.ACCENT')
          local available=_PresentationAssetCatalogLogic:GetRuid('UI.BLUE_BUTTON_SAFE.SECONDARY')
          local tabs={makeButton(),makeButton(),makeButton()}
          for i,b in ipairs(tabs) do
            b.Id='detail-tab-'..i
            b.UITransformComponent.RectSize=Vector2(180,88)
            b.TextGUIRendererComponent.FontSize=28
            b.ButtonComponent.Colors={}
            -- A previously installed tall skin must be unwound before choosing its safe replacement.
            policy:NormalizeEntity(b)
          end
          for visit=1,30 do
            for i,b in ipairs(tabs) do
              local active=i==(visit%3)+1
              _MaintenanceDetailLayoutLogic:SetDetailButton(b,active)
              assert(b.SpriteGUIRendererComponent.ImageRUID.DataId==(active and selected or available),'detail tab reinstalled tall artwork')
              policy:NormalizeEntity(b)
            end
            -- OPEN_CHARACTER_SKILLS applies the shared theme, which restores all button compensation.
            policy:RestoreAll()
            for _,b in ipairs(tabs) do
              assert(b.UITransformComponent.RectSize.x==180 and b.UITransformComponent.RectSize.y==88)
              assert(b.UITransformComponent.UIScale.x==1 and b.UITransformComponent.UIScale.y==1)
              assert(b.TextGUIRendererComponent.FontSize==28,'skill popup changed underlying tab font')
              assert(policy.States[b.Id]==nil,'88px safe tab must need no temporary compensation')
            end
          end
        ''')

    def test_nested_controls_restore_children_before_parent_compensation(self):
        self.h.lua.execute('''
          local parent=makeButton();parent.Id='parent'
          local child=parent.child
          child.Id='nested';child.Parent=parent;child.ButtonComponent={}
          child.SpriteGUIRendererComponent={Type=1,ImageRUID=parent.SpriteGUIRendererComponent.ImageRUID}
          child.Children={ToTable=function()return{}end}
          function child:GetChildByName()return nil end
          for i=1,30 do
            policy:NormalizeEntity(parent);policy:NormalizeEntity(child)
            policy:RestoreEntity(parent)
            assert(child.UITransformComponent.UIScale.x==1,'nested scale leaked on pass '..i)
            assert(child.UITransformComponent.anchoredPosition.x==32,'nested offset leaked')
            assert(child.UITransformComponent.RectSize.x==24,'nested width leaked')
            assert(next(policy.States)==nil)
          end
        ''')

    def test_outgoing_fade_keeps_font_and_geometry_until_retention_is_released(self):
        self.h.lua.execute('''
          local root={Id='dispatch'}
          local outgoing=makeButton();outgoing.Id='outgoing';outgoing.Parent=root
          local incoming=makeButton();incoming.Id='incoming'
          policy:NormalizeEntity(outgoing);policy:NormalizeEntity(incoming)
          local height=outgoing.UITransformComponent.RectSize.y
          local scale=outgoing.UITransformComponent.UIScale.y
          local font=outgoing.TextGUIRendererComponent.FontSize
          _UIScreenStateLogic={TransitionRetainedRoot=root}
          for i=1,10 do
            policy:RestoreAll();policy:RestoreEntity(outgoing);policy:NormalizeEntity(outgoing)
            assert(outgoing.UITransformComponent.RectSize.y==height)
            assert(outgoing.UITransformComponent.UIScale.y==scale)
            assert(outgoing.TextGUIRendererComponent.FontSize==font)
            assert(policy.States.outgoing~=nil)
          end
          assert(incoming.UITransformComponent.RectSize.y==88 and incoming.TextGUIRendererComponent.FontSize==26)
          assert(policy.States.incoming==nil,'incoming theme/layout must still restore normally')
          _UIScreenStateLogic.TransitionRetainedRoot=nil
          policy:RestoreAll()
          assert(outgoing.UITransformComponent.RectSize.y==88 and outgoing.TextGUIRendererComponent.FontSize==26)
          assert(next(policy.States)==nil,'completed or canceled transition must release ownership')
          policy:NormalizeEntity(outgoing)
          assert(outgoing.UITransformComponent.RectSize.y==height and outgoing.TextGUIRendererComponent.FontSize==font)
        ''')

    def setUp(self):
        self.h=create_harness()
        self.h.load_class('SlicedButtonPresentationLogic')
        self.h.load_class('UIMotionLogic', only={'Cancel'})
        self.h.load_class('UIMotionRunnerSupportLogic', only={'Cancel', 'Capture', 'Restore', 'ReleasePending', 'ClearKey', 'EnsureLedger', 'ResolveCanvas'})
        self.h.load_class('HubThemeLogic',only={'ResolveSpriteType'})
        self.h.lua.execute('''
          Vector2=function(x,y)return{x=x,y=y}end
          Vector3=function(x,y,z)return{x=x,y=y,z=z}end
          RectOffset=function(left,right,top,bottom)return{left=left,right=right,top=top,bottom=bottom}end
          ImageType={Simple=0,Sliced=1,Tiled=2,Filled=3}
          function makeButton()
            local child={UITransformComponent={anchoredPosition=Vector2(32,0),UIScale=Vector3(1,1,1),RectSize=Vector2(24,24),AnchorsMin=Vector2(.5,.5),AnchorsMax=Vector2(.5,.5)}}
            local children={child}
            local button={Id='test',ButtonComponent={},SpriteGUIRendererComponent={Type=0,ImageRUID={DataId='ec1990ab72944d96b7d52caa2424fe24'}},
              UITransformComponent={RectSize=Vector2(350,88),UIScale=Vector3(1,1,1),anchoredPosition=Vector2(0,0)},
              TextGUIRendererComponent={FontSize=26,MinSize=10,MaxSize=40,Padding=RectOffset(24,0,0,0),OutlineWidth=.1,UnderlayOffsetX=1,UnderlayOffsetY=-1,UnderlayDilate=0,UnderlaySoftness=0},
              Children={ToTable=function()return children end},child=child}
            function button:GetChildByName()return nil end
            return button
          end
          policy=_SlicedButtonPresentationLogic
        ''')

    def test_native_height_keeps_visual_size_font_child_and_hit_rectangle(self):
        self.h.lua.execute('''
          local b=makeButton();policy:NormalizeEntity(b)
          local t=b.UITransformComponent
          assert(b.SpriteGUIRendererComponent.Type==1 and t.RectSize.y==156)
          assert(math.abs(t.RectSize.x*t.UIScale.x-350)<.0001 and math.abs(t.RectSize.y*t.UIScale.y-88)<.0001)
          assert(math.abs(b.TextGUIRendererComponent.FontSize*t.UIScale.y-26)<.0001)
          assert(math.abs(b.TextGUIRendererComponent.Padding.left*t.UIScale.x-24)<.5)
          assert(b.TextGUIRendererComponent.OutlineWidth==.1 and b.TextGUIRendererComponent.UnderlayOffsetX==1,'SDF effect strengths stay unchanged')
          assert(math.abs(b.child.UITransformComponent.anchoredPosition.x*t.UIScale.x-32)<.0001)
          assert(math.abs(b.child.UITransformComponent.RectSize.x*b.child.UITransformComponent.UIScale.x*t.UIScale.x-24)<.0001)
          policy:NormalizeEntity(b);assert(t.RectSize.y==156,'double compensation')
          policy:RestoreAll();assert(t.RectSize.y==88 and t.UIScale.y==1 and b.TextGUIRendererComponent.FontSize==26)
          assert(b.child.UITransformComponent.anchoredPosition.x==32 and b.child.UITransformComponent.UIScale.x==1)
          assert(b.TextGUIRendererComponent.Padding.left==24)
        ''')

    def test_repeated_theme_and_layout_keep_authored_coordinates(self):
        self.h.lua.execute('''
          local b=makeButton()
          for i=1,20 do
            policy:NormalizeEntity(b);policy:RestoreAll()
            assert(math.abs(b.UITransformComponent.UIScale.x-1)<.0001)
            assert(b.UITransformComponent.RectSize.x==350 and b.TextGUIRendererComponent.FontSize==26)
          end
          policy:NormalizeEntity(b)
          b.UITransformComponent.RectSize.x=420
          policy:RestoreEntity(b)
          assert(b.UITransformComponent.RectSize.x==420 and b.UITransformComponent.RectSize.y==88,'preserve newer width only')
          policy:NormalizeEntity(b)
          b.UITransformComponent.UIScale.x=b.UITransformComponent.UIScale.x*1.05
          policy:RestoreEntity(b)
          assert(math.abs(b.UITransformComponent.UIScale.x-1.05)<.0001,'preserve animation multiplier')
        ''')

    def test_press_capture_is_canceled_before_repeated_layout_rebase(self):
        self.h.lua.execute('''
          local b=makeButton();local runner=_UIMotionRunnerSupportLogic
          runner:EnsureLedger()
          local cleared=0
          _TimerService={ClearTimer=function()cleared=cleared+1 end}
          for i=1,30 do
            policy:NormalizeEntity(b)
            runner.Captured.test=runner:Capture(b,nil,{channels={SCALE=true}})
            runner.Timers.test=i
            b.UITransformComponent.UIScale.x=b.UITransformComponent.UIScale.x*.94
            b.UITransformComponent.UIScale.y=b.UITransformComponent.UIScale.y*.94
            policy:RestoreAll()
            assert(runner.Timers.test==nil and runner.Captured.test==nil)
            assert(math.abs(b.UITransformComponent.UIScale.x-1)<.0001)
            assert(b.UITransformComponent.RectSize.x==350 and b.TextGUIRendererComponent.FontSize==26)
          end
          assert(cleared==30)
        ''')

    def test_fixed_art_filled_and_item_cells_keep_their_size(self):
        self.h.lua.execute('''
          local b=makeButton();b.SpriteGUIRendererComponent.Type=3
          policy:NormalizeEntity(b);assert(b.UITransformComponent.RectSize.y==88 and b.SpriteGUIRendererComponent.Type==3)
          b.SpriteGUIRendererComponent.Type=0;b.SpriteGUIRendererComponent.ImageRUID.DataId='eb226e248a0d467a9a2e35b10c78ad23'
          policy:NormalizeEntity(b);assert(b.UITransformComponent.RectSize.y==88)
          b=makeButton();function b:GetChildByName(name)return name=='GradeFrame' and {} or nil end
          policy:NormalizeEntity(b);assert(b.UITransformComponent.RectSize.y==88,'virtualized item grid keeps cell geometry')
          assert(_HubThemeLogic:ResolveSpriteType('ec1990ab72944d96b7d52caa2424fe24',0)==1)
          assert(_HubThemeLogic:ResolveSpriteType('ec1990ab72944d96b7d52caa2424fe24',3)==3)
        ''')

    def test_live_font_padding_and_child_layout_writes_are_recompensated(self):
        self.h.lua.execute('''
          local b=makeButton();b.child.UITransformComponent.anchoredPosition.y=8
          policy:NormalizeEntity(b)
          b.TextGUIRendererComponent.FontSize=20
          b.TextGUIRendererComponent.Padding=RectOffset(10,2,0,0)
          b.child.UITransformComponent.anchoredPosition.x=7
          policy:NormalizeEntity(b)
          local t=b.UITransformComponent
          assert(math.abs(b.TextGUIRendererComponent.FontSize*t.UIScale.y-20)<.0001)
          assert(math.abs(b.TextGUIRendererComponent.Padding.left*t.UIScale.x-10)<.5)
          assert(math.abs(b.child.UITransformComponent.anchoredPosition.x*t.UIScale.x-7)<.0001)
          assert(math.abs(b.child.UITransformComponent.anchoredPosition.y*t.UIScale.y-8)<.0001)
          policy:RestoreAll()
          assert(b.TextGUIRendererComponent.FontSize==20 and b.TextGUIRendererComponent.Padding.left==10)
        ''')

    def test_theme_owner_installs_detached_group_names_for_visible_scan(self):
        self.h.load_class('HubThemeLogic',only={'ApplyShared'})
        self.h.lua.execute('''
          local hub=_HubThemeLogic
          hub.Groups={{name='PopupGroup',rows={}},{name='ToastGroup',rows={}}}
          local refits=0
          _NoticePopupLogic={RefreshLayout=function()refits=refits+1 end}
          hub:ApplyShared()
          assert(refits==1,'theme pass must re-fit an open notice')
          assert(#policy.SharedGroupNames==2 and policy.SharedGroupNames[1]=='PopupGroup')
          hub.Groups[1].name='ChangedAfterInstall'
          assert(policy.SharedGroupNames[1]=='PopupGroup','helper retained mutable owner data')
          local lookedUp={}
          _UIScreenStateLogic={CurrentLayer='BASE',CurrentScreen='HOME',GetModalRootMap=function()return{}end}
          _UIScreenRegistryLogic={ResolvePresentationRootPath=function()return '' end,GetModalRootMap=function()return{}end}
          _EntityService={GetEntityByPath=function(_,path)table.insert(lookedUp,path);return nil end}
          _HubThemeLogic=nil
          policy:NormalizeVisible()
          assert(#lookedUp==2 and lookedUp[1]=='/ui/PopupGroup' and lookedUp[2]=='/ui/ToastGroup')
          policy:InstallSharedGroups({{name='DialogUI',rows={}}})
          assert(#policy.SharedGroupNames==1 and policy.SharedGroupNames[1]=='DialogUI')
          policy:OnEndPlay()
          assert(policy.SharedGroupNames==nil)
        ''')

    def test_hidden_home_buttons_commit_once_and_survive_repeated_modal_returns(self):
        self.h.lua.execute('''
          local b=makeButton();b.EnabledInHierarchy=false;b.TextGUIRendererComponent.BestFit=true
          b.SpriteGUIRendererComponent.Entity=b
          local root={Id='home',Name='Window',EnabledInHierarchy=false,
            GetChildComponentsByTypeName=function()return{b.SpriteGUIRendererComponent}end}
          policy:FreezeRoot(root)
          assert(b.UITransformComponent.RectSize.y==156 and not b.TextGUIRendererComponent.BestFit)
          local width,height=b.UITransformComponent.RectSize.x,b.UITransformComponent.RectSize.y
          local font=b.TextGUIRendererComponent.FontSize
          local iconX,iconScale=b.child.UITransformComponent.anchoredPosition.x,b.child.UITransformComponent.UIScale.x
          for i=1,100 do
            policy:RestoreAll();policy:RestoreEntity(b)
            policy:NormalizeEntity(b)
            assert(b.UITransformComponent.RectSize.x==width and b.UITransformComponent.RectSize.y==height)
            assert(b.TextGUIRendererComponent.FontSize==font)
            assert(b.child.UITransformComponent.anchoredPosition.x==iconX and b.child.UITransformComponent.UIScale.x==iconScale)
          end
          policy:OnEndPlay();assert(policy.FrozenEntities==nil)
        ''')

if __name__=='__main__':unittest.main()
