"""Member detail must never leave the management screen blank without its close button (2026-10-15).

Release report: after opening a member's detail and pressing the growth-policy tab, the screen sometimes went
white with no close button, only on the first visit after launch. The blank state is the management root with
the gallery, the member window (header + close) and its dim all switched off. Three paths produced it:
- a gallery pass that failed left `Rendering` set, so every later gallery render only queued behind it;
- a gallery pass still in flight swallowed the member window's own render;
- a detail tab press outside the open member window retargeted the management screen to a detail-only page.
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class MaintenanceDetailBlankRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('MaintenanceDetailLayoutLogic', {'Render', 'RenderGalleryPass', 'SelectDetailTab', 'RestoreDetailTab'})
        self.lua.execute('''
            function node(name)
                return {Name=name,Enable=false,CanvasGroupComponent={Interactable=true},UITransformComponent={},TextGUIRendererComponent={}}
            end
            nodes={}
            function control(path) if not nodes[path] then nodes[path]=node(path) end return nodes[path] end
            currentTab='CHARACTER'; detailRenders=0; passes=0; failPass=false; growthRenders=0
            view={GetCurrentTab=function() return currentTab end, SetCurrentTab=function(t) currentTab=t end,
                GetPolicyEditorMode=function() return 'PRESET' end, HideSkillTooltip=function() end,
                GetTemp=function() return {maintenanceLoading=false} end, Render=function() growthRenders=growthRenders+1 end,
                GrowthTab=node('GrowthTab'), CharacterTab=node('CharacterTab'),
                GetCharacterIds=function() return {'a','b','c','d'} end}
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end,
                FormatLegacy=function(_,_,args) return args[1]..' / '..args[2] end}
            _CharacterDetailUILogic={Snapshot={rosterCapacity=15}}
            _UIScreenStateLogic={CurrentScreen='MANAGEMENT'}
            _UIMotionLogic={RevealTabContent=function() end}
            covered={}
            _UIViewportLayoutLogic={CoverScreen=function(_,target,bleed) covered[#covered+1]={target=target,bleed=bleed} end}
            g=_MaintenanceDetailLayoutLogic
            g._T={}; g.Mode='GALLERY'; g.DetailTab='OVERVIEW'
            g.GetContext=function() return view end
            g.Control=function(_,path) return control(path) end
            g.RenderDetail=function() detailRenders=detailRenders+1 end
            g.RenderGalleryPass=function()
                passes=passes+1
                if failPass then error('portrait nil') end
            end
        ''')

    def test_failed_gallery_pass_does_not_block_every_later_render(self):
        self.lua.execute('''
            failPass=true
            g:Render()
            assert(g.Rendering==false,'flag released after a failed pass')
            assert(#security_error_logs==1 and string.find(security_error_logs[1],'GALLERY_RENDER_FAILED'))
            failPass=false
            g:Render()
            assert(passes==2 and g._T.galleryRenderPending==false,'the next render runs instead of queueing')
            assert(control('Gallery').Enable==true)
        ''')

    def test_open_member_window_renders_even_while_a_gallery_pass_is_in_flight(self):
        self.lua.execute('''
            g.Rendering=true; g.Mode='DETAIL'; _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
            g:Render()
            assert(detailRenders==1,'member window rendered')
            -- The roster header beneath the dim keeps its count even when no gallery pass ran (2026-10-17).
            assert(control('Gallery/Count/Label').TextGUIRendererComponent.Text=='4 / 15')
            assert(control('MemberChrome').Enable==true and control('DetailDim').Enable==true,'close button row stays')
            -- The dim shades the physical screen (wide screens, mobile notch strips), not just the 1920 window.
            assert(#covered==1 and covered[1].target==control('DetailDim') and covered[1].bleed==64)
            assert(passes==0)
        ''')

    def test_detail_tab_press_outside_the_member_window_is_ignored(self):
        self.lua.execute('''
            -- Gallery still on screen (window closed or never opened).
            g:SelectDetailTab('GROWTH')
            assert(g.DetailTab=='OVERVIEW' and currentTab=='CHARACTER' and growthRenders==0)
            -- Detail mode left over while another screen owns presentation.
            g.Mode='DETAIL'; _UIScreenStateLogic.CurrentScreen='MANAGEMENT'
            g:SelectDetailTab('GROWTH')
            assert(g.DetailTab=='OVERVIEW' and currentTab=='CHARACTER')
            -- The open member window switches normally.
            _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
            g:SelectDetailTab('GROWTH')
            assert(g.DetailTab=='GROWTH' and currentTab=='GROWTH' and growthRenders==1)
        ''')

    def test_member_window_order_is_replayed_after_its_panels_first_draw(self):
        # 2026-10-16: on the first open after launch the content panel drew under DetailDim with only the title
        # row above it, although the reported sibling indices were right. The same order applied on a later frame
        # (as every second open does) draws correctly, so the shell replays it for a few frames after opening.
        self.h.load_class('MaintenanceDetailLayoutLogic', {'OnUpdate'})
        self.lua.execute('''
            applied=0; infoLogs={}
            function log(message) table.insert(infoLogs, tostring(message)) end
            g.ApplyShellOrder=function(_, window) applied=applied+1; assert(window==control('Window')) end
            control('Gallery').Parent=control('Window')
            g.Mode='DETAIL'; _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
            g._T.shellOrderFrames=3
            for _=1,5 do g:OnUpdate(0.016) end
            assert(applied==3 and g._T.shellOrderFrames==0, 'replayed on the three frames after opening, then stops')
            assert(#infoLogs==1 and string.find(infoLogs[1],'DETAIL_ORDER_REPLAYED'))
            -- Closed before the replay ran: the gallery order is left alone.
            applied=0; g._T.shellOrderFrames=3; _UIScreenStateLogic.CurrentScreen='MANAGEMENT'
            for _=1,4 do g:OnUpdate(0.016) end
            assert(applied==0 and g._T.shellOrderFrames==0)
        ''')
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/MaintenanceDetailLayoutLogic.mlua').read_text(encoding='utf-8')
        prepare = source[source.index('method void PrepareShell'):source.index('method void ApplyShellOrder')]
        self.assertIn('self:ApplyShellOrder(window)', prepare)
        self.assertIn('self._T.shellOrderFrames = detail and 3 or 0', prepare)

    def test_detail_tab_fades_only_the_content_on_its_card(self):
        # 2026-10-16: fading the whole tab body showed the black member dim through the card, so every tab switch
        # (and closing appearance back to the member window) flashed dark and rose 18 px.
        self.lua.execute('''
            local function child(name, enable) local c=node(name); c.Enable=enable; return c end
            local kids={child('Surface',true), child('PolicyPanel',true), child('Content',false), child('Primary0',true)}
            view.GrowthTab.Enable=true
            view.GrowthTab.Children={ToTable=function() return kids end}
            played={}
            _UIMotionLogic={RevealTabContent=function() error('whole body faded') end,
                PlayTuned=function(_, target, preset, overrides)
                    played[#played+1]=target.Name..':'..preset..':'..tostring(overrides.channels) end}
            g.Mode='DETAIL'; _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
            g:SelectDetailTab('GROWTH')
            assert(table.concat(played,',')=='PolicyPanel:TAB_CONTENT_IN:ALPHA,Primary0:TAB_CONTENT_IN:ALPHA',
                table.concat(played,','))
            -- Returning from appearance restores the page without a tab entrance.
            played={}
            g:RestoreDetailTab('GROWTH')
            assert(#played==0 and g.DetailTab=='GROWTH' and growthRenders==2)
        ''')
        adapters = (ROOT / 'RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenHistoryExpeditionAdaptersLogic.mlua').read_text(encoding='utf-8')
        self.assertIn('_MaintenanceDetailLayoutLogic:RestoreDetailTab(state.tab)', adapters)

    def test_management_tab_switch_keeps_the_open_member_window(self):
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua').read_text(encoding='utf-8')
        self.assertIn('if tab ~= "CHARACTER" and tab ~= "INSTRUCTOR" and _UIScreenStateLogic.CurrentScreen ~= "MEMBER_DETAIL" then\n'
                      '\t\t\t_MaintenanceDetailLayoutLogic:HideGalleryShell()', source)


if __name__ == '__main__':
    unittest.main()
