"""Bind restored auto detail to the authoritative job before publishing a replay.

Uses authored archive IO, current codecs/CSV aliases, job projection and final
response methods. Native JSON/storage are host ports. Bad stored associations
are deliberate inputs, not evidence of corruption in a real account. These
duplicate-settlement reads do not execute rewards, native transactions or RPCs.
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploration_checkpoint_archive_regression as archive_fixture
from checkpoint_decode_failure_regression import connect_actual_codec


class AutoArchiveDetailBindingRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive_fixture.CheckpointArchiveRegression.setUpClass()
        cls.h = archive_fixture.CheckpointArchiveRegression.h
        cls.lua = cls.h.lua

    def setUp(self):
        archive_fixture.CheckpointArchiveRegression.setUp(self)
        connect_actual_codec(self.h)
        self.h.load_class("ExplorationResultCodecLogic")
        for name, methods in (
            ("DungeonResultReportLogic", {"PruneRetiredFields"}),
            ("SharedEndgameStorageLogic", {"SaveUserJson", "LoadUserJson", "DeleteUserJson"}),
            ("PendingJobComponent", {"ProjectAutoJobForClient", "RestorePayload"}),
            ("PersistenceUnitOfWorkLogic", {"ChangedEntries"}),
            ("ExplorationSettlementServiceLogic", {"ClaimAutoFinalizeResponse", "AutoEnvelope"}),
        ):
            self.lua.globals()["_" + name] = self.h.load_class(name, methods)
        self.lua.execute('''
            userRecords={};userWrites=0;userReads=0
            storage.SetAndWait=function(_,key,raw)
                userWrites=userWrites+1;userRecords[key]=raw;return 0
            end
            storage.GetAndWait=function(_,key)
                userReads=userReads+1
                if userRecords[key]==nil then return 1000002,nil end
                return 0,userRecords[key]
            end
            storage.DeleteAndWait=function(_,key)
                userWrites=userWrites+1;userRecords[key]=nil;return 0
            end
            pending=_PendingJobComponent
            -- Current wallet balance is a read-only response port; this fixture settles no rewards.
            resources={GetData=function() return {gold=1234} end}
            archive.replay.dungeonId='DUNGEON_A'
            job={schemaVersion=1,jobType='AUTO_EXPLORATION',jobId=archive.explorationId,
                state='SETTLEMENT',version=7,snapshotStorageKey=archive.storageKey,
                snapshot={squadId='S01'},result={status='COMPLETE',score=42}}
            function storeDetail(value,chunked)
                value.replay.battleReplays[1].replay.cues[1].text=chunked and string.rep('x',300000) or 'small'
                assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,value).ok)
                local stored=_HttpService:JSONDecode(userRecords[value.storageKey])
                assert((stored.detailCheckpoint~=nil)==chunked)
            end
            function assertResponse(expectedDungeon)
                local data={schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=copy(job)}}
                pending:RestorePayload(_HttpService:JSONEncode(data))
                local raw=pending.PayloadJson
                local work={ok=true,entries={{target=pending,domainKey='PendingJobs',payloadJson=raw}}}
                local beforeStores=_HttpService:JSONEncode(userRecords)
                local beforeChunks=_HttpService:JSONEncode(records)
                local beforeWrites=userWrites
                local result=_ExplorationSettlementServiceLogic:ClaimAutoFinalizeResponse(owner,work,
                    {pending=pending,resources=resources},data,{ok=true,code='OK',mutated=false,duplicate=true,job=data.jobs['AUTO:S01']},
                    {mutated=false},job.jobId)
                assert(result.ok and result.code=='OK','completed response must remain available')
                local response=_HttpService:JSONDecode(result.payloadJson)
                assert(response.gold==1234,'completed response lost the current wallet balance')
                local delivered=response.job
                assert(delivered.jobId==job.jobId and delivered.state=='SETTLEMENT' and delivered.version==7)
                assert(delivered.result.status=='COMPLETE' and delivered.result.score==42)
                assert(pending.PayloadJson==raw and _HttpService:JSONEncode(data)==raw,'pending payload changed')
                assert(beforeStores==_HttpService:JSONEncode(userRecords),'stored detail changed')
                assert(beforeChunks==_HttpService:JSONEncode(records),'checkpoint chunks changed')
                assert(userWrites==beforeWrites,'read wrote native records')
                if expectedDungeon==false then
                    assert(delivered.result.replay==nil,'unbound detail was published for '..job.jobId)
                else
                    assert(delivered.result.replay and delivered.result.replay.dungeonId==expectedDungeon,
                        'matching detail was not restored')
                end
            end
        ''')

    def test_matching_archive_in_both_storage_formats(self):
        for chunked in (False, True):
            with self.subTest(chunked=chunked):
                self.lua.globals().chunked = chunked
                self.lua.execute("storeDetail(archive,chunked);assertResponse('DUNGEON_A')")

    def test_direct_archive_wrong_or_missing_identity_is_not_published(self):
        for field in ("explorationId", "storageKey"):
            for missing in (False, True):
                with self.subTest(field=field, missing=missing):
                    self.lua.globals().field = field
                    self.lua.globals().missing = missing
                    self.lua.execute('''
                        storeDetail(archive,false)
                        local wrong=copy(archive)
                        if missing then wrong[field]=nil else wrong[field]='other-expedition' end
                        userRecords[archive.storageKey]=_HttpService:JSONEncode(wrong)
                        assertResponse(false)
                    ''')

    def test_job_referencing_another_valid_archive_is_not_published(self):
        for chunked in (False, True):
            with self.subTest(chunked=chunked):
                self.lua.globals().chunked = chunked
                self.lua.execute('''
                    local other=copy(archive)
                    other.explorationId='auto-other';other.storageKey='auto-snapshot:auto-other'
                    other.replay.dungeonId='DUNGEON_B'
                    storeDetail(other,chunked)
                    job.snapshotStorageKey=other.storageKey
                    assertResponse(false)
                ''')

    def test_missing_detail_preserves_completed_response(self):
        self.lua.execute("assertResponse(false);assert(userReads==1)")

    def test_scalar_detail_reference_preserves_completed_response(self):
        for bad in (17, True, False):
            with self.subTest(reference=bad):
                self.lua.globals().badReference = bad
                self.lua.execute('''
                    assert(_SharedEndgameStorageLogic:SaveUserJson(owner,archive.storageKey,{schemaVersion=3,
                        explorationId=archive.explorationId,storageKey=archive.storageKey,detailCheckpoint=badReference}).ok)
                    assertResponse(false)
                ''')

    def test_scalar_detail_reference_is_rejected_before_checkpoint_load(self):
        for bad in (17, True, False):
            with self.subTest(reference=bad):
                self.lua.globals().badReference = bad
                self.lua.execute('''
                    assert(_SharedEndgameStorageLogic:SaveUserJson(owner,archive.storageKey,{schemaVersion=3,
                        explorationId=archive.explorationId,storageKey=archive.storageKey,detailCheckpoint=badReference}).ok)
                    local raw=userRecords[archive.storageKey];local writes=userWrites
                    local original=_ExplorationCheckpointStorageLogic.Load
                    local calls=0
                    _ExplorationCheckpointStorageLogic.Load=function(self,entity,reference)
                        calls=calls+1;return original(self,entity,reference)
                    end
                    local ok,value=pcall(function()return _AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)end)
                    _ExplorationCheckpointStorageLogic.Load=original
                    assert(userRecords[archive.storageKey]==raw and userWrites==writes and next(records)==nil)
                    assert(ok and value==nil,'scalar detail reference escaped the archive read boundary')
                    assert(calls==0,'non-table reference reached a table-typed method')
                ''')

    def test_scalar_detail_reference_cleanup_preserves_manifest(self):
        for bad in (17, True, False):
            with self.subTest(reference=bad):
                self.lua.globals().badReference = bad
                self.lua.execute('''
                    assert(_SharedEndgameStorageLogic:SaveUserJson(owner,archive.storageKey,{schemaVersion=3,
                        explorationId=archive.explorationId,storageKey=archive.storageKey,detailCheckpoint=badReference}).ok)
                    local raw=userRecords[archive.storageKey];local writes=userWrites
                    local original=_ExplorationCheckpointStorageLogic.Delete
                    local calls=0
                    _ExplorationCheckpointStorageLogic.Delete=function(self,entity,reference)
                        calls=calls+1;return original(self,entity,reference)
                    end
                    local ok,value=pcall(function()return _AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey)end)
                    _ExplorationCheckpointStorageLogic.Delete=original
                    assert(userRecords[archive.storageKey]==raw and userWrites==writes and next(records)==nil)
                    assert(ok and not value.ok and value.code=='AUTO_ARCHIVE_CHUNK_DELETE_FAILED',
                        'scalar detail reference escaped the archive cleanup boundary')
                    assert(calls==0,'non-table reference reached a table-typed method')
                ''')

    def test_live_projection_does_not_expose_or_load_archive_key(self):
        self.lua.execute("job.liveAuto=true;assertResponse(false);assert(userReads==0)")

    def test_invalid_detail_reference_fields_preserve_all_records(self):
        cases = (("prefix", None), ("prefix", 17), ("prefix", True), ("prefix", ""),
                 ("prefix", "outside-checkpoint"), ("count", None), ("count", True),
                 ("count", "2"), ("count", 0), ("count", -1), ("count", 1.5), ("count", 9))
        for field, value in cases:
            with self.subTest(field=field, value=value):
                self.lua.globals().badField = field
                self.lua.globals().badValue = value
                self.lua.execute('''
                    storeDetail(archive,true)
                    local manifest=_HttpService:JSONDecode(userRecords[archive.storageKey])
                    manifest.detailCheckpoint[badField]=badValue
                    userRecords[archive.storageKey]=_HttpService:JSONEncode(manifest)
                    records['outside-checkpoint:1']='unrelated data'
                    local beforeUsers=_HttpService:JSONEncode(userRecords)
                    local beforeChunks=_HttpService:JSONEncode(records)
                    local writes=userWrites
                    local original=storage.BatchDeleteAndWait
                    local calls=0
                    storage.BatchDeleteAndWait=function(self,keys)
                        calls=calls+1;return original(self,keys)
                    end
                    local ok,value=pcall(function()return _AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey)end)
                    storage.BatchDeleteAndWait=original
                    assert(ok and not value.ok and value.code=='AUTO_ARCHIVE_CHUNK_DELETE_FAILED',
                        'invalid reference fields did not return a cleanup failure')
                    assert(calls==0 and userWrites==writes,'invalid reference reached native deletion')
                    assert(_HttpService:JSONEncode(userRecords)==beforeUsers,'manifest changed')
                    assert(_HttpService:JSONEncode(records)==beforeChunks,'checkpoint or unrelated data changed')
                ''')

    def test_checkpoint_delete_preserves_nil_and_valid_count_boundaries(self):
        self.lua.execute('''
            local original=storage.BatchDeleteAndWait
            local calls=0
            storage.BatchDeleteAndWait=function(self,keys)
                calls=calls+1;return original(self,keys)
            end
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,nil) and calls==0)
            for _,count in ipairs({1,8}) do
                local prefix='exploration-checkpoint:boundary-'..tostring(count)
                for index=1,count do records[prefix..':'..tostring(index)]='chunk' end
                records[prefix..':9']='outside declared count'
                records['outside-checkpoint:1']='unrelated data'
                assert(_ExplorationCheckpointStorageLogic:Delete(owner,{prefix=prefix,count=count,bytes=count*5}))
                for index=1,count do assert(records[prefix..':'..tostring(index)]==nil) end
                assert(records[prefix..':9']=='outside declared count')
                assert(records['outside-checkpoint:1']=='unrelated data')
            end
            storage.BatchDeleteAndWait=original
            assert(calls==2 and userWrites==0)
        ''')

    def test_dispatch_snapshot_keeps_its_original_shared_load_contract(self):
        self.lua.execute('''
            local frozen={schemaVersion=1,snapshotRuleVersion='auto-snapshot-v4',squadId='S01',
                memberIds={'C1'},combatants={{characterId='C1'}}}
            assert(_SharedEndgameStorageLogic:SaveUserJson(owner,'auto-dispatch:test',frozen).ok)
            local raw=userRecords['auto-dispatch:test'];local writes=userWrites
            local loaded=_AutoSnapshotRetentionLogic:LoadArchive(owner,'auto-dispatch:test')
            assert(loaded.schemaVersion==1 and loaded.explorationId==nil and loaded.storageKey==nil)
            assert(loaded.combatants[1].characterId=='C1')
            assert(userRecords['auto-dispatch:test']==raw and userWrites==writes)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
