"""Manual replay compatibility and failure recovery with authored codecs and bounded native IO ports."""
import unittest

import manual_replay_identity_regression as identity_fixture
from checkpoint_decode_failure_regression import connect_actual_codec


class ManualReplayChunkRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        identity_fixture.ManualReplayIdentityRegression.setUpClass()
        cls.h = identity_fixture.ManualReplayIdentityRegression.h
        cls.lua = cls.h.lua
        cls.h.load_class('ExplorationCheckpointStorageLogic')
        cls.h.load_class('SharedEndgameStorageLogic', {'SaveUserJson', 'LoadUserJson', 'DeleteUserJson'})
        cls.h.load_class('SupportCaseReplayLogic')
        cls.h.load_class('PersistenceRecoveryLogic', {'ReadSource', 'CollectReferences'})

    def setUp(self):
        identity_fixture.ManualReplayIdentityRegression.setUp(self)
        self.lua.globals()._PersistenceDomainRegistryLogic.ActiveRunKey = 'ActiveRun'
        connect_actual_codec(self.h)
        self.lua.execute('''
            failChunks=false;failManifest=false;commitBeforeError=false;failDelete=false
            batchWrites=0;deleteWrites=0;maxValueBytes=0
            local factory=_DataStorageService.GetUserDataStorage
            _DataStorageService.GetUserDataStorage=function(self,profile)
                local s=factory(self,profile)
                local set=s.SetAndWait
                s.SetAndWait=function(self,key,raw)
                    assert(#raw<=300000,'native value limit exceeded')
                    maxValueBytes=math.max(maxValueBytes,#raw)
                    if failManifest then
                        if commitBeforeError then set(self,key,raw) end
                        return 1000004
                    end
                    return set(self,key,raw)
                end
                s.BatchSetAndWait=function(_,values)
                    batchWrites=batchWrites+1
                    local written={}
                    records[profile]=records[profile] or {}
                    for key,raw in pairs(values) do
                        assert(#raw<=280000 and utf8.len(raw)~=nil,'invalid UTF-8 chunk or size')
                        maxValueBytes=math.max(maxValueBytes,#raw)
                        if not failChunks or #written==0 then
                            records[profile][key]=raw;table.insert(written,key)
                        end
                    end
                    return failChunks and 1000006 or 0,written
                end
                s.BatchGetAndWait=function(_,keys)
                    -- One item per page exercises every page, including a missing last chunk.
                    local pages={};local page=1
                    for _,key in ipairs(keys) do
                        local raw=(records[profile] or {})[key]
                        if raw then table.insert(pages,{{KeyInfo={Key=key},Value=raw}}) end
                    end
                    local result={IsLastPage=#pages<=1}
                    result.GetCurrentPageDatas=function()return pages[page] or {} end
                    result.LoadNextPageAndWait=function()return 0 end
                    result.MoveToNextPageAndWait=function(self)page=page+1;self.IsLastPage=page>=#pages end
                    return 0,result
                end
                s.BatchDeleteAndWait=function(_,keys)
                    if failDelete then return 1000006,{} end
                    for _,key in ipairs(keys) do records[profile][key]=nil end
                    deleteWrites=deleteWrites+1;return 0,keys
                end
                s.DeleteAndWait=function(_,key)
                    if failDelete then return 1000004 end
                    records[profile][key]=nil;deleteWrites=deleteWrites+1;return 0
                end
                return s
            end
            run=makeRun('large-manual-run','DUNGEON_A')
            run.manual.decisionTrace={{command='WAIT',partyId='P1',text=string.rep('한글 기록 ',36000)}}
            svc=_ExplorationSettlementServiceLogic
            key='manual-replay:'..run.runId
            function saveLarge()
                local result=svc:SaveManualReplayArchive(owner,run)
                assert(result.ok,result.code)
                return _HttpService:JSONDecode(records['manual-owner'][key])
            end
            function inspect()
                local count=writes+batchWrites+deleteWrites
                local result=svc:LoadManualReplay(owner,run.runId)
                assert(writes+batchWrites+deleteWrites==count,'read changed storage')
                return result
            end
        ''')

    def test_half_megabyte_utf8_archive_round_trips_without_changing_gameplay_facts(self):
        self.lua.execute('''
            local manifest=saveLarge()
            assert(manifest.storageCodec==_PersistenceRecordShapeCodecLogic.ManualReplayCheckpointCodecId and manifest.runId==run.runId)
            assert(manifest.detailCheckpoint.count>=2 and maxValueBytes<=280000)
            local loaded=inspect();assert(loaded.ok,loaded.code)
            assert(_ExplorationCheckpointCodecLogic:SameTableValue(loaded.replay.decisionTrace,run.manual.decisionTrace))
            assert(_ExplorationCheckpointCodecLogic:SameTableValue(loaded.replay.frozenNodeLayout,run.manual.frozenNodeLayout))
            assert(_ExplorationCheckpointCodecLogic:SameTableValue(loaded.replay.parties,run.manual.parties))
            assert(loaded.replay.layoutFingerprint==run.manual.layoutFingerprint)
            local before=records['manual-owner'][key]
            local count=writes+batchWrites
            assert(svc:SaveManualReplayArchive(owner,run).ok)
            assert(records['manual-owner'][key]==before and writes+batchWrites==count,'retry rewrote retained archive')
        ''')

    def test_failed_chunks_or_manifest_do_not_publish_incomplete_replay(self):
        for stage in ('CHUNKS', 'MANIFEST'):
            with self.subTest(stage=stage):
                self.setUp()
                self.lua.globals().failureStage = stage
                self.lua.execute('''
                    failChunks=failureStage=='CHUNKS';failManifest=failureStage=='MANIFEST'
                    local result=svc:SaveManualReplayArchive(owner,run)
                    assert(not result.ok and (records['manual-owner'] or {})[key]==nil)
                    if failureStage=='CHUNKS' then
                        assert(next(records['manual-owner'] or {})==nil,'unpublished chunks leaked')
                    else
                        -- An unconfirmed owner Set can commit late; do not delete its valid dependencies.
                        assert(next(records['manual-owner'] or {})~=nil and deleteWrites==0)
                    end
                    failChunks=false;failManifest=false
                    saveLarge();assert(inspect().ok)
                ''')

    def test_lost_manifest_ack_keeps_committed_chunks_and_recovers_readable_archive(self):
        self.lua.execute('''
            failManifest=true;commitBeforeError=true
            local manifest=saveLarge()
            assert(manifest.detailCheckpoint and deleteWrites==0)
            assert(inspect().ok)
        ''')

    def test_missing_corrupt_or_unknown_records_are_not_replaced_by_retry(self):
        for kind in ('MISSING_CHUNK', 'BAD_BYTES', 'UNKNOWN_CODEC', 'BROKEN_JSON', 'WRONG_RUN'):
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().damageKind = kind
                self.lua.execute('''
                    local manifest=saveLarge()
                    local part=manifest.detailCheckpoint.prefix..':2'
                    if damageKind=='MISSING_CHUNK' then records['manual-owner'][part]=nil
                    elseif damageKind=='BAD_BYTES' then records['manual-owner'][part]='bad'
                    elseif damageKind=='BROKEN_JSON' then records['manual-owner'][key]='{bad'
                    else
                        if damageKind=='UNKNOWN_CODEC' then manifest.storageCodec='MANUAL_REPLAY_CHECKPOINT_9'
                        else manifest.runId='another-run' end
                        records['manual-owner'][key]=_HttpService:JSONEncode(manifest)
                    end
                    local count=writes+batchWrites+deleteWrites
                    local before=records['manual-owner'][key]
                    assert(not inspect().ok)
                    assert(not svc:SaveManualReplayArchive(owner,run).ok)
                    assert(count==writes+batchWrites+deleteWrites and before==records['manual-owner'][key])
                ''')

    def test_retention_keeps_manifest_for_cleanup_retry_and_preserves_other_runs(self):
        self.lua.execute('''
            local manifest=saveLarge()
            local other=makeRun('other-run','DUNGEON_B')
            assert(svc:SaveManualReplayArchive(owner,other).ok)
            local otherRaw=records['manual-owner']['manual-replay:other-run']
            failDelete=true
            assert(not svc:DeleteManualReplayArchive(owner,run.runId).ok and records['manual-owner'][key])
            failDelete=false
            assert(svc:DeleteManualReplayArchive(owner,run.runId).ok)
            assert(records['manual-owner'][key]==nil)
            for index=1,manifest.detailCheckpoint.count do
                assert(records['manual-owner'][manifest.detailCheckpoint.prefix..':'..index]==nil)
            end
            assert(svc:DeleteManualReplayArchive(owner,run.runId).ok)
            assert(records['manual-owner']['manual-replay:other-run']==otherRaw)
        ''')

    def test_support_inspection_hydrates_the_same_archive_without_writing(self):
        self.lua.execute('''
            saveLarge()
            _SupportInquiryPolicyLogic={IsReference=function(_,id)return id==run.runId end}
            _SharedStorageLogic={ReadAccountInspectionKeys=function(_,profile,keys)
                local values={};for _,k in ipairs(keys) do values[k]=records[profile][k] end
                return {ok=true,values=values}
            end}
            local count=writes+batchWrites+deleteWrites
            local result=_SupportCaseReplayLogic:Read('manual-owner',{{evidenceId='E1',facts={runId=run.runId,replayStorageKey=key}}})
            assert(result.status=='REPLAY_DATA_LOADED',result.status)
            assert(result.archive.runId==run.runId and result.archive.decisionTrace[1].text==run.manual.decisionTrace[1].text)
            assert(count==writes+batchWrites+deleteWrites)
        ''')

    def test_oversized_single_record_is_rejected_before_native_set(self):
        self.lua.execute('''
            local result=_SharedEndgameStorageLogic:SaveUserJson(owner,'unrelated-record',{text=string.rep('가',100001)})
            assert(not result.ok and result.code=='USER_JSON_TOO_LARGE')
            assert(writes==0 and batchWrites==0 and next(records)==nil)
        ''')

    def test_existing_backup_walk_preserves_all_manifest_dependencies(self):
        self.lua.execute('''
            local manifest=saveLarge()
            _ExplorationJournalStorageLogic=nil
            local context={values={},keys={},visited={},storage=_DataStorageService:GetUserDataStorage('manual-owner')}
            local savedWrites=writes+batchWrites+deleteWrites
            local result=_PersistenceRecoveryLogic:CollectReferences(context,{replayKind='MANUAL',runId=run.runId},0)
            assert(result.ok,result.code)
            assert(#context.keys==manifest.detailCheckpoint.count+1)
            for _,k in ipairs(context.keys) do assert(context.values[k]==records['manual-owner'][k]) end
            local readCount=#reads
            context.visited={};context.snapshotOnly=true
            assert(_PersistenceRecoveryLogic:CollectReferences(context,{replayKind='MANUAL',runId=run.runId},0).ok)
            assert(#reads==readCount and savedWrites==writes+batchWrites+deleteWrites)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
