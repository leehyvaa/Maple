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
        self.h.load_class('MaintenanceDetailLayoutLogic', {'Render', 'RenderGalleryPass', 'SelectDetailTab'})
        self.lua.execute('''
            function node(name)
                return {Name=name,Enable=false,CanvasGroupComponent={Interactable=true},UITransformComponent={}}
            end
            nodes={}
            function control(path) if not nodes[path] then nodes[path]=node(path) end return nodes[path] end
            currentTab='CHARACTER'; detailRenders=0; passes=0; failPass=false; growthRenders=0
            view={GetCurrentTab=function() return currentTab end, SetCurrentTab=function(t) currentTab=t end,
                GetPolicyEditorMode=function() return 'PRESET' end, HideSkillTooltip=function() end,
                GetTemp=function() return {maintenanceLoading=false} end, Render=function() growthRenders=growthRenders+1 end,
                GrowthTab=node('GrowthTab'), CharacterTab=node('CharacterTab')}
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

    def test_management_tab_switch_keeps_the_open_member_window(self):
        source = (ROOT / 'RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua').read_text(encoding='utf-8')
        self.assertIn('if tab ~= "CHARACTER" and tab ~= "INSTRUCTOR" and _UIScreenStateLogic.CurrentScreen ~= "MEMBER_DETAIL" then\n'
                      '\t\t\t_MaintenanceDetailLayoutLogic:HideGalleryShell()', source)


if __name__ == '__main__':
    unittest.main()
