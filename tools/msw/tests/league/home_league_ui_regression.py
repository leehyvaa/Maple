"""Authored HOME templates + real mLua pool/layout/render methods; no Maker emulation."""
import csv
import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from mlua_test_harness import create_harness

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "RootDesk/MyDesk/Data/Catalogs"


class HomeLeagueUIRegression(unittest.TestCase):
    def test_recharge_click_explains_limits_then_hands_off_to_purchase_confirmation(self):
        h = create_harness()
        h.load_class('ExpeditionProgressionDomainLogic', {'IsLeagueUnlocked', 'LeagueUnlockLevel'})
        h.load_class('HeadquartersLeaguePresenterLogic', {
            'Install', 'GetContext', 'RechargeTicket', 'CheckTicketRecharge',
            'RenderButtons', 'CanEnterFromHome', 'ApplyExpeditionLevel'})
        h.load_class('HeadquartersLifecycleSupportLogic', {
            'SupportWireHeadquartersLeague', 'SupportUnwireHeadquartersLeague'})
        h.load_class('HeadquartersNavigationSupportLogic', {'FormatErrorMessage'})
        h.lua.execute('''
            function Vector2(x,y) return {x=x,y=y} end
            ButtonClickEvent='CLICK'
            -- Native buttons, notice/purchase popup rendering and RPC are explicit ports.
            function button(x,y)
                local e={Enable=true,TextGUIRendererComponent={Text=''},
                    UITransformComponent={anchoredPosition=Vector2(x,y)}}
                function e:ConnectEvent(event,callback) self.click=callback;return callback end
                function e:DisconnectEvent(event,connection) assert(self.click==connection);self.click=nil end
                return {Enable=true,Entity=e}
            end
            _PresentationCopyCatalogLogic={Text=function(_,key) return key end}
            local notices,purchases,temp,handles={},{},{},{}
            _NoticePopupLogic={Show=function(_,text,code) table.insert(notices,code) end}
            _GameRequestBridgeLeagueLogic={RequestRechargeLeagueTicket=function()
                error('plus charged before purchase confirmation') end}
            local start=button(496,-293);local plus=button(690,0)
            local league={matchAvailable=true,ticket={balance=20,maximum=20,rechargeAmount=5,rechargeRemaining=3}}
            local context={LeagueStartButton=start,LeagueRechargeButton=plus,
                GetTemp=function() return temp end,GetHandles=function() return handles end,
                GetLatestLeague=function() return league end,GetBridge=function() return {} end,
                SetState=function() error('purchase submitted before confirmation') end,
                FormatErrorMessage=function(code) return _HeadquartersNavigationSupportLogic:FormatErrorMessage(code) end,
                OpenLeagueEntry=function() error('plus was routed to league entry') end,
                OpenLeagueTicketPurchase=function(ticket) table.insert(purchases,ticket.balance) end}
            local presenter=_HeadquartersLeaguePresenterLogic
            presenter:ApplyExpeditionLevel(2)
            context.RechargeLeagueTicket=function() presenter:RechargeTicket('default') end
            presenter:Install('default',context)
            _HeadquartersLifecycleSupportLogic:SupportWireHeadquartersLeague(context)
            local function click()
                presenter:RenderButtons(context,league)
                assert(plus.Enable,'plus must explain a rejected recharge')
                assert(plus.Entity.UITransformComponent.anchoredPosition.y==-293)
                plus.Entity.click()
            end
            click();assert(notices[#notices]=='LEAGUE_TICKET_FULL' and #purchases==0)
            for balance=6,15 do
                league.ticket.balance=balance;click()
                assert(purchases[#purchases]==balance and #purchases==balance-5)
            end
            local count=#purchases
            for balance=16,20 do
                league.ticket.balance=balance;click()
                assert(notices[#notices]=='LEAGUE_TICKET_FULL' and #purchases==count)
            end
            league.ticket.balance=5;league.ticket.rechargeRemaining=0;click()
            assert(notices[#notices]=='LEAGUE_TICKET_RECHARGE_LIMIT' and #purchases==count)
            league=nil;click();assert(notices[#notices]=='LEAGUE_TICKET_NOT_READY' and #purchases==count)
            league={ticket={balance=5,maximum=20,rechargeAmount=5,rechargeRemaining=3}}
            click();assert(#purchases==count+1 and purchases[#purchases]==5)
            -- The confirmation flow owns its pending purchase identity; the presenter must respect it.
            temp.hqMutationIds={RechargeLeagueTicket='confirmed-pending'}
            local noticeCount=#notices
            click();click();assert(#purchases==count+1 and #notices==noticeCount)
            temp.hqMutationIds.RechargeLeagueTicket=nil;click();assert(#purchases==count+2)
            _HeadquartersLifecycleSupportLogic:SupportUnwireHeadquartersLeague(context)
            assert(plus.Entity.click==nil and start.Entity.click==nil)
        ''')

    def test_recharge_feedback_keys_are_registered_in_all_locales(self):
        with (DATA / 'LocaleHeadquartersData.csv').open(encoding='utf-8-sig', newline='') as source:
            rows = {row['Key']: row for row in csv.DictReader(source)}
        with (DATA / 'ContentLocaleKeys.csv').open(encoding='utf-8-sig', newline='') as source:
            keys = {row['localeKey'] for row in csv.DictReader(source)}
        for suffix in ('full', 'limit', 'not_ready'):
            key = 'ui.league.recharge_' + suffix
            self.assertIn(key, keys)
            for language in ('ko', 'en', 'ja', 'zh-cn', 'zh-tw', 'es'):
                self.assertTrue(rows[key][language].strip(), (key, language))

    @classmethod
    def setUpClass(cls):
        code = r"""
const assert = require('node:assert/strict');
const {UIBuilder} = require('./.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {apply} = require('./tools/msw/builders/patch_headquarters_entity_budget.cjs');
const b = UIBuilder.read('ui/HeadquartersUI.ui');
const prefix = 'ScreenRoot/Window/ContentRoot/HOME/LeaguePanel';
const initial = b.listEntities().length;
apply(b); apply(b);
assert.equal(b.listEntities().length, initial, 'budget patch must preserve all restored parts');
assert(b.find('ScreenRoot/Window/ObjectivesButton/ThemeIcon'));
const entities = b.listEntities().filter(e => e.path.startsWith('/ui/HeadquartersUI/'+prefix+'/'));
assert.equal(entities.filter(e => /Template$/.test(e.name)).length, 7);
assert(entities.some(e => e.name === 'ZoneLegend'), 'zone legend sits under the table');
assert.equal(entities.filter(e => /^Column/.test(e.name) && e.enable).length, 5);
console.log(JSON.stringify(entities.map(e => ({name:e.name, pos:e.pos, size:e.size,
  sprite:!!b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent'),
  text:!!b.getComponent(e.path,'MOD.Core.TextGUIRendererComponent')}))));
"""
        output = subprocess.check_output(["node", "-e", code], cwd=ROOT, encoding="utf-8")
        cls.entities = json.loads(output.strip().splitlines()[-1])

    def test_pool_keeps_columns_and_does_not_rescale_on_refresh(self):
        h = create_harness()
        h.load_class("HeadquartersLeaguePresenterLogic", {"EnsureRows", "RenderRows", "ResolveDisplayRows", "ResolveZones", "RenderZoneLegend", "FormatTeamName", "FormatScore"})
        h.load_class("LeagueZonePresentationLogic", {"ResolveZone", "BuildRuleText", "StandingsMetricHeader",
            "FormatStandingsMetric"})
        h.load_class("UISafeContentLayoutLogic", {"ResizeTree"})
        h.load_class("SlicedButtonPresentationLogic", {"IsTransitionRetained"})
        h.lua.globals().templateJson = json.dumps(self.entities)
        h.lua.execute(r'''
            function Vector2(x,y) return {x=x,y=y} end
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function DataRef(value) return value end
            ImageType={Simple=0,Sliced=1}
            paths = {}; cloneCount = 0
            panel = {Name='LeaguePanel', children={}}
            function panel:GetChildByName(name) return self.children[name] end
            _EntityService={GetEntityByPath=function(self,path) return paths[path] end}
            _PresentationCopyCatalogLogic={Text=function(self,key) return key=='ui.league.035' and '위' or key end}
            siblingZero={}
            _UILogic={SetSiblingIndex=function(self,transform,index) siblingZero[transform]=index end}
            _LeagueEmblemCatalogLogic={GetEmblemRuid=function() return 'emblem' end}
            local prefix='/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeaguePanel'
            paths[prefix]=panel
            function add(spec, name)
                local entity={Name=name,Id=name,Parent=panel,Enable=false}
                entity.UITransformComponent={anchoredPosition=Vector2(spec.pos[1],spec.pos[2]),
                    RectSize=Vector2(spec.size[1],spec.size[2]),AnchorsMin=Vector2(0,1),AnchorsMax=Vector2(0,1)}
                entity.Children={ToTable=function() return {} end}
                if spec.text then entity.TextGUIRendererComponent={Text=''} end
                if spec.sprite then entity.SpriteGUIRendererComponent={} end
                function entity:Clone(newName) cloneCount=cloneCount+1 return add(spec,newName) end
                panel.children[name]=entity;paths[prefix..'/'..name]=entity
                return entity
            end
            for _,spec in ipairs(_HttpService:JSONDecode(templateJson)) do add(spec,spec.name) end
            local presenter=_HeadquartersLeaguePresenterLogic
            presenter.RowCount=12; presenter.RowPathPrefix=prefix..'/Row'
            presenter:EnsureRows()
            assert(cloneCount==84, 'each row needs five text columns, an emblem and a zone band')
            for index=1,12 do
                local zone=panel.children['Row'..index..'Zone']
                assert(siblingZero[zone.UITransformComponent]==0, 'zone band must sit under the row cells')
                assert(not zone.Enable, 'bands stay hidden until a tier is rendered')
            end
            local layout=_UISafeContentLayoutLogic;layout.Geometry={}
            for _,factor in ipairs({1.3,0.8,1.0,1.3}) do
                for _,entity in pairs(panel.children) do layout:ResizeTree(entity,factor,{},false) end
                local first=panel.children.Row1.UITransformComponent
                local last=panel.children.Row12.UITransformComponent
                local width,x=first.RectSize.x,first.anchoredPosition.x
                assert(math.abs(width-924*factor)<0.01)
                assert(math.abs(x-26*factor)<0.01)
                assert(first.anchoredPosition.y-last.anchoredPosition.y==11*52)
                presenter:EnsureRows()
                assert(cloneCount==84, 'refresh must reuse the pool')
                assert(first.RectSize.x==width and first.anchoredPosition.x==x, 'refresh reset fitted geometry')
            end
            presenter:RenderRows({standings={{rank=1,displayName='긴 원정대 이름',played=30,points=91,performance=123456,isPlayer=true}}})
            assert(panel.children.Row1.TextGUIRendererComponent.Text=='1위')
            assert(panel.children.Row1Name.TextGUIRendererComponent.Text=='긴 원정대 이름')
            assert(panel.children.Row1Played.TextGUIRendererComponent.Text=='30')
            assert(panel.children.Row1Points.TextGUIRendererComponent.Text=='91')
            assert(panel.children.Row1Score.TextGUIRendererComponent.Text=='123,456')
            assert(panel.children.Row1.SpriteGUIRendererComponent.Enable)
            assert(not panel.children.Row2Emblem.Enable)
            assert(panel.children.Row2Score.TextGUIRendererComponent.Text=='')
            -- 2026-10-18: the emblem is a plain image, and returning home with the same emblem never
            -- re-assigns (reloads) it, which used to pop its size for a frame.
            local emblem=panel.children.Row1Emblem.SpriteGUIRendererComponent
            assert(emblem.ImageRUID=='emblem' and emblem.Type==ImageType.Simple)
            -- Route ImageRUID through a proxy so every write is counted.
            local writes,stored=0,emblem.ImageRUID
            rawset(emblem,'ImageRUID',nil)
            setmetatable(emblem,{__index=function(t,k) if k=='ImageRUID' then return stored end end,
                __newindex=function(t,k,v) if k=='ImageRUID' then writes=writes+1 stored=v else rawset(t,k,v) end end})
            presenter:RenderRows({standings={{rank=1,displayName='긴 원정대 이름',played=30,points=91,performance=123456,isPlayer=true}}})
            assert(writes==0,'unchanged emblem was re-assigned on refresh')
            assert(panel.children.ColumnScore.TextGUIRendererComponent.Text=='ui.league.column_score')
            -- 2026-10-24: a duel season shows its win rate (single games) or game difference (series), never the
            -- hidden HP tie-break score.
            local duelRows={{rank=1,displayName='A',played=5,wins=3,roundDiff=4,points=9,performance=42292},
                {rank=2,displayName='B',played=5,wins=0,roundDiff=-7,points=0,performance=0}}
            presenter:RenderRows({standingsMetric='WIN_RATE',standings=duelRows})
            assert(panel.children.ColumnScore.TextGUIRendererComponent.Text=='ui.league.column_win_rate')
            assert(panel.children.Row1Score.TextGUIRendererComponent.Text=='60%')
            assert(panel.children.Row2Score.TextGUIRendererComponent.Text=='0%')
            presenter:RenderRows({standingsMetric='ROUND_DIFF',standings=duelRows})
            assert(panel.children.ColumnScore.TextGUIRendererComponent.Text=='ui.league.column_round_diff')
            assert(panel.children.Row1Score.TextGUIRendererComponent.Text=='+4')
            assert(panel.children.Row2Score.TextGUIRendererComponent.Text=='-7')
        ''')

    def test_zone_bands_follow_tier_cutoffs(self):
        h = create_harness()
        h.load_class("HeadquartersLeaguePresenterLogic", {"RenderRows", "ResolveDisplayRows", "ResolveZones", "RenderZoneLegend", "FormatTeamName", "FormatScore"})
        h.load_class("LeagueZonePresentationLogic", {"ResolveZone", "BuildRuleText"})
        h.lua.execute(r'''
            function Color(r,g,b,a) return {r=r,g=g,b=b,a=a} end
            function DataRef(value) return value end
            _PresentationCopyCatalogLogic={Text=function(self,key)
                if key=='ui.league.zone_promote' then return 'top {n}' end
                if key=='ui.league.zone_relegate' then return 'from {n}' end
                return key end, ContentText=function(self,a,b,c) return c end}
            _LeagueEmblemCatalogLogic={GetEmblemRuid=function() return '' end}
            paths={}
            local prefix='/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeaguePanel'
            local function cell(path, sprite)
                local e={Enable=true,TextGUIRendererComponent={Text=''}}
                if sprite then e.SpriteGUIRendererComponent={} end
                paths[path]=e
                return e
            end
            for i=1,12 do
                cell(prefix..'/Row'..i, true); cell(prefix..'/Row'..i..'Name'); cell(prefix..'/Row'..i..'Zone', true)
            end
            legend=cell(prefix..'/ZoneLegend')
            _EntityService={GetEntityByPath=function(self,path) return paths[path] end}
            local p=_HeadquartersLeaguePresenterLogic
            p.RowCount=12; p.RowPathPrefix=prefix..'/Row'; p.EnsureRows=function() end
            local function league(tier, direct, relegate, has)
                local rows={}
                for i=1,12 do rows[i]={rank=i,displayName='T'..i,isPlayer=i==12} end
                return {hasSeason=true,tierId=tier,phase='REGULAR',standings=rows,promoteDirectRank=direct,
                    playoffFromRank=0,playoffToRank=0,relegateFromRank=relegate,hasRelegation=has}
            end
            local function zone(i) return paths[prefix..'/Row'..i..'Zone'] end
            p:RenderRows(league('SILVER',2,11,true))
            assert(zone(1).Enable and zone(2).Enable and not zone(3).Enable and not zone(10).Enable)
            assert(zone(11).Enable and zone(12).Enable)
            assert(zone(1).SpriteGUIRendererComponent.Color.g > zone(1).SpriteGUIRendererComponent.Color.r, 'promotion is green')
            assert(zone(12).SpriteGUIRendererComponent.Color.r > zone(12).SpriteGUIRendererComponent.Color.g, 'relegation is red')
            assert(legend.Enable and legend.TextGUIRendererComponent.Text:find('top 2') and legend.TextGUIRendererComponent.Text:find('from 11'))
            p:RenderRows(league('BRONZE',2,11,false))
            assert(zone(1).Enable and zone(2).Enable and not zone(11).Enable and not zone(12).Enable, 'bronze never relegates')
            assert(not legend.TextGUIRendererComponent.Text:find('from'))
            p:RenderRows(league('DIAMOND',0,11,true))
            assert(not zone(1).Enable and not zone(2).Enable and zone(11).Enable and zone(12).Enable, 'diamond never promotes')
            assert(not legend.TextGUIRendererComponent.Text:find('top'))
            p:RenderRows({hasSeason=false})
            assert(not legend.Enable)
            for i=1,12 do assert(not zone(i).Enable) end
        ''')

    def test_dynamic_objective_copy_is_translated_and_registered(self):
        with (DATA / "LocaleLiveServiceData.csv").open(encoding="utf-8-sig", newline="") as source:
            rows = {row["Key"]: row for row in csv.DictReader(source)}
        with (DATA / "ContentLocaleKeys.csv").open(encoding="utf-8-sig", newline="") as source:
            registered = {row["localeKey"] for row in csv.DictReader(source)}
        keys = "achievements_summary claim_all claim_short claim_success claimed completed gold in_progress locked points reset_hint retry sort_hint".split()
        for suffix in keys:
            key = "ui.p2.objectives." + suffix
            self.assertIn(key, registered)
            for language in ("ko", "en"):
                self.assertTrue(rows[key][language].strip(), (key, language))
        h = create_harness()
        h.load_class("PresentationCopyCatalogLogic", {"NormalizeText"})
        copy = h.classes["PresentationCopyCatalogLogic"]
        self.assertEqual(copy.NormalizeText(copy, rows["ui.p2.objectives.points"]["en"]), " pts")
        self.assertIn("\n", rows["ui.p2.objectives.sort_hint"]["ko"])


if __name__ == "__main__":
    unittest.main()
