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
from mlua_test_harness import create_harness, lower_continue, method_bodies
from lupa.lua54 import LuaRuntime


class GlobalOverlayOrderRegression(unittest.TestCase):
    def test_real_display_paths_restore_order_without_stealing_screen_or_input(self):
        h = create_harness()
        h.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
        ''')
        h.load_class('UIPresentationOverlayOrderLogic')
        h.load_class('MakerSystemOverlayLogic')
        h.load_class('UIScreenStateLogic', {'PublishStateChanged'})
        h.load_class('NoticePopupLogic', {'PresentNotice'})
        # Formatting is a native test port below; install it before self-helper expansion.
        h.load_class('MaplestoryToast', set())
        h.lua.execute('_MaplestoryToast.MergeSentenceWithArgs=function()return "toast" end')
        h.load_class('MaplestoryToast', {'Show','ChangeArgs','Hide','ClearPreviousTimer'})
        h.lua.execute('''
            -- Explicit native hierarchy/timer/motion/text ports; authored display methods execute.
            Environment={IsMakerPlay=function()return false end,IsPublishedPlay=function()return true end}
            local children={};local parent={Children={ToTable=function()return children end}}
            local function entity(name)
                local e={Name=name,Parent=parent,Enable=false,CanvasGroupComponent={
                    GroupAlpha=1,BlocksRaycasts=false,Interactable=false}}
                e.UITransformComponent={Entity=e};table.insert(children,e);return e
            end
            local toast=entity('ToastGroup');local screen=entity('Screen');local popup=entity('PopupGroup')
            local later=entity('LaterScreen')
            local registry={['/ui/PopupGroup']=popup,['/ui/ToastGroup']=toast}
            _EntityService={GetEntityByPath=function(_,p)return registry[p] end}
            local moves=0
            _UILogic={GetSiblingIndex=function(_,t)
                for i,e in ipairs(children)do if e==t.Entity then return i end end
            end,SetSiblingIndex=function(_,t,index)
                for i,e in ipairs(children)do if e==t.Entity then table.remove(children,i) break end end
                table.insert(children,math.min(index,#children+1),t.Entity);moves=moves+1
            end}
            local function ordered()
                assert(children[#children-1]==popup and children[#children]==toast)
                assert(children[1]==screen and children[2]==later)
            end
            assert(_UIPresentationOverlayOrderLogic:EnsureGlobalOrder());ordered()
            assert(not popup.Enable and not toast.Enable)
            local priorMoves=moves
            assert(_UIPresentationOverlayOrderLogic:EnsureGlobalOrder() and moves==priorMoves)
            _UILogic:SetSiblingIndex(later.UITransformComponent,#children)
            _UIPresentationEventBusLogic={Publish=function()ordered()end}
            _UIScreenStateLogic.CurrentScreen='SHOP';_UIScreenStateLogic.CurrentLayer='MODAL'
            _UIScreenStateLogic:PublishStateChanged()
            assert(_UIScreenStateLogic.CurrentScreen=='SHOP' and _UIScreenStateLogic.CurrentLayer=='MODAL')
            local notice=_NoticePopupLogic
            notice.PopupRoot=popup;notice.MessageEntity={TextGUIRendererComponent={Text=''}}
            notice.OkEntity={ButtonComponent={},UITransformComponent={}}
            notice.CancelEntity={ButtonComponent={},UITransformComponent={}}
            notice.NoticeQueue={};notice.RenderReceipt=function()end
            -- Text measurement is a native port; overlay ordering is what this test owns.
            notice.ApplyLayout=function()end
            _UIMotionLogic={Show=function(_,target) ordered();target.Enable=true end}
            _UILogic:SetSiblingIndex(later.UITransformComponent,#children)
            notice:PresentNotice({message='notice'})
            assert(popup.Enable and popup.CanvasGroupComponent.BlocksRaycasts and notice.IsShowing)
            local t=_MaplestoryToast
            t.Toast={Parent=toast,CanvasGroupComponent={GroupAlpha=1},Enable=false}
            t.InformText={Text=''};t.SplitSentence=function()end
            t.MergeSentenceWithArgs=function()return 'toast' end
            t.SetInformTextAndRUIDs=function()end;t.ResizeUI=function()end
            _TimerService={SetTimerOnce=function()return 1 end,ClearTimer=function()end}
            t:Show('toast',{},Color(1,1,1,1),1,{},false);ordered()
            assert(toast.Enable and t.Toast.Enable and not toast.CanvasGroupComponent.BlocksRaycasts)
            assert(not toast.CanvasGroupComponent.Interactable and popup.Enable)
            _UILogic:SetSiblingIndex(later.UITransformComponent,#children)
            t:ChangeArgs({});ordered()
            t:Hide();assert(not t.Toast.Enable and popup.Enable)
            registry['/ui/ToastGroup']=nil;local before=moves
            assert(not _UIPresentationOverlayOrderLogic:EnsureGlobalOrder() and moves==before)
            registry['/ui/ToastGroup']=toast;toast.Parent={}
            assert(not _UIPresentationOverlayOrderLogic:EnsureGlobalOrder() and moves==before)
            -- Release remains hidden; Maker keeps the inert chrome above notices and toasts.
            toast.Parent=parent
            local maker=entity('MakerSystemOverlayUI')
            registry['/ui/MakerSystemOverlayUI']=maker
            _MakerSystemOverlayLogic:OnBeginPlay()
            assert(not maker.Enable)
            Environment={IsMakerPlay=function()return true end,IsPublishedPlay=function()return false end}
            _MakerSystemOverlayLogic:OnBeginPlay()
            assert(maker.Enable and children[#children]==maker)
            _UILogic:SetSiblingIndex(later.UITransformComponent,#children)
            assert(_UIPresentationOverlayOrderLogic:EnsureGlobalOrder())
            assert(children[#children]==maker and children[#children-1]==toast
                and children[#children-2]==popup)
            assert(not maker.CanvasGroupComponent.BlocksRaycasts and not maker.CanvasGroupComponent.Interactable)
            assert(_UIScreenStateLogic.CurrentScreen=='SHOP' and popup.Enable)
            Environment={IsMakerPlay=function()return true end,IsPublishedPlay=function()return true end}
            _MakerSystemOverlayLogic:OnBeginPlay()
            assert(not maker.Enable)
        ''')


class WidgetInputOwnershipRegression(unittest.TestCase):
    def test_mail_attachment_table_keeps_legacy_shapes_nil_and_six_row_cap(self):
        h = create_harness()
        h.load_class('MailboxUILogic', {'BuildAttachmentRows'})
        h.lua.execute('''
            _PresentationCopyCatalogLogic={Text=function(_,key)return key..':'end}
            local view=_MailboxUILogic
            assert(#view:BuildAttachmentRows(nil)==0)
            assert(#view:BuildAttachmentRows({})==0)
            assert(#view:BuildAttachmentRows({attachmentJson=''})==0)
            assert(#view:BuildAttachmentRows({attachmentJson='not-json'})==0)
            local mail={attachmentJson=_HttpService:JSONEncode({items={schemaVersion=1,gold=3.9},
                wallet={gem=2},stackables={item=1},equipment={{templateId='weapon'}}})}
            local before=mail.attachmentJson
            local rows=view:BuildAttachmentRows(mail)
            assert(#rows==4 and mail.attachmentJson==before)
            local labels={};for _,row in ipairs(rows)do labels[row.label]=true end
            assert(labels['ui.mailbox.020:gold x3'] and labels['ui.mailbox.017:gem x2'])
            assert(labels['ui.mailbox.018:item x1'] and labels['ui.mailbox.019:weapon'])
            mail.attachmentJson=_HttpService:JSONEncode({equipment={{templateId='1'},{templateId='2'},
                {templateId='3'},{templateId='4'},{templateId='5'},{templateId='6'},{templateId='7'}}})
            rows=view:BuildAttachmentRows(mail)
            assert(#rows==6 and rows[6].label=='ui.mailbox.019:6')
            rows[1].label='changed'
            assert(view:BuildAttachmentRows(mail)[1].label=='ui.mailbox.019:1')
        ''')
        source=(ROOT/'RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua').read_text(encoding='utf-8')
        self.assertIn('BuildAttachmentRows(table mail)',source)

    def test_dropdown_defaults_keep_legacy_and_current_native_text_contracts(self):
        h = create_harness()
        h.load_class('UIDropdown', {'OnRefreshTextDefault', 'OnRefreshButtonTextDefault'})
        h.lua.execute('''
            local dropdown=_UIDropdown
            dropdown.DataList={{label='one'},{label='two'}}
            dropdown.PlaceHolder='choose'
            for _,nativeKind in ipairs({'TextComponent','TextGUIRendererComponent'}) do
                -- Native renderer/Component identity is the explicit host port.
                local renderer={Text='old',kind=nativeKind}
                dropdown:OnRefreshTextDefault(2,renderer)
                assert(renderer.Text=='2')
                dropdown:OnRefreshTextDefault(3,renderer)
                assert(renderer.Text=='')
                dropdown:OnRefreshButtonTextDefault(1,renderer)
                assert(renderer.Text=='1')
                dropdown:OnRefreshButtonTextDefault(0,renderer)
                assert(renderer.Text=='choose' and renderer.kind==nativeKind)
            end
        ''')
        source=(ROOT / 'RootDesk/MyDesk/Shared/UIShell/Widgets/UIDropdown.mlua').read_text(encoding='utf-8')
        self.assertIn('OnRefreshTextDefault(integer index, Component textComp)', source)
        self.assertIn('OnRefreshButtonTextDefault(integer index, Component textComp)', source)

    def test_scroll_item_and_pagination_callback_use_their_authored_types(self):
        h = create_harness()
        h.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            function Vector4(x,y,z,w) return {x=x,y=y,z=z,w=w} end
        ''')
        h.load_class('ScrollItem', {'Set'})
        h.load_class('RecycleScrollView', {'UpdateCell'})
        h.load_class('UIPagination', {'OnPaginationItemClick'})
        h.load_class('UIPaginationItem', {'OnClickBtn', 'SetPageNumber', 'SetClickHandler'})
        h.lua.execute('''
            local cell=_ScrollItem
            local entity={UITransformComponent={}}
            function entity:SetEnable(value) self.Enable=value end
            cell:Set(3,1,entity)
            local scroll=_RecycleScrollView
            scroll.TotalCount=2
            local updates=0
            scroll.onUpdateCell=function(index,target)
                assert(index==2 and target==entity)
                updates=updates+1
            end
            scroll:UpdateCell(cell,Vector2(11,22),2)
            assert(cell.RealIndex==3 and cell.CurrentIndex==2 and entity.Enable and updates==1)
            assert(entity.UITransformComponent.anchoredPosition.x==11)
            scroll:UpdateCell(cell,Vector2(33,44),3)
            assert(not entity.Enable and updates==1 and cell.CurrentIndex==3)
            assert(entity.UITransformComponent.anchoredPosition.y==44)
            local pagination=_UIPagination
            local page=0
            pagination.SendItemClickedEvent=function(_,value) page=value end
            local item=_UIPaginationItem
            item:SetClickHandler(1,function(pageNumber) pagination:OnPaginationItemClick(pageNumber) end)
            item:SetPageNumber(7)
            item:OnClickBtn()
            assert(page==7 and item.Index==1)
            item.ClickHandler=nil
            item:SetPageNumber(8)
            item:OnClickBtn()
            assert(page==7)
        ''')
        widgets=ROOT / 'RootDesk/MyDesk/Shared/UIShell/Widgets'
        self.assertIn('UpdateCell(ScrollItem cell,', (widgets / 'RecycleScrollView.mlua').read_text(encoding='utf-8'))
        self.assertIn('OnPaginationItemClick(integer pageNumber)', (widgets / 'UIPagination.mlua').read_text(encoding='utf-8'))
        # 2026-09-27 dependency-cycle plan E2: the item receives a click handler and never names its parent type.
        self.assertNotIn('UIPagination ', (widgets / 'UIPaginationItem.mlua').read_text(encoding='utf-8'))
        self.assertIn('SetClickHandler(index, function(pageNumber)', (widgets / 'UICenteredPagination.mlua').read_text(encoding='utf-8'))


class MethodIndentationRegression(unittest.TestCase):
    def test_mixed_declaration_indent_preserves_nested_bodies_and_current_equipment_projection(self):
        source = ('@Logic\nscript Example extends Logic\n'
                  '\tmethod integer First(integer value)\n'
                  '\t\tif value > 0 then\n\t\t\treturn value\n\t\tend\n'
                  '\t\treturn -1\n\tend\n'
                  '\t\t@ExecSpace("ServerOnly")\n'
                  '\t\tmethod integer Second()\n\t\t\treturn 2\n\t\tend\n'
                  '    method integer Third(integer a,\n        integer b)\n        return 3\n    end\nend\n')
        methods = list(method_bodies(source))
        self.assertEqual(['First', 'Second', 'Third'], [row[0] for row in methods])
        self.assertEqual(['a', 'b'], [p.strip().split()[-1] for p in methods[2][1].split(',')])
        lua = LuaRuntime()
        first = lua.eval('function(value)\n' + methods[0][2] + '\nend')
        self.assertEqual(7, first(7))
        self.assertEqual(-1, first(0))
        for _, _, body in methods[1:]:
            self.assertIn(lua.execute(body), (2, 3))
        harness = create_harness()
        catalog = harness.load_class('EquipmentCatalogLogic')
        self.assertIsNotNone(catalog.BuildInventoryItem)
        self.assertIsNotNone(catalog.ProjectCurrentItem)
        self.assertIsNone(catalog.ProjectCurrentItem(catalog, None))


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
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('UIViewportLayoutLogic', {'CoverInitialLoadingLayout',
            'AdvanceInitialLoadingLayout', 'StopLoadingLayout'})
        self.lua = self.h.lua
        self.lua.execute('''
            _BGMStateLogic={SetLoadingMode=function()end}
            function DataRef(id) return {DataId=id} end
            function Vector2(x,y) return {x=x,y=y} end
            PreloadResultStatus={Success=1,Failure=2}
            _UILogic={ScreenWidth=960,ScreenHeight=540}
            loads={}
            _ResourceService={PreloadAsync=function(self,ids,done)
                table.insert(loads,{ids=ids,done=done})
            end}
            _UITransitionStatusLogic={SetBusy=function() end,IsBusy=function() return false end,SetCoverSettling=function() end}
            -- Layout traversal is unrelated to image-tier selection; keep its boundary explicit.
            _UIViewportLayoutLogic.RefreshLayout=function() end
            _UIViewportLayoutLogic.FitLoadingChrome=function() end
            _PresentationCopyCatalogLogic={Text=function(self,key) return key end}
            _PresentationAssetCatalogLogic={GetRuid=function(_,key)
                assert(key=='UI.LOADING.CHROME');return 'chrome' end}
            a=_IllustratedLoadingLogic
            a.Themes={FOREST={ruid='original',phoneRuid='phone',tabletRuid='tablet',nameKey='forest'}}
            a.TipPools={FOREST={'forest-tip'},COMMON={'common-tip'}}
            a.Artwork={Enable=true,ImageRUID=DataRef('old')}
            a.Canvas={};a.Root={};a.Caption={};a.Tip={};a.Percent={};a.BarTransform={}
            a.Bar={ImageRUID=DataRef('test-loading-bar'),Entity={Enable=true}}
            -- Native startup-overlay components are separate from the artwork under test.
            a.StartupBlackout={Enable=false};a.StartupBlackoutCanvas={GroupAlpha=0}
            a.StartupBlackout.UITransformComponent={}
            a.StartupBlackout.Parent={Children={ToTable=function() return {a.Root,a.StartupBlackout} end}}
            a.Root.CanvasGroupComponent=a.Canvas
            a.Root.UITransformComponent={UIScale='1,1,1',anchoredPosition='0,0'}
            a.StartupBlackout.CanvasGroupComponent=a.StartupBlackoutCanvas
            a.Artwork.Entity={UITransformComponent={RectSize='1920,1080',anchoredPosition='0,0'}}
            _UIViewportLayoutLogic.LoadingRoot=a.Root
            _UIViewportLayoutLogic.StartupBlackout=a.StartupBlackout
            _UIViewportLayoutLogic.LoadingArtwork=a.Artwork.Entity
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

    def test_new_loading_ticket_resets_previous_progress(self):
        self.lua.execute('''
            begin(960,540)
            a:SetProgress(1)
            a:Cancel('DONE')
            a:Begin('MANUAL','FOREST','next-ticket')
            assert(a.Progress==0 and a.Percent.Text=='0%' and not a.Bar.Entity.Enable)
            a:SetProgress(0.4);a:SetProgress(0.2)
            assert(a.Progress==0.4,'one ticket still cannot move backwards')
            a:Begin('AUTO','FOREST','superseding-ticket')
            assert(a.Progress==0 and a.Percent.Text=='0%' and not a.Bar.Entity.Enable)
            assert(a.VisibleElapsed==0 and a.Elapsed==0)
        ''')

    def test_progress_does_not_rebound_after_a_later_lower_update(self):
        self.lua.execute('''
            a.Mode='STARTUP';a.Progress=0
            a:SetProgress(0.99);a:SetProgress(0.96)
            assert(a.Progress==0.99 and a.Percent.Text=='99%')
            a:SetProgress(1);a:SetProgress(0.98)
            assert(a.Progress==1 and a.Percent.Text=='100%')
        ''')

    def test_loading_artwork_fill_never_publishes_uncorrected_intermediate_value(self):
        self.lua.execute('''
            a.Mode='STARTUP';a.Progress=0
            local writes,lookups={},{}
            local fill=0
            a.Bar=setmetatable({ImageRUID=DataRef('chrome'),Entity={Enable=true}}, {
                __index=function(_,key) if key=='FillAmount' then return fill end end,
                __newindex=function(_,key,value)
                    assert(key=='FillAmount');fill=value;table.insert(writes,value)
                end})
            _PresentationAssetCatalogLogic.GetRuid=function(_,key)
                assert(key=='UI.LOADING.CHROME');table.insert(lookups,fill);return 'chrome'
            end
            for _,ratio in ipairs({0.95,0.99,1}) do
                writes={};a:SetProgress(ratio)
                assert(#writes==1,'renderer saw '..#writes..' fills for one update')
                assert(math.abs(fill-(100+1972*ratio)/2172)<1e-12)
                assert(math.abs((fill*2172-100)/1972-ratio)<1e-12)
            end
            assert(lookups[1]==0,'asset lookup exposed a near-complete intermediate bar')
            writes={};a:SetProgress(0.95)
            assert(#writes==1 and a.Progress==1 and a.Percent.Text=='100%')
            a.Bar.ImageRUID=DataRef('other');writes={};a:SetProgress(1)
            assert(#writes==1 and fill==1,'other artwork retains its normal fill')
        ''')

    def test_startup_stays_at_99_until_final_layout_is_ready(self):
        self.lua.execute('''
            a.Mode='STARTUP';a.Elapsed=3.99;a.VisibleElapsed=3.99;a.Progress=0.95
            a.AssetsReady=true;a.ContentReady=true;a.UIWarmReady=true
            a.TickStartupWarmup=function()end;a.TickArtworkResolution=function()end
            local ready=false
            _UILargeScreenLayoutLogic={FreezeSessionLayout=function()return ready end}
            _UIViewportLayoutLogic.InitialLayoutPending=false
            a:OnUpdate(0.02)
            assert(a.Progress==0.99 and not a.Revealing)
            ready=true;a:OnUpdate(0.02)
            assert(a.Progress==1 and a.Revealing)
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

    def test_initial_layout_state_has_one_owner_and_keeps_reveal_cancel_and_timeout_guards(self):
        self.lua.execute('''
            local layout=_UIViewportLayoutLogic
            begin(960,540)
            assert(layout.LoadingLayoutActive and layout.InitialLayoutPending)
            assert(a.StartupBlackout.Enable and a.StartupBlackoutCanvas.GroupAlpha==1 and a.Canvas.GroupAlpha==0)
            assert(a._T.initialLayoutPending==nil and a._T.initialLayoutKey==nil)
            assert(not layout:AdvanceInitialLoadingLayout(0.6,false,false,0.4))
            assert(not layout:AdvanceInitialLoadingLayout(0.6,true,true,0.4))
            assert(not layout:AdvanceInitialLoadingLayout(0.6,true,false,0.39))
            layout.SettlePasses=1
            assert(not layout:AdvanceInitialLoadingLayout(0.6,true,false,0.4))
            layout.SettlePasses=0
            assert(layout:AdvanceInitialLoadingLayout(0.1,true,false,0.4))
            assert(not layout.InitialLayoutPending and a.Canvas.GroupAlpha==1 and not a.StartupBlackout.Enable)
            layout:CoverInitialLoadingLayout()
            assert(not layout:AdvanceInitialLoadingLayout(0.6,true,false,0.4))
            layout.ViewportKey='changed'
            assert(not layout:AdvanceInitialLoadingLayout(0.6,true,false,0.4))
            assert(not layout:AdvanceInitialLoadingLayout(0.49,true,false,0.4))
            assert(layout:AdvanceInitialLoadingLayout(0.01,true,false,0.4))
            a.TickStartupWarmup=function()end;a.TickArtworkResolution=function()end
            a.AssetsReady=true;a.ContentReady=true;a.VisibleElapsed=4;a.ResolutionStable=0.4
            a:OnUpdate(0.01)
            assert(a.Revealing and not layout.LoadingLayoutActive and not layout.InitialLayoutPending)
            a:Cancel('TEST')
            assert(a.Mode=='' and not a.Root.Enable and not layout.LoadingLayoutActive)
            begin(960,540);a.Elapsed=29.9
            a:OnUpdate(0.2)
            assert(a.Mode=='' and not a.StartupBlackout.Enable and not layout.InitialLayoutPending)
            begin(960,540);a:Cancel('NAVIGATION')
            assert(not layout.LoadingLayoutActive and not layout.InitialLayoutPending)
        ''')
        source=(ROOT/'RootDesk/MyDesk/Shared/UIShell/Screen/UIViewportLayoutLogic.mlua').read_text(encoding='utf-8')
        self.assertNotIn('_IllustratedLoadingLogic',source)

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
            -- Existing geometry fixtures model the mobile safe-area coordinate basis.
            Environment={IsMobilePlatform=function()return true end}
            -- Runtime code reads the platform through _ApplicationService; follow each test's Environment.
            _ApplicationService=setmetatable({},{__index=function(_,key)
                return function(_,...) return Environment[key](...) end end})
            AlignmentType={Center=0}
            function near(actual,expected) assert(math.abs(actual-expected)<0.000001,
                tostring(actual)..' ~= '..tostring(expected)) end
            function entity(parent,x,y,w,h,sx,sy,px,py,ax,ay)
                return {Parent=parent,UITransformComponent={anchoredPosition=Vector2(x,y),
                    RectSize=Vector2(w,h),UIScale=Vector3(sx,sy,1),Pivot=Vector2(px,py),
                    AnchorsMin=Vector2(ax,ay),AnchorsMax=Vector2(ax,ay)},
                    GetChildByName=function() return nil end}
            end
        ''')

    def test_tall_home_grows_the_body_panel_and_keeps_header_and_dock_gaps_equal(self):
        # Authored HeadquartersUI geometry (window coordinates): the white body touched the header
        # (top 420 vs header bottom 414) while it sat 18 above the dock. Every height keeps both gaps 18.
        self.lua.execute('''
            local viewport=_UIViewportLayoutLogic
            log=function() end
            local function node(id,y,h,kids)
                local e={Id=id,UITransformComponent={anchoredPosition=Vector2(0,y),RectSize=Vector2(100,h)},Kids=kids or {}}
                e.GetChildByName=function(self,name) return self.Kids[name] end
                return e
            end
            local divider=node('divider',-58,3)
            local facility=node('facility',84.58993,616,{Divider=divider})
            local league=node('league',8.043165,776)
            local dock=node('dock',-468,144)
            local alliance=node('alliance',219.330933,97.59712)
            local home=node('home',-21,1080,{Dock=dock,LeaguePanel=league,FacilityPanel=facility,AllianceButton=alliance})
            local content=node('content',21,798,{HOME=home})
            local support=node('support',-45.2805748,97.59712)
            local objectives=node('objectives',-468,120)
            viewport.HomeWindow=node('window',0,1080,{ContentRoot=content,SupportButton=support,ObjectivesButton=objectives})
            viewport.HomeHeaderHeight=126
            local function top(e,base) local t=e.UITransformComponent return base+t.anchoredPosition.y+t.RectSize.y/2 end
            local function bottom(e,base) local t=e.UITransformComponent return base+t.anchoredPosition.y-t.RectSize.y/2 end
            for pass=1,2 do
                for _,extra in ipairs({0,359,120}) do
                    viewport:StretchHomeHeight(extra)
                    local half=(1080+extra)/2
                    local c=content.UITransformComponent.anchoredPosition.y
                    local h=c+home.UITransformComponent.anchoredPosition.y
                    near((half-126)-top(content,0),18)
                    near(bottom(content,0)-top(dock,h),18)
                    near(bottom(dock,h),-half+(-468-72+540))
                    -- Home itself stays a full-height frame centred on the window.
                    near(h,0);near(home.UITransformComponent.RectSize.y,1080+extra)
                    -- Inner panels keep their authored inset from the body's top and bottom edges.
                    near(top(content,0)-top(league,h),420-(8.043165+388))
                    near(bottom(league,h)-bottom(content,0),(8.043165-388)-(-378))
                    near(top(facility,h)-top(alliance,h),(84.58993+308)-(219.330933+97.59712/2))
                    near(top(facility,h)-(h+facility.UITransformComponent.anchoredPosition.y+divider.UITransformComponent.anchoredPosition.y),
                        (84.58993+308)-(84.58993-58))
                    near(top(support,0),half-540+(-45.2805748+97.59712/2)-24)
                    near(objectives.UITransformComponent.anchoredPosition.y,-468-extra/2)
                end
            end
        ''')

    def test_tall_shop_window_grows_its_list_and_pins_the_pager_row_to_the_bottom(self):
        self.lua.execute('''
            local layout=_UILargeScreenLayoutLogic
            local function row(id,y,h)
                return {Id=id,UITransformComponent={anchoredPosition=Vector2(-900,y),RectSize=Vector2(1800,h),Pivot=Vector2(0,1)}}
            end
            local inner=row('inner',-248,688)
            local bottomBar=row('bottom',-960,120)
            local owner={GetChildByName=function(_,name) return ({InnerFill=inner,BottomBar=bottomBar})[name] end}
            for _,extra in ipairs({360,0,96}) do
                layout:StretchWindowRows(owner,{grow='InnerFill',bottom='BottomBar'},extra)
                near(inner.UITransformComponent.RectSize.y,688+extra)
                near(inner.UITransformComponent.anchoredPosition.y,-248)
                near(bottomBar.UITransformComponent.anchoredPosition.y,-960-extra)
                -- The gap between the list's bottom edge and the pager row never changes.
                near((-248-(688+extra))-(-960-extra),-248-688+960)
            end
        ''')

    def test_pc_uses_full_ui_viewport_at_multiple_physical_resolutions_while_mobile_keeps_top_and_side_insets(self):
        self.lua.execute('''
            local viewport=_UIViewportLayoutLogic
            local parent=entity(nil,0,0,1860,1040,1,1,.5,.5,.5,.5)
            viewport.Background=entity(parent,0,0,1920,1080,1,1,.5,.5,.5,.5)
            viewport.HomeWindow=entity(parent,0,0,1920,1080,1,1,.5,.5,.5,.5)
            viewport.HomeHeader=nil
            local mobile=false
            Environment={IsMobilePlatform=function()return mobile end}
            _UILogic={ScreenWidth=1920,ScreenHeight=1080,ScreenToLocalUIPosition=function(self,p,basis)
                return Vector2((p.x/self.ScreenWidth-.5)*1920,(p.y/self.ScreenHeight-.5)*1080) end}
            for _,physical in ipairs({{1920,1080},{1280,720},{3840,2160}}) do
                _UILogic.ScreenWidth=physical[1];_UILogic.ScreenHeight=physical[2]
                local size=viewport:GetSafeSize()
                near(size.x,1920);near(size.y,1080)
                viewport:FitHome()
                near(viewport.HomeWindow.UITransformComponent.UIScale.x,1)
                near(viewport.HomeWindow.UITransformComponent.UIScale.y,1)
            end
            viewport:FreezeLayout()
            near(viewport.FixedMetrics.safeWidth,1920);near(viewport.FixedMetrics.safeHeight,1080)
            parent.UITransformComponent.RectSize=Vector2(900,500)
            near(viewport:GetSafeSize().x,1920)
            viewport.LayoutFrozen=false;mobile=true
            parent.UITransformComponent.RectSize=Vector2(1860,1040)
            near(viewport:GetSafeSize().x,1860);near(viewport:GetSafeSize().y,1040)
            -- 2026-10-16: the physical bottom lies 20 below the safe area (home indicator). By design HOME ignores
            -- that bottom inset: the dock reaches the screen edge and the body takes the height, while the scale
            -- and the top/side edges stay bound to the safe area.
            log=function() end
            local function node(id,y,h,kids)
                local e={Id=id,UITransformComponent={anchoredPosition=Vector2(0,y),RectSize=Vector2(100,h)},Kids=kids or {}}
                e.GetChildByName=function(self,name) return self.Kids[name] end
                return e
            end
            local dock=node('dock',-468,144)
            local button=node('button',-468,156)
            local home=node('home',-21,1080,{Dock=dock,ManagementButton=button})
            local content=node('content',21,798,{HOME=home})
            viewport.HomeWindow.GetChildByName=function(self,name) return name=='ContentRoot' and content or nil end
            viewport:FitHome()
            near(viewport.HomeWindow.UITransformComponent.UIScale.x,1040/1080)
            near(viewport.HomeWindow.UITransformComponent.UIScale.y,1040/1080)
            -- Window centre drops by half the inset; 1060/(1040/1080) = 1100.8 is rounded up to 1101.
            near(viewport.HomeWindow.UITransformComponent.anchoredPosition.y,-10)
            near(viewport.HomeWindow.UITransformComponent.RectSize.y,1101)
            -- Top edge stays on the safe area (520); the bottom edge reaches or passes the screen edge (-540).
            local s=1040/1080
            assert(math.abs(-10+1101*s/2-520)<0.5,'top edge stays on the safe area')
            assert(-10-1101*s/2<=-540,'window bottom reaches the physical bottom')
            -- Dock bar and buttons follow the bottom edge (DOWN rows move by extra/2 = 10.5); heights stay.
            near(dock.UITransformComponent.RectSize.y,144);near(dock.UITransformComponent.anchoredPosition.y,-478.5)
            near(button.UITransformComponent.anchoredPosition.y,-478.5)
            mobile=false;viewport:FitHome()
            near(viewport.HomeWindow.UITransformComponent.anchoredPosition.y,0)
            near(dock.UITransformComponent.anchoredPosition.y,-468)
            mobile=true;viewport:FitHome()
            viewport:FreezeLayout()
            near(viewport.FixedMetrics.safeWidth,1860);near(viewport.FixedMetrics.safeHeight,1040)
        ''')

    def test_league_title_starts_after_the_tier_artwork_on_widened_panels(self):
        # 2026-10-16: on a 1.44x wide HOME the safe-content pass moved/widened the TierBadge frame (20/56 ->
        # 28.8/80.7) while the 56 artwork stayed at its centre; the title kept padding 84 and ran under it.
        self.lua.execute('''
            function RectOffset(l,r,t,b) return {left=l,right=r,top=t,bottom=b} end
            local panel={TextGUIRendererComponent={Padding=RectOffset(84,12,18,0)}}
            local art={UITransformComponent={RectSize=Vector2(56,56)}}
            local badge={UITransformComponent={anchoredPosition=Vector2(20,-10),RectSize=Vector2(56,56),Pivot=Vector2(0,1)},
                GetChildByName=function(_,n) return n=='BRONZE' and art or nil end}
            panel.GetChildByName=function(_,n) return n=='TierBadge' and badge or nil end
            local layout=_UILargeScreenLayoutLogic
            layout:PlaceLeagueTitle(panel)
            local pad=panel.TextGUIRendererComponent.Padding
            assert(pad.left==84 and pad.right==12 and pad.top==18,'authored 16:9 spacing unchanged')
            badge.UITransformComponent.anchoredPosition=Vector2(28.822,-10)
            badge.UITransformComponent.RectSize=Vector2(80.703,56)
            layout:PlaceLeagueTitle(panel)
            pad=panel.TextGUIRendererComponent.Padding
            -- artwork right edge 28.822+40.35+28 = 97.17 -> title from 105, same 8 gap
            assert(pad.left==105 and pad.right==12 and pad.top==18,tostring(pad.left))
        ''')

    def test_home_icon_measures_resolved_native_label(self):
        self.lua.execute('''
            local icon={UITransformComponent={RectSize=Vector2(64,64)}}
            local copy='임무'
            local label={Text='ui.p2.home.objectives',Padding={left=48,right=0},
                GetLocalizedText=function()return copy end,
                GetPreferredWidth=function(_,value)
                    assert(value==copy,'measured locale key instead of visible text')
                    return copy=='임무' and 144 or 192
                end}
            local button={Name='ObjectivesButton',TextGUIRendererComponent=label,
                GetChildByName=function()return icon end}
            _UILargeScreenLayoutLogic:CenterHomeNavigation(button)
            near(icon.UITransformComponent.anchoredPosition.x,-80)
            copy='Missions'
            _UILargeScreenLayoutLogic:CenterHomeNavigation(button)
            near(icon.UITransformComponent.anchoredPosition.x,-104)
        ''')

    def test_dim_repairs_native_anchor_even_when_preset_and_size_look_correct(self):
        self.h.load_class('UIPopupDimLayoutLogic', {'OnBeginPlay','OnUpdate'})
        self.lua.execute('''
            local dim=entity(nil,9,8,7680,4320,1,1,0.5,0.5,0,1)
            dim.EnabledInHierarchy=true
            dim.UITransformComponent.AlignmentOption=AlignmentType.Center
            _EntityService={GetEntityByPath=function()return dim end}
            _UIPopupDimLayoutLogic:OnBeginPlay()
            _UIPopupDimLayoutLogic.Paths={'dim'}
            _UIPopupDimLayoutLogic:OnUpdate(0.2)
            local t=dim.UITransformComponent
            near(t.AnchorsMin.x,0.5);near(t.AnchorsMin.y,0.5)
            near(t.AnchorsMax.x,0.5);near(t.AnchorsMax.y,0.5)
            near(t.anchoredPosition.x,0);near(t.anchoredPosition.y,0)
        ''')

    def test_party_hud_restores_actual_anchors_after_exploration(self):
        self.h.load_class('PartyStatusHudUILogic', {'ApplyExplorationLayout'})
        self.lua.execute('''
            AlignmentType.TopLeft=4
            local parent=entity(nil,0,0,1920,1080,1,1,0.5,0.5,0.5,0.5)
            local party=entity(parent,10,20,1000,200,1,1,0.5,0.5,0.5,0)
            parent.Name='Original';party.Name='Party'
            party.SpriteGUIRendererComponent={Enable=false}
            party.GetChildByName=function()return nil end
            party.UITransformComponent.AlignmentOption=6
            local chip=entity(parent,-20,-40,150,40,1,1,0.5,0.5,1,1)
            chip.UITransformComponent.AlignmentOption=5
            chip.AttachTo=function(self,newParent)self.Parent=newParent end
            local label={Entity={Parent=chip}}
            _UILogic={SetSiblingIndex=function()end}
            local hud=_PartyStatusHudUILogic
            hud.PlayerPartyRoot=party
            hud.MobilityTextPort=function()return label end
            hud:ApplyExplorationLayout(true)
            assert(chip.Parent==party)
            near(chip.UITransformComponent.AnchorsMin.x,0)
            near(chip.UITransformComponent.AnchorsMax.y,1)
            near(party.UITransformComponent.AnchorsMin.x,0)
            near(party.UITransformComponent.AnchorsMax.y,1)
            hud:ApplyExplorationLayout(false)
            assert(chip.Parent==parent)
            near(chip.UITransformComponent.AnchorsMin.x,1)
            near(chip.UITransformComponent.AnchorsMax.y,1)
            near(chip.UITransformComponent.anchoredPosition.x,-20)
            near(party.UITransformComponent.AnchorsMin.x,0.5)
            near(party.UITransformComponent.AnchorsMax.y,0)
            near(party.UITransformComponent.anchoredPosition.y,20)
        ''')

    def test_home_return_preserves_settings_and_status_header_geometry(self):
        self.h.load_class('HeadquartersSettingsSupportLogic', {'LayoutChrome'})
        self.lua.execute('''
            local settings=entity(nil,892,489,88,88,1,1,0.5,0.5,0.5,0.5)
            local status=entity(nil,490,489,156,40,1,1,0.5,0.5,0.5,0.5)
            status.UITransformComponent.Entity=status
            local context={SettingsButton={Entity=settings},
                StateText={Entity=status},CloseButton={Entity={Enable=false}}}
            _HeadquartersSettingsSupportLogic.RegisteredContexts={test=context}
            local published=false
            Environment={IsPublishedPlay=function()return published end}
            for _,screen in ipairs({'HOME','SETTINGS','HOME','HOME'})do
                _HeadquartersSettingsSupportLogic:LayoutChrome('test',screen)
                assert(settings.Enable==(screen=='HOME'))
                near(settings.UITransformComponent.anchoredPosition.x,892)
                near(settings.UITransformComponent.anchoredPosition.y,489)
                near(status.UITransformComponent.anchoredPosition.x,490)
                near(status.UITransformComponent.anchoredPosition.y,489)
            end
            published=true
            _HeadquartersSettingsSupportLogic:LayoutChrome('test','HOME')
            assert(not status.Enable)
        ''')

    def test_home_measurement_resuming_after_freeze_cannot_overwrite_scaled_icon(self):
        self.lua.execute('''
            local icon={UITransformComponent={RectSize=Vector2(64,64),anchoredPosition=Vector2(-100,0)}}
            local label={Text='ui.asset.260',Padding={left=48,right=0},
                GetLocalizedText=function()return '정비하기' end,
                GetPreferredWidth=function()
                    -- Model a yielded native measurement resuming after another layout pass commits.
                    _UIViewportLayoutLogic.LayoutFrozen=true
                    icon.UITransformComponent.anchoredPosition=Vector2(-130,0)
                    return 180
                end}
            local button={Name='ManagementButton',TextGUIRendererComponent=label,
                GetChildByName=function()return icon end}
            _UILargeScreenLayoutLogic:CenterHomeNavigation(button)
            near(icon.UITransformComponent.anchoredPosition.x,-130)
        ''')

    def test_viewport_resize_covers_before_geometry_without_reverse_loading_reference(self):
        self.lua.execute('''
            local layout=_UIViewportLayoutLogic
            local parent=entity(nil,0,0,1920,1080,1,1,0.5,0.5,0.5,0.5)
            for _,name in ipairs({'Background','HomeWindow','LoadingRoot','LoadingBackdrop','LoadingArtwork','StartupBlackout'})do
                layout[name]=entity(parent,0,0,1920,1080,1,1,0.5,0.5,0.5,0.5)
                layout[name].CanvasGroupComponent={GroupAlpha=1}
            end
            parent.Children={ToTable=function()return {layout.LoadingRoot,layout.StartupBlackout}end}
            Environment={IsMobilePlatform=function()return false end}
            _IllustratedLoadingLogic=nil
            local covers=0;local geometry=0
            _UILogic={ScreenWidth=1920,ScreenHeight=1080,
                ScreenToLocalUIPosition=function()return Vector2(0,0)end,
                SetSiblingIndex=function(_,transform)
                    if transform==layout.StartupBlackout.UITransformComponent then covers=covers+1 end
                end}
            layout.FitHome=function()
                geometry=geometry+1
                if layout.LoadingLayoutActive then assert(layout.StartupBlackout.Enable
                    and layout.LoadingRoot.CanvasGroupComponent.GroupAlpha==0)end
            end
            layout.FitDesign=function()end;layout.FitLoadingChrome=function()end;layout.CoverScreen=function()end
            layout.LoadingLayoutActive=true
            layout:RefreshLayout()
            assert(covers==1 and geometry==1 and layout.InitialLayoutPending)
            layout:RefreshLayout();assert(covers==1 and geometry==1)
            _UILogic.ScreenWidth=1600
            layout:RefreshLayout();assert(covers==2 and geometry==2)
            layout:StopLoadingLayout()
            layout.StartupBlackout.Enable=false;layout.LoadingRoot.CanvasGroupComponent.GroupAlpha=0.7
            _UILogic.ScreenWidth=1200;layout:RefreshLayout()
            assert(covers==2 and geometry==3 and not layout.StartupBlackout.Enable)
            assert(layout.LoadingRoot.CanvasGroupComponent.GroupAlpha==0.7)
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
            assert(t.AnchorsMin.x==0.5 and t.AnchorsMin.y==0.5
                and t.AnchorsMax.x==0.5 and t.AnchorsMax.y==0.5,
                'runtime AlignmentOption must update native anchors too')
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
            assert(#calls==1 and calls[1].screen=='LIFECYCLE' and not calls[1].restore,
                'scout shares the full-screen clinic layout rather than restoring a popup')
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
            _SlicedButtonPresentationLogic={RestoreAll=function()mark('restore')end,NormalizeVisible=function()mark('slice')end,
                IsTransitionRetained=function()return false end}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function()return '' end}
            layout.Entries={}
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL'}
            _UISafeContentLayoutLogic={Profiles={},PrepareCurrent=function(self,screen)
                assert(screen=='MANAGEMENT');mark('content') end}
            _MaintenanceDetailLayoutLogic={PrepareDetailGeometry=function() mark('detail') end}
            -- The composition root installs the member-detail geometry port (UIScreenShellPortsLogic).
            layout:RegisterLayoutPort('prepare.MEMBER_DETAIL',function() _MaintenanceDetailLayoutLogic:PrepareDetailGeometry() end)
            layout.PrepareCurrent=function() mark('window') end
            layout.PrepareChrome=function() mark('chrome') end
            layout.CurrentLayoutKey=function() return 'layout-key' end
            layout:PrepareCurrentLayout()
            assert(table.concat(order,',')=='restore,window,content,chrome,detail,slice')
            assert(layout.PollLayoutKey=='layout-key' and layout.ContentLayoutPasses==1)
        ''')

    def test_frozen_session_ignores_resolution_animation_and_home_return_layout(self):
        self.lua.execute('''
            local viewport=_UIViewportLayoutLogic
            viewport.Background={Parent={UITransformComponent={RectSize=Vector2(1600,900)}}}
            _UILogic={ScreenWidth=1600,ScreenHeight=900}
            viewport.ViewportKey='initial';viewport:FreezeLayout()
            viewport.Background.Parent.UITransformComponent.RectSize=Vector2(800,450)
            _UILogic.ScreenWidth=800;_UILogic.ScreenHeight=450
            _UILogic.ScreenToLocalUIPosition=function(_,p)return Vector2(p.x,p.y)end
            local function unexpected()error('layout ran after freeze')end
            viewport.FitHome=unexpected;viewport.CoverScreen=unexpected
            viewport:RefreshLayout();viewport:OnUpdate(1)
            assert(viewport:GetSafeSize().x==1600 and viewport:GetScreenSize().y==900)
            assert(viewport.ViewportKey=='initial')
            local large=_UILargeScreenLayoutLogic
            large.PrepareViewport=unexpected;large.PrepareCurrent=unexpected
            _SlicedButtonPresentationLogic={RestoreAll=unexpected,IsTransitionRetained=function()return false end}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function()return '' end}
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            -- A geometry change while a screen transition runs never reaches the committed layout.
            _UITransitionStatusLogic={IsIdle=function() return false end,IsSwapSettled=function() return false end}
            for i=1,100 do
                large:OnUpdate(1);large:PrepareCurrentLayout();large:PrepareHomeChrome()
                large:CenterHomeNavigation(nil)
                _UISafeContentLayoutLogic:Layout({screen='PRODUCT_HOME'},false)
            end
            assert(large.ContentLayoutPasses==0)
            assert(viewport:GetSafeSize().x==1600 and viewport.ViewportKey=='initial')
        ''')

    def test_settled_viewport_change_recommits_once_and_ignores_transients(self):
        self.lua.execute('''
            local viewport=_UIViewportLayoutLogic
            viewport.Background={Parent={UITransformComponent={RectSize=Vector2(1600,900)}}}
            viewport.HomeWindow={UITransformComponent={UIScale=Vector3(0.8,0.8,1)}}
            viewport.LoadingRoot=nil;viewport.LoadingBackdrop=nil;viewport.LoadingArtwork=nil;viewport.StartupBlackout=nil
            _UILogic={ScreenWidth=1600,ScreenHeight=900,ScreenToLocalUIPosition=function(_,p)return Vector2(p.x,p.y)end}
            viewport.ViewportKey='initial';viewport:FreezeLayout()
            local covers,header=0,nil
            viewport.CoverScreen=function()covers=covers+1 end
            viewport.FitLoadingChrome=function()end
            viewport.PlaceHomeHeader=function(_,scale)header=scale end
            local large=_UILargeScreenLayoutLogic
            large.PrepareCurrent=function()error('home content must keep its committed layout')end
            _UIScreenStateLogic={CurrentScreen='PRODUCT_HOME'}
            _UITransitionStatusLogic={IsIdle=function() return true end,IsSwapSettled=function() return true end}
            _UISafeContentLayoutLogic.Profiles={{screen='PRODUCT_HOME',fixedFactor=1.2},{screen='SHOP',fixedFactor=1.3}}
            -- A one-poll blip (window drag) returns before it settles: nothing is committed.
            local function resize(w,h)viewport.Background.Parent.UITransformComponent.RectSize=Vector2(w,h)
                _UILogic.ScreenWidth=w;_UILogic.ScreenHeight=h end
            resize(800,450);large:OnUpdate(0.3);resize(1600,900)
            for i=1,10 do large:OnUpdate(0.3) end
            assert(viewport.ViewportRevision==0 and covers==0 and viewport.ViewportKey=='initial')
            -- A held change commits exactly once: HOME scales as a block, backgrounds re-cover,
            -- L-screen factors follow the new safe width, HOME content is not re-laid out.
            resize(800,450)
            for i=1,10 do large:OnUpdate(0.3) end
            assert(viewport.ViewportRevision==1, 'revision '..tostring(viewport.ViewportRevision))
            assert(viewport:GetSafeSize().x==800 and viewport:GetScreenSize().y==450)
            assert(viewport.ViewportKey~='initial' and covers==1)
            near(viewport.HomeWindow.UITransformComponent.UIScale.x,0.4);near(header,0.4)
            near(_UISafeContentLayoutLogic.Profiles[1].fixedFactor,1.2)
            -- (800-48)/(1600-48) * fit(1600x900)/fit(800x450) = 752/1552 * 0.8333/0.4167
            near(_UISafeContentLayoutLogic.Profiles[2].fixedFactor,1.3*752/1552*(1600/1920)/(800/1920))
            -- Returning to the committed size restores the factor (no compounding drift).
            resize(1600,900)
            for i=1,10 do large:OnUpdate(0.3) end
            assert(viewport.ViewportRevision==2)
            near(viewport.HomeWindow.UITransformComponent.UIScale.x,0.8)
            near(_UISafeContentLayoutLogic.Profiles[2].fixedFactor,1.3)
            assert(large.ContentLayoutPasses==0)
        ''')

    def test_startup_commit_prepares_hidden_home_before_freezing_and_is_idempotent(self):
        self.lua.execute('''
            local viewport=_UIViewportLayoutLogic
            viewport.Background={Parent={UITransformComponent={RectSize=Vector2(1600,900)}}}
            viewport.HomeWindow={};viewport.ViewportKey='initial';viewport.SettlePasses=0
            _UILogic={ScreenWidth=1600,ScreenHeight=900}
            local large=_UILargeScreenLayoutLogic;large.Entries={}
            local calls={};local function mark(s)table.insert(calls,s)end
            large.PrepareViewport=function()mark('prewarm')end
            viewport.FitHome=function()mark('home')end
            large.PrepareHomeChrome=function()
                mark('chrome')
                assert(large.FreezeInProgress and not large:FreezeSessionLayout(), 'reentrant freeze')
            end
            _UISafeContentLayoutLogic={Profiles={{screen='PRODUCT_HOME',lastFactor=1.2},{screen='SHOP',lastFactor=1.4}},
                PrepareCurrent=function(_,screen)assert(screen=='PRODUCT_HOME');mark('content')end}
            _SlicedButtonPresentationLogic={RestoreAll=function()mark('restore')end,
                FreezeRoot=function(_,root)assert(root==viewport.HomeWindow and not viewport.LayoutFrozen);mark('buttons')end,
                NormalizeVisible=function()assert(viewport.LayoutFrozen);mark('visible')end}
            assert(large:FreezeSessionLayout())
            assert(table.concat(calls,',')=='restore,prewarm,home,content,chrome,buttons,visible')
            assert(_UISafeContentLayoutLogic.Profiles[2].fixedFactor==1.4)
            assert(large:FreezeSessionLayout() and #calls==7)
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
            ImageType={Simple=0,Sliced=1};PreserveSpriteType={AspectOnly=1}
            Color={white={r=1,g=1,b=1,a=1}}
            Environment={IsPublishedPlay=function() return false end}
            _PresentationAssetCatalogLogic={GetRuid=function() return 'default' end,
                FindRuid=function(_,kind,id,role) assert(role=='MAP_BACKDROP');return id=='known' and 'preview' or '' end}
            local bg=_ExpeditionDispatchBackgroundSupportLogic
            local content={SpriteGUIRendererComponent={ImageRUID=DataRef('old')}}
            local artwork={SpriteGUIRendererComponent={ImageRUID=DataRef('empty')}}
            local clip={Enable=false,GetChildByName=function(_,name)assert(name=='Artwork');return artwork end}
            clip.UITransformComponent={}
            _UILogic={SetSiblingIndex=function(_,target,index)assert(target==clip.UITransformComponent and index==1)end}
            _EntityService={GetEntityByPath=function(_,path)assert(string.find(path,'BackgroundClip',1,true));return clip end}
            bg.ContentEntity=content
            bg:ApplyDungeonSelectionBackground('known')
            assert(artwork.SpriteGUIRendererComponent.ImageRUID.DataId=='preview' and clip.Enable)
            assert(content.SpriteGUIRendererComponent.ImageRUID.DataId=='old')
            assert(bg.DispatchBackgroundCaptured and bg.OriginalContentImageRuid=='default')
            bg:RestoreDefaultBackground()
            assert(content.SpriteGUIRendererComponent.ImageRUID.DataId=='default' and not bg.DispatchBackgroundCaptured and not clip.Enable)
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
        # The view passes the selected row's backdrop id (a tower row borrows its floor arena), never itself.
        self.assertIn('ApplyDungeonSelectionBackground(backdropId)', view)
        self.assertNotIn('ApplyDungeonSelectionBackground(self)', view)


if __name__ == '__main__':
    unittest.main(verbosity=2)
