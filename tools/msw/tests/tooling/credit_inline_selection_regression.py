"""Observer neutrality over actual storage methods, not native workload evidence."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))

import credit_exploration_cycle_probe as cycle
import credit_inline_selection_probe as selection


class CreditInlineSelectionRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replays = cycle.produce_replays(1, 1)

    def test_observer_preserves_all_actions_records_io_and_whole_owner_costs(self):
        for inline in (False, True):
            with self.subTest(inline=inline):
                original = cycle.cycle(self.replays, inline=inline)
                with selection.observe_cycles() as cases:
                    observed = cycle.cycle(self.replays, inline=inline)
                self.assertEqual(len(cases), 1)
                for field in ('logicalSha256', 'publicRepliesSha256', 'totals', 'byPhase',
                              'commandCount', 'checkpointKeysCreated', 'checkpointKeysDeleted',
                              'remainingCheckpointKeys', 'maximumPendingJobsStoredBytes', 'archiveWrites'):
                    self.assertEqual(original[field], observed[field], field)
                report = selection.read_observation(cases[0])
                self.assertTrue(report['complete'], report['gateCounts'])
                self.assertEqual(report['calls'], 4)
                if inline:
                    self.assertGreater(report['gateCounts'].get('SELECTED', 0), 0)
                    for row in report['rows']:
                        self.assertEqual(row['mainCredits'], max(1, (row['storedBytes'] + 3999) // 4000))
                        self.assertIsInstance(row.get('candidateOwnerBytes'), int)
                else:
                    self.assertEqual(report['gateCounts'], {'WRITER_DISABLED': 4})
                for row in report['rows']:
                    self.assertTrue(all(isinstance(value, (str, int, float, bool)) for value in row.values()))
                    self.assertFalse({'body', 'jobId', 'profileCode', 'reference', 'keys', 'values'} & row.keys())

    def test_original_exception_restores_helpers_and_is_not_changed_into_success(self):
        case = cycle.prepare_cycle([], inline=True)
        case.lua.execute('''
            _ExplorationCheckpointStorageLogic.EncodeValue=function() error('HOST_ENCODE_FAILURE') end
            originalFailureEncode=_ExplorationCheckpointStorageLogic.EncodeValue
            originalFailureJson=_HttpService.JSONEncode
        ''')
        selection.install_observer(case)
        with self.assertRaisesRegex(Exception, 'HOST_ENCODE_FAILURE'):
            case.lua.globals().cycleCall('AUTO_STEP', '', 'observer-failure')
        self.assertTrue(case.lua.eval('_ExplorationCheckpointStorageLogic.EncodeValue==originalFailureEncode'))
        self.assertTrue(case.lua.eval('_HttpService.JSONEncode==originalFailureJson'))
        report = selection.read_observation(case)
        self.assertEqual(report['gateCounts'], {'ORIGINAL_FAILURE': 1})
        self.assertFalse(report['rows'][0]['originalReturned'])
        self.assertFalse(report['rows'][0]['originalOk'])

    def test_bounded_observation_drops_metadata_not_the_original_commit(self):
        case = cycle.prepare_cycle([], inline=True)
        selection.install_observer(case)
        case.lua.execute('''
            -- Synthetic diagnostic buffer saturation, not a fabricated account state.
            for index=1,4096 do inlineSelectionRows[index]={gate='TEST_BUFFER_ENTRY'} end
        ''')
        result = json.loads(case.lua.globals().cycleCall('AUTO_STEP', '', 'observer-cap'))
        self.assertTrue(result['ok'])
        report = selection.read_observation(case)
        self.assertEqual(report['calls'], 4096)
        self.assertEqual(report['dropped'], 1)
        self.assertFalse(report['complete'])

    def test_observation_failure_cannot_change_original_storage_or_result(self):
        plain = cycle.prepare_cycle([], inline=True)
        expected = plain.lua.globals().cycleCall('AUTO_STEP', '', 'observer-neutrality')
        observed = cycle.prepare_cycle([], inline=True)
        selection.install_observer(observed)
        observed.lua.execute('inlineSelectionRows=nil')
        actual = observed.lua.globals().cycleCall('AUTO_STEP', '', 'observer-neutrality')
        self.assertEqual(json.loads(actual), json.loads(expected))
        for name in ('cycleRecords', 'cycleIo'):
            def value(case):
                g = case.lua.globals()
                return json.loads(str(g._HttpService.JSONEncode(g._HttpService, g[name])))
            self.assertEqual(value(plain), value(observed), name)
        self.assertEqual(observed.lua.globals().inlineSelectionErrors, 1)

    def test_context_restores_factory_after_caller_exception(self):
        factory = cycle.prepare_cycle
        with self.assertRaisesRegex(RuntimeError, 'HOST_CALLER_FAILURE'):
            with selection.observe_cycles():
                self.assertIsNot(cycle.prepare_cycle, factory)
                raise RuntimeError('HOST_CALLER_FAILURE')
        self.assertIs(cycle.prepare_cycle, factory)

    def test_failed_lifecycle_keeps_original_exception_even_when_diagnostic_output_fails(self):
        import credit_full_flow_probe as full_flow
        factory = cycle.prepare_cycle
        for broken_output in (False, True):
            with self.subTest(broken_output=broken_output):
                with patch.object(full_flow, 'build_actual_lifecycle_report', side_effect=RuntimeError('HOST_SOURCE_DRIFT')):
                    with patch('builtins.print', side_effect=BrokenPipeError() if broken_output else None):
                        with self.assertRaisesRegex(RuntimeError, 'HOST_SOURCE_DRIFT'):
                            selection.build_report()
                self.assertIs(cycle.prepare_cycle, factory)


if __name__ == '__main__':
    unittest.main(verbosity=2)
