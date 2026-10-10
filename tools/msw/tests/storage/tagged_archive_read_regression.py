"""Authored immutable archive tag lookup: exact refs, failures, fallback and retention.

The native port records tags explicitly. It is not a Maker/billing measurement.
"""
from __future__ import annotations
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
sys.path[:0]=[str(ROOT/'tools/msw/tests/storage'),str(ROOT/'tools/msw')]
import exploration_checkpoint_archive_regression as checkpoint

class TaggedArchiveReadRegression(checkpoint.CheckpointArchiveRegression):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.h.load_class("ExplorationCheckpointCodecLogic")
        cls.h.load_class("ExplorationResultCodecLogic", {"PruneRetiredReportFields"})
    def setUp(self):
        super().setUp()
        self.lua.execute(r'''
            tagMetadata={}; tagCalls={set=0,list=0,get=0}; listFailure=0; listNotLast=false
            hideTaggedKey=nil; duplicateTaggedKey=false; tagWrongWritten=false; tagResponseLost=false
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            local originalSet=storage.BatchSetAndWait
            local originalGet=storage.BatchGetAndWait
            local originalDelete=storage.BatchDeleteAndWait
            storage.BatchSetByInfoAndWait=function(self,tagged)
                tagCalls.set=tagCalls.set+1
                local values,infos={},{}
                for info,value in pairs(tagged) do
                    assert(info.Version=='' and #info.Tag<=64)
                    values[info.Key]=value;infos[info.Key]=info
                end
                local code,written=originalSet(self,values)
                local result={}
                for _,key in ipairs(written) do
                    tagMetadata[key]=infos[key]
                    result[#result+1]=tagWrongWritten and {Key='unrelated'} or infos[key]
                end
                return tagResponseLost and 1000004 or code,result
            end
            storage.BatchGetAndWait=function(self,keys)
                tagCalls.get=tagCalls.get+1
                return originalGet(self,keys)
            end
            storage.GetPagesAndWait=function(self,tag)
                tagCalls.list=tagCalls.list+1
                if listFailure~=0 then return listFailure,nil end
                local rows={}
                for key,info in pairs(tagMetadata) do
                    if info.Tag==tag and key~=hideTaggedKey and records[key]~=nil then
                        rows[#rows+1]={KeyInfo=info,Value=records[key]}
                    end
                end
                if duplicateTaggedKey and #rows>0 then rows[#rows+1]=rows[1] end
                return 0,{IsLastPage=not listNotLast,GetCurrentPageDatas=function()return rows end}
            end
            storage.BatchDeleteAndWait=function(self,keys)
                local code,deleted=originalDelete(self,keys)
                for _,key in ipairs(deleted) do tagMetadata[key]=nil end
                return code,deleted
            end
        ''')

    def tagged(self):
        self.lua.execute('''
            taggedRaw=_HttpService:JSONEncode({schemaVersion=1,archive=archive})
            taggedSaved=_ExplorationCheckpointStorageLogic:SaveTaggedEncoded(owner,taggedRaw)
            assert(taggedSaved.ok and taggedSaved.tagged and taggedSaved.reference.count==2)
            taggedReference=taggedSaved.reference
        ''')

    def test_tagged_chunks_round_trip_without_get(self):
        self.tagged()
        self.lua.execute('''
            local loaded=_ExplorationCheckpointStorageLogic:LoadTagged(owner,taggedReference)
            assert(loaded.ok and loaded.value.archive.storageKey==archive.storageKey)
            assert(tagCalls.set==1 and tagCalls.list==1 and tagCalls.get==0)
            for _,info in pairs(tagMetadata) do assert(info.Tag==taggedReference.prefix and info.Version=='') end
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,taggedReference))
            assert(next(records)==nil and next(tagMetadata)==nil)
        ''')

    def test_list_failure_or_partial_index_falls_back_to_exact_keys(self):
        self.tagged()
        for setup in ("listFailure=1000005", "listFailure=1000004", "listNotLast=true",
                      "hideTaggedKey=taggedReference.prefix..':2'"):
            with self.subTest(setup=setup):
                self.lua.execute('listFailure=0;listNotLast=false;hideTaggedKey=nil;tagCalls.get=0;'+setup)
                self.lua.execute('''
                    local loaded=_ExplorationCheckpointStorageLogic:LoadTagged(owner,taggedReference)
                    assert(loaded.ok and tagCalls.get==1)
                ''')

    def test_missing_corrupted_and_duplicate_rows_cannot_restore_partial_state(self):
        self.tagged()
        self.lua.execute('''
            local key=taggedReference.prefix..':2'
            local old=records[key]
            records[key]=nil
            local missing=_ExplorationCheckpointStorageLogic:LoadTagged(owner,taggedReference)
            assert(not missing.ok and missing.code=='CHECKPOINT_CHUNK_MISSING')
            records[key]=old..'!'
            local corrupt=_ExplorationCheckpointStorageLogic:LoadTagged(owner,taggedReference)
            assert(not corrupt.ok and corrupt.code=='CHECKPOINT_SIZE_MISMATCH')
            records[key]=old;duplicateTaggedKey=true;tagCalls.get=0
            local duplicate=_ExplorationCheckpointStorageLogic:LoadTagged(owner,taggedReference)
            assert(not duplicate.ok and duplicate.code=='CHECKPOINT_TAG_ROWS_INVALID' and tagCalls.get==0)
        ''')

    def test_partial_and_false_success_writes_never_publish_a_reference(self):
        for failure in ('failSet=true','tagWrongWritten=true','tagResponseLost=true'):
            with self.subTest(failure=failure):
                self.setUp()
                self.lua.execute(failure+'''
                    local raw=_HttpService:JSONEncode({schemaVersion=1,archive=archive})
                    local saved=_ExplorationCheckpointStorageLogic:SaveTaggedEncoded(owner,raw)
                    assert(not saved.ok and saved.reference==nil and next(records)==nil)
                ''')

    def test_archive_hint_rolls_back_without_rewrite_and_cleanup_remains_retryable(self):
        self.lua.execute('''
            local retention=_AutoSnapshotRetentionLogic
            retention.TaggedArchiveWritesEnabled=true
            local saved=retention:SaveArchive(owner,archive)
            assert(saved.ok and manifests[archive.storageKey].taggedDetail==true)
            local original=_HttpService:JSONEncode(archive)
            retention.TaggedArchiveWritesEnabled=false
            local restored=retention:LoadArchive(owner,archive.storageKey)
            assert(tagCalls.get==0 and tagCalls.list==1)
            taggedOriginalArchive=original
            taggedRestoredArchive=_HttpService:JSONEncode(restored)
            failDelete=true
            assert(not retention:DeleteArchive(owner,archive.storageKey).ok)
            assert(manifests[archive.storageKey]~=nil)
            failDelete=false
            assert(retention:DeleteArchive(owner,archive.storageKey).ok)
            assert(next(records)==nil and next(tagMetadata)==nil)
        ''')

        self.assertEqual(json.loads(str(self.lua.globals().taggedOriginalArchive)),
                         json.loads(str(self.lua.globals().taggedRestoredArchive)))

    def test_legacy_manifest_does_not_spend_list_budget(self):
        self.lua.execute('''
            _AutoSnapshotRetentionLogic.TaggedArchiveWritesEnabled=false
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(manifests[archive.storageKey].taggedDetail==nil)
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)~=nil)
            assert(tagCalls.list==0 and tagCalls.get==1)
        ''')

    def test_failed_replacement_keeps_confirmed_archive_until_successful_retry(self):
        self.lua.execute('''
            local retention=_AutoSnapshotRetentionLogic
            retention.TaggedArchiveWritesEnabled=true
            assert(retention:SaveArchive(owner,archive).ok)
            local confirmed=copy(manifests[archive.storageKey].detailCheckpoint)
            local originalText=archive.replay.battleReplays[1].replay.cues[1].text
            archive.replay.battleReplays[1].replay.cues[1].text=originalText..'retry'
            for attempt=1,2 do
                failSet=attempt==1
                tagResponseLost=attempt==2
                assert(not retention:SaveArchive(owner,archive).ok)
                assert(manifests[archive.storageKey].detailCheckpoint.prefix==confirmed.prefix)
                local restored=retention:LoadArchive(owner,archive.storageKey)
                assert(restored.replay.battleReplays[1].replay.cues[1].text==originalText)
            end
            failSet=false;tagResponseLost=false
            assert(retention:SaveArchive(owner,archive).ok)
            local restored=retention:LoadArchive(owner,archive.storageKey)
            assert(restored.replay.battleReplays[1].replay.cues[1].text==originalText..'retry')
            assert(retention:DeleteArchive(owner,archive.storageKey).ok)
            -- The old independently confirmed body was never the failed write's cleanup target.
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,confirmed))
            assert(next(records)==nil and next(tagMetadata)==nil)
        ''')

if __name__=='__main__':unittest.main(verbosity=2)
