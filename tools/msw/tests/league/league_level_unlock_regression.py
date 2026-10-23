"""Execute production level gates; UI/network/storage boundaries are explicit ports."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class LeagueLevelUnlockRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('ExpeditionProgressionDomainLogic', {'IsLeagueUnlocked', 'LeagueUnlockLevel'})

    def raise_gate(self):
        # Production opens the league at Lv.1 (2026-10-23); the gate mechanics stay and are exercised at Lv.2.
        self.h.lua.execute('_ExpeditionProgressionDomainLogic.LeagueUnlockLevel=function() return 2 end')

    def test_production_gate_opens_at_level_one(self):
        self.h.lua.execute('''
            local p=_ExpeditionProgressionDomainLogic
            assert(p:LeagueUnlockLevel()==1)
            assert(p:IsLeagueUnlocked(1) and p:IsLeagueUnlocked(7))
        ''')

    def client(self):
        self.raise_gate()
        self.h.load_class('HeadquartersLeaguePresenterLogic', {
            'Install', 'ApplyExpeditionLevel', 'OpenLeagueEntry', 'CheckTicketRecharge'})
        self.h.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            _PresentationCopyCatalogLogic={Text=function(_,key)
                if key=='ui.league.level_locked' then return '원정대 Lv.{level}에 리그 해제' end
                return key end}
            notices={};routes={}
            _NoticePopupLogic={Show=function(_,text,code) table.insert(notices,code) end}
            _UIScreenStateLogic={Navigate=function(_,action) table.insert(routes,action) end}
            -- The league welcome film is already read here (its own flow: league_welcome_film_regression.py).
            _FeatureIntroCardLogic={IsCardUnseen=function() return false end}
            -- The press opens the duel popup over the home (its own flow: league duel session tests).
            popups=0
            _LeagueDuelSessionLogic={OpenFromHome=function() popups=popups+1 end}
            function button() return {Enable=true,Entity={TextGUIRendererComponent={},
                UITransformComponent={anchoredPosition=Vector2(0,0)}}} end
            start=button();plus=button()
            league={matchAvailable=true,ticket={balance=5,maximum=20,rechargeRemaining=3}}
            context={LeagueStartButton=start,LeagueRechargeButton=plus,ScreenRoot={Enable=true},
                GetLatestLeague=function() return league end,
                ShowToast=function(text) table.insert(notices,text) end}
            p=_HeadquartersLeaguePresenterLogic
            p:Install('default',context)
        ''')

    def test_locked_before_load_and_level_one_then_unlocks_without_reopening(self):
        self.client()
        self.h.lua.execute('''
            assert(not start.Enable and not plus.Enable)
            assert(not plus.Entity.Enable, 'locked recharge icon must be hidden')
            assert(start.Entity.TextGUIRendererComponent.Text=='원정대 Lv.2에 리그 해제')
            p:OpenLeagueEntry('default');assert(#routes==0 and popups==0 and context.ScreenRoot.Enable)
            assert(p:CheckTicketRecharge(context)==nil and notices[#notices]=='LEAGUE_LEVEL_LOCKED')
            p:ApplyExpeditionLevel(1);assert(not start.Enable)
            p:ApplyExpeditionLevel(2);assert(start.Enable and plus.Enable)
            assert(plus.Entity.Enable, 'unlock must restore the recharge hit target')
            assert(not start.Entity.TextGUIRendererComponent.Text:find('해제'))
            p:OpenLeagueEntry('default');assert(popups==1 and #routes==0)
            p:ApplyExpeditionLevel(9);assert(start.Enable)
            p:ApplyExpeditionLevel(1);assert(not start.Enable and not plus.Enable)
            assert(not plus.Entity.Enable, 'relocking must hide the recharge icon again')
        ''')

    def test_unlock_preserves_ticket_and_pending_settlement_rules(self):
        self.client()
        self.h.lua.execute('''
            p:ApplyExpeditionLevel(2)
            league.ticket.balance=0;p:RenderButtons(context,league);assert(not start.Enable)
            league.settlement={available=true};p:RenderButtons(context,league);assert(start.Enable)
            p:ApplyExpeditionLevel(1);assert(not start.Enable)
            league.settlement=nil;league.pendingMatchOpen=true
            p:ApplyExpeditionLevel(2);assert(start.Enable)
            league.pendingMatchOpen=false;league.ticketRequired=false
            p:RenderButtons(context,league);assert(start.Enable)
        ''')

    def test_direct_navigation_cannot_bypass_the_lock(self):
        self.client()
        self.h.load_class('UIScreenRouteLogic', {'Register'})
        self.h.lua.execute('''
            opened=0
            _UIScreenStateLogic.OpenExclusive=function() opened=opened+1 end
            handlers={};_UIScreenRouteLogic:Register(handlers)
            handlers.OPEN_PRODUCT_HOME=function() opened=opened+1 end
            handlers.OPEN_LEAGUE_ENTRY('');assert(opened==0 and popups==0 and notices[1]=='LEAGUE_LEVEL_LOCKED')
            p:ApplyExpeditionLevel(2);handlers.OPEN_LEAGUE_ENTRY('');assert(opened==1 and popups==1)
        ''')

    def test_server_rejects_entry_and_purchase_before_any_mutation(self):
        self.raise_gate()
        self.h.load_class('LeagueApplicationSupportLogic', {'IsLeagueUnlocked'})
        self.h.load_class('LeagueApplicationLogic', {'RechargeTicket', 'GetEntryOptions', 'StartDuelBattle', 'RegisterDiamondDuelRoster'})
        self.h.lua.execute('''
            level=1;passed=0
            local domains={core={GetExpeditionProgression=function() return {level=level} end}}
            -- Fail immediately if a locked request reaches catalog/season/storage/roster work.
            _LeagueApplicationSupportLogic.ResolveDomains=function() return domains end
            _LeagueCatalogLogic={EnsureLoaded=function() passed=passed+1;return false end,
                GetLastErrorCode=function() return 'TEST_PAST_LEVEL_GATE' end}
            local app=_LeagueApplicationLogic
            app.ResolveDomains=function() return domains end
            assert(app:StartDuelBattle({},'{}','request').code=='LEAGUE_LEVEL_LOCKED')
            assert(app:RegisterDiamondDuelRoster({},'{}','request').code=='LEAGUE_LEVEL_LOCKED')
            assert(app:GetEntryOptions({}).code=='LEAGUE_LEVEL_LOCKED')
            assert(app:RechargeTicket({},'request').code=='LEAGUE_LEVEL_LOCKED')
            assert(passed==0)
            for _,unlockedLevel in ipairs({2,3,99}) do
                level=unlockedLevel
                assert(app:GetEntryOptions({}).code=='TEST_PAST_LEVEL_GATE')
                assert(app:StartDuelBattle({},'{}','request').code=='TEST_PAST_LEVEL_GATE')
                assert(app:RegisterDiamondDuelRoster({},'{}','request').code=='TEST_PAST_LEVEL_GATE')
                assert(app:RechargeTicket({},'request').code=='TEST_PAST_LEVEL_GATE')
            end
            assert(passed==12)
        ''')


if __name__ == '__main__':
    unittest.main()
