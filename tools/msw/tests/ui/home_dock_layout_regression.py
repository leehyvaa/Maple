"""HOME dock buttons keep one size per device, however often startup re-lays them out (2026-10-03 first-launch bug)."""
import sys
import json
import subprocess
import csv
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

    def test_retained_screen_never_adopts_compensated_button_geometry(self):
        self.h.lua.execute('''
          safe:Layout(home_profile,false)
          _SlicedButtonPresentationLogic:NormalizeRoot(window)
          local width,height=visible()
          local x=button.UITransformComponent.anchoredPosition.x
          _UIScreenStateLogic.TransitionRetainedRoot=window
          for i=1,20 do
            safe:Layout(home_profile,false)
            local w,h=visible()
            assert(math.abs(w-width)<.01,'retained button width changed on pass '..i..': '..w)
            assert(math.abs(h-height)<.01)
            assert(math.abs(button.UITransformComponent.anchoredPosition.x-x)<.01,'retained button moved')
          end
          _UIScreenStateLogic.TransitionRetainedRoot=nil
          _SlicedButtonPresentationLogic:RestoreAll()
          safe:Layout(home_profile,false)
          assert(math.abs(visible()-width)<.01,'retention contaminated the next visit')
        ''')

    def test_every_authored_safe_content_profile_survives_retention_and_reentry(self):
        groups = [profile.group for profile in self.h.lua.globals().safe.Profiles.values()]
        # Inspect structured files through the official builder; never parse raw .ui JSON.
        script = '''
          const {UIBuilder}=require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
          const groups=JSON.parse(process.argv[1]), out={};
          for(const group of groups){
            const b=UIBuilder.read('ui/'+group+'.ui');
            out[group]=b.listEntities().map(e=>{const n=b.find(e.path);return{
              Id:n.id,Name:n.jsonString.name,Path:e.path,components:n.jsonString['@components']};});
          }
          process.stdout.write('FIXTURE='+JSON.stringify(out));
        '''
        output = subprocess.check_output(['node', '-e', script, json.dumps(groups)], cwd=ROOT, text=True, encoding='utf-8')
        authored = json.loads(output.split('FIXTURE=', 1)[1])
        self.h.lua.globals().authoredUi = self.h.lua.table_from(authored, recursive=True)
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv').open(encoding='utf-8-sig', newline='') as stream:
            assets = {row['assetKey']: row['ruid'] for row in csv.DictReader(stream)}
        self.h.lua.globals().actualAssets = self.h.lua.table_from(assets)
        self.h.lua.execute('''
          PreserveSpriteType={None=0,AspectOnly=1,NativeSize=2}
          GridViewFixedType={ColumnCountFixed=0,RowCountFixed=1}
          _PresentationAssetCatalogLogic.GetRuid=function(_,key)return actualAssets[key] or '' end
          local nodes={}
          for _,entries in pairs(authoredUi) do
            for _,entry in ipairs(entries) do
              local e={Id=entry.Id,Name=entry.Name,Path=entry.Path,Enable=true,EnabledInHierarchy=true,childList={}}
              for _,component in ipairs(entry.components) do
                local name=string.match(component['@type'],'^MOD.Core.(.+)$')
                if name then e[name]=component end
              end
              if e.GridViewComponent then e.GridViewComponent.Refresh=function()end end
              e.Children={ToTable=function()return e.childList end}
              function e:GetChildByName(name)
                for _,child in ipairs(self.childList)do if child.Name==name then return child end end
              end
              function e:GetChildComponentsByTypeName()
                local result={}
                local function walk(parent)
                  for _,child in ipairs(parent.childList)do
                    if child.SpriteGUIRendererComponent then table.insert(result,child.SpriteGUIRendererComponent)end
                    walk(child)
                  end
                end
                walk(self);return result
              end
              for _,component in pairs(e)do
                if type(component)=='table' and component['@type'] then component.Entity=e end
              end
              nodes[e.Path]=e
            end
          end
          for path,e in pairs(nodes)do
            local parent=nodes[string.match(path,'^(.*)/[^/]+$')]
            if parent then e.Parent=parent table.insert(parent.childList,e)end
          end
          _EntityService.GetEntityByPath=function(_,path)return nodes[path]end
          local policy=_SlicedButtonPresentationLogic
          local function snapshot(root)
            local result={}
            local function walk(e)
              local t=e.UITransformComponent
              if t then result[e.Id]={t.RectSize.x,t.RectSize.y,t.UIScale.x,t.UIScale.y,
                t.anchoredPosition.x,t.anchoredPosition.y,e.TextGUIRendererComponent and e.TextGUIRendererComponent.FontSize or 0}end
              for _,child in ipairs(e.childList)do walk(child)end
            end
            walk(root);return result
          end
          local function equal(before,root,screen)
            for id,values in pairs(snapshot(root))do
              for i,value in ipairs(values)do assert(math.abs(value-before[id][i])<.02,
                screen..' geometry drift id='..id..' field='..i..' '..value..' vs '..before[id][i])end
            end
          end
          for _,profile in ipairs(safe.Profiles)do
            local root=nodes['/ui/'..profile.group..'/'..profile.root]
            assert(root,'missing profile '..profile.screen)
            safe.Geometry={} policy.States={} policy.FrozenEntities={}
            _UIViewportLayoutLogic.LayoutFrozen=false
            safe:Layout(profile,false)
            profile.fixedFactor=profile.lastFactor
            _UIViewportLayoutLogic.LayoutFrozen=true
            policy:NormalizeRoot(root)
            local before=snapshot(root)
            _UIScreenStateLogic.TransitionRetainedRoot=root
            for i=1,10 do safe:Layout(profile,false);policy:RestoreAll();equal(before,root,profile.screen)end
            _UIScreenStateLogic.TransitionRetainedRoot=nil
            for i=1,10 do
              policy:RestoreAll();safe:Layout(profile,false);policy:NormalizeRoot(root)
              equal(before,root,profile.screen)
            end
          end
        ''')

    def test_large_window_and_chrome_wait_until_retained_owner_is_released(self):
        self.h.load_class('UILargeScreenLayoutLogic', only={'PrepareCurrentLayout', 'Apply'})
        self.h.lua.execute('''
          local large=_UILargeScreenLayoutLogic
          large.Entries={}
          large.GetLayoutScreen=function()return 'PRODUCT_HOME' end
          local writes=0
          large.PrepareCurrent=function()writes=writes+1 end
          large.PrepareChrome=function()writes=writes+1 end
          large.CurrentLayoutKey=function()return 'settled' end
          safe.PrepareCurrent=function()writes=writes+1 end
          _UIViewportLayoutLogic.FitHome=function()writes=writes+1 end
          _UIScreenRegistryLogic={ResolvePresentationRootPath=function()
            return '/ui/HeadquartersUI/ScreenRoot/Window' end,GetModalRootMap=function()return{}end}
          _UIScreenStateLogic.TransitionRetainedRoot=window
          large:PrepareCurrentLayout()
          assert(not large:Apply('/ui/HeadquartersUI/ScreenRoot/Window',false))
          assert(writes==0,'retained owner allowed partial window/chrome layout')
          local detail={Id='detail',Parent=window}
          local detailWrites=0
          large.Ports={['prepare.MEMBER_DETAIL']=function()detailWrites=detailWrites+1 end}
          _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
          _UIScreenRegistryLogic.ResolvePresentationRootPath=function()return 'detail' end
          local lookup=_EntityService.GetEntityByPath
          _EntityService.GetEntityByPath=function(_,path)
            if path=='detail' then return detail end return lookup(_,path) end
          large:PrepareCurrentLayout()
          assert(detailWrites==1 and writes==0,'incoming popup must prepare without refitting its retained roster')
          _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
          _UIScreenRegistryLogic.ResolvePresentationRootPath=function()
            return '/ui/HeadquartersUI/ScreenRoot/Window' end
          _UIScreenStateLogic.TransitionRetainedRoot=nil
          large:PrepareCurrentLayout()
          assert(writes==4 and large.ContentLayoutPasses==1,'released owner did not finish layout')
        ''')

    def test_startup_loading_exit_without_reveal_still_freezes_layout(self):
        self.h.load_class('IllustratedLoadingLogic',only={'Cancel'})
        self.h.lua.execute('''
          local forced={}
          _UILargeScreenLayoutLogic={FreezeSessionLayout=function(_,force)table.insert(forced,force)return true end}
          _UIViewportLayoutLogic.StopLoadingLayout=function()end
          _UITransitionStatusLogic={SetBusy=function() end,SetCoverSettling=function() end}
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
