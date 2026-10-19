"""Launch-unverified features stay closed: notice popups, Maker-only entry points and auto-scored minigames."""
import csv
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

DESK = ROOT / 'RootDesk/MyDesk'
CATALOGS = DESK / 'Data/Catalogs'
GATE_KEYS = ['ui.headquarters.launch_gate.alliance', 'ui.headquarters.launch_gate.champions',
             'ui.headquarters.launch_gate.maintenance', 'ui.headquarters.launch_gate.live_maintenance']


def source(rel):
    return (DESK / rel).read_text(encoding='utf-8')


def rule_value(name, rule_id):
    with open(CATALOGS / name, encoding='utf-8-sig', newline='') as handle:
        for row in csv.DictReader(handle):
            if row['ruleId'] == rule_id:
                return row
    return None


class LaunchFeatureGate(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('LaunchFeatureGateLogic', {'NoticeKey', 'IsBlocked', 'BlockWithNotice', 'IsMakerOnlyVisible'})
        h.lua.execute('''
            published = false
            Environment = {IsPublishedPlay=function() return published end}
            shown = {}
            _NoticePopupLogic = {Show=function(_, message, reason) table.insert(shown, reason .. '=' .. message) return true end}
            _PresentationCopyCatalogLogic = {Text=function(_, key) return 'T:' .. key end}
        ''')

    def test_gated_features_show_their_notice_in_maker_and_live(self):
        self.h.lua.execute('''
            local gate = _LaunchFeatureGateLogic
            for _, live in ipairs({false, true}) do
                published = live
                shown = {}
                assert(gate:BlockWithNotice('ALLIANCE') and gate:BlockWithNotice('CHAMPIONS'))
                assert(gate:BlockWithNotice('RETIREMENT') and gate:BlockWithNotice('CRYSTAL_PAYMENT'))
                assert(shown[1] == 'LAUNCH_GATE_ALLIANCE=T:ui.headquarters.launch_gate.alliance', shown[1])
                assert(shown[2] == 'LAUNCH_GATE_CHAMPIONS=T:ui.headquarters.launch_gate.champions', shown[2])
                assert(shown[3] == 'LAUNCH_GATE_RETIREMENT=T:ui.headquarters.launch_gate.maintenance', shown[3])
                assert(shown[4] == 'LAUNCH_GATE_CRYSTAL_PAYMENT=T:ui.headquarters.launch_gate.maintenance', shown[4])
                assert(not gate:BlockWithNotice('SHOP') and #shown == 4, 'ungated feature passes silently')
            end
        ''')

    def test_transfer_market_opens_in_maker_but_stays_closed_live(self):
        # 2026-10-09: the market is open in Maker for verification; the published world still shows the notice.
        self.h.lua.execute('''
            local gate = _LaunchFeatureGateLogic
            published = false;shown = {}
            assert(not gate:BlockWithNotice('TRANSFER_MARKET') and #shown == 0)
            published = true
            assert(gate:BlockWithNotice('TRANSFER_MARKET'))
            assert(shown[1] == 'LAUNCH_GATE_TRANSFER_MARKET=T:ui.headquarters.launch_gate.live_maintenance', shown[1])
        ''')

    def test_maker_bypass_and_maker_only_visibility_never_reach_live(self):
        self.h.lua.execute('''
            local gate = _LaunchFeatureGateLogic
            gate.MakerBypass = true
            published = false
            assert(not gate:IsBlocked('ALLIANCE') and gate:IsMakerOnlyVisible())
            published = true
            assert(gate:IsBlocked('ALLIANCE') and not gate:IsMakerOnlyVisible())
        ''')

    def test_entry_points_check_the_gate_before_opening(self):
        hq = source('Expedition/UI/HeadquartersLifecycleSupportLogic.mlua')
        for feature, opener in [('TRANSFER_MARKET', '_UIScreenStateLogic:Navigate("OPEN_TRANSFER_MARKET"'),
                                ('ALLIANCE', 'context.Navigate("ALLIANCE"'),
                                ('CHAMPIONS', 'context.Navigate("CHAMPIONS"')]:
            gate = hq.index(f'BlockWithNotice("{feature}")')
            self.assertLess(gate, hq.index(opener), feature)
        retire = source('Expedition/UI/ExpeditionMaintenanceLifecycleSupportLogic.mlua')
        body = retire[retire.index('method void SupportOpenRetirement'):]
        self.assertLess(body.index('BlockWithNotice("RETIREMENT")'), body.index('OPEN_RETIREMENT'))
        shop = source('Season/UI/ShopUILogic.mlua')
        self.assertEqual(shop.count('BlockWithNotice("CRYSTAL_PAYMENT")'), 2)
        prompt = shop.index('_WorldShopService:PromptPurchase')
        self.assertLess(shop.rindex('BlockWithNotice("CRYSTAL_PAYMENT")', 0, prompt), prompt)

    def test_mutation_and_history_show_only_in_maker_while_auto_is_live(self):
        dispatch = source('Expedition/UI/ExpeditionDispatchUILogic.mlua')
        self.assertIn('self.MutationButton.Entity.Enable = _LaunchFeatureGateLogic:IsMakerOnlyVisible()', dispatch)
        self.assertRegex(dispatch, r'history\.Enable = step == "DUNGEON" and _LaunchFeatureGateLogic:IsMakerOnlyVisible\(\)')
        # 2026-10-18: auto exploration and league auto progress are open in live play (the clear rule is server-side).
        toggle = dispatch[dispatch.index('method void RefreshAutoExploreToggle'):]
        toggle = toggle[:toggle.index('\n\t@ExecSpace')]
        self.assertNotIn('IsMakerOnlyVisible', toggle)
        league = source('League/UI/LeagueEntryUILogic.mlua')
        self.assertNotRegex(league, r'AutoProgress[^\n]*IsMakerOnlyVisible')
        self.assertNotIn('not _LaunchFeatureGateLogic:IsMakerOnlyVisible() then return end', league)

    def test_notice_copy_exists_in_every_language(self):
        with open(CATALOGS / 'LocaleHeadquartersData.csv', encoding='utf-8-sig', newline='') as handle:
            rows = {row['Key']: row for row in csv.DictReader(handle)}
        keys = set((CATALOGS / 'ContentLocaleKeys.csv').read_text(encoding='utf-8-sig').split())
        for key in GATE_KEYS:
            self.assertIn(key, rows)
            self.assertIn(key, keys)
            for lang in ['ko', 'en', 'zh-cn', 'zh-tw', 'ja', 'es']:
                self.assertTrue(rows[key][lang], f'{key}:{lang}')
            for lang in ['en', 'zh-cn', 'zh-tw', 'ja', 'es']:
                self.assertIsNone(re.search('[가-힣]', rows[key][lang]), f'{key}:{lang}')
        self.assertIn('현재 개최되지 않았습니다', rows['ui.headquarters.launch_gate.champions']['ko'])

    def test_invasion_off_and_all_ingame_minigames_auto_resolve(self):
        self.assertEqual(rule_value('ExplorationNumericRuleData.csv', 'INVASION_CHANCE_BP')['value'], '0')
        # All in-game kinds use server scoring; practice and per-kind authoring settings stay intact.
        self.assertEqual(rule_value('ExplorationNumericRuleData.csv', 'MANUAL_MINIGAME_AUTO_RESOLVE')['value'], '1')
        for kind, value in (('MINING', '0'), ('LOCKPICK', '0'), ('ARROW_DODGE', '0'), ('SPIKE_PATH', '1')):
            self.assertEqual(rule_value('ExplorationNumericRuleData.csv', f'MANUAL_MINIGAME_AUTO_{kind}')['value'], value)
        self.assertEqual(rule_value('ManualPresentationRuleData.csv', 'MINIGAME_AUTO_SITE_SECONDS')['value'], '2.4')
        command = source('Exploration/Domain/ManualExplorationCommandDomainLogic.mlua')
        self.assertIn('self:SupportAutoMiniGameArgument(run, party, argument)', command)
        controller = source('Exploration/Presentation/ManualExplorationMiniGameControllerLogic.mlua')
        self.assertIn('self.PracticeCompletionHandler == nil and activity ~= nil and activity.autoResolve == true',
                      controller)


class AutoMiniGameArgument(unittest.TestCase):
    def setUp(self):
        self.h = h = create_harness()
        h.load_class('ManualExplorationCommandDomainLogic', {'SupportAutoMiniGameArgument'})
        h.lua.execute('''
            autoRule = 1
            perKind = {}
            _ExplorationRuleCatalogLogic = {GetInteger=function(_, id)
                if id == 'MANUAL_MINIGAME_AUTO_RESOLVE' then return autoRule end
                assert(string.sub(id, 1, 21) == 'MANUAL_MINIGAME_AUTO_') return perKind[id] or 0 end,
                IsManualMiniGameAutoResolved=ManualMiniGameAutoResolvedByRules}
            _AutoExplorationCombatLogic = {BuildMiniGameScore=function(_, run, party, kind) return 50 + #kind end}
        ''')

    def test_server_replaces_the_client_score_and_keeps_the_token(self):
        self.h.lua.execute('''
            local cmd = _ManualExplorationCommandDomainLogic
            local party = {pendingActivity={kind='FARMING', miniGameKind='MINING_TIMING', phase='SITE'}}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 'tok:MINING_TIMING:100') == 'tok:MINING_TIMING:63')
            party.pendingActivity = {kind='TREASURE_CHEST', miniGameKind='LOCKPICK'}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 'c:LOCKPICK:0') == 'c:LOCKPICK:58')
            party.pendingActivity = {kind='NONE'}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 'x:y:5') == 'x:y:5')
            autoRule = 0
            party.pendingActivity = {kind='FARMING', miniGameKind='MINING_TIMING'}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 'tok:MINING_TIMING:100') == 'tok:MINING_TIMING:100')
            -- Per-kind switch: a server-scored trap kind still replaces the score while the global switch is off.
            perKind.MANUAL_MINIGAME_AUTO_SPIKE_PATH = 1
            party.pendingActivity = {kind='FARMING', miniGameKind='SPIKE_PATH', phase='TRAP'}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 't:SPIKE_PATH:100') == 't:SPIKE_PATH:60')
            party.pendingActivity = {kind='FARMING', miniGameKind='ARROW_DODGE', phase='TRAP'}
            assert(cmd:SupportAutoMiniGameArgument({}, party, 't:ARROW_DODGE:100') == 't:ARROW_DODGE:100')
        ''')


if __name__ == '__main__':
    unittest.main()
