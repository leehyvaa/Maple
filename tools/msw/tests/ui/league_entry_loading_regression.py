"""Auto keeps its loading overlay during the live-map route.

The league lineup screen's manual loading ticket was removed with the 2026-10-23 duel revamp.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies


class LeagueEntryLoadingTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()

    def test_live_auto_route_does_not_cancel_its_loading_overlay(self):
        self.h.load_class('IllustratedLoadingLogic', {'Complete'})
        source=(ROOT/'RootDesk/MyDesk/Shared/UIShell/Screen/IllustratedLoadingLogic.mlua').read_text(encoding='utf-8-sig')
        source=source.replace('handler OnNavigation(', 'method void OnNavigation(')
        body=next(row[2] for row in method_bodies(source) if row[0]=='OnNavigation')
        self.h.lua.globals()._IllustratedLoadingLogic.OnNavigation=self.h.lua.eval('function(self,event)\n'+body+'\nend')
        self.h.lua.execute('''
            local a=_IllustratedLoadingLogic
            local cancelled=0;a.Cancel=function()cancelled=cancelled+1 end
            a.Mode='AUTO';a.Ticket='entry-auto';a.RoutePending=true;a.RoutedAction='OPEN_MANUAL'
            a:OnNavigation({Topic='NAVIGATION',Action='OPEN_MANUAL'})
            assert(cancelled==0)
            assert(not a:Complete('AUTO','stale','OPEN_MANUAL',''))
            a:OnNavigation({Topic='NAVIGATION',Action='OPEN_PRODUCT_HOME'})
            assert(cancelled==1)
        ''')


if __name__=='__main__': unittest.main(verbosity=2)
