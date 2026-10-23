"""Execute the duel 대전 시작 entry with an encoder as strict as MSW's (a nested empty table fails, LEA-3001)."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness


class LeagueDuelBeginMatchRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('LeagueDuelSessionLogic', {'BeginMatch', 'StageBoard'})
        self.h.lua.execute('''
            -- Maker 2026-10-23: JSONEncode({ a = {} }) throws LuaTableToJsonType.UnknownType.
            local encode = _HttpService.JSONEncode
            local function reject_empty(value, nested)
                if type(value) ~= 'table' then return end
                if nested and next(value) == nil then error('LEA-3001 LuaTableToJsonType.UnknownType') end
                for _, child in pairs(value) do reject_empty(child, true) end
            end
            _HttpService.JSONEncode = function(service, value) reject_empty(value, false) return encode(service, value) end
            routes={}
            _UIScreenStateLogic={Navigate=function(_, action, payload) table.insert(routes, {action=action, payload=payload}) end}
            _BattleTransitionOverlayLogic={BeginVersusIntro=function() return true end}
            _ToastPresenterLogic={ShowText=function() end}
            _PresentationCopyCatalogLogic={Text=function(_, key) return key end}
            local s=_LeagueDuelSessionLogic
            s.BuildVersus=function() return {} end
        ''')

    def begin(self, mode, board):
        self.h.lua.execute('routes={}')
        # Decoded in Lua so nested tables (the preview cues) arrive as Lua tables.
        self.h.lua.globals()['board_json'] = json.dumps(board) if board is not None else None
        self.h.lua.execute('board_in = board_json and _HttpService:JSONDecode(board_json) or nil')
        self.h.lua.execute(f'''
            local s=_LeagueDuelSessionLogic
            s.Phase='READY'; s.Mode='{mode}'
            s.Entry={{duelBattle=board_in, series={{gameIndex=1}}, ticket={{balance=3}}}}
            s:BeginMatch()
        ''')

    def test_hidden_tier_board_reaches_the_route(self):
        self.begin('MATCH', {'battleSize': 5, 'revealed': False, 'dungeonId': 'DUN_TOP_RUINS'})
        self.h.lua.execute('''
            assert(_LeagueDuelSessionLogic.Phase=='STAGING')
            assert(#routes==1 and routes[1].action=='START_LEAGUE_DUEL_REPLAY')
            local replay=_HttpService:JSONDecode(routes[1].payload).replay
            assert(replay.preparation==true and replay.leagueDuel==true and replay.dungeonId=='DUN_TOP_RUINS')
            assert(replay.cues==nil)
            assert(_LeagueDuelSessionLogic.PreviewHidden==false)
        ''')

    def late_reply(self, hold):
        self.h.load_class('LeagueDuelSessionLogic', {'AcceptStartReply', 'OnUpdate', 'PlayReply'})
        self.h.lua.execute(f'''
            _UIPresentationRuleCatalogLogic={{GetNumber=function(_, id)
                assert(id=='LEAGUE_DUEL_LATE_REVEAL_HOLD_SECONDS') return {hold} end}}
            routes={{}}
            local s=_LeagueDuelSessionLogic
            s.Phase='START_REQUEST'; s.CountdownActive=false; s.Waiting=true; s.RevealHoldLeft=0; s.PreviewHidden=false
            s.Entry={{duelBattle={{revealed=false}}}}
            s:AcceptStartReply({{replay={{winner='PARTY', cues={{{{type='SPAWN', team='ENEMY', unitId='E1'}},
                {{type='SPAWN', team='PARTY', unitId='P1'}}}}}}, seriesDone=false, won=true}})
        ''')

    def test_reply_after_countdown_holds_the_reveal_then_plays(self):
        # Maker 2026-10-23: the Platinum game reply came ~1.5 s after the 3-2-1 and the reveal spawned 0 units.
        # Since the preload this is the fallback of a board that opened without a preview.
        self.late_reply(1.2)
        self.h.lua.execute('''
            local s=_LeagueDuelSessionLogic
            assert(#s.RevealCues==1 and s.Waiting==true and s.RevealHoldLeft==1.2 and s.Phase=='START_REQUEST')
            assert(#routes==0)
            s:OnUpdate(1.0)
            assert(#routes==0 and s.Phase=='START_REQUEST')
            s:OnUpdate(0.3)
            assert(#routes==1 and routes[1].action=='START_LEAGUE_DUEL_REPLAY')
            assert(s.Phase=='BATTLE' and s.Waiting==false and s.RevealHoldLeft==0)
        ''')

    def test_missing_hold_rule_plays_at_once(self):
        self.late_reply(0)
        self.h.lua.execute('assert(#routes==1 and _LeagueDuelSessionLogic.Phase=="BATTLE")')

    def test_diamond_registration_reaches_the_route(self):
        self.begin('REGISTER', None)
        self.h.lua.execute('''
            assert(#routes==1 and routes[1].action=='START_LEAGUE_DUEL_REPLAY')
            assert(_HttpService:JSONDecode(routes[1].payload).replay.preparation==true)
        ''')

    def test_hidden_preview_rides_the_board_and_steps_out_under_the_fog(self):
        # 2026-10-23: the hidden opponent is loaded with the board. 2026-10-24: on the start it steps out under a fog
        # that clears first; the 3-2-1 countdown runs only after the fog is gone.
        cues = [{'type': 'SPAWN', 'team': 'MONSTER', 'unitId': 'E1', 'cell': 5}]
        self.begin('MATCH', {'battleSize': 5, 'revealed': False, 'dungeonId': 'D', 'gameIndex': 1,
                             'replay': {'preparation': True, 'leagueDuel': True, 'cues': cues}})
        self.h.lua.execute('''
            local s=_LeagueDuelSessionLogic
            assert(s.PreviewHidden==true)
            local replay=_HttpService:JSONDecode(routes[1].payload).replay
            assert(#replay.cues==1 and replay.cues[1].unitId=='E1')
        ''')
        self.h.load_class('LeagueDuelSessionLogic', {'Start', 'AcceptStartReply', 'OnUpdate', 'PlayReply',
                                                     'OnCountdownFinished', 'CollectFormation', 'CanStart',
                                                     'PlacedCount', 'ArmTimeout', 'ClearTimeout'})
        self.h.lua.execute('''
            _UIPresentationRuleCatalogLogic={GetNumber=function() return 1.2 end}
            _UtilLogic={NewGuid=function() return 'g' end}
            _TimerService={SetTimerOnce=function() return 1 end, ClearTimer=function() end}
            sent=0
            _GameRequestBridgeLeagueLogic={RequestStartLeagueDuel=function() sent=sent+1 end}
            local s=_LeagueDuelSessionLogic
            s.GetBridge=function() return {} end
            s.Phase='PREPARED'; s.BannerActive=false; s.SlotCount=1; s.SlotMembers={'c1'}
            s.Entry.tierId='PLATINUM'; s.Entry.entryVersion=4; s.Entry.duelBattle.countdownSeconds=3
            local serial=s.RevealSerial
            s:Start('[9]', nil)
            assert(sent==1 and not s.CountdownActive and s.FogLeft==1.2 and s.RevealSerial==serial+1)
            routes={}
            s:OnUpdate(1.3)
            -- The fog took its time; the countdown starts from the top only now.
            assert(s.FogLeft==0 and s.CountdownActive and s.CountdownLeft==3 and not s.Waiting)
            s:OnUpdate(3.1)
            assert(s.Waiting==true)
            s:AcceptStartReply({replay={winner='PARTY', cues={{type='SPAWN', team='MONSTER', unitId='E1'}}}, seriesDone=false})
            -- Already on the board: no second reveal and no hold, the battle plays at once.
            assert(s.RevealCues==nil and s.RevealHoldLeft==0)
            assert(#routes==1 and s.Phase=='BATTLE')
        ''')

    def test_open_series_lays_the_next_game_on_the_board(self):
        # 2026-10-23: a Diamond best of three plays its games back to back, never through the home.
        self.h.load_class('LeagueDuelSessionLogic', {'ReturnHome', 'ContinueSeries', 'ClaimBoard', 'FinishBanner',
                                                     'CanStart', 'PlacedCount'})
        self.h.lua.execute('''
            routes={}
            local s=_LeagueDuelSessionLogic
            s.Entry={tierId='DIAMOND', roundsToWin=2, candidates={{characterId='c1'}}, duelBattle={gameIndex=1}}
            s.Reply={replay={winner='PARTY'}, seriesDone=false, league={tierId='DIAMOND', roundsToWin=2, entryVersion=8,
                series={gameIndex=2, playerWins=1, opponentWins=0},
                duelBattle={gameIndex=2, battleSize=5, revealed=false, dungeonId='D',
                    replay={preparation=true, cues={{type='SPAWN', team='MONSTER', unitId='E1'}}}}}}
            s.Phase='BATTLE'
            s:ReturnHome('OPEN_PRODUCT_HOME')
            assert(#routes==1 and routes[1].action=='START_LEAGUE_DUEL_REPLAY')
            assert(s.Phase=='STAGING' and s.Mode=='MATCH' and s.PreviewHidden==true)
            assert(s.Entry.duelBattle.gameIndex==2 and s.Entry.entryVersion==8 and #s.Entry.candidates==1)
            -- The board opens behind its round banner: no start until the banner is gone.
            assert(s:ClaimBoard() and s.BannerActive==true)
            s.SlotMembers={'a','b','c','d','e'}
            assert(not s:CanStart())
            s:FinishBanner()
            assert(s:CanStart())
        ''')

    def test_decided_series_or_missing_board_still_returns_home(self):
        self.h.load_class('LeagueDuelSessionLogic', {'ReturnHome', 'ContinueSeries'})
        self.h.lua.execute('''
            routes={}; settled=0; reopened=0
            _LeagueSettlementFlowLogic={TryStartSettlementFlowWithReturn=function() settled=settled+1 return true end}
            local s=_LeagueDuelSessionLogic
            s.OpenFromHome=function() reopened=reopened+1 end
            s.Entry={duelBattle={gameIndex=2}}
            s.Reply={replay={}, seriesDone=true, league={settlement={available=true}}}
            s:ReturnHome('OPEN_PRODUCT_HOME')
            assert(settled==1 and #routes==0)
            s.Reply={replay={}, seriesDone=false, league={}}
            s:ReturnHome('OPEN_PRODUCT_HOME')
            assert(#routes==1 and routes[1].action=='OPEN_PRODUCT_HOME' and reopened==1)
        ''')


if __name__ == '__main__':
    unittest.main()
