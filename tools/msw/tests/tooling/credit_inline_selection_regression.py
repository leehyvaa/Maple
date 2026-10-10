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


def normalized(value):
    if isinstance(value, str):
        try:
            return normalized(json.loads(value))
        except (ValueError, TypeError):
            return value
    if isinstance(value, dict):
        return {key: normalized(child) for key, child in value.items()}
    if isinstance(value, list):
        return [normalized(child) for child in value]
    return value


def state(case):
    import credit_connected_bootstrap_probe as bootstrap
    g = case.lua.globals()
    return normalized({'logical': bootstrap._collect_current_logical(case),
                       'stores': bootstrap.plain(case, g.bootStores),
                       'io': bootstrap.plain(case, g.bootIo)[case.current_io_start:],
                       'sharedIo': bootstrap.plain(case, g.stage3GlobalIo),
                       'sortedIo': bootstrap.plain(case, g.stage3SortableIo)})


class CreditInlineSelectionRegression(unittest.TestCase):
    def test_current_observer_preserves_result_all_domains_and_native_io(self):
        import credit_connected_bootstrap_probe as bootstrap
        plain = cycle.prepare_current_cycle()
        original = cycle.call_current_cycle(plain)
        with selection.observe_cycles() as cases:
            observed = cycle.prepare_current_cycle()
            observed.lua.execute('''
                currentOriginalCalls=0
                local original=_LiveAutoExplorationApplicationLogic.Execute
                _LiveAutoExplorationApplicationLogic.Execute=function(...)
                    currentOriginalCalls=currentOriginalCalls+1
                    return original(...)
                end
            ''')
            result = cycle.call_current_cycle(observed)
        self.assertEqual(len(cases), 1)
        self.assertEqual(1, observed.lua.globals().currentOriginalCalls)
        self.assertTrue(result.ok)
        self.assertEqual(normalized(bootstrap.plain(plain, original)),
                         normalized(bootstrap.plain(observed, result)))
        self.assertEqual(state(plain), state(observed))
        self.assertEqual('EPHEMERAL_RUN_V1', observed.current_dispatch['storageModel'])
        self.assertNotIn('liveCheckpoint', observed.current_dispatch['headerKeys'])
        report = selection.read_observation(observed)
        self.assertTrue(report['complete'])
        self.assertEqual({'CURRENT_SUCCESS': 1}, report['gateCounts'])
        for row in report['rows']:
            self.assertTrue(all(isinstance(value, (str, int, float, bool)) for value in row.values()))
            self.assertFalse({'body', 'jobId', 'profileCode', 'reference', 'keys', 'values'} & row.keys())

    def test_original_native_exception_is_propagated_without_helper_replacement(self):
        case = cycle.prepare_current_cycle()
        case.lua.execute('''
            normalJson=_HttpService.JSONEncode
            _HttpService.JSONEncode=function() error('HOST_ENCODE_FAILURE') end
            failingJson=_HttpService.JSONEncode
        ''')
        selection.install_observer(case)
        with self.assertRaisesRegex(Exception, 'HOST_ENCODE_FAILURE'):
            cycle.call_current_cycle(case)
        self.assertTrue(case.lua.eval('_HttpService.JSONEncode==failingJson'))
        case.lua.execute('_HttpService.JSONEncode=normalJson')
        report = selection.read_observation(case)
        self.assertEqual({'ORIGINAL_FAILURE': 1}, report['gateCounts'])
        self.assertFalse(report['rows'][0]['originalReturned'])
        self.assertFalse(report['rows'][0]['originalOk'])

    def test_bounded_observation_drops_metadata_not_the_original_result(self):
        case = cycle.prepare_current_cycle()
        selection.install_observer(case)
        case.lua.execute('''
            -- Diagnostic saturation, not a fabricated game state.
            for index=1,4096 do inlineSelectionRows[index]={gate='TEST_BUFFER_ENTRY'} end
        ''')
        self.assertTrue(cycle.call_current_cycle(case).ok)
        report = selection.read_observation(case)
        self.assertEqual(4096, report['calls'])
        self.assertEqual(1, report['dropped'])
        self.assertFalse(report['complete'])

    def test_metadata_failure_cannot_change_original_storage_or_result(self):
        import credit_connected_bootstrap_probe as bootstrap
        plain = cycle.prepare_current_cycle()
        expected = cycle.call_current_cycle(plain)
        observed = cycle.prepare_current_cycle()
        selection.install_observer(observed)
        observed.lua.execute('inlineSelectionRows=nil')
        actual = cycle.call_current_cycle(observed)
        self.assertEqual(normalized(bootstrap.plain(plain, expected)),
                         normalized(bootstrap.plain(observed, actual)))
        self.assertEqual(state(plain), state(observed))
        self.assertEqual(1, observed.lua.globals().inlineSelectionErrors)

    def test_context_restores_factory_after_caller_exception(self):
        factory = cycle.prepare_current_cycle
        with self.assertRaisesRegex(RuntimeError, 'HOST_CALLER_FAILURE'):
            with selection.observe_cycles():
                self.assertIsNot(cycle.prepare_current_cycle, factory)
                raise RuntimeError('HOST_CALLER_FAILURE')
        self.assertIs(cycle.prepare_current_cycle, factory)

    def test_failed_report_preserves_original_error_even_with_broken_output(self):
        factory = cycle.prepare_current_cycle
        with patch.object(cycle, 'prepare_current_cycle', side_effect=RuntimeError('HOST_SOURCE_DRIFT')):
            with patch('builtins.print', side_effect=BrokenPipeError()):
                with self.assertRaisesRegex(RuntimeError, 'HOST_SOURCE_DRIFT'):
                    selection.build_report()
        self.assertIs(cycle.prepare_current_cycle, factory)

    def test_retired_writer_option_rejected_before_current_factory(self):
        with patch.object(cycle, 'prepare_current_cycle') as factory:
            with self.assertRaisesRegex(ValueError, 'LEGACY_EXPLORATION_WRITER_REMOVED'):
                selection.build_report(active_run_v5=True)
            factory.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
