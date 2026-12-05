"""Appearance entry/exit goes through a black cover that lifts only when the destination is ready (2026-10-17).

Home -> maintenance -> member detail -> appearance: leaving appearance rebuilt the maintenance + member detail stack in
view, and the retained home showed through for a moment. Both directions now fade to black (APPEARANCE_COVER_SECONDS),
route under the cover, and fade in (APPEARANCE_REVEAL_SECONDS) only after the destination's coverReady port is true.
Local mlua harness regression; Maker evidence is DE-UI BLACK_RETURN_BEGIN/ROUTED/REVEAL around the route.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class AppearanceCoverRoute(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('UITransitionLogic', {'ResolveDungeonCover', 'IsCurrentScreenReady', 'Rule'})
        self.lua.execute('''
            t=_UITransitionLogic
            t.Ports={}
            _UIScreenStateLogic={CurrentScreen='MEMBER_DETAIL'}
            _UIPresentationRuleCatalogLogic={GetNumber=function(_,key) return 0 end}
        ''')

    def test_entry_and_exit_are_covered(self):
        self.lua.execute('''
            local enter=t:ResolveDungeonCover('OPEN_APPEARANCE')
            assert(enter~=nil and enter.out>=0.25 and enter.reveal>=0.25 and enter.hooks.ready~=nil)
            assert(enter.out+enter.reveal>=0.5, 'the cover fades for at least half a second in total')
            _UIScreenStateLogic.CurrentScreen='APPEARANCE'
            assert(t:ResolveDungeonCover('RESTORE_L_HISTORY')~=nil, 'leaving appearance is covered too')
            _UIScreenStateLogic.CurrentScreen='MEMBER_DETAIL'
            assert(t:ResolveDungeonCover('RESTORE_L_HISTORY')==nil, 'other history returns keep their cross-fade')
            assert(t:ResolveDungeonCover('OPEN_MEMBER_DETAIL')==nil)
        ''')

    def test_reveal_waits_for_the_destination_port(self):
        self.lua.execute('''
            local ready=t:ResolveDungeonCover('OPEN_APPEARANCE').hooks.ready
            assert(ready()==true, 'a screen without a port is ready once routed')
            local loaded=false
            t.Ports['coverReady.MEMBER_DETAIL']=function() return loaded end
            assert(ready()==false, 'cover holds while the member detail is still loading')
            loaded=true
            assert(ready()==true)
            t.Ports['coverReady.MEMBER_DETAIL']=function() error('boom') end
            assert(ready()==true, 'a failing port never strands the cover')
        ''')


class CoveredRouteReadyHold(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('IllustratedLoadingLogic', {'BeginCoveredRoute', 'IsCoveredDestinationReady'})
        self.lua.execute('''
            l=_IllustratedLoadingLogic
            l._T={}
            l.Mode=''
            l.Generation=0
            l.StartupBlackout={Enable=false}
            l.StartupBlackoutCanvas={GroupAlpha=0,BlocksRaycasts=false}
            l.Root={Enable=true}
            l.RaiseReturnCover=function() end
            _UITransitionStatusLogic={SetBusy=function() end}
        ''')

    def test_ready_hook_keeps_the_navigate_and_holds_only_the_reveal(self):
        self.lua.execute('''
            local done=false
            assert(l:BeginCoveredRoute('OPEN_APPEARANCE','char-a',0.3,0.3,{ready=function() return done end}))
            assert(l._T.returnHooks==nil, 'a ready-only hook must not replace the queued Navigate')
            assert(l:IsCoveredDestinationReady()==false)
            done=true
            assert(l:IsCoveredDestinationReady()==true)
        ''')



class CoveredRouteYieldReentry(unittest.TestCase):
    """A covered hook that yields (the tower return opens dispatch, which waits a frame) lets the next frame's
    tick run while the hook is suspended; that tick used to Navigate the already-cleared queued action ('')
    and logged DE-UI ROUTE_UNKNOWN action= (2026-10-23)."""

    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('IllustratedLoadingLogic', {'BeginCoveredRoute', 'TickCoveredReturn', 'RunCoveredHooks'})
        self.lua.execute('''
            l=_IllustratedLoadingLogic
            l._T={}
            l.Mode=''
            l.Generation=0
            l.Elapsed=0
            l.FadeElapsed=0
            l.StartupBlackout={Enable=false}
            l.StartupBlackoutCanvas={GroupAlpha=0,BlocksRaycasts=false}
            l.Root={Enable=true}
            l.RaiseReturnCover=function() end
            routed={}
            _UITransitionStatusLogic={SetBusy=function() end,IsRevealHeld=function() return false end,
                SetCoverSettling=function() end}
            _ClientDisplaySettingsLogic={IsReducedMotion=function() return false end}
            _UIScreenStateLogic={Navigate=function(_,action) table.insert(routed,action) end}
        ''')

    def test_tick_during_a_yielding_hook_does_not_route_again(self):
        self.lua.execute('''
            local hookRuns=0
            assert(l:BeginCoveredRoute('OPEN_DUNGEON_EXPEDITION','',0,0.6,{covered=function()
                hookRuns=hookRuns+1
                -- Simulates the next frame running while the hook waits inside the dispatch open.
                l:TickCoveredReturn(0.016)
                _UIScreenStateLogic:Navigate('OPEN_DUNGEON_EXPEDITION','{}')
            end}))
            l:TickCoveredReturn(0.016)
            assert(hookRuns==1, 'the covered hook runs once')
            assert(#routed==1 and routed[1]=='OPEN_DUNGEON_EXPEDITION', 'only the hook routes: '..table.concat(routed,','))
            assert(l._T.returnPhase=='SETTLE')
        ''')

    def test_a_queued_navigate_that_yields_routes_once(self):
        self.lua.execute('''
            _UIScreenStateLogic.Navigate=function(_,action)
                table.insert(routed,action)
                if #routed==1 then l:TickCoveredReturn(0.016) end
            end
            assert(l:BeginCoveredRoute('SHOW_BASE','',0,0.6,nil))
            l:TickCoveredReturn(0.016)
            assert(#routed==1 and routed[1]=='SHOW_BASE', table.concat(routed,','))
        ''')


if __name__ == '__main__':
    unittest.main()
