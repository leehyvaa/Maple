"""League uses the normal owned loading ticket; auto keeps its overlay during the live-map route."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies


class LeagueEntryLoadingTests(unittest.TestCase):
    def setUp(self):
        self.h=create_harness()
        self.h.load_class('LeagueEntryUILogic', {'EnterStartedMatch'})
        self.h.lua.execute('''
            view=_LeagueEntryUILogic;view.ScreenRoot={Enable=true};view.SessionActive=true
            view.RenderGeneration=0;view.SetState=function(_,s)state=s end
            view.ClearSelection=function()cleared=true end;view.Refresh=function()refreshed=true end
            _LeagueRewardTablePresenterLogic={Hide=function()end}
            _PresentationCopyCatalogLogic={ContentText=function(_,kind,id)return id end}
            calls={}
            _IllustratedLoadingLogic={Begin=function(_,mode,theme,ticket)
                table.insert(calls,{kind='loading',mode=mode,theme=theme,ticket=ticket})end}
            _UIScreenStateLogic={Navigate=function(_,action,json)
                table.insert(calls,{kind='navigate',action=action,payload=_HttpService:JSONDecode(json)})end}
        ''')

    def test_manual_loading_begins_before_navigation_with_matching_ticket(self):
        self.h.lua.execute('''
            view:EnterStartedMatch({dungeonId='D',themeId='SNOW',squadId='squad-league',run={},entryActionId='entry'})
            assert(#calls==2 and calls[1].kind=='loading' and calls[1].mode=='MANUAL' and calls[1].theme=='SNOW')
            assert(calls[2].action=='OPEN_MANUAL' and calls[2].payload.loadingTicket==calls[1].ticket)
            assert(calls[1].ticket~='' and calls[2].payload.leagueEntryActionId=='entry')
        ''')

    def test_registration_and_invalid_results_never_start_loading(self):
        self.h.lua.execute('''
            view:EnterStartedMatch({registrationOnly=true})
            assert(cleared and refreshed and #calls==0)
            view:EnterStartedMatch({dungeonId='D'})
            assert(state=='ERROR' and #calls==0)
        ''')

    def test_auto_strategy_screen_retains_its_existing_start_loading_owner(self):
        self.h.lua.execute('''
            view:EnterStartedMatch({progressMode='AUTO',dungeonId='D',themeId='SNOW'})
            assert(#calls==1 and calls[1].action=='OPEN_AUTO' and calls[1].payload.loadingTicket=='')
        ''')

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
