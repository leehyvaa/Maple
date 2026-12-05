"""Fault-port contracts and actual recovery execution; no Maker/native IO."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness
from storage_fault_port import FaultClock, StorageFaultPort


class AuthoredSharedStorageFaultGuard(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.shared = self.h.load_class('SharedStorageLogic')
        self.policy = self.h.load_class('ResiliencePolicyLogic')
        self.lua = self.h.lua
        self.lua.execute('''
            faultMaker=true;faultPublished=false;faultFlag=true
            Environment.IsMakerPlay=function() return faultMaker end
            Environment.IsPublishedPlay=function() return faultPublished end
            _OperationalFlagLogic={IsCachedFeatureEnabled=function(_,id)
                assert(id=='RESILIENCE_FAULT_INJECTION_ENABLED');return faultFlag end}
            _DataStorageService=setmetatable({}, {__index=function() error('fault guard touched native storage') end})
            log=function() end
        ''')

    def test_published_rejects_preloaded_fault_and_flag_even_with_maker_true(self):
        self.lua.execute('''
            faultPublished=true
            _SharedStorageLogic.FailureInjection={GET=3,CAS=2}
            assert(not _SharedStorageLogic:ShouldInjectFailure('GET'),'published used a preloaded fault')
            assert(_SharedStorageLogic.FailureInjection.GET==3)
            assert(not _SharedStorageLogic:ConfigureFailureInjection('CAS',9))
            assert(_SharedStorageLogic.FailureInjection.CAS==2)
            assert(not _ResiliencePolicyLogic:IsEnabled('RESILIENCE_FAULT_INJECTION_ENABLED'))
        ''')

    def test_only_maker_with_verified_flag_can_configure_or_consume(self):
        self.lua.execute('''
            for _,state in ipairs({{false,false},{false,true},{true,false}}) do
                faultMaker,faultFlag=state[1],state[2]
                _SharedStorageLogic.FailureInjection={GET=2}
                assert(not _SharedStorageLogic:ConfigureFailureInjection('GET',7))
                assert(not _SharedStorageLogic:ShouldInjectFailure('GET'))
                assert(_SharedStorageLogic.FailureInjection.GET==2)
            end
            faultMaker,faultFlag=true,true
            assert(_SharedStorageLogic:ConfigureFailureInjection('GET',15))
            assert(_SharedStorageLogic.FailureInjection.GET==10)
            assert(_SharedStorageLogic:ShouldInjectFailure('GET'))
            faultFlag=false
            assert(not _SharedStorageLogic:ShouldInjectFailure('GET'))
            assert(_SharedStorageLogic.FailureInjection.GET==9)
            faultFlag=true
            for i=1,9 do assert(_SharedStorageLogic:ShouldInjectFailure('GET')) end
            assert(not _SharedStorageLogic:ShouldInjectFailure('GET'))
            assert(not _SharedStorageLogic:ConfigureFailureInjection('UNKNOWN',1))
        ''')

    def test_unavailable_policy_never_changes_normal_storage_decision(self):
        self.lua.execute('''
            _SharedStorageLogic.FailureInjection={GET=2}
            _ResiliencePolicyLogic=nil
            assert(not _SharedStorageLogic:ShouldInjectFailure('GET'))
            assert(not _SharedStorageLogic:ConfigureFailureInjection('GET',5))
            _ResiliencePolicyLogic={IsEnabled=function()error('unavailable policy')end}
            assert(not _SharedStorageLogic:ShouldInjectFailure('GET'))
            assert(_SharedStorageLogic.FailureInjection.GET==2)
        ''')


class StorageFaultPortRegression(unittest.TestCase):
    def test_guard_rejects_published_unknown_environment_and_disabled_flag(self):
        for maker, published, enabled in ((True, True, True), (False, False, True),
                                           (True, False, False), (None, False, True), (True, None, True)):
            with self.subTest(maker=maker, published=published, enabled=enabled):
                with self.assertRaises(PermissionError):
                    StorageFaultPort(maker=maker, published=published, enabled=enabled)

    def test_ack_loss_late_commit_partial_and_versions_are_real_memory_effects(self):
        original = {'Resources': 'old', 'League': 'old'}
        port = StorageFaultPort(maker=True, published=False, enabled=True, seed=original)
        port.inject('Set', code=1000001, commit=True)
        self.assertEqual(port.write({'Resources': 'new'}, atomic=True), (1000001, []))
        self.assertEqual(port.durable['Resources'], 'new')
        port.inject('Set', code=1000004, late_commit=3)
        port.write({'League': 'late'}, atomic=True)
        self.assertEqual(port.durable['League'], 'old')
        port.clock.advance(3)
        self.assertEqual(port.durable['League'], 'late')
        port.inject('Set', code=1000006, commit=True, success_keys=['League'])
        self.assertEqual(port.write({'League': 'partial', 'Resources': 'not-stored'}), (1000006, ['League']))
        self.assertEqual(port.durable, {'Resources': 'new', 'League': 'partial'})
        self.assertEqual(port.write({'League': 'stale'}, versions={'League': '1'}), (1000003, []))
        self.assertEqual(port.durable['League'], 'partial')
        port.assert_isolated(original)

    def test_virtual_delay_3_10_30_and_utf8_credit_boundaries(self):
        for delay in (3, 10, 30):
            port = StorageFaultPort(maker=True, published=False, enabled=True)
            port.inject('Get', code=1000006, delay=delay)
            self.assertEqual(port.read(['missing']), (1000006, None))
            self.assertEqual(port.clock.seconds, delay)
            self.assertEqual(port.credits['Get'], 1)
        self.assertEqual(StorageFaultPort.cost('x' * 4000), 1)
        self.assertEqual(StorageFaultPort.cost('x' * 4001), 2)
        self.assertEqual(StorageFaultPort.cost('\uac00' * 1334), 2)

    def test_poison_and_close_fail_instead_of_escaping_to_native(self):
        port = StorageFaultPort(maker=True, published=False, enabled=True)
        with self.assertRaisesRegex(AssertionError, 'NATIVE_STORAGE_ACCESS'):
            port.poison_native('SetAndWait')
        with self.assertRaisesRegex(AssertionError, 'NATIVE_STORAGE_ACCESSED'):
            port.assert_isolated({})
        port.close()
        with self.assertRaisesRegex(AssertionError, 'FAULT_PORT_CLOSED'):
            port.write({'x': 'x'})

    def recovery(self, initial_code, *, alive=True, read_code=0, committed=False):
        harness = create_harness()
        harness.load_class('PersistenceWriteRecoveryLogic')
        lua = harness.lua
        port = StorageFaultPort(maker=True, published=False, enabled=True,
                                seed={'Resources': 'before', 'League': 'before'})
        frozen = {'Resources': 'after', 'League': 'after', 'opsjournal:stable': 'receipt'}
        if committed:
            port.durable.update(frozen)
        if read_code:
            for _ in range(3):
                port.inject('Get', code=read_code)
        def read(keys):
            code, values = port.read(list(keys.values()))
            return lua.table_from({'code': code, 'values': lua.table_from(values) if values is not None else None})
        def write(values):
            code, keys = port.write(dict(values.items()), atomic=True)
            return lua.table_from({'code': code, 'keys': lua.table_from(keys)})
        request = lua.table_from({'code': initial_code, 'values': lua.table_from(frozen),
            'before': lua.table_from({'Resources': 'before', 'League': 'before'}),
            'journalKey': 'opsjournal:stable', 'reason': 'LEAGUE_REWARD_CHEST'})
        ports = lua.table_from({'alive': lambda: alive, 'now': lambda: port.clock.seconds,
            'pause': port.clock.advance, 'read': read, 'write': write})
        recovery = lua.globals()._PersistenceWriteRecoveryLogic
        return recovery.Resolve(recovery, request, ports), port, frozen

    def test_actual_recovery_never_replays_timeout_or_failed_confirmation(self):
        for code in (1000001, 1000004, 1000006):
            result, port, _ = self.recovery(1000001, read_code=code)
            self.assertFalse(result['ok'])
            self.assertEqual(result['resolution'], 'READ_FAILED')
            self.assertFalse(any(call['operation'] == 'Set' for call in port.calls))
            self.assertEqual(port.durable, port.source)
        result, port, _ = self.recovery(1000004)
        self.assertFalse(result['ok'])
        self.assertFalse(any(call['operation'] == 'Set' for call in port.calls))

    def test_actual_recovery_quota_backoff_and_owner_leave_preserve_unknown(self):
        result, port, _ = self.recovery(1000001, read_code=1000005)
        self.assertEqual(result['nextCheckDelay'], 60)
        self.assertEqual(result['reads'], 1)
        self.assertEqual(port.credits['Set'], 0)
        result, port, _ = self.recovery(1000001, alive=False)
        self.assertEqual(result['resolution'], 'CLOSING')
        self.assertEqual(port.calls, [])

    def test_actual_recovery_exact_baseline_replays_frozen_bytes_once(self):
        result, port, frozen = self.recovery(1000001)
        self.assertTrue(result['ok'])
        writes = [call for call in port.calls if call['operation'] == 'Set']
        self.assertEqual(len(writes), 1)
        self.assertEqual(writes[0]['values'], frozen)
        self.assertEqual(port.durable, frozen)
        result, port, frozen = self.recovery(1000001, committed=True)
        self.assertTrue(result['ok'])
        self.assertEqual(result['resolution'], 'COMMITTED')
        self.assertEqual(port.credits['Set'], 0)


if __name__ == '__main__':
    unittest.main(verbosity=2)
