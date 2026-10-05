"""Help overlay walks a screen's visible features one step per tap (2026-10-03), framing grouped targets."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class HelpOverlaySteps(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HelpOverlayLogic', {'Open', 'Advance', 'ShowStep', 'Close', 'TargetRect', 'LayoutCallouts',
                                               'SetRect', 'OverlapArea'})
        self.lua = self.h.lua
        self.lua.execute('''
            o=_HelpOverlayLogic
            o._T={}
            Vector2=function(x,y) return {x=x,y=y} end
            function ent(name, rect, visible)
                local e={name=name,Enable=true,EnabledInHierarchy=visible~=false,VisibleInHierarchy=true,
                    rect=rect,children={},UITransformComponent={RectSize={x=10,y=10},anchoredPosition={x=0,y=0}}}
                function e:GetChildByName(n) return self.children[n] end
                return e
            end
            function child(parent, name, w, h)
                local c=ent(name)
                if w then c.UITransformComponent.RectSize={x=w,y=h} end
                c.TextGUIRendererComponent={Text=''}
                parent.children[name]=c
                return c
            end
            root=ent('OverlayRoot')
            slot=child(root,'Callout1')
            for _,edge in ipairs({'Top','Bottom','Left','Right'}) do child(slot,edge) end
            label=child(slot,'Label',640,240)
            for _,n in ipairs({'Title','Body','Page','Next'}) do child(label,n) end
            o.OverlayRoot=root
            o.CloseHint={Text=''}
            o.HelpButton=nil;o.DimButton=nil
            o.OpenScreen='';o.Steps={};o.StepIndex=0
            targets={
                ['/a']=ent('a',{minX=-500,maxX=-300,minY=100,maxY=200}),
                ['/b']=ent('b',{minX=-500,maxX=-300,minY=-200,maxY=-100}),
                ['/c']=ent('c',{minX=200,maxX=400,minY=0,maxY=50}),
                ['/hidden']=ent('hidden',{minX=0,maxX=10,minY=0,maxY=10},false)}
            o.Screens={DUNGEON_EXPEDITION={anchors={},nativeButtonPath='',callouts={
                {targetPath='/a|/b',titleKey='grade.t',bodyKey='grade.b'},
                {targetPath='/hidden',titleKey='members.t',bodyKey='members.b'},
                {targetPath='/c',titleKey='mutation.t',bodyKey='mutation.b'}}}}
            function o:LocalRect(e, space)
                if e==root then return {minX=-960,maxX=960,minY=-540,maxY=540} end
                local r=e.rect
                return {minX=r.minX,maxX=r.maxX,minY=r.minY,maxY=r.maxY}
            end
            _EntityService={GetEntityByPath=function(_,p) return targets[p] end}
            _UIScreenStateLogic={CurrentScreen='DUNGEON_EXPEDITION'}
            _OnboardingPresentationGateLogic={IsScreenSettled=function() return true end}
            _FeatureIntroCardLogic={IsOpen=function() return false end}
            _UIViewportLayoutLogic={CoverScreen=function() end}
            _UIPresentationMotionLogic={Play=function() end}
            _PresentationCopyCatalogLogic={Text=function(_,k) return k end}
        ''')

    def test_each_tap_shows_the_next_visible_step_and_the_last_tap_closes(self):
        self.lua.execute('''
            o:Open()
            assert(o.OpenScreen=='DUNGEON_EXPEDITION' and #o.Steps==2,'hidden targets are not steps')
            assert(label.children.Title.TextGUIRendererComponent.Text=='grade.t','step 1 text')
            assert(label.children.Page.TextGUIRendererComponent.Text=='1 / 2','page count')
            assert(label.children.Next.TextGUIRendererComponent.Text=='ui.p2.common.help.next','next cue')
            assert(o.CloseHint.Text=='ui.p2.common.help.next_hint','tap hint')
            o:Advance()
            assert(label.children.Title.TextGUIRendererComponent.Text=='mutation.t','step 2 text')
            assert(label.children.Page.TextGUIRendererComponent.Text=='2 / 2','page count')
            assert(label.children.Next.TextGUIRendererComponent.Text=='ui.p2.common.help.done','last step: close cue')
            assert(o.CloseHint.Text=='ui.p2.common.help.close_hint','last step: close hint')
            o:Advance()
            assert(o.OpenScreen=='' and not root.Enable,'tap on the last step closes')
        ''')

    def test_grouped_target_frames_the_union_of_its_visible_parts(self):
        self.lua.execute('''
            local r=o:TargetRect('/a|/b|/hidden')
            assert(r.minX==-500 and r.maxX==-300 and r.minY==-200 and r.maxY==200,'union of /a and /b only')
            assert(o:TargetRect('/hidden')==nil,'nothing visible')
        ''')

    def test_no_visible_step_keeps_the_film_closed(self):
        self.lua.execute('''
            o.Screens.DUNGEON_EXPEDITION.callouts={{targetPath='/hidden',titleKey='x',bodyKey='y'}}
            o:Open()
            assert(o.OpenScreen=='' and not root.Enable,'no empty film')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
