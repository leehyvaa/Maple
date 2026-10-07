"""Actual shared dungeon snapshot query with explicit native pages and policy inputs.

Checks observation bytes/privacy and unchanged read/error/call-count contracts.
Native storage, indexing, clock and catalog policy are host ports, not MSW runtime.
"""
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness


class SharedSnapshotQueryObservationRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.lua = self.h.lua
        for name in ("DiagnosticLogLogic", "MasterDataValueLogic", "SharedStorageBatchLogic",
                     "SharedEndgameStorageSupportLogic", "FixedPointMathLogic"):
            self.h.load_class(name)
        self.lua.execute('''
            _DiagnosticLogLogic:ConfigureStorageMetrics(true)
            _UtilLogic.ElapsedSeconds=100
            local rules={BASIS_POINTS_DENOMINATOR=10000,DUNGEON_USER_TOLERANCE_BP=1000,
                DUNGEON_SIMILAR_POWER_PERCENT=100,DUNGEON_HIGH_POWER_PERCENT=150,POWER_RATIO_SCALE=100}
            _SnapshotMatchCatalogLogic={GetRuleInteger=function(_,key) assert(rules[key]);return rules[key] end}
            rawOne=_HttpService:JSONEncode({snapshotId='snapshot:secret-one',publicOwnerId='secret-other-one',
                version=1,expiresAtUtcMs=2000,power=1000,privateUserId='',padding=string.rep('private-body',500)})
            rawTwo=_HttpService:JSONEncode({snapshotId='snapshot:secret-two',publicOwnerId='secret-other-two',
                version=1,expiresAtUtcMs=2000,power=1500,privateUserId=''})
            batchCode,pageCode=0,0
            batchCalls,pageCalls,moveCalls,currentCalls,writes=0,0,0,0,0
            page={index=1,IsLastPage=false}
            function page:GetCurrentPageDatas()
                currentCalls=currentCalls+1
                if self.index==1 then return {{KeyInfo={Key='snapshot:secret-one'},Value=rawOne}} end
                return {{KeyInfo={Key='snapshot:secret-two'},Value=rawTwo}}
            end
            function page:LoadNextPageAndWait() pageCalls=pageCalls+1;return pageCode end
            function page:MoveToNextPageAndWait() moveCalls=moveCalls+1;self.index=2;self.IsLastPage=true end
            native={}
            function native:BatchGetAndWait(keys)
                batchCalls=batchCalls+1
                assert(#keys==2 and keys[1]=='snapshot:secret-one' and keys[2]=='snapshot:secret-two')
                if batchCode~=0 then return batchCode,nil end
                return 0,page
            end
            native.BatchSetAndWait=function() writes=writes+1;error('unexpected write') end
            _DataStorageService={GetGlobalDataStorage=function(_,name) assert(name=='snapshot-fixture');return native end}
            _EndgameSnapshotStorageLogic={GetSnapshotStorage=function()return native end,
                GetPowerIndex=function()return {} end}
            port={policyReady=true,snapshotStorageName='snapshot-fixture',snapshotQueryLimitMax=4,
                ensureMakerCaches=function()end,isDurableRelease=function()return true end,
                appendIndexedSnapshotKeys=function(_,minimum,maximum,limit,keys,seen)
                    if #keys==0 then
                        table.insert(keys,'snapshot:secret-one');table.insert(keys,'snapshot:secret-two')
                    end
                end}
        ''')

    def query(self):
        g = self.lua.globals()
        return g._SharedEndgameStorageSupportLogic.SupportQueryDungeonSnapshots(
            g._SharedEndgameStorageSupportLogic, g.port, 1000, "secret-current-owner", 1000)

    def metric(self):
        g = self.lua.globals()
        snapshot = g._DiagnosticLogLogic.StorageMetricsSnapshot(g._DiagnosticLogLogic)
        raw = g._HttpService.JSONEncode(g._HttpService, snapshot)
        self.assertNotIn("secret-", raw)
        self.assertNotIn("private-body", raw)
        rows = [r for r in json.loads(raw)["buckets"] if r["site"] == "SNAPSHOT_QUERY"]
        self.assertEqual(len(rows), 1)
        return rows[0]

    def assert_native_counts(self, batch, current, page, move):
        g = self.lua.globals()
        self.assertEqual((g.batchCalls, g.currentCalls, g.pageCalls, g.moveCalls, g.writes),
                         (batch, current, page, move, 0))

    def test_initial_batch_and_next_page_observe_actual_bytes_without_payloads(self):
        result = self.query()
        self.assertTrue(result.ok)
        self.assertEqual([result.snapshots[i].snapshotId for i in (1, 2)],
                         ["snapshot:secret-one", "snapshot:secret-two"])
        self.assert_native_counts(1, 2, 1, 1)
        row = self.metric()
        self.assertEqual((row["attempts"], row["completions"], row["pageLoads"],
                          row["requestedKeys"], row["observedKeys"], row["incompleteReads"]),
                         (2, 2, 1, 2, 2, 0))
        g = self.lua.globals()
        sizes = [len(v.encode("utf-8")) for v in (g.rawOne, g.rawTwo)]
        self.assertEqual(row["returnedBytes"], sum(sizes))
        self.assertEqual(row["attemptedModelCredits"], sum((n + 3999) // 4000 for n in sizes))

    def test_batch_and_page_error_codes_remain_failures_without_retry_or_move(self):
        for boundary in ("batchCode", "pageCode"):
            with self.subTest(boundary=boundary):
                self.setUp()
                self.lua.globals()[boundary] = 1000005
                result = self.query()
                self.assertFalse(result.ok)
                self.assertEqual(result.code, "SNAPSHOT_QUERY_1000005" if boundary == "batchCode"
                                 else "SNAPSHOT_PAGE_1000005")
                self.assertEqual(len(result.snapshots), 0)
                self.assert_native_counts(1, 0 if boundary == "batchCode" else 1,
                                          0 if boundary == "batchCode" else 1, 0)
                row = self.metric()
                self.assertEqual((row["failures"], row["exhausted"], row["lastErrorCode"]),
                                 (1, 1, 1000005))

    def test_each_observation_exception_leaves_native_results_and_counts_unchanged(self):
        for method in ("BeginStorageObservation", "FinishStorageObservation", "TrackStorageReadPages",
                       "FindStorageReadObservation", "ObserveStorageReadPage", "BeginStoragePageObservation"):
            with self.subTest(method=method):
                self.setUp()
                self.lua.execute("_DiagnosticLogLogic." + method + "=function() error('observation-only') end")
                result = self.query()
                self.assertTrue(result.ok)
                self.assertEqual(len(result.snapshots), 2)
                self.assert_native_counts(1, 2, 1, 1)

    def test_nondurable_branch_has_no_native_read_or_phantom_observation(self):
        self.lua.execute("port.isDurableRelease=function()return false end;port.makerSnapshots={}")
        self.assertTrue(self.query().ok)
        self.assert_native_counts(0, 0, 0, 0)
        g = self.lua.globals()
        snapshot = g._DiagnosticLogLogic.StorageMetricsSnapshot(g._DiagnosticLogLogic)
        self.assertEqual(len(snapshot.buckets), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
