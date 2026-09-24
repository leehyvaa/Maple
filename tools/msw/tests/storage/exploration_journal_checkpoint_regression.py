"""Exercise journal ownership through the actual buffered command/coordinator paths."""
from pathlib import Path
import sys
import unittest
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
import exploration_buffered_checkpoint_regression as buffered

class JournalRegression(buffered.BufferedExplorationRegression):
    def setUp(self):
        super().setUp()
        for name in ("ExplorationJournalCodecLogic", "ExplorationJournalStorageLogic"):
            self.case.h.load_class(name)
        self.lua.execute("""
            local session=bufferSession()
            for _,key in ipairs({'fixedRunCheckpoint','fixedRunOmissions','_fixedRunSnapshot',
                'runRecordManifest','_runRecordSnapshot','battleReplayCheckpoint','battleReplaySegments',
                'savedBattleReplayCount','playerLastCombatReplayIndex'}) do session[key]=nil end
            local saved=_ExplorationJournalStorageLogic:Save(owner,session,nil,{fixture=true})
            assert(saved.ok,saved.code)
            local data=pending:CreateWorkingCopy()
            data.jobs['AUTO:S01'].liveCheckpoint=saved.reference
            pending:ReplaceData(data)
            cycleRecords.PendingJobs=pending.PayloadJson
            pending._T={}
            assert(bufferSession().steps==0)
        """)

    def test_backup_graph_includes_v2_fixed_and_replay_chunks(self):
        self.case.h.load_class("PersistenceRecoveryLogic")
        self.lua.execute("""
            bufferBattle('backup');flushBuffer()
            local context={values=copy(cycleRecords),keys={},visited={},snapshotOnly=true}
            local result=_PersistenceRecoveryLogic:CollectReferences(context,pending:CreateWorkingCopy(),0)
            assert(result.ok,result.code)
            for _,part in ipairs(bufferJob().liveCheckpoint.parts) do assert(context.visited[part.prefix]) end
            local first=bufferJob().liveCheckpoint.parts[1]
            context.values[first.prefix..':1']=nil; context.keys={};context.visited={}
            assert(not _PersistenceRecoveryLogic:CollectReferences(context,pending:CreateWorkingCopy(),0).ok)
            local packet=_ExplorationJournalStorageLogic:EncodeArchive({explorationId='archive-backup',
                dependency=bufferJob().liveCheckpoint})
            assert(packet.ok,packet.code)
            local body=_HttpService:JSONDecode(packet.storedJson)
            context={values=copy(cycleRecords),keys={},visited={},snapshotOnly=true}
            assert(_PersistenceRecoveryLogic:CollectReferences(context,body,0).ok)
            context.values[first.prefix..':1']=nil;context.visited={}
            assert(not _PersistenceRecoveryLogic:CollectReferences(context,body,0).ok)
        """)

    def test_fixed_fields_changed_after_dispatch_are_preserved_on_cold_load(self):
        self.lua.execute("""
            local session=bufferSession()
            session.run.graph={schemaVersion=1,changed=true,unknownFutureField='keep'}
            session.run.parties.P01.snapshots={{characterId='new',hp=81}}
            pending._T.liveAutoSessions['auto-1'].value=session
            pending._T.liveAutoSessions['auto-1'].buffered=true
            coordinator:MarkDomainDirty('PendingJobs')
            flushBuffer();cycleReconnect()
            local restored=bufferSession()
            assert(restored.run.graph.changed and restored.run.graph.unknownFutureField=='keep')
            assert(restored.run.parties.P01.snapshots[1].hp==81)
        """)

    def test_missing_fixed_snapshot_fails_closed_without_recreating_the_run(self):
        self.lua.execute("""
            bufferMove('first');flushBuffer()
            local first=bufferJob().liveCheckpoint.parts[1]
            cycleRecords[first.prefix..':1']=nil
            pending._T={}
            assert(not _LiveAutoExplorationApplicationLogic:LoadSession(owner,bufferJob()).ok)
        """)

    def test_takeover_commits_latest_memory_and_releases_fixed_body_after_success(self):
        self.lua.execute("""
            bufferMove('before-handoff')
            local turn=bufferSession().run.turn
            local parts=copy(bufferJob().liveCheckpoint.parts)
            local result=executeAuto('AUTO_TAKEOVER','',bufferJob().version,'takeover')
            assert(result.ok,result.code)
            local decoded=_PersistencePayloadCodecLogic:DecodePayload(cycleRecords.ActiveRun,
                _PersistenceDomainRegistryLogic:GetDescriptor('ActiveRun'))
            assert(decoded.ok,decoded.code)
            local active=_HttpService:JSONDecode(decoded.logicalJson)
            assert(active.run.transferredFromAuto and active.run.manual.turn==turn)
            for _,part in ipairs(parts)do assert(cycleRecords[part.prefix..':1']==nil)end
            assert(pending:CreateWorkingCopy().jobs['AUTO:S01']==nil)
        """)

    def test_bounded_chain_rebases_and_old_heads_survive_failed_preparation(self):
        self.lua.execute("""
            for i=1,20 do
                bufferMove('long-'..i);flushBuffer()
                local ref=bufferJob().liveCheckpoint
                assert(#ref.parts<=8)
                pending._T={}
                assert(bufferSession().steps==i)
            end
            assert(bufferJob().liveCheckpoint.firstSequence>0)
            local ref=copy(bufferJob().liveCheckpoint)
            ref.parts[1],ref.parts[2]=ref.parts[2],ref.parts[1]
            assert(not _ExplorationJournalStorageLogic:Load(owner,ref,'auto-1').ok)
        """)

    def test_encoding_capacity_falls_back_without_discarding_the_confirmed_head(self):
        self.case.h.load_class("SharedEndgameStorageLogic")
        self.lua.execute("""
            cycleStorage.SetAndWait=function(self,key,raw)
                local code=self:BatchSetAndWait({[key]=raw});return code
            end
            local old=copy(bufferJob().liveCheckpoint)
            local session=bufferSession()
            -- Large arbitrary gameplay extensions exceeded the journal object-shape budget.
            session.run.future={}
            for i=1,513 do session.run.future['field-'..i]=i end
            local saved=_LiveAutoExplorationApplicationLogic:SaveSession(owner,session)
            assert(saved.ok,saved.code)
            assert(saved.reference.kind==nil and session._journalReference==nil)
            for _,part in ipairs(old.parts)do assert(cycleRecords[part.prefix..':1'])end
            local job=copy(bufferJob());job.liveCheckpoint=saved.reference
            pending._T={}
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(loaded.ok and loaded.value.run.future['field-513']==513)
            _ExplorationJournalStorageLogic:ReleaseSuperseded(owner,old,saved.reference)
            for _,part in ipairs(old.parts)do assert(cycleRecords[part.prefix..':1']==nil)end
        """)

    def test_journal_fallback_retains_live_session_cache_and_warm_load_has_zero_io(self):
        self.case.h.load_class("SharedEndgameStorageLogic")
        self.lua.execute("""
            cycleStorage.SetAndWait=function(self,key,raw)
                local code=self:BatchSetAndWait({[key]=raw});return code
            end
            local old=copy(bufferJob().liveCheckpoint)
            local session=bufferSession()
            session.run.future={}
            for i=1,513 do session.run.future['field-'..i]=i end
            local saved=_LiveAutoExplorationApplicationLogic:SaveSession(owner,session)
            assert(saved.ok,saved.code)
            assert(saved.reference.kind==nil and session._journalReference==nil)
            local job=copy(bufferJob())
            job.liveCheckpoint=saved.reference
            pending:PublishCheckpointSession(job.jobId, job.liveCheckpoint, session, false)
            assert(pending:GetCheckpointReadContext(job.jobId, job.liveCheckpoint) ~= nil)
            _ExplorationJournalStorageLogic:ReleaseSuperseded(owner,old,saved.reference)
            assert(pending:GetCheckpointReadContext(job.jobId, job.liveCheckpoint) ~= nil, "Session cache must be preserved after journal format transition")
            local ioReads = 0
            local origBatchGet = cycleStorage.BatchGetAndWait
            cycleStorage.BatchGetAndWait = function(self, keys)
                ioReads = ioReads + 1
                return origBatchGet(self, keys)
            end
            local loaded = _LiveAutoExplorationApplicationLogic:LoadSession(owner, job)
            cycleStorage.BatchGetAndWait = origBatchGet
            assert(loaded.ok, loaded.code)
            assert(loaded.value.run.future['field-513'] == 513)
            assert(ioReads == 0, "Warm load must perform 0 storage reads")
        """)

if __name__ == "__main__": unittest.main(verbosity=2)
