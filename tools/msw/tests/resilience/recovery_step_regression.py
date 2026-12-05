"""Actual one-step product recovery against isolated storage and time ports."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
from storage_fault_port import StorageFaultPort


class RecoveryStepRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('PersistenceWriteRecoveryLogic', {'CompleteAck'})
        self.h.load_class('PersistenceRecoveryStepLogic', {'Resolve'})
        self.lua = self.h.lua
        self.lua.execute("wait=function()error('ONE_STEP_MUST_NOT_SLEEP')end")
        self.logic = self.lua.globals()._PersistenceRecoveryStepLogic

    def run_step(self, *, code=1000001, native_completed=True, rejected=False, allow=True,
                 seed=None, expected=None, before=None, absent=None, journal='', read_code=0,
                 read_delay=0, leave_on_read=False, write_fault=None):
        original = {'Resources': 'before', 'League': 'before'} if seed is None else seed
        expected = {'Resources': 'after', 'League': 'after'} if expected is None else expected
        before = {'Resources': 'before', 'League': 'before'} if before is None else before
        port = StorageFaultPort(maker=True, published=False, enabled=True, seed=original)
        if read_code or read_delay:
            port.inject('Get', code=read_code, delay=read_delay)
        if write_fault:
            port.inject('Set', **write_fault)
        active = [True]
        def read(keys):
            result, values = port.read(list(keys.values()))
            if leave_on_read:
                active[0] = False
            return self.lua.table_from({'code': result, 'values': self.lua.table_from(values) if values is not None else None})
        def write(values):
            result, keys = port.write(dict(values.items()), atomic=True)
            return self.lua.table_from({'code': result, 'keys': self.lua.table_from(keys)})
        request = self.lua.table_from({'code': code, 'nativeCompleted': native_completed,
            'writeRejected': rejected, 'allowReplay': allow, 'journalKey': journal,
            'values': self.lua.table_from(expected), 'before': self.lua.table_from(before),
            'absentBefore': self.lua.table_from(absent or {})})
        ports = self.lua.table_from({'alive': lambda: active[0], 'read': read, 'write': write})
        result = self.logic.Resolve(self.logic, request, ports)
        port.assert_isolated(original)
        return result, port

    def test_read_errors_are_one_attempt_no_replay_and_no_authored_wait(self):
        for code in (1000001, 1000004, 1000006, 1000005):
            result, port = self.run_step(read_code=code)
            self.assertFalse(result['ok'])
            self.assertEqual(result['resolution'], 'READ_FAILED')
            self.assertEqual(result['reads'], 1)
            self.assertEqual(result['retries'], 0)
            self.assertEqual(port.clock.seconds, 0)
            self.assertEqual(port.credits['Set'], 0)
            if code == 1000005:
                self.assertGreaterEqual(result['nextCheckDelay'], 60)

    def test_timeout_exception_and_inflight_never_replay_even_when_old_values_match(self):
        for code, completed in ((1000004, True), (-1, True), (1000001, False)):
            result, port = self.run_step(code=code, native_completed=completed)
            self.assertFalse(result['ok'])
            self.assertEqual(result['resolution'], 'UNCHANGED')
            self.assertEqual(port.credits['Set'], 0)
        result, port = self.run_step(code=1000004, native_completed=True, rejected=True)
        self.assertFalse(result['ok'], 'contradictory stale rejection marker must not make timeout replayable')
        self.assertEqual(port.credits['Set'], 0)

    def test_proven_internal_error_replays_identical_values_once(self):
        expected = {'Resources': 'after', 'League': 'after', 'opsjournal:frozen': 'receipt'}
        result, port = self.run_step(expected=expected, journal='opsjournal:frozen')
        self.assertTrue(result['ok'])
        self.assertEqual(result['retries'], 1)
        self.assertEqual(port.durable, expected)
        writes = [call for call in port.calls if call['operation'] == 'Set']
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0]['values'], expected)

    def test_committed_single_batch_and_journal_require_every_frozen_value(self):
        for values, journal in (({'Resources': 'after'}, ''),
                                ({'Resources': 'after', 'League': 'after'}, ''),
                                ({'Resources': 'after', 'opsjournal:frozen': 'receipt'}, 'opsjournal:frozen')):
            result, port = self.run_step(seed=values, expected=values, journal=journal)
            self.assertTrue(result['ok'])
            self.assertEqual(result['resolution'], 'COMMITTED')
            self.assertEqual(port.credits['Set'], 0)
        result, port = self.run_step(seed={'Resources': 'before', 'opsjournal:frozen': 'receipt'},
            expected={'Resources': 'after', 'opsjournal:frozen': 'receipt'}, journal='opsjournal:frozen')
        self.assertFalse(result['ok'])
        self.assertEqual(result['resolution'], 'CONFLICT')
        self.assertEqual(port.credits['Set'], 0)

    def test_partial_newer_and_absent_conflict_never_overwrite(self):
        for values in ({'Resources': 'after', 'League': 'before'},
                       {'Resources': 'newer-generation', 'League': 'before'}):
            result, port = self.run_step(seed=values)
            self.assertFalse(result['ok'])
            self.assertEqual(port.credits['Set'], 0)
            self.assertEqual(port.durable, values)
        result, port = self.run_step(seed={'new-key': 'someone-else'}, expected={'new-key': 'mine'},
                                      before={}, absent={'new-key': True})
        self.assertEqual(result['resolution'], 'CONFLICT')
        self.assertEqual(port.credits['Set'], 0)

    def test_present_empty_and_changed_preimages_are_conflicts_not_retryable_reads(self):
        for values in ({'Resources': '', 'League': 'before'},
                       {'Resources': 'newer-generation', 'League': 'before'},
                       {'League': 'before'}):
            result, port = self.run_step(seed=values)
            self.assertEqual(result['resolution'], 'CONFLICT')
            self.assertFalse(result['ok'])
            self.assertEqual(port.credits['Set'], 0)
        result, port = self.run_step(seed={'Resources': 'before', 'opsjournal:frozen': ''},
            expected={'Resources': 'after', 'opsjournal:frozen': 'receipt'}, journal='opsjournal:frozen')
        self.assertEqual(result['resolution'], 'CONFLICT')
        self.assertEqual(port.credits['Set'], 0)
        for code in (1000002, 1000003):
            result, port = self.run_step(read_code=code)
            self.assertEqual(result['resolution'], 'READ_INVALID')
            self.assertEqual(port.credits['Set'], 0)

    def test_partial_frozen_values_remain_unknown_even_for_previously_absent_keys(self):
        result, port = self.run_step(seed={'Resources': 'before', 'new-key': 'after'},
            expected={'Resources': 'after', 'new-key': 'after'}, before={'Resources': 'before'},
            absent={'new-key': True})
        self.assertEqual(result['resolution'], 'UNKNOWN')
        self.assertEqual(port.credits['Set'], 0)

    def test_native_reader_preserves_empty_value_and_rejects_malformed_rows(self):
        self.h.load_class('LiveOpsJournalStorageLogic', {'ReadRecoveryValues'})
        self.lua.execute('''
            recovery_test_rows={{KeyInfo={Key='opsjournal:frozen',Version='v1'},Value=''}}
            _DataStorageService={GetUserDataStorage=function()
                return {BatchGetAndWait=function()return 0,{IsLastPage=true,
                    GetCurrentPageDatas=function()return recovery_test_rows end}end}
            end}
            local owner={PlayerComponent={ProfileCode='isolated-recovery-test'}}
            local read=_LiveOpsJournalStorageLogic:ReadRecoveryValues(owner,{'opsjournal:frozen'})
            assert(read.code==0 and read.values['opsjournal:frozen']=='')
            recovery_test_rows={{KeyInfo={Key='opsjournal:frozen',Version='*0'}}}
            read=_LiveOpsJournalStorageLogic:ReadRecoveryValues(owner,{'opsjournal:frozen'})
            assert(read.code==0 and read.values['opsjournal:frozen']==nil)
            recovery_test_rows={{KeyInfo={Key='opsjournal:frozen',Version='v1'},Value=42}}
            read=_LiveOpsJournalStorageLogic:ReadRecoveryValues(owner,{'opsjournal:frozen'})
            assert(read.code==0 and read.invalid==true and read.values==nil)
        ''')

    def test_leave_after_read_and_slow_reads_do_not_create_second_write_or_sleep(self):
        result, port = self.run_step(leave_on_read=True)
        self.assertEqual(result['resolution'], 'CLOSING')
        self.assertEqual(port.credits['Set'], 0)
        for seconds in (3, 10, 30):
            result, port = self.run_step(read_code=1000006, read_delay=seconds)
            self.assertEqual(result['reads'], 1)
            self.assertEqual(port.clock.seconds, seconds)
            self.assertEqual(port.credits['Set'], 0)
        # Native elapsed time is separate from the already-returned pending UI response.

    def test_replay_failure_or_lost_ack_stays_unknown_without_second_attempt(self):
        for fault in ({'code': 1000001, 'commit': True}, {'code': 1000005},
                      {'throw': True, 'commit': True}, {'code': 0, 'success_keys': []}):
            result, port = self.run_step(write_fault=fault)
            self.assertFalse(result['ok'])
            self.assertEqual(result['reads'], 1)
            self.assertEqual(result['retries'], 1)
            self.assertEqual(len([call for call in port.calls if call['operation'] == 'Set']), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
