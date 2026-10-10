"""Authored checkpoint/retention methods with a controllable native storage port."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.builder-work/ui-review-deps'))
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class CheckpointArchiveRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        cls.lua = cls.h.lua
        cls.h.load_class('MasterDataValueLogic', {'CopyValue', 'CopyJsonSafe', 'ContainsEveryKey'})
        cls.h.load_class('ExplorationCheckpointStorageLogic')
        cls.h.load_class('AutoSnapshotRetentionLogic', {'SaveArchive', 'LoadArchive', 'DeleteArchive'})
        cls.h.load_class('ExplorationResultCodecLogic', {'PruneRetiredReportFields'})

    def setUp(self):
        # This fixture keeps the legacy writer as its control. The derived tag
        # regression supplies native tag metadata and enables that writer explicitly.
        self.lua.globals()._AutoSnapshotRetentionLogic.TaggedArchiveWritesEnabled = False
        self.lua.execute('''
            records={}; manifests={}; failSet=false; failDelete=false
            owner={PlayerComponent={ProfileCode='test-profile'}}
            _PersistenceDomainRegistryLogic={ActiveRunKey='ActiveRun',GetDescriptor=function()return {} end}
            _PersistencePayloadCodecLogic={
                EncodePayload=function(_,raw)
                    if _HttpService:JSONDecode(raw).schemaVersion~=1 then return {ok=false,code='PERSIST_CODEC_SCHEMA'} end
                    return {ok=true,storedJson=raw}
                end,
                DecodePayload=function(_,raw)return {ok=true,logicalJson=raw} end}
            _DungeonResultReportLogic={PruneRetiredFields=function()end}
            storage={
                BatchSetAndWait=function(_,values)
                    local written={}
                    for key,value in pairs(values) do
                        if not failSet or #written==0 then
                            records[key]=value;table.insert(written,key)
                        end
                    end
                    return failSet and 1000006 or 0,written
                end,
                BatchGetAndWait=function(_,keys)
                    local rows={}
                    for _,key in ipairs(keys) do
                        if records[key] then table.insert(rows,{KeyInfo={Key=key},Value=records[key]}) end
                    end
                    return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                end,
                BatchDeleteAndWait=function(_,keys)
                    if failDelete then return 1000006,{} end
                    for _,key in ipairs(keys) do records[key]=nil end
                    return 0,keys
                end}
            _DataStorageService={GetUserDataStorage=function()return storage end}
            _SharedEndgameStorageLogic={
                SaveUserJson=function(_,entity,key,value)
                    assert(#_HttpService:JSONEncode(value)<=300000,'native value limit exceeded')
                    manifests[key]=copy(value);return {ok=true,code='OK',value=copy(value)}
                end,
                LoadUserJson=function(_,entity,key)
                    return {ok=manifests[key]~=nil,code=manifests[key] and 'OK' or 'USER_JSON_LOAD_1000002',
                        value=copy(manifests[key])}
                end,
                DeleteUserJson=function(_,entity,key)manifests[key]=nil;return {ok=true,code='OK'} end}
            archive={schemaVersion=2,explorationId='auto-test',storageKey='auto-snapshot:auto-test',
                purgeAtUtcMs=1000000,replay={battleReplays={{replay={cues={{kind='TEST',
                    text=string.rep('한글',50000)}}}}}}}
        ''')

    def test_unicode_chunks_round_trip_and_delete(self):
        self.lua.execute('''
            local saved=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,archive=archive})
            assert(saved.ok and saved.reference.count==2)
            for _,raw in pairs(records) do assert(utf8.len(raw)~=nil and #raw<=280000) end
            local loaded=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
            assert(loaded.ok and loaded.value.archive.replay.battleReplays[1].replay.cues[1].text==
                archive.replay.battleReplays[1].replay.cues[1].text)
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,saved.reference))
            assert(next(records)==nil)
        ''')

    def test_partial_write_does_not_publish_a_reference(self):
        self.lua.execute('''
            failSet=true
            local saved=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,archive=archive})
            assert(not saved.ok and saved.reference==nil)
        ''')

    def test_missing_chunk_fails_closed(self):
        self.lua.execute('''
            local saved=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,archive=archive})
            records[saved.reference.prefix..':2']=nil
            local loaded=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
            assert(not loaded.ok and loaded.code=='CHECKPOINT_CHUNK_MISSING')
        ''')

    def test_large_archive_uses_manifest_and_restores_complete_history(self):
        self.lua.execute('''
            local saved=_AutoSnapshotRetentionLogic:SaveArchive(owner,archive)
            assert(saved.ok and saved.value.replay~=nil)
            local manifest=manifests[archive.storageKey]
            assert(manifest.schemaVersion==3 and manifest.detailCheckpoint~=nil and manifest.replay==nil)
            restored=_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)
        ''')
        encode = self.lua.globals()._HttpService.JSONEncode
        self.assertEqual(json.loads(encode(self.lua.globals()._HttpService, self.lua.globals().archive)),
                         json.loads(encode(self.lua.globals()._HttpService, self.lua.globals().restored)))

    def test_failed_chunk_cleanup_keeps_manifest_for_retry(self):
        self.lua.execute('''
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            failDelete=true
            local failed=_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey)
            assert(not failed.ok and manifests[archive.storageKey]~=nil)
            failDelete=false
            assert(_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey).ok)
            assert(manifests[archive.storageKey]==nil and next(records)==nil)
            assert(_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey).ok)
        ''')

    def test_legacy_archive_still_loads_without_checkpoint(self):
        self.lua.execute('''
            archive.replay.battleReplays[1].replay.cues[1].text='small'
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(manifests[archive.storageKey].detailCheckpoint==nil)
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey).replay~=nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
