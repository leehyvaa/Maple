"""LIVE_V1 manual combat without commands equals the one-shot RunBattle result (tactical gear plan T-1).

The live path advances the same saved battle state through AdvanceBattleTo in server-clock steps and closes it
with FinishLiveBattle. Executes authored mLua with PowerHost; no account or storage is touched.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.combat.simulation_time_slicing_regression import make_host


def run_battle(h, scenario):
    return h.plain(h.call('HeadlessCombatLogic', 'RunBattle', scenario['snapshots'], scenario['encounter'], scenario['seed']))


def live_battle(h, scenario, step, interleave=None):
    state = h.call('HeadlessCombatLogic', 'BeginLiveBattle', scenario['snapshots'], scenario['encounter'], scenario['seed'])
    assert state is not None
    frames = 0
    while not h.call('HeadlessCombatLogic', 'IsLiveBattleFinished', state):
        target = int(state['currentTick'] or 0) + step
        h.call('HeadlessCombatLogic', 'AdvanceBattleTo', state, target)
        frames += 1
        if interleave is not None:
            interleave()
        assert frames < 100000
    return h.plain(h.call('HeadlessCombatLogic', 'FinishLiveBattle', state)), frames


class LiveManualCombatParityTests(unittest.TestCase):
    def test_live_steps_match_run_battle_for_every_fixture_scenario(self):
        direct, live = make_host(), make_host()
        scenarios_direct = direct.call('CombatDeterminismFixtureLogic', 'BuildScenarios')
        scenarios_live = live.call('CombatDeterminismFixtureLogic', 'BuildScenarios')
        for index in range(1, 7):
            for step in (1, 3):
                with self.subTest(scenario=index, step=step):
                    expected = run_battle(direct, scenarios_direct[index])
                    self.assertNotEqual(expected['winner'], 'INVALID')
                    actual, frames = live_battle(live, scenarios_live[index], step)
                    self.assertGreater(frames, 1)
                    self.assertEqual(expected, actual)
        self.assertEqual(direct.errors + live.errors, [])

    def test_other_battles_between_live_frames_do_not_mix_counters(self):
        direct, live = make_host(), make_host()
        scenarios_direct = direct.call('CombatDeterminismFixtureLogic', 'BuildScenarios')
        scenarios_live = live.call('CombatDeterminismFixtureLogic', 'BuildScenarios')
        expected = run_battle(direct, scenarios_direct[1])
        nested_expected = run_battle(direct, scenarios_direct[5])
        nested = []

        def other_battle():
            # An NPC battle on the same server frame between two live steps.
            if not nested:
                nested.append(run_battle(live, scenarios_live[5]))

        actual, _ = live_battle(live, scenarios_live[1], 2, other_battle)
        self.assertEqual(expected, actual)
        self.assertEqual([nested_expected], nested)
        self.assertEqual(live.errors, [])


if __name__ == '__main__':
    unittest.main()
