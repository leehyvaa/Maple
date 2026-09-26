"""Exercise authored adaptive loading and warmup with explicit native/layout ports.

UI hierarchy, viewport layout, renderer components and PreloadAsync are controlled
ports, not a rendered-Maker test. The complete authored class is still compiled.
"""
from pathlib import Path
import sys
import re
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools" / "msw"))
from mlua_test_harness import create_harness, lower_continue
from lupa.lua54 import LuaRuntime


class ContinueTranslationRegression(unittest.TestCase):
    """Control-flow checks for the host translation used by startup warmup."""

    def test_nested_loops_preserve_locals_break_and_return(self):
        code = '''
            local total = 0
            for i=1,4 do
                if i==2 then continue end
                local value = i * 10
                for j=1,4 do
                    if j==2 then continue end
                    if j==4 then break end
                    total = total + value + j
                end
                if i==3 then return total end
            end
            return -1
        '''
        self.assertEqual(LuaRuntime().execute(lower_continue(code)), 88)

    def test_while_and_standalone_continue_keep_condition_and_outer_progress(self):
        code = '''
            local i,total = 0,0
            while i<5 do
                i=i+1
                if i%2==0 then
                    continue
                end
                do local value=i; total=total+value end
            end
            return total,i
        '''
        self.assertEqual(LuaRuntime().execute(lower_continue(code)), (9, 5))

    def test_strings_comments_and_label_names_are_not_rewritten(self):
        code = '''
            local __mlua_continue_1 = "continue for end"
            local text = [=[continue while do end]=]
            --[==[ continue for do end ]==]
            for i=1,2 do
                -- continue if function end
                if i==1 then continue end
                return __mlua_continue_1,text
            end
        '''
        self.assertEqual(LuaRuntime().execute(lower_continue(code)),
                         ('continue for end', 'continue while do end'))
        untouched = 'return "continue" -- continue\n'
        self.assertEqual(lower_continue(untouched), untouched)

    def test_repeat_or_callback_escape_fails_explicitly(self):
        for code in ('repeat continue until true', 'continue',
                     'for i=1,2 do local callback=function() continue end end'):
            with self.subTest(code=code), self.assertRaisesRegex(AssertionError, 'Unsupported continue'):
                lower_continue(code)


class LoadingResolutionRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class("IllustratedLoadingLogic")
        self.lua = self.h.lua
        self.lua.execute('''
            function DataRef(id) return {DataId=id} end
            function Vector2(x,y) return {x=x,y=y} end
            PreloadResultStatus={Success=1,Failure=2}
            _UILogic={ScreenWidth=960,ScreenHeight=540}
            loads={}
            _ResourceService={PreloadAsync=function(self,ids,done)
                table.insert(loads,{ids=ids,done=done})
            end}
            _UITransitionStatusLogic={SetBusy=function() end,IsBusy=function() return false end}
            -- Layout traversal is unrelated to image-tier selection; keep its boundary explicit.
            _UIViewportLayoutLogic={RefreshLayout=function() end,FitLoadingChrome=function() end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            a=_IllustratedLoadingLogic
            a.Themes={FOREST={ruid='original',phoneRuid='phone',tabletRuid='tablet',nameKey='forest'}}
            a.TipPools={FOREST={'forest-tip'},COMMON={'common-tip'}}
            a.Artwork={Enable=true,ImageRUID=DataRef('old')}
            a.Canvas={};a.Root={};a.Caption={};a.Tip={};a.Percent={};a.BarTransform={};a.Bar={}
            -- Native startup-overlay components are separate from the artwork under test.
            a.StartupBlackout={Enable=false};a.StartupBlackoutCanvas={GroupAlpha=0}
            a.StartupBlackout.UITransformComponent={}
            a.StartupBlackout.Parent={Children={ToTable=function() return {a.Root,a.StartupBlackout} end}}
            _UILogic.SetSiblingIndex=function(self,transform,index)
                assert(transform==a.StartupBlackout.UITransformComponent and index==2)
            end
            function finish(index,success)
                local values={}
                for i=1,#loads[index].ids do values[i]=success and 1 or 2 end
                loads[index].done(values)
            end
            function begin(width,height)
                _UILogic.ScreenWidth=width;_UILogic.ScreenHeight=height
                a:Begin('MANUAL','FOREST','ticket')
            end
            function tick(width,height,delta)
                _UILogic.ScreenWidth=width;_UILogic.ScreenHeight=height
                a:TickArtworkResolution(delta or 0.2,width,height)
            end
        ''')

    def test_lower_resolution_preference_hysteresis_and_minimized_window(self):
        self.lua.execute('''
            assert(a:ResolveArtworkTier(1440,900,'')=='PHONE')
            assert(a:ResolveArtworkTier(1600,900,'')=='TABLET')
            assert(a:ResolveArtworkTier(3840,2160,'')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1920,1080,'')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1920,1000,'')=='TABLET')
            assert(a:ResolveArtworkTier(1800,1100,'TABLET')=='TABLET')
            assert(a:ResolveArtworkTier(1800,1100,'ORIGINAL')=='ORIGINAL')
            assert(a:ResolveArtworkTier(1600,900,'ORIGINAL')=='TABLET')
            assert(a:ResolveArtworkTier(960,540,'ORIGINAL')=='PHONE')
            assert(a:ResolveArtworkTier(2560,600,'')=='PHONE')
            assert(a:ResolveArtworkTier(1500,1000,'PHONE')=='PHONE')
            assert(a:ResolveArtworkTier(1400,1000,'TABLET')=='TABLET')
            assert(a:ResolveArtworkTier(1200,800,'TABLET')=='PHONE')
            assert(a:ResolveArtworkTier(0,0,'TABLET')=='TABLET')
        ''')

    def test_fullscreen_original_and_resize_between_all_three_tiers(self):
        self.lua.execute('''
            begin(1920,1080);finish(1,true)
            assert(a.ArtworkTier=='ORIGINAL' and a.Artwork.ImageRUID.DataId=='original')
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(a.Artwork.ImageRUID.DataId=='original')
            finish(2,true);assert(a.ArtworkTier=='TABLET')
            tick(960,540);tick(960,540);tick(960,540);finish(3,true)
            assert(a.ArtworkTier=='PHONE')
            tick(1920,1080);tick(1920,1080);tick(1920,1080);finish(4,true)
            assert(a.ArtworkTier=='ORIGINAL' and a.Artwork.ImageRUID.DataId=='original')
        ''')

    def test_initial_image_waits_for_preload_and_uses_selected_copy(self):
        self.lua.execute('''
            begin(1600,900)
            assert(loads[1].ids[1]=='tablet' and not a.Artwork.Enable)
            assert(not a.AssetsReady)
            finish(1,true)
            assert(a.AssetsReady and a.Artwork.Enable)
            assert(a.Artwork.ImageRUID.DataId=='tablet')
        ''')

    def test_drag_debounce_and_preload_preserve_image_and_progress(self):
        self.lua.execute('''
            begin(1600,900);finish(1,true)
            a.VisibleElapsed=2.75;a.TipKey='chosen';a.Percent.Text='60%'
            tick(1200,700);tick(1100,650);tick(960,540)
            tick(960,540)
            assert(#loads==1)
            tick(960,540)
            assert(#loads==2 and a.Artwork.ImageRUID.DataId=='tablet')
            finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone' and a.ArtworkTier=='PHONE')
            assert(a.VisibleElapsed==2.75 and a.TipKey=='chosen' and a.Percent.Text=='60%')
        ''')

    def test_stale_resize_callback_and_new_session_do_not_overwrite(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(#loads==2)
            tick(960,540);finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
            tick(1600,900);tick(1600,900);tick(1600,900)
            assert(#loads==3)
            a:Cancel('TEST');begin(960,540);finish(4,true);finish(3,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
        ''')

    def test_viewport_change_before_poll_and_reveal_reject_swap(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900)
            _UILogic.ScreenWidth=960;finish(2,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
            tick(1600,900)
            a.Revealing=true;finish(3,true)
            assert(a.Artwork.ImageRUID.DataId=='phone')
        ''')

    def test_failure_keeps_image_and_throttles_retries(self):
        self.lua.execute('''
            begin(960,540);finish(1,true)
            tick(1600,900);tick(1600,900);tick(1600,900);finish(2,false)
            assert(a.Artwork.ImageRUID.DataId=='phone' and a.AssetsReady)
            for i=1,5 do tick(1600,900) end
            assert(#loads==2)
            tick(1600,900,1.1)
            assert(#loads==3)
            finish(3,true);assert(a.Artwork.ImageRUID.DataId=='tablet')
        ''')

    def test_inactive_or_unready_loading_does_not_request_variants(self):
        self.lua.execute('''
            begin(960,540)
            for i=1,4 do tick(1600,900) end
            assert(#loads==1)
            finish(1,true);a:Cancel('TEST')
            for i=1,4 do tick(1600,900) end
            assert(#loads==1)
        ''')

    def test_authored_warmup_skips_invalid_and_seen_entities_without_losing_children(self):
        self.lua.execute('''
            local function unexpected() error('continued entity was traversed') end
            local dead=setmetatable({destroyed=true},{__index=unexpected})
            local seen=setmetatable({Id='seen',destroyed=false},{__index=unexpected})
            local child={Id='child',SpriteGUIRendererComponent={ImageRUID=DataRef('shared')},
                Children={ToTable=function() return {} end}}
            local parent={Id='parent',SpriteGUIRendererComponent={ImageRUID=DataRef('shared')},
                Children={ToTable=function() return {child} end}}
            a.Mode='STARTUP';a.ContentReady=true;a.UIWarmStarted=true;a.UIWarmAvatarsReady=true
            a.UIWarmQueue={dead,seen,parent,parent};a.UIWarmSeen={seen=true};a.UIWarmAssets={}
            -- Dispatch-card rendering is a separate native-dependent warmup stage.
            a.TickDispatchCardWarmup=function() return true end
            a:TickStartupWarmup()
            assert(a.UIWarmIndex==6 and a.UIWarmSeen.parent and a.UIWarmSeen.child)
            assert(a.UIWarmCount==1 and #loads==1 and loads[1].ids[1]=='shared')
            assert(a.UIWarmPending==1 and not a.UIWarmReady)
            finish(1,true);a:TickStartupWarmup()
            assert(a.UIWarmReady and a.UIWarmPending==0 and a.UIWarmFailures==0 and #loads==1)
        ''')


class LayoutOwnershipRegression(unittest.TestCase):
    """Execute authored geometry with explicit native entity/transform ports."""

    def setUp(self):
        self.h = create_harness()
        for name in ('UIViewportLayoutLogic', 'UILargeScreenLayoutLogic',
                     'UISafeContentLayoutLogic'):
            self.h.load_class(name)
        self.lua = self.h.lua
        self.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Vector3(x,y,z) return {x=x,y=y,z=z} end
            AlignmentType={Center=0}
            function near(actual,expected) assert(math.abs(actual-expected)<0.000001,
                tostring(actual)..' ~= '..tostring(expected)) end
            function entity(parent,x,y,w,h,sx,sy,px,py,ax,ay)
                return {Parent=parent,UITransformComponent={anchoredPosition=Vector2(x,y),
                    RectSize=Vector2(w,h),UIScale=Vector3(sx,sy,1),Pivot=Vector2(px,py),
                    AnchorsMin=Vector2(ax,ay),AnchorsMax=Vector2(ax,ay)}}
            end
        ''')

    def test_chrome_keeps_nested_anchor_scale_and_rejects_foreign_targets(self):
        self.lua.execute('''
            local owner=entity(nil,20,-10,800,600,2,0.5,0.5,0.5,0.5,0.5)
            local parent=entity(owner,12,18,200,100,0.5,2,0.2,0.8,1,0)
            local target=entity(parent,999,999,1,1,1,1,0,0,0,0)
            -- Desired owner-parent point (100,40): owner local (40,100), then
            -- parent anchor (+400,-300), offset (+12,+18), scale (0.5,2).
            _UIViewportLayoutLogic:PlaceChrome(owner,target,100,40,88,96,0.75)
            local t=target.UITransformComponent
            near(t.anchoredPosition.x,-804);near(t.anchoredPosition.y,221)
            near(t.UIScale.x,0.75);near(t.UIScale.y,0.75)
            assert(t.RectSize.x==88 and t.RectSize.y==96 and t.AlignmentOption==0)
            assert(t.Pivot.x==0.5 and t.Pivot.y==0.5)
            local foreign=entity(nil,7,8,9,10,1,1,0.5,0.5,0.5,0.5)
            _UIViewportLayoutLogic:PlaceChrome(owner,foreign,100,40,88,96,0.75)
            assert(foreign.UITransformComponent.anchoredPosition.x==7)
            _UIViewportLayoutLogic:PlaceChrome(owner,nil,100,40,88,96,0.75)
        ''')

    def test_safe_content_accepts_resolved_screen_without_reverse_lookup(self):
        self.lua.execute('''
            local layout=_UILargeScreenLayoutLogic
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL'}
            local screen=layout:GetLayoutScreen()
            assert(screen=='MANAGEMENT')
            _UILargeScreenLayoutLogic=nil -- the lower-level traversal must not call back
            local safe=_UISafeContentLayoutLogic
            safe:OnBeginPlay()
            local calls={}
            safe.Layout=function(self,profile,restore)
                table.insert(calls,{screen=profile.screen,restore=restore})
            end
            safe:PrepareCurrent(screen)
            assert(#calls==1 and calls[1].screen=='MANAGEMENT' and not calls[1].restore)
            calls={};safe:PrepareCurrent('SCOUT')
            assert(#calls==1 and calls[1].screen=='LIFECYCLE' and calls[1].restore)
            calls={};safe:PrepareCurrent('CHARACTER_META')
            assert(#calls==1 and calls[1].screen=='APPEARANCE' and calls[1].restore)
            calls={};safe:PrepareCurrent('AUTO_REPLAY')
            assert(#calls==1 and string.find(calls[1].screen,'AUTO_REPLAY',1,true))
        ''')

    def test_orchestrator_preserves_layout_order_and_resolves_host_screen(self):
        self.lua.execute('''
            local layout=_UILargeScreenLayoutLogic
            local order={}
            local function mark(name) table.insert(order,name) end
            layout.Entries={}
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL'}
            _UISafeContentLayoutLogic={Profiles={},PrepareCurrent=function(self,screen)
                assert(screen=='MANAGEMENT');mark('content') end}
            _MaintenanceDetailLayoutLogic={PrepareDetailGeometry=function() mark('detail') end}
            layout.PrepareCurrent=function() mark('window') end
            layout.PrepareChrome=function() mark('chrome') end
            layout.CurrentLayoutKey=function() return 'layout-key' end
            layout:PrepareCurrentLayout()
            assert(table.concat(order,',')=='window,content,chrome,detail')
            assert(layout.PollLayoutKey=='layout-key' and layout.ContentLayoutPasses==1)
        ''')


class WidgetStyleContractRegression(unittest.TestCase):
    def test_eight_style_setters_match_getter_types_and_preserve_nil_guard(self):
        widgets = ROOT / 'RootDesk/MyDesk/Shared/UIShell/Widgets'
        getter_source = (widgets / 'UICompoundButtonStyleLogic.mlua').read_text(encoding='utf-8-sig')
        for suffix in ('CheckBox', 'RadioButton', 'Switch', 'Toggle'):
            expected_type = 'UI' + suffix + 'StyleStruct'
            self.assertRegex(getter_source, r'method ' + expected_type + r' Get\w+Style\(')
            for prefix in ('UI', 'UIStyle'):
                name = prefix + suffix
                method = 'SetStyleStruct' if prefix == 'UIStyle' else 'SetStyleByStruct'
                with self.subTest(widget=name):
                    source = (widgets / (name + '.mlua')).read_text(encoding='utf-8-sig')
                    match = re.search(r'^\tmethod void ' + method + r'\(' + expected_type
                                      + r' styleStruct\)\s*\n(.*?)^\tend\s*$', source, re.M | re.S)
                    self.assertIsNotNone(match)
                    lua = LuaRuntime()
                    lua.execute('warnings=0;function log_warning() warnings=warnings+1 end')
                    apply = lua.eval('function(self,styleStruct)\n' + match.group(1) + '\nend')
                    fields = sorted(set(re.findall(r'styleStruct\.(\w+)', match.group(1))))
                    style = lua.table_from({field: index + 10 for index, field in enumerate(fields)})
                    owner = lua.table_from({'sentinel': 'kept'})
                    apply(owner, None)
                    self.assertEqual(dict(owner.items()), {'sentinel': 'kept'})
                    self.assertEqual(lua.globals().warnings, 1)
                    apply(owner, style)
                    for field in fields:
                        self.assertEqual(owner[field], style[field])
                    if prefix == 'UIStyle':
                        self.assertTrue(lua.eval('function(a,b) return a==b end')(owner.StyleStruct, style))
                    self.assertEqual(owner.sentinel, 'kept')
                    self.assertEqual(lua.globals().warnings, 1)


class DispatchBackgroundOwnershipRegression(unittest.TestCase):
    def test_preview_restore_and_missing_reference_are_owned_without_view_backreference(self):
        h = create_harness()
        h.load_class('ExpeditionDispatchBackgroundSupportLogic')
        h.lua.execute('''
            function isvalid(value) return type(value)=='table' and value.invalid~=true end
            function DataRef(value) return {DataId=value} end
            warnings={}
            function log_warning(value) table.insert(warnings,value) end
            Environment={IsPublishedPlay=function() return false end}
            _PresentationAssetCatalogLogic={GetRuid=function() return 'default' end,
                FindRuid=function(_,kind,id,role) return id=='known' and 'preview' or '' end}
            local bg=_ExpeditionDispatchBackgroundSupportLogic
            local content={SpriteGUIRendererComponent={ImageRUID=DataRef('old')}}
            bg.ContentEntity=content
            bg:ApplyDungeonSelectionBackground('known')
            assert(content.SpriteGUIRendererComponent.ImageRUID.DataId=='preview')
            assert(bg.DispatchBackgroundCaptured and bg.OriginalContentImageRuid=='default')
            bg:RestoreDefaultBackground()
            assert(content.SpriteGUIRendererComponent.ImageRUID.DataId=='default' and not bg.DispatchBackgroundCaptured)
            bg:ApplyDungeonSelectionBackground('missing')
            assert(content.SpriteGUIRendererComponent.ImageRUID.DataId=='default' and #warnings==1)
            bg:ApplyDungeonSelectionBackground('')
            assert(#warnings==1)
            for _,lookup in ipairs({'id','path','root','missing'}) do
                bg.ContentEntity=nil
                _EntityService={GetEntity=function() return lookup=='id' and content or nil end,
                    GetEntityByPath=function() return lookup=='path' and content or nil end}
                bg.ScreenRoot=lookup=='root' and {GetChildByName=function()
                    return {GetChildByName=function() return content end} end} or nil
                local resolved=bg:ResolveContentEntity()
                assert((resolved==content)==(lookup~='missing'))
                if lookup~='missing' then assert(bg.ContentEntity==content) end
            end
            bg:ApplyDungeonSelectionBackground('known')
            assert(string.find(warnings[#warnings],'APPLY_FAILED',1,true))
            bg:RestoreDefaultBackground()
            assert(not bg.DispatchBackgroundCaptured)
            assert(string.find(warnings[#warnings],'RESTORE_FAILED',1,true))
        ''')
        base = ROOT / 'RootDesk/MyDesk/Expedition/UI'
        owner = (base / 'ExpeditionDispatchBackgroundSupportLogic.mlua').read_text(encoding='utf-8')
        view = (base / 'ExpeditionDispatchUILogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('ExpeditionDispatchUILogic', owner)
        self.assertNotIn('property boolean DispatchBackgroundCaptured', view)
        self.assertNotIn('RestoreDefaultBackground(self)', view)
        self.assertIn('ApplyDungeonSelectionBackground(self.SelectedDungeon', view)


if __name__ == '__main__':
    unittest.main(verbosity=2)
