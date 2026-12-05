"""Row12: authored archive/checkpoint failure provenance and immutable references.

Native storage/JSON and the account codec are explicit host ports. No reward or
login completion is inferred from an archive write. No Maker/live storage calls.
"""
import sys
import json
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import exploration_checkpoint_archive_regression as fixture
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class ArchiveFailureProvenanceRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.CheckpointArchiveRegression.setUpClass()
        cls.h = fixture.CheckpointArchiveRegression.h
        cls.lua = cls.h.lua
        cls.h.load_class('AutoSnapshotRetentionLogic', {'Archive'})
        cls.h.load_class('SharedEndgameStorageLogic', {'SaveUserJson', 'LoadUserJson'})
        cls.shared = cls.lua.globals()._SharedEndgameStorageLogic
        cls.h.load_class('ExplorationJournalStorageLogic', {'EncodeArchive'})
        cls.h.load_class('ExplorationJournalCodecLogic')

    def setUp(self):
        fixture.CheckpointArchiveRegression().setUp()
        self.lua.globals()._SharedEndgameStorageLogic.SaveUserJson = self.shared.SaveUserJson
        self.lua.execute('''
            _AutoSnapshotRetentionLogic.DetailRetentionMs=3600000
            _AutoSnapshotRetentionLogic.MaxSummaryHistory=100
            _AutoSnapshotRetentionLogic.CompressArchiveWritesEnabled=false
            _AutoSnapshotRetentionLogic.ArchivePacketWritesEnabled=false
            archiveCode=0;archiveAck='ALL';setCalls=0;deleteCalls=0
            records['existing-receipt']='unchanged receipt'
            storage.SetAndWait=function(_,key,raw)
                setCalls=setCalls+1
                if archiveCode==0 then records[key]=raw end
                return archiveCode
            end
            storage.BatchSetAndWait=function(_,values)
                setCalls=setCalls+1;local keys={}
                if archiveCode==0 then
                    for key,raw in pairs(values)do records[key]=raw;table.insert(keys,key)end
                end
                if archiveAck=='MISSING' then return 0,{} end
                if archiveAck=='DUPLICATE' then for i=2,#keys do keys[i]=keys[1]end end
                return archiveCode,keys
            end
            local remove=storage.BatchDeleteAndWait
            storage.BatchDeleteAndWait=function(_,keys)
                deleteCalls=deleteCalls+1
                for _,key in ipairs(keys)do assert(key~='existing-receipt')end
                return remove(storage,keys)
            end
            data={jobs={schemaVersion=1},autoSnapshotArchive={schemaVersion=1},autoResultHistory={schemaVersion=1}}
            job={jobId='auto-test',dungeonId='test',snapshot={squadId='squad',memberIds={'character'}},
                settlementId='frozen-settlement',settlementDraftStorageKey='auto-settlement-draft:existing',
                state='CLAIMABLE',result={status='FROZEN'}}
            simulation={run={graph={}},report={summary={gold=1},retained='small'}}
            function attempt_archive()
                local before=_HttpService:JSONEncode(job)
                local result=_AutoSnapshotRetentionLogic:Archive(owner,data,job,simulation,1)
                if not result.ok then assert(_HttpService:JSONEncode(job)==before,'failed archive published owner metadata')end
                assert(records['existing-receipt']=='unchanged receipt')
                return result
            end
        ''')

    def test_direct_native_errors_retain_exact_code_and_never_publish_job_or_retry(self):
        for code in (1000001, 1000004, 1000005, 1000006):
            with self.subTest(code=code):
                self.lua.globals().archiveCode = code
                before = self.lua.globals().setCalls
                result = self.lua.globals().attempt_archive()
                self.assertFalse(result.ok)
                self.assertEqual(result.nativeCode, code)
                self.assertEqual(result.code, 'AUTO_ARCHIVE_SAVE_USER_JSON_SAVE_' + str(code))
                self.assertEqual(result.failureStage, 'ARCHIVE_BODY_WRITE')
                self.assertEqual(self.lua.globals().setCalls, before + 1)
                self.assertEqual(self.lua.globals().deleteCalls, 0)

    def test_chunk_native_errors_and_bad_ack_remain_distinct_without_owner_publication(self):
        self.lua.execute("simulation.report.retained=string.rep('x',300000)")
        for code, ack, detail in [(1000001, 'ALL', 'NATIVE_WRITE_FAILED'),
                                  (1000004, 'ALL', 'NATIVE_WRITE_FAILED'),
                                  (1000005, 'ALL', 'NATIVE_WRITE_FAILED'),
                                  (1000006, 'ALL', 'NATIVE_WRITE_FAILED'),
                                  (0, 'MISSING', 'ACK_INCOMPLETE'),
                                  (0, 'DUPLICATE', 'ACK_KEYS_INVALID')]:
            with self.subTest(code=code, ack=ack):
                self.lua.globals().archiveCode, self.lua.globals().archiveAck = code, ack
                before = self.lua.globals().setCalls
                result = self.lua.globals().attempt_archive()
                self.assertFalse(result.ok)
                self.assertEqual(result.nativeCode, code)
                self.assertEqual(result.failureStage, 'ARCHIVE_CHUNK_WRITE')
                self.assertEqual(result.detailCode, detail)
                self.assertEqual(result.code, 'AUTO_ARCHIVE_SAVE_CHECKPOINT_SAVE_FAILED')
                self.assertEqual(self.lua.globals().setCalls, before + 1)
                self.assertIsNone(self.lua.globals().records['auto-snapshot:auto-test'])

    def test_hard_limits_fail_before_native_io_and_keep_existing_reward_references(self):
        self.lua.execute('''
            simulation.report.retained=string.rep('x',2240001)
            local result=attempt_archive()
            assert(not result.ok and result.code=='AUTO_ARCHIVE_SAVE_CHECKPOINT_TOO_LARGE')
            assert(result.nativeCode==nil and result.detailCode=='CHECKPOINT_TOO_LARGE')
            assert(result.failureStage=='ARCHIVE_PREPARE' and setCalls==0 and deleteCalls==0)
            local packet=_ExplorationJournalStorageLogic:EncodeArchive({schemaVersion=2,padding=simulation.report.retained})
            assert(not packet.ok and packet.code=='JOURNAL_VALUE_LIMIT',packet.code)
            assert(setCalls==0 and deleteCalls==0 and job.state=='CLAIMABLE')
            assert(job.settlementId=='frozen-settlement' and job.settlementDraftStorageKey=='auto-settlement-draft:existing')
        ''')

    def test_normal_archive_still_uses_one_body_write_and_adds_no_persistent_fields(self):
        self.lua.execute('''
            local result=attempt_archive();assert(result.ok and setCalls==1 and deleteCalls==0)
            local body=_HttpService:JSONDecode(records['auto-snapshot:auto-test'])
            assert(body.schemaVersion==2 and body.report.retained=='small' and body.report.summary.gold==1)
            assert(body.nativeCode==nil and body.failureStage==nil and body.detailCode==nil)
            assert(job.snapshotRetained==true and job.snapshotStorageKey=='auto-snapshot:auto-test')
            assert(job.settlementId=='frozen-settlement' and job.settlementDraftStorageKey=='auto-settlement-draft:existing')
        ''')

    def test_actual_a23_json_reader_writer_roundtrip_keeps_normal_fields_and_byte_count(self):
        source = subprocess.check_output(['git', 'show',
            'a23a64a6:RootDesk/MyDesk/Shared/Storage/SharedEndgameStorageLogic.mlua'],
            cwd=ROOT).decode('utf-8-sig')
        self.lua.execute('oldArchiveStorage={};storage.GetAndWait=function(_,key)return 0,records[key]end')
        for name, params, body in method_bodies(source):
            if name not in ('SaveUserJson', 'LoadUserJson'):
                continue
            args = [p.strip().split()[-1] for p in params.split(',') if p.strip()]
            self.lua.globals().oldArchiveStorage[name] = self.lua.eval('function(self,' + ','.join(args) + ')\n' +
                lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.globals().currentArchiveStorage = self.shared
        self.lua.execute('''
            assert(attempt_archive().ok and setCalls==1)
            local raw=records['auto-snapshot:auto-test']
            local loaded=oldArchiveStorage:LoadUserJson(owner,'auto-snapshot:auto-test');assert(loaded.ok)
            assert(oldArchiveStorage:SaveUserJson(owner,'auto-snapshot:auto-test',loaded.value).ok)
            assert(#records['auto-snapshot:auto-test']==#raw and setCalls==2)
            local current=currentArchiveStorage:LoadUserJson(owner,'auto-snapshot:auto-test');assert(current.ok)
            archiveBefore=raw;archiveAfter=_HttpService:JSONEncode(current.value)
        ''')
        self.assertEqual(json.loads(self.lua.globals().archiveBefore), json.loads(self.lua.globals().archiveAfter))


if __name__ == '__main__':
    unittest.main(verbosity=2)
