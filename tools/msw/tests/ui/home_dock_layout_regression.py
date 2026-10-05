"""HOME dock buttons keep one size per device, however often startup re-lays them out (2026-10-03 first-launch bug)."""
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
from mlua_test_harness import create_harness

class HomeDockLayoutRegression(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('SlicedButtonPresentationLogic')
        self.h.load_class('UISafeContentLayoutLogic',only={'OnBeginPlay','Layout','ResizeTree'})
        self.h.lua.execute('''
          Vector2=function(x,y)return{x=x,y=y}end
          Vector3=function(x,y,z)return{x=x,y=y,z=z}end
          RectOffset=function(left,right,top,bottom)return{left=left,right=right,top=top,bottom=bottom}end
          ImageType={Simple=0,Sliced=1,Tiled=2,Filled=3}
          _PresentationAssetCatalogLogic={GetRuid=function(_,key)return key=='UI.NAV_BUTTON.SELECTED' and 'nav' or ('x'..key)end}
          _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
          -- Geometry fixture has no active press animation; cancellation is covered by sliced-button tests.
          _UIMotionLogic={Cancel=function()end}
          _UIViewportLayoutLogic={LayoutFrozen=false,GetSafeSize=function()return Vector2(1920,1080)end}
          local function node(name,size)
            local e={Id=name,Name=name,EnabledInHierarchy=true,childList={},
              UITransformComponent={anchoredPosition=Vector2(0,0),RectSize=size,UIScale=Vector3(1,1,1),
                AnchorsMin=Vector2(.5,.5),AnchorsMax=Vector2(.5,.5)}}
            e.Children={ToTable=function()return e.childList end}
            function e:GetChildByName(n)for _,c in ipairs(self.childList)do if c.Name==n then return c end end return nil end
            function e:GetChildComponentsByTypeName()
              local out={}
              local function walk(x)for _,c in ipairs(x.childList)do
                if c.SpriteGUIRendererComponent~=nil then table.insert(out,c.SpriteGUIRendererComponent)end walk(c)end end
              walk(self)
              return out
            end
            return e
          end
          local function add(parent,child)child.Parent=parent table.insert(parent.childList,child)return child end
          window=node('Window',Vector2(1920,1080))
          local content=add(window,node('ContentRoot',Vector2(1488,798)))
          local home=add(content,node('HOME',Vector2(1488,798)))
          button=add(home,node('ManualButton',Vector2(234,120)))
          button.UITransformComponent.anchoredPosition=Vector2(-365,-468)
          button.ButtonComponent={}
          button.SpriteGUIRendererComponent={Type=1,ImageRUID={DataId='nav'},Entity=button}
          _EntityService={GetEntityByPath=function(_,path)
            if path=='/ui/HeadquartersUI/ScreenRoot/Window' then return window end
            if path=='/ui/HeadquartersUI' then return {} end
            return nil end}
          safe=_UISafeContentLayoutLogic
          safe:OnBeginPlay()
          home_profile=safe.Profiles[1]
          visible=function()local t=button.UITransformComponent return t.RectSize.x*t.UIScale.x,t.RectSize.y*t.UIScale.y end
        ''')

    def test_relayout_over_normalized_buttons_keeps_authored_width(self):
        self.h.lua.execute('''
          safe:Layout(home_profile,false)
          local width=visible()
          assert(math.abs(width-234*home_profile.lastFactor)<.01)
          _SlicedButtonPresentationLogic:NormalizeRoot(window)
          assert(button.UITransformComponent.RectSize.y==156,'button is normalized')
          -- Viewport prewarm re-runs the profile without RestoreAll; it used to adopt the normalized width.
          for i=1,5 do
            safe:Layout(home_profile,false)
            local w,h=visible()
            assert(math.abs(w-width)<.01,'width grew on pass '..i..': '..w)
            assert(math.abs(h-120)<.01)
            assert(button.UITransformComponent.RectSize.y==156,'pass keeps the normalized native height')
          end
        ''')

    def test_buttons_committed_by_startup_freeze_are_never_remeasured(self):
        self.h.lua.execute('''
          safe:Layout(home_profile,false)
          local width=visible()
          _SlicedButtonPresentationLogic:FreezeRoot(window)
          for i=1,5 do
            safe:Layout(home_profile,false)
            assert(math.abs(visible()-width)<.01,'frozen dock button changed on pass '..i)
          end
        ''')

    def test_relayout_without_normalized_buttons_does_not_normalize(self):
        self.h.lua.execute('''
          _SlicedButtonPresentationLogic.States={}
          safe:Layout(home_profile,false)
          assert(button.UITransformComponent.RectSize.y==120,'route layout leaves normalization to its own pass')
        ''')

    def test_startup_loading_exit_without_reveal_still_freezes_layout(self):
        self.h.load_class('IllustratedLoadingLogic',only={'Cancel'})
        self.h.lua.execute('''
          local forced={}
          _UILargeScreenLayoutLogic={FreezeSessionLayout=function(_,force)table.insert(forced,force)return true end}
          _UIViewportLayoutLogic.StopLoadingLayout=function()end
          _UITransitionStatusLogic={SetBusy=function()end}
          _BGMStateLogic={SetLoadingMode=function()end}
          _UIScreenStateLogic.Navigate=function()end
          local loading=_IllustratedLoadingLogic
          local function reset(mode)
            loading.Mode=mode loading.Generation=0 loading.QueuedAction='' loading.QueuedPayload=''
            loading.Root={Enable=true} loading.StartupBlackout={Enable=true}
            loading.StartupBlackoutCanvas={GroupAlpha=1} loading.Canvas={BlocksRaycasts=true}
          end
          reset('STARTUP') loading:Cancel('TIMEOUT')
          assert(#forced==1 and forced[1]==true,'timeout before reveal must commit the device layout')
          reset('STARTUP') loading:Cancel('SESSION_END')
          assert(#forced==1,'session end does not touch layout')
          reset('MANUAL') loading:Cancel('TIMEOUT')
          assert(#forced==1,'only startup loading owns the session freeze')
        ''')

if __name__=='__main__':unittest.main()
