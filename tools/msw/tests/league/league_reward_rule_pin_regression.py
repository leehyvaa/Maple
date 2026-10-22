"""League score-only reward rule pin (2026-10-11).

The rule is pinned on the run when it starts, so matches already in flight and existing settlement envelopes
keep the payout they started with (a missing field means the legacy rule). This executes the production
ResolveLeagueRewardRule and checks that both run creators store its result on the object BuildRewardCargo
reads (manual: run.manual; live auto: session.run, which becomes run.autoSimulation.run or the manual
takeover run), and that BuildRewardCargo applies the transform only for the exact pinned rule id.
The cargo transform itself is executed in exploration/mana_settlement_pipeline_regression.py.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness, method_bodies

MYDESK = ROOT / 'RootDesk/MyDesk'


def body(relative, method):
    text = (MYDESK / relative).read_text(encoding='utf-8-sig')
    return next(row[2] for row in method_bodies(text) if row[0] == method)


class LeagueRewardRulePinTests(unittest.TestCase):
    def test_only_standard_league_squad_runs_are_pinned(self):
        h = create_harness()
        h.load_class('SquadRuleCatalogLogic', {'GetLeagueSquadId', 'GetLeagueScoreOnlyRewardRule',
                                               'ResolveLeagueRewardRule'})
        h.lua.execute(r'''
            local s=_SquadRuleCatalogLogic
            assert(s:ResolveLeagueRewardRule('squad-league','STANDARD')=='LEAGUE_SCORE_ONLY_V1')
            assert(s:ResolveLeagueRewardRule('squad-league','PRACTICE')=='')
            assert(s:ResolveLeagueRewardRule('squad-1','STANDARD')=='')
            assert(s:ResolveLeagueRewardRule('','STANDARD')=='')
        ''')

    def test_manual_and_live_auto_creators_pin_the_run_cargo_reads(self):
        manual = body('Exploration/State/PlayerRunStateSupportLogic.mlua', 'SupportStartRun')
        self.assertRegex(manual, r'ResolveLeagueRewardRule\(activeSquad\.squadId,\s*rewardMode\)')
        self.assertRegex(manual, r'manualRun\.leagueRewardRule\s*=\s*leagueRewardRule')
        auto = body('Exploration/State/PendingJobSupportLogic.mlua', 'SupportPersistAutoJob')
        self.assertRegex(auto, r'ResolveLeagueRewardRule\(active\.squadId,\s*rewardMode\)')
        self.assertRegex(auto, r'session\.run\.leagueRewardRule\s*=\s*leagueRewardRule')

    def test_league_runs_start_without_the_node_loot_rule(self):
        # 2026-10-23 (plan Equipment_Drop_Soul_Stone §4): league matches keep the pre-node-loot bag, with no
        # dungeon equipment record. The manual creator clears the rule before the entry record is written.
        manual = body('Exploration/State/PlayerRunStateSupportLogic.mlua', 'SupportStartRun')
        cleared = re.search(r'activeSquad\.squadId == _SquadRuleCatalogLogic:GetLeagueSquadId\(\) then\s*'
                            r'(?:--[^\n]*\n\s*)?manualRun\.nodeLootRuleVersion = nil', manual)
        self.assertIsNotNone(cleared)
        self.assertLess(cleared.start(), manual.index('_DungeonEquipmentDomainLogic:InitPartyEquipment'))
        auto = body('Exploration/State/PendingJobSupportLogic.mlua', 'SupportPersistAutoJob')
        self.assertRegex(auto, r'active\.squadId == _SquadRuleCatalogLogic:GetLeagueSquadId\(\) then\s*'
                               r'(?:--[^\n]*\n\s*)?session\.run\.nodeLootRuleVersion = nil')
        self.assertRegex(auto, r'party\.memberEquipment = nil')

    def test_cargo_transform_requires_the_exact_pinned_rule(self):
        cargo = body('Settlement/SettlementLogic.mlua', 'BuildRewardCargo')
        # The pin is read from the same run object the rest of the cargo uses (manual or auto session run).
        self.assertRegex(cargo, r'local manual\s*=\s*run\.manual or')
        guard = re.search(r'if manual ~= nil and \(manual\.leagueRewardRule or ""\) ~= ""\s*'
                          r'and manual\.leagueRewardRule == _SquadRuleCatalogLogic:GetLeagueScoreOnlyRewardRule\(\) then\s*'
                          r'self:ApplyLeagueScoreOnlyRule\(cargo\)', cargo)
        self.assertIsNotNone(guard, 'score-only transform must stay gated on the pinned rule id')


if __name__ == '__main__':
    unittest.main(verbosity=2)
