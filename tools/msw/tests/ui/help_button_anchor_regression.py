"""Help button anchor rect comes from the transform chain, not a stale GetWorldCorners (native doubles)."""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class HelpButtonAnchor(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('HelpOverlayLogic', {'ChainCorners', 'LocalRect', 'SpaceSize', 'ShouldShowButton',
                                               'ScreenAlpha', 'PositionButton', 'OnUpdate'})
        self.lua = self.h.lua
        self.lua.execute('''
            o=_HelpOverlayLogic
            Vector2=function(x,y) return {x=x,y=y} end
            Vector3=function(x,y,z) return {x=x,y=y,z=z} end
            function node(parent,t)
                t.UIScale=t.UIScale or {x=1,y=1,z=1}
                t.anchoredPosition=t.anchoredPosition or {x=0,y=0}
                t.Pivot=t.Pivot or {x=.5,y=.5}
                t.AnchorsMin=t.AnchorsMin or {x=.5,y=.5}
                t.AnchorsMax=t.AnchorsMax or t.AnchorsMin
                -- Stale engine corners: the pre-move authored rect.
                function t:GetWorldCorners() return {{x=999,y=999},{x=999,y=999},{x=999,y=999},{x=999,y=999}} end
                function t:ToWorldPoint(p) return {x=p.x,y=p.y,z=0} end
                function t:ToLocalPoint(p) return {x=p.x,y=p.y,z=0} end
                return {Parent=parent,UITransformComponent=t}
            end
            group=node(nil,{RectSize={x=1920,y=1080},AnchorsMin={x=0,y=0},AnchorsMax={x=1,y=1}})
            group.UIGroupComponent={}
            -- Nested stretch root reporting its 100x100 authoring size.
            screen=node(group,{RectSize={x=100,y=100},AnchorsMin={x=0,y=0},AnchorsMax={x=1,y=1}})
            window=node(screen,{RectSize={x=1640,y=900},anchoredPosition={x=10,y=0},UIScale={x=.8,y=.8,z=1}})
            -- L chrome re-anchors the back button to the window centre and counter-scales it.
            back=node(window,{RectSize={x=88,y=88},anchoredPosition={x=(-960+72-10)/.8,y=(540-60)/.8},UIScale={x=1.25,y=1.25,z=1}})
        ''')

    def test_rect_follows_reanchored_back_button_not_stale_corners(self):
        self.lua.execute('''
            local r=o:LocalRect(back,group)
            local function near(a,b) return math.abs(a-b)<1e-6 end
            assert(near(r.minX,-960+72-44) and near(r.maxX,-960+72+44),'x from chain')
            assert(near(r.minY,540-60-44) and near(r.maxY,540-60+44),'y from chain: same line as the header back button')
        ''')

    def test_authored_top_left_anchor_in_fixed_window_is_still_computed(self):
        self.lua.execute('''
            local authored=node(window,{RectSize={x=88,y=88},AnchorsMin={x=0,y=1},anchoredPosition={x=54,y=-53}})
            local c=o:ChainCorners(authored)
            assert(c~=nil,'fixed-size parent: RectSize is trustworthy')
        ''')

    def test_stretch_parent_dependent_offset_falls_back_to_engine_corners(self):
        self.lua.execute('''
            local corner=node(screen,{RectSize={x=88,y=88},AnchorsMin={x=0,y=1},anchoredPosition={x=44,y=-44}})
            assert(o:ChainCorners(corner)==nil,'would read the stale 100x100 stretch size')
            local r=o:LocalRect(corner,group)
            assert(r.minX==999,'falls back to GetWorldCorners')
        ''')

    def wire_swap(self):
        self.lua.execute('''
            o._T=o._T or {}
            layer=node(group,{RectSize={x=1920,y=1080},AnchorsMin={x=0,y=0},AnchorsMax={x=1,y=1}})
            layer.Enable=true
            layer.CanvasGroupComponent={GroupAlpha=1,Interactable=true,BlocksRaycasts=true}
            local button=node(layer,{RectSize={x=88,y=88}})
            button.Enable=false
            o.ButtonLayer=layer;o.HelpButton={Entity=button}
            o.OpenScreen='';o.PollElapsed=0
            o.Screens={DUNGEON_EXPEDITION={callouts={{}},nativeButtonPath='',anchors={'/back'}}}
            back.Enable=true;back.EnabledInHierarchy=true;back.VisibleInHierarchy=true
            screen.Enable=true;screen.CanvasGroupComponent={GroupAlpha=0.4}
            busy=true;pendingCard=false
            _UITransitionStatusLogic={IsIdle=function() return not busy end}
            _UIScreenStateLogic={CurrentLayer='MODAL',CurrentScreen='DUNGEON_EXPEDITION'}
            _UIScreenRegistryLogic={ResolvePresentationRootPath=function() return '/screen' end}
            _EntityService={GetEntityByPath=function(_,p) if p=='/back' then return back end if p=='/screen' then return screen end end}
            _UIViewportLayoutLogic={CoverScreen=function() end}
            _FeatureIntroCardLogic={IsBlockingTutorial=function() return pendingCard end,
                PendingCardKey=function() return '' end,PendingCardKeys=function() return {} end}
            _NoticePopupLogic={};_TutorialFlowLogic={}
            _OnboardingPresentationGateLogic={IsScreenUncovered=function() return true end,
                IsIntroBlocking=function() return pendingCard end,IsTutorialVisible=function() return false end,
                IsScreenSettled=function() error('the button must not wait for the swap to settle') end}
        ''')

    def test_button_arrives_with_the_screen_during_the_swap(self):
        self.wire_swap()
        self.lua.execute('''
            o:OnUpdate(0.016)
            assert(o.HelpButton.Entity.Enable,'shown on the first frame of the swap, not after it')
            assert(layer.CanvasGroupComponent.GroupAlpha==0.4,'fades in at the arriving screen opacity')
            -- 2026-10-16: input is held by BlocksRaycasts; Interactable=false tinted the button DisabledColor.
            assert(not layer.CanvasGroupComponent.BlocksRaycasts,'no input until the swap ends')
            assert(layer.CanvasGroupComponent.Interactable,'no disabled tint during the swap')
            screen.CanvasGroupComponent.GroupAlpha=0.9
            o:OnUpdate(0.016)
            assert(layer.CanvasGroupComponent.GroupAlpha==0.9,'every swap frame is followed, no 0.1s poll gap')
            busy=false
            o:OnUpdate(0.016)
            assert(layer.CanvasGroupComponent.GroupAlpha==1 and layer.CanvasGroupComponent.Interactable and layer.CanvasGroupComponent.BlocksRaycasts,'settled')
        ''')

    def test_pending_first_entry_card_keeps_the_button_hidden(self):
        self.wire_swap()
        self.lua.execute('''
            pendingCard=true
            o:OnUpdate(0.016)
            assert(not o.HelpButton.Entity.Enable,'card about to open: no blink-in for the swap')
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
