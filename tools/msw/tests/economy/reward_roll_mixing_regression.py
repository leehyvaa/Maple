"""Per-kill reward rolls are independent in new runs; saved runs keep their legacy rolls (2026-10-14).

DJB2 moved by exactly one when only a salt's last digit changed, so "normal-equipment:1".."9" rolled
consecutive values: a run dropped equipment on nearly every kill or on none. New runs stamp
rewardRollRuleVersion and pass the hash through MixHashV2; runs saved without the stamp keep the exact
legacy values so retries, reloads and in-progress cargo rebuild unchanged.
"""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness

PRIME = 2147483647
KILLS = 60
CHANCE_BP = 1000


def legacy_roll(run_id, seed, salt, maximum):
    value = max(1, seed)
    for byte in (run_id + ':' + salt).encode():
        value = (value * 33 + byte) % PRIME
    return value % maximum


class RewardRollMixingRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('DeterministicRandomLogic')
        self.policy = self.h.load_class('SettlementRewardPolicyLogic', only={'StableRewardRoll'})
        self.h.lua.execute('V2="reward-roll-mixed-v2"')

    def run_table(self, run_id, seed, shape):
        lua = self.h.lua
        version = lua.eval('V2')
        if shape == 'legacy':
            return lua.table_from({'runId': run_id, 'seed': seed, 'manual': lua.table_from({'seed': seed})})
        if shape == 'manual':
            return lua.table_from({'runId': run_id, 'seed': seed,
                'manual': lua.table_from({'rewardRollRuleVersion': version})})
        if shape == 'auto':
            simulation = lua.table_from({'run': lua.table_from({'rewardRollRuleVersion': version})})
            return lua.table_from({'runId': run_id, 'seed': seed, 'autoSimulation': simulation})
        return lua.table_from({'runId': run_id, 'seed': seed, 'rewardRollRuleVersion': version})

    def roll(self, run, salt, maximum):
        return self.policy.StableRewardRoll(self.policy, run, salt, maximum)

    def successes(self, run):
        return sum(self.roll(run, 'normal-equipment:' + str(index), 10000) < CHANCE_BP
            for index in range(1, KILLS + 1))

    def test_saved_runs_without_the_stamp_keep_exact_legacy_rolls(self):
        for index in range(40):
            run_id, seed = 'legacy-run-' + str(index), 1000003 * index + 17
            run = self.run_table(run_id, seed, 'legacy')
            for salt in ('normal-equipment:1', 'normal-equipment:37', 'boss-equipment', 'x:level'):
                for maximum in (10000, 3, 7):
                    self.assertEqual(self.roll(run, salt, maximum), legacy_roll(run_id, seed, salt, maximum))

    def test_every_carrier_of_the_stamp_selects_the_mixed_roll(self):
        for shape in ('manual', 'auto', 'top'):
            run = self.run_table('stamped-run', 4242, shape)
            rolls = [self.roll(run, 'normal-equipment:' + str(index), 10000) for index in range(1, 10)]
            spreads = [b - a for a, b in zip(rolls, rolls[1:])]
            self.assertNotEqual(spreads, [1] * 8, shape + ' still rolls consecutive values')

    def test_new_runs_drop_per_kill_like_independent_rolls(self):
        runs = 400
        legacy = [self.successes(self.run_table('run-' + str(i), 7919 * i + 3, 'legacy')) for i in range(runs)]
        mixed = [self.successes(self.run_table('run-' + str(i), 7919 * i + 3, 'manual')) for i in range(runs)]
        # The legacy roll reproduces the live report: some runs drop on (nearly) every kill, most on none.
        self.assertGreater(sum(count == 0 for count in legacy), runs // 2)
        self.assertTrue(any(count >= 40 for count in legacy))
        # Independent 10% rolls over 60 kills: P(0) is about 0.2% and 20+ is practically impossible.
        self.assertLessEqual(sum(count == 0 for count in mixed), runs // 50)
        self.assertEqual(max(mixed) < 20, True, 'a mixed run dropped on ' + str(max(mixed)) + ' of 60 kills')
        mean = sum(mixed) / runs
        variance = sum((count - mean) ** 2 for count in mixed) / runs
        self.assertAlmostEqual(mean, KILLS * CHANCE_BP / 10000, delta=0.6)
        self.assertLess(variance, 8.0)

    def test_only_new_runs_are_stamped_and_load_never_backfills(self):
        domain = (ROOT / 'RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua').read_text(encoding='utf-8-sig')
        versions = (ROOT / 'RootDesk/MyDesk/Exploration/Util/ExplorationRunVersionLogic.mlua').read_text(encoding='utf-8-sig')
        build = domain.split('method table BuildInitialRunState', 1)[1].split('\n\tend', 1)[0]
        self.assertIn('rewardRollRuleVersion = _ExplorationRunVersionLogic.RewardRollRuleVersion', build)
        self.assertEqual(domain.count('rewardRollRuleVersion'), 1, 'a load path must not backfill the stamp')
        self.assertRegex(versions, r'property string RewardRollRuleVersion = "reward-roll-mixed-v2"')


if __name__ == '__main__':
    unittest.main(verbosity=2)
