"""Authored metric bucket admission/reuse; no native storage or live account access."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class DiagnosticBucketCapacityTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('DiagnosticLogLogic')
        self.h.lua.execute('''
            diagnostic=_DiagnosticLogLogic
            methods={'Activity','GetAndWait','BatchGetAndWait','GetSortedAndWait','GetPagesAndWait',
                'DeleteAndWait','BatchDeleteAndWait','TransactDeleteAndWait','SortableSetAndWait',
                'IncreaseAndWait','SetAndWait','BatchSetAndWait','SetByInfoAndWait','BatchSetByInfoAndWait',
                'UpdateAndWait','TransactSetAndWait','TransactSetByInfoAndWait'}
            function install(limit)
                diagnostic:InstallPolicy({DIAGNOSTIC_CHANNEL_BUDGET=200,DIAGNOSTIC_STORAGE_BUCKET_LIMIT=limit})
                diagnostic:ConfigureStorageMetrics(true)
            end
            function record(method,reason)
                local observed=diagnostic:BeginStorageObservation('SHARED_GET',method,{payload='x'},1,reason,1)
                diagnostic:FinishStorageObservation(observed,0,'x')
                return observed
            end
            function fillNativeOverflow()
                for _,method in ipairs(methods)do record(method,'NATIVE')end
            end
        ''')

    def test_all_supported_native_methods_stay_within_minimum_bucket_limit(self):
        self.h.lua.execute('''
            install(16);fillNativeOverflow()
            local snapshot=diagnostic:StorageMetricsSnapshot()
            assert(#snapshot.buckets<=16,'minimum capacity exceeded: '..#snapshot.buckets)
            assert(snapshot.schemaVersion==1 and snapshot.actualPlatformBalanceKnown==false)
        ''')

    def test_full_regular_window_cannot_overflow_default_128_bucket_limit(self):
        self.h.lua.execute('''
            install(128)
            for index=1,112 do assert(record('GetAndWait','REGULAR_'..index)~=nil)end
            fillNativeOverflow()
            assert(#diagnostic:StorageMetricsSnapshot().buckets<=128,'default capacity exceeded')
        ''')

    def test_full_capacity_reuses_existing_bucket_without_resetting_its_evidence(self):
        self.h.lua.execute('''
            install(16);fillNativeOverflow()
            local before=diagnostic:StorageMetricsSnapshot()
            assert(#before.buckets<=16,'capacity exceeded before reuse')
            local prior=diagnostic._T.storageMetricState.buckets['OTHER|GetAndWait|OTHER']
            local attempts=prior.attempts
            local observed=record('GetAndWait','LATER_REASON')
            assert(observed~=nil and observed.bucket==prior and prior.attempts==attempts+1)
            assert(#diagnostic:StorageMetricsSnapshot().buckets==#before.buckets)
            local snapshot=diagnostic:StorageMetricsSnapshot();snapshot.buckets[1].latency[1]=999
            assert(diagnostic:StorageMetricsSnapshot().buckets[1].latency[1]~=999)
        ''')


if __name__ == '__main__':
    unittest.main()
