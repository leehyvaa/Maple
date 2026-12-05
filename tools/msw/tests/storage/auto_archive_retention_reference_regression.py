"""ACK/retention regressions with explicit synthetic inputs and native I/O ports.

The real PendingJob ACK, UoW rollback and retention/checkpoint methods execute.
The aggregate acknowledgement is a controlled port; normal 13-domain account
generation and complete connected lifecycle are exercised by the connected probe.
No native billing, gameplay sample or production-data deletion is claimed here.
"""
from __future__ import annotations

import csv
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import exploration_checkpoint_archive_regression as fixture
from checkpoint_decode_failure_regression import connect_actual_codec


class AutoArchiveRetentionReferenceRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.CheckpointArchiveRegression.setUpClass()
        cls.h, cls.lua = fixture.CheckpointArchiveRegression.h, fixture.CheckpointArchiveRegression.lua

    def setUp(self):
        fixture.CheckpointArchiveRegression.setUp(self)
        connect_actual_codec(self.h)
        for name, methods in (
            ('AutoSnapshotRetentionLogic', {'EnsurePolicy', 'EnsureBuckets', 'RetainAcknowledgedDetail',
                                           'SaveArchive', 'LoadArchive', 'DeleteArchive', 'Cleanup', 'TrimSummaryHistory'}),
            ('SharedEndgameStorageLogic', {'SaveUserJson', 'LoadUserJson', 'DeleteUserJson'}),
            ('PersistenceRuntimePolicyCatalogLogic', None),
            ('DataSetManifestCatalogLogic', None),
            ('PersistencePayloadCacheLogic', None),
            ('PendingJobSupportLogic', {'SupportNormalizeAppliedOperations'}),
            ('ExplorationResultCodecLogic', {'PruneRetiredReportFields'}),
            ('PersistenceUnitOfWorkLogic', None),
            ('PendingJobComponent', {'GetData', 'CreateWorkingCopy', 'RestorePayload',
                                    'AutoJobKey', 'HasAppliedOperation', 'MarkAppliedOperation',
                                    'NormalizeAppliedOperations', 'AcknowledgeAutoExploration'}),
        ):
            self.h.classes.pop(name, None)
            self.h.load_class(name, methods)
        values = {}
        for path in (ROOT / 'RootDesk/MyDesk/Data/Catalogs').glob('*.csv'):
            with path.open(encoding='utf-8-sig', newline='') as stream:
                rows = list(csv.DictReader(stream))
            values[path.stem] = self.lua.table_from({
                'GetRowCount': lambda _, rows=rows: len(rows),
                'GetCell': lambda _, index, key, rows=rows: rows[int(index) - 1].get(key, ''),
            })
        self.lua.globals()._DataService = self.lua.table_from({'GetTable': lambda _, name: values.get(str(name))})
        self.lua.execute('''
            local retention=_AutoSnapshotRetentionLogic
            retention:EnsurePolicy()
            assert(retention.DetailRetentionMs==604800000,'current seven-day CSV changed')
            assert(retention.MaxDetachedPurgesPerCleanup==1)
            retentionData={schemaVersion=1,dataVersion=1,jobs={schemaVersion=1},
                autoSnapshotArchive={schemaVersion=1},autoResultHistory={schemaVersion=1}}
            retentionJob={jobType='AUTO_EXPLORATION',jobId=archive.explorationId,state='SETTLEMENT',
                result={status='COMPLETE'},snapshotRetained=true,
                snapshotStorageKey=archive.storageKey,snapshotPurgeAtUtcMs=archive.purgeAtUtcMs}
            retentionData.jobs['AUTO:S01']=copy(retentionJob)
            pending=_PendingJobComponent;pending.Entity=owner
            pending:RestorePayload(_HttpService:JSONEncode(retentionData))
            ackCalls=0;ackFailure=false;ackDurable=pending.PayloadJson
            local manager={LoadComplete=true,LoadSucceeded=true}
            function manager:MarkDomainsDirty(keys) end
            function manager:SaveDomainsAtomicAndWait(keys,reason)
                assert(#keys==1 and keys[1]=='PendingJobs'
                    and (reason=='AUTO_SETTLEMENT_ACK' or reason=='RETENTION_UNIT_TEST'))
                ackCalls=ackCalls+1
                if ackFailure then return false end
                ackDurable=pending.PayloadJson;return true
            end
            local coordinator={WriteInProgress=false,_T={}}
            function owner:GetComponent(name)
                if name=='script.PendingJobComponent' then return pending end
                if name=='script.PlayerDBManagerComponent' then return manager end
                if name=='script.PlayerSaveCoordinatorComponent' then return coordinator end
            end
            local priorDescriptor=_PersistenceDomainRegistryLogic.GetDescriptor
            _PersistenceDomainRegistryLogic.GetDescriptor=function(self,key)
                if key=='PendingJobs' then return {componentType='script.PendingJobComponent'} end
                return priorDescriptor(self,key)
            end
            function retentionAck()
                local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'}})
                assert(work.ok)
                local result=pending:AcknowledgeAutoExploration('S01',retentionJob.jobId,'retention-ack')
                if not result.ok then return result end
                local commit=_PersistenceUnitOfWorkLogic:Commit(work,{reason='AUTO_SETTLEMENT_ACK'})
                if not commit.ok then return commit end
                return result
            end
            -- Execute the real detached-record storage boundary, not a pre-normalized missing result.
            missingArchiveCode=0
            storage.SetAndWait=function(_,key,raw)
                assert(#raw<=300000,'native value limit exceeded')
                manifests[key]=_HttpService:JSONDecode(raw);return 0
            end
            storage.GetAndWait=function(_,key)
                if manifests[key]==nil then return missingArchiveCode,nil end
                return 0,_HttpService:JSONEncode(manifests[key])
            end
            storage.DeleteAndWait=function(_,key) manifests[key]=nil;return 0 end
            -- Current tagged writer uses native key-info objects; keep its authored path enabled.
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            retentionTags={}
            storage.BatchSetByInfoAndWait=function(self,tagged)
                local values,infos={},{}
                for info,raw in pairs(tagged)do
                    assert(info.Version=='' and #info.Tag<=64)
                    values[info.Key]=raw;infos[info.Key]=info
                end
                local code,written=self:BatchSetAndWait(values);local confirmed={}
                for _,key in ipairs(written)do
                    retentionTags[key]=infos[key];confirmed[#confirmed+1]=infos[key]
                end
                return code,confirmed
            end
            storage.GetPagesAndWait=function(self,tag)
                local rows={}
                for key,info in pairs(retentionTags)do
                    if info.Tag==tag and records[key]~=nil then rows[#rows+1]={KeyInfo=info,Value=records[key]}end
                end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            archiveReads=0;archiveDeletes=0;chunkDeletes=0;retentionReadFailure=false
            local read=_SharedEndgameStorageLogic.LoadUserJson
            _SharedEndgameStorageLogic.LoadUserJson=function(self,entity,key)
                archiveReads=archiveReads+1
                if retentionReadFailure then return {ok=false,code='USER_JSON_LOAD_1000005',resourceExhausted=true} end
                return read(self,entity,key)
            end
            local delete=_SharedEndgameStorageLogic.DeleteUserJson
            _SharedEndgameStorageLogic.DeleteUserJson=function(self,entity,key)
                archiveDeletes=archiveDeletes+1;return delete(self,entity,key)
            end
            local chunkDelete=storage.BatchDeleteAndWait
            storage.BatchDeleteAndWait=function(self,keys)
                chunkDeletes=chunkDeletes+1;return chunkDelete(self,keys)
            end
            function detachedInput()
                local data=copy(retentionData)
                assert(retention:RetainAcknowledgedDetail(data,retentionJob).ok)
                data.jobs['AUTO:S01']=nil
                return data
            end
        ''')

    def test_ack_and_retention_reference_commit_together_and_failure_rolls_both_back(self):
        self.lua.execute('''
            local original=pending.PayloadJson
            ackFailure=true
            local failed=retentionAck()
            assert(not failed.ok and pending.PayloadJson==original and ackDurable==original)
            assert(pending:GetData().jobs['AUTO:S01']~=nil)
            assert(pending:GetData().autoSnapshotArchive[retentionJob.jobId]==nil)
            ackFailure=false
            assert(retentionAck().ok)
            local cold=_HttpService:JSONDecode(ackDurable)
            assert(cold.jobs['AUTO:S01']==nil)
            assert(cold.autoSnapshotArchive[retentionJob.jobId].kind=='AUTO_DETAIL_REF_V1')
            assert(cold.autoSnapshotArchive[retentionJob.jobId].purgeAtUtcMs==archive.purgeAtUtcMs)
            local calls=ackCalls
            assert(retentionAck().duplicate and ackCalls==calls)
            assert(archiveReads==0 and archiveDeletes==0 and chunkDeletes==0)
        ''')

    def test_expired_current_job_keeps_identity_through_codec_and_header_reload(self):
        self.h.load_class('PendingJobSupportLogic', {'SupportBuildEphemeralAutoHeader', 'SupportValidateEphemeralAutoHeader'})
        self.h.load_class('PendingJobComponent', {'ValidatePayload'})
        self.h.load_class('FacilityStatePolicyLogic', {'GetValidationCode'})
        with (ROOT / 'RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv').open(
                encoding='utf-8-sig', newline='') as stream:
            descriptor = next(row for row in csv.DictReader(stream) if row['domainKey'] == 'PendingJobs')
        descriptor['schemaVersion'] = int(descriptor['schemaVersion'])
        self.lua.globals().pendingDescriptor = self.lua.table_from(descriptor)
        self.lua.execute('''
            _ExplorationRuleCatalogLogic={GetInteger=function(_,key)
                assert(key=='MANUAL_RUN_SQUAD_MEMBER_COUNT');return 3 end}
            local original=copy(retentionJob)
            original.snapshot={squadId='S01',memberIds={'old-c1','old-c2','old-c3'}}
            original.result.report={summary={outcomeCode='SUCCESS',bossDefeated=true}}
            local job=_PendingJobSupportLogic:SupportBuildEphemeralAutoHeader(original)
            assert(_PendingJobSupportLogic:SupportValidateEphemeralAutoHeader(job))
            local data=copy(retentionData)
            data.jobs['AUTO:S01']=job
            data.jobs['SCOUT:other']={jobType='SCOUTING',state='RUNNING',jobId='other-work'}
            pending:MarkAppliedOperation(data,'original-dispatch')
            local report=_HttpService:JSONEncode(job.result)
            local function saveReload(value)
                local raw=_HttpService:JSONEncode(value)
                local encoded=_PersistencePayloadCodecLogic:EncodePayload(raw,pendingDescriptor)
                assert(encoded.ok, tostring(encoded.code))
                local decoded=_PersistencePayloadCodecLogic:DecodePayload(encoded.storedJson,pendingDescriptor)
                assert(decoded.ok, tostring(decoded.code))
                pending:RestorePayload(decoded.logicalJson)
                assert(pending:ValidatePayload(), 'retention cleanup invalidated the saved auto header')
                return pending:CreateWorkingCopy()
            end
            data=saveReload(data)
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            local cleanup=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
            assert(cleanup.changed and cleanup.purgedCount==1 and cleanup.failedDeleteCount==0)
            data=saveReload(data)
            job=data.jobs['AUTO:S01']
            assert(job.snapshot.purged and not job.snapshotRetained)
            assert(job.snapshot.squadId=='S01' and table.concat(job.snapshot.memberIds,',')=='old-c1,old-c2,old-c3')
            assert(_HttpService:JSONEncode(job.result)==report)
            assert(data.jobs['SCOUT:other'].jobId=='other-work' and data.jobs['SCOUT:other'].state=='RUNNING')
            assert(pending:HasAppliedOperation(data,'original-dispatch'))
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)==nil)
            local deletes=archiveDeletes
            assert(not _AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs+1).changed)
            assert(archiveDeletes==deletes and pending:ValidatePayload())
        ''')

    def test_direct_and_chunked_original_bodies_survive_until_the_exact_deadline(self):
        for chunked in (False, True):
            with self.subTest(chunked=chunked):
                self.setUp()
                self.lua.globals().chunked = chunked
                self.lua.execute('''
                    if not chunked then archive.replay.battleReplays[1].replay.cues[1].text='한글😀' end
                    assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
                    local data=detachedInput()
                    local before=_HttpService:JSONEncode(manifests)
                    local chunksBefore=_HttpService:JSONEncode(records)
                    local early=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs-1)
                    assert(not early.changed and archiveReads==0 and archiveDeletes==0 and chunkDeletes==0)
                    assert(_HttpService:JSONEncode(manifests)==before and _HttpService:JSONEncode(records)==chunksBefore)
                    local due=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
                    assert(due.changed and due.purgedCount==1 and due.failedDeleteCount==0)
                    assert(data.autoSnapshotArchive[retentionJob.jobId]==nil)
                    assert(data.autoResultHistory[retentionJob.jobId]==nil,'compact metadata invented a history entry')
                    assert(manifests[archive.storageKey]==nil and next(records)==nil)
                    assert(archiveReads==1 and archiveDeletes==1 and chunkDeletes==(chunked and 1 or 0))
                ''')

    def test_successful_delete_followed_by_failed_owner_commit_keeps_a_retryable_reference(self):
        self.lua.execute('''
            -- Explicit aggregate failure port; actual UoW captures/restores the entire owner.
            archive.replay.battleReplays[1].replay.cues[1].text='small'
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(retentionAck().ok)
            local committedAck=ackDurable
            function cleanupUnit()
                local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'}})
                assert(unit.ok)
                local working=pending:CreateWorkingCopy()
                local result=_AutoSnapshotRetentionLogic:Cleanup(owner,working,archive.purgeAtUtcMs)
                assert(result.changed and result.purgedCount==1)
                pending:RestorePayload(_HttpService:JSONEncode(working))
                return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='RETENTION_UNIT_TEST'})
            end
            ackFailure=true
            assert(not cleanupUnit().ok)
            assert(ackDurable==committedAck and pending.PayloadJson==committedAck)
            assert(manifests[archive.storageKey]==nil and archiveDeletes==1)
            assert(pending:GetData().autoSnapshotArchive[retentionJob.jobId]~=nil)
            -- A later cold read must remove only the now-confirmed missing archive reference.
            pending:RestorePayload(ackDurable)
            ackFailure=false
            assert(cleanupUnit().ok)
            assert(pending:GetData().autoSnapshotArchive[retentionJob.jobId]==nil)
            assert(_HttpService:JSONDecode(ackDurable).autoSnapshotArchive[retentionJob.jobId]==nil)
            assert(archiveReads==2 and archiveDeletes==1)
        ''')

    def test_both_native_missing_results_are_idempotent_without_another_delete(self):
        self.lua.execute('''
            for _,code in ipairs({0,1000002}) do
                missingArchiveCode=code
                local result=_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey)
                assert(result.ok and result.code=='OK')
            end
            assert(archiveReads==2 and archiveDeletes==0 and chunkDeletes==0)
        ''')

    def test_empty_corrupt_or_failed_native_reads_keep_the_retention_reference(self):
        self.lua.execute('''
            local cases={{code=0,raw=''}, {code=1000004}, {code=1000005},
                {code=0,raw='broken JSON'}, {code=0,raw='{}'}, {code=0,raw='false'}}
            for _,input in ipairs(cases) do
                storage.GetAndWait=function() return input.code,input.raw end
                local data=detachedInput();local before=_HttpService:JSONEncode(data)
                local result=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
                assert(not result.changed and result.failedDeleteCount==1)
                assert(_HttpService:JSONEncode(data)==before)
            end
            assert(archiveReads==#cases and archiveDeletes==0 and chunkDeletes==0)
        ''')

    def test_exhaustion_keeps_all_references_and_does_not_attempt_the_next_archive(self):
        self.lua.execute('''
            archive.replay.battleReplays[1].replay.cues[1].text='small'
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            local data=detachedInput()
            local other=copy(archive);other.explorationId='auto-second';other.storageKey='auto-snapshot:auto-second'
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,other).ok)
            data.autoSnapshotArchive[other.explorationId]={kind='AUTO_DETAIL_REF_V1',purgeAtUtcMs=other.purgeAtUtcMs}
            local before=_HttpService:JSONEncode(data)
            retentionReadFailure=true
            local failed=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
            assert(not failed.changed and failed.failedDeleteCount==1)
            assert(_HttpService:JSONEncode(data)==before and archiveReads==1 and archiveDeletes==0)
            retentionReadFailure=false
            for index=1,2 do
                local cleaned=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
                assert(cleaned.purgedCount==1,'bounded pass did not advance exactly one original reference')
            end
            assert(archiveDeletes==2 and next(manifests)==nil)
        ''')

    def test_failed_chunks_keep_manifest_and_reference_for_a_later_successful_retry(self):
        self.lua.execute('''
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            local data=detachedInput();local before=_HttpService:JSONEncode(data)
            failDelete=true
            local failed=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
            assert(not failed.changed and failed.failedDeleteCount==1)
            assert(manifests[archive.storageKey]~=nil and _HttpService:JSONEncode(data)==before)
            failDelete=false
            assert(_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs).purgedCount==1)
            assert(manifests[archive.storageKey]==nil and next(records)==nil)
        ''')

    def test_foreign_manifest_or_future_schema_cannot_authorize_deleting_its_chunks(self):
        for field, value in (('explorationId', 'foreign'), ('storageKey', 'auto-snapshot:foreign'), ('schemaVersion', 99)):
            with self.subTest(field=field):
                self.setUp()
                self.lua.globals().badField, self.lua.globals().badValue = field, value
                self.lua.execute('''
                    assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
                    manifests[archive.storageKey][badField]=badValue
                    local data=detachedInput();local before=_HttpService:JSONEncode(records)
                    local failed=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
                    assert(not failed.changed and failed.failedDeleteCount==1)
                    assert(chunkDeletes==0 and archiveDeletes==0 and _HttpService:JSONEncode(records)==before)
                    assert(data.autoSnapshotArchive[retentionJob.jobId]~=nil)
                ''')

    def test_invalid_reference_and_future_metadata_are_kept_without_native_io(self):
        self.lua.execute('''
            local data=detachedInput()
            data.autoSnapshotArchive[retentionJob.jobId].purgeAtUtcMs=true
            data.autoSnapshotArchive['future']={kind='AUTO_DETAIL_REF_V2',purgeAtUtcMs=1,unknown={exact='kept'}}
            local before=_HttpService:JSONEncode(data)
            local result=_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs)
            assert(not result.changed and result.failedDeleteCount==1)
            assert(_HttpService:JSONEncode(data)==before and archiveReads==0 and archiveDeletes==0)
            local invalid=copy(retentionJob);invalid.snapshotStorageKey='auto-snapshot:foreign'
            assert(not _AutoSnapshotRetentionLogic:RetainAcknowledgedDetail(data,invalid).ok)
            assert(_HttpService:JSONEncode(data)==before)
        ''')

    def test_current_job_pin_prevents_detached_cleanup(self):
        self.lua.execute('''
            local data=copy(retentionData)
            data.jobs['AUTO:S01'].state='RUNNING'
            assert(_AutoSnapshotRetentionLogic:RetainAcknowledgedDetail(data,retentionJob).ok)
            local before=_HttpService:JSONEncode(data)
            assert(not _AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs).changed)
            assert(_HttpService:JSONEncode(data)==before and archiveReads==0 and archiveDeletes==0)
        ''')

    def test_legacy_embedded_report_is_preserved_and_summarized_only_after_expiry(self):
        self.lua.execute('''
            archive.replay.battleReplays[1].replay.cues[1].text='small'
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            local data=copy(retentionData)
            data.autoSnapshotArchive[retentionJob.jobId]={storageKey=archive.storageKey,
                purgeAtUtcMs=archive.purgeAtUtcMs,completedAtUtcMs=1234,
                resultSummary={gold=42},report={summary={exact='legacy'}},unknown={preserved=true}}
            assert(_AutoSnapshotRetentionLogic:RetainAcknowledgedDetail(data,retentionJob).ok)
            data.jobs['AUTO:S01']=nil
            local record=data.autoSnapshotArchive[retentionJob.jobId]
            assert(record.unknown.preserved and record.report.summary.exact=='legacy' and record.resultSummary.gold==42)
            assert(not _AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs-1).changed)
            assert(_AutoSnapshotRetentionLogic:Cleanup(owner,data,archive.purgeAtUtcMs).purgedCount==1)
            local summary=data.autoResultHistory[retentionJob.jobId]
            assert(summary.resultSummary.gold==42 and summary.reportSummary.exact=='legacy' and summary.completedAtUtcMs==1234)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
