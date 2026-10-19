"""Re-entry guards around multi-frame UI passes must release on failure (2026-10-15).

A pass that sets its busy flag, then fails before the reset, left the flag set for the rest of the session:
every later pass returned early behind it. The maintenance gallery went blank this way. The same shape existed
in the help film layout (FollowLayout waits on layoutBusy) and the startup session-layout freeze
(FreezeInProgress). Both now run the pass under pcall, release the flag and log the failure.
"""
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class HelpLayoutGuardRelease(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('HelpOverlayLogic', {'LayoutCallouts', 'FollowLayout', 'CoverKey'})
        self.lua.execute('''
            h=_HelpOverlayLogic
            h._T={}; h.OpenKey='K'; h.OpenScreen='SCREEN'; h.OverlayRoot={}; h.Shown={}
            h.CloseHint=nil
            passes=0; failPass=true
            h.SpaceSize=function() return {x=1920,y=1080} end
            h.TargetRect=function(_,path) return {minX=-100,maxX=100,minY=-50,maxY=50} end
            h.HolePaddings=function(_,measured) local p={} for i=1,#measured do p[i]={l=4,r=4,t=4,b=4} end return p end
            h.CoverFilm=function() end
            h.LayoutCalloutsPass=function() passes=passes+1; if failPass then error('label missing') end end
            _UILogic={ScreenWidth=1920,ScreenHeight=1080}
            -- Screen size plus the film parent's size (none here): the cover is current.
            h._T.coveredScreen='1920x1080|'
            callouts={{targetPath='/ui/A',titleKey='t',bodyKey='b'}}
            h.Shown=callouts
        ''')

    def test_failed_layout_releases_busy_and_does_not_retry_every_poll(self):
        self.lua.execute('''
            local holes=h:LayoutCallouts(callouts)
            assert(holes==1)
            assert(h._T.layoutBusy==false,'busy released after a failed pass')
            assert(#security_error_logs==1 and string.find(security_error_logs[1],'DE%-HELP LAYOUT_FAILED'))
            -- Polling the same film keeps the failed placement instead of failing every frame.
            h:FollowLayout()
            assert(passes==1)
            -- A changed film lays out again, and FollowLayout is no longer blocked.
            failPass=false
            h._T.layoutSignature=nil
            h:FollowLayout()
            assert(passes==2 and h._T.layoutBusy==false and h._T.layoutSignature~=nil)
        ''')


class SessionLayoutFreezeGuardRelease(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        self.h.load_class('UILargeScreenLayoutLogic', {'FreezeSessionLayout'})
        self.lua.execute('''
            g=_UILargeScreenLayoutLogic
            g.Entries={}; g.FreezeInProgress=false
            g.PrepareViewport=function() end
            g.PrepareHomeChrome=function() end
            fitFails=true; frozen=false
            _UIViewportLayoutLogic={LayoutFrozen=false,ViewportKey='1920x1080',SettlePasses=0,HomeWindow={},
                RefreshLayout=function() end,
                FitHome=function() if fitFails then error('home window missing') end end,
                FreezeLayout=function(self) frozen=true; self.LayoutFrozen=true end}
            _UISafeContentLayoutLogic={Profiles={{lastFactor=1}},PrepareCurrent=function() end}
            _SlicedButtonPresentationLogic={RestoreAll=function() end,FreezeRoot=function() end,NormalizeVisible=function() end}
        ''')

    def test_failed_freeze_releases_the_flag_so_a_later_attempt_can_freeze(self):
        self.lua.execute('''
            assert(g:FreezeSessionLayout(false)==false)
            assert(g.FreezeInProgress==false,'flag released after a failed freeze')
            assert(#security_error_logs==1 and string.find(security_error_logs[1],'SESSION_LAYOUT_FREEZE_FAILED'))
            fitFails=false
            assert(g:FreezeSessionLayout(true)==true and frozen==true and g.FreezeInProgress==false)
        ''')


if __name__ == '__main__':
    unittest.main()
