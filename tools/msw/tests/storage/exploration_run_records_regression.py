"""Lossless append records, cold recovery, and publication failure boundaries.

Authored live app, codec, UoW and storage execute in the existing host harness.
Native storage/clock and the tiny exploration scheduler are ports, not Maker.
"""
import unittest
import hashlib
import exploration_buffered_checkpoint_regression as base


class RunRecordsRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replays = base.probe.produce_replays(1, 3)

    def setUp(self):
        base.BufferedExplorationRegression.setUp(self)
        self.lua.execute('''
            local s=pending._T.liveAutoSessions['auto-1'].value
            s.run.decisionTrace={}
            s.run.parties.P02={partyId='P02',lastCombatReplay={events={{kind='HIT',damage=17}},future={label='보존'}}}
            function recordMove(id)
                bufferMove(id)
                local current=pending._T.liveAutoSessions['auto-1'].value
                table.insert(current.run.decisionTrace,{turn=current.run.turn,reason=id,unknown={id=id,count=17,flag=false}})
            end
            function coldRecords()
                cycleReconnect();return bufferSession()
            end
            function recordBodies(s)return _ExplorationCheckpointStorageLogic:RunRecordReferences(s)end
        ''')

    def test_append_reuses_confirmed_prefix_and_preserves_all_values(self):
        self.lua.execute('''
            recordMove('first');flushBuffer()
            local first=bufferSession()
            local reference=recordBodies(first)[1]
            local raw=cycleRecords[reference.prefix..':1']
            recordMove('second');flushBuffer()
            local expected=bufferSession().run
            local restored=coldRecords()
            assert(bufferJob().liveCheckpoint.kind=='LIVE_INLINE_V3')
            assert(#restored.runRecordManifest.segments==2)
            assert(restored.runRecordManifest.partySegments.P02==1)
            assert(cycleRecords[reference.prefix..':1']==raw)
            assert(_ExplorationCheckpointStorageLogic:SameTableValue(expected,restored.run))
            local body=_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(bufferJob().liveCheckpoint,'auto-1').value
            assert(body.run.decisionTrace==nil and body.run.parties.P02.lastCombatReplay==nil)
            assert(body._runRecordSnapshot==nil)
        ''')

    def test_dispatch_keeps_start_row_without_an_extra_record_write(self):
        self.lua.execute('''
            local s=bufferSession()
            s.run.parties.P02=nil
            s.run.decisionTrace={{command='AUTO_START',turn=0,unknown=false}}
            local before=#cycleIo
            local prepared=_LiveAutoExplorationApplicationLogic:PrepareSession(owner,s)
            assert(prepared.ok and prepared.unpublishedRecord==nil and #cycleIo==before)
            assert(prepared.value.run.decisionTrace[1].command=='AUTO_START')
            assert(prepared.value.run.decisionTrace[1].unknown==false and prepared.value.runRecordManifest==nil)
        ''')

    def test_changed_old_row_consolidates_without_losing_unknown_fields(self):
        self.lua.execute('''
            recordMove('old');flushBuffer()
            local old=recordBodies(bufferSession())[1]
            recordMove('new')
            local s=pending._T.liveAutoSessions['auto-1'].value
            s.run.decisionTrace[1].unknown.extra='변경'
            flushBuffer()
            local restored=coldRecords()
            assert(#restored.runRecordManifest.segments==1)
            assert(restored.run.decisionTrace[1].unknown.extra=='변경')
            assert(#restored.run.decisionTrace==2 and cycleRecords[old.prefix..':1']==nil)
        ''')

    def test_changed_and_removed_replay_do_not_restore_stale_values(self):
        self.lua.execute('''
            recordMove('a');flushBuffer()
            recordMove('b')
            pending._T.liveAutoSessions['auto-1'].value.run.parties.P02.lastCombatReplay.events[1].damage=91
            flushBuffer()
            assert(coldRecords().run.parties.P02.lastCombatReplay.events[1].damage==91)
            recordMove('c')
            pending._T.liveAutoSessions['auto-1'].value.run.parties.P02.lastCombatReplay=nil
            flushBuffer();assert(coldRecords().run.parties.P02.lastCombatReplay==nil)
        ''')

    def test_chain_is_bounded_and_old_chain_deleted_only_after_owner_success(self):
        self.lua.execute('''
            for i=1,8 do recordMove('r'..i);flushBuffer() end
            local old=recordBodies(bufferSession())
            assert(#old==8)
            recordMove('ninth');flushBuffer()
            local restored=coldRecords()
            assert(#recordBodies(restored)==1 and #restored.run.decisionTrace==9)
            for _,ref in ipairs(old)do assert(cycleRecords[ref.prefix..':1']==nil)end
        ''')

    def test_failed_record_save_keeps_old_owner_and_all_recovery_records(self):
        self.lua.execute('''
            recordMove('saved');flushBuffer()
            local old=copy(cycleRecords)
            recordMove('unsaved')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function()return 1000005,{}end
            assert(not coordinator:SaveDirtyAndWait('EXPLORATION_CHECKPOINT'))
            cycleStorage.BatchSetAndWait=write
            for key,raw in pairs(old)do assert(cycleRecords[key]==raw)end
            assert(#coldRecords().run.decisionTrace==1)
        ''')

    def test_lost_owner_ack_retains_new_and_old_chains(self):
        self.lua.execute('''
            for i=1,8 do recordMove('r'..i);flushBuffer() end
            local old=recordBodies(bufferSession())
            recordMove('last')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs then return 1000004,keys end
                return code,keys
            end
            assert(not coordinator:SaveDirtyAndWait('EXPLORATION_CHECKPOINT'))
            assert(not manager.RequestReady)
            cycleStorage.BatchSetAndWait=write
            for _,ref in ipairs(old)do assert(cycleRecords[ref.prefix..':1']~=nil)end
            manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
            assert(#coldRecords().run.decisionTrace==9)
        ''')

    def test_missing_and_cross_job_record_fail_without_progress_or_writes(self):
        self.lua.execute('''
            recordMove('a');flushBuffer()
            local s=bufferSession()
            local ref=recordBodies(s)[1]
            local key=ref.prefix..':1'
            local raw=cycleRecords[key]
            cycleRecords[key]=nil;pending._T={}
            local before=#cycleIo
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,bufferJob())
            assert(not loaded.ok and loaded.code=='CHECKPOINT_CHUNK_MISSING')
            for i=before+1,#cycleIo do assert(cycleIo[i].method=='BatchGetAndWait')end
            cycleRecords[key]=raw
            local read=_ExplorationCheckpointStorageLogic.LoadMany
            _ExplorationCheckpointStorageLogic.LoadMany=function(self,...)
                local result=read(self,...)
                if result.ok then result.values[1].jobId='another-job' end
                return result
            end
            loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,bufferJob())
            assert(not loaded.ok and loaded.code=='CHECKPOINT_RECORD_MISMATCH')
        ''')

    def test_backup_and_manual_handoff_preserve_exact_records(self):
        self.case.h.load_class('PersistenceRecoveryLogic')
        self.lua.execute('''
            recordMove('a');flushBuffer()
            local s=bufferSession()
            local refs=recordBodies(s)
            local context={values=copy(cycleRecords),keys={},visited={},snapshotOnly=true}
            assert(_PersistenceRecoveryLogic:CollectReferences(context,pending:CreateWorkingCopy(),0).ok)
            for _,ref in ipairs(refs)do assert(context.visited[ref.prefix])end
            assert(executeAuto('AUTO_TAKEOVER','',bufferJob().version,'handoff').ok)
            local decoded=_PersistencePayloadCodecLogic:DecodePayload(cycleRecords.ActiveRun,
                _PersistenceDomainRegistryLogic:GetDescriptor('ActiveRun'))
            local run=_HttpService:JSONDecode(decoded.logicalJson).run.manual
            assert(_ExplorationCheckpointStorageLogic:SameTableValue(run.decisionTrace,s.run.decisionTrace))
            assert(run.parties.P02.lastCombatReplay.events[1].damage==17)
            for _,ref in ipairs(refs)do assert(cycleRecords[ref.prefix..':1']==nil)end
        ''')

    def prepare_large_completed_checkpoint(self):
        self.lua.globals().recordPadding = ''.join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(200))
        self.lua.execute('''
            recordMove('finished')
            local s=pending._T.liveAutoSessions['auto-1'].value
            s.finished=true
            s.futurePreservedText=recordPadding
            flushBuffer()
            assert(bufferJob().liveCheckpoint.kind=='LIVE_INLINE_V3')
            function commitTerminalOwner()
                local unit=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'}})
                assert(unit.ok)
                local data=pending:CreateWorkingCopy()
                data.jobs['AUTO:S01'].state='SETTLEMENT'
                data.jobs['AUTO:S01'].result={status='COMPLETE'}
                pending:ReplaceData(data)
                return _PersistenceUnitOfWorkLogic:Commit(unit,{reason='AUTO_SETTLEMENT'})
            end
        ''')

    def test_completed_body_detaches_once_and_cold_load_preserves_full_state(self):
        self.prepare_large_completed_checkpoint()
        self.lua.execute('''
            local expected=bufferSession()
            assert(commitTerminalOwner().ok)
            local ref=bufferJob().liveCheckpoint
            assert(ref.kind==nil and cycleRecords[ref.prefix..':1']~=nil)
            local restored=coldRecords()
            assert(_ExplorationCheckpointStorageLogic:SameTableValue(restored.run,expected.run))
            assert(restored.futurePreservedText==recordPadding and restored.finished)
            local before=#cycleIo
            local prepared=pending:PrepareInlineCheckpointsForPersistence()
            assert(prepared.ok and pending:PrepareSettledInline(prepared).ok)
            assert(#cycleIo==before and #prepared.createdReferences==0)
        ''')

    def test_unsubmitted_completed_body_can_be_discarded_without_losing_owner(self):
        self.prepare_large_completed_checkpoint()
        self.lua.execute('''
            local data=pending:CreateWorkingCopy()
            data.jobs['AUTO:S01'].state='SETTLEMENT';data.jobs['AUTO:S01'].result={status='COMPLETE'}
            pending:ReplaceData(data)
            local original=pending.PayloadJson
            local prepared=pending:PrepareInlineCheckpointsForPersistence()
            assert(prepared.ok and pending:PrepareSettledInline(prepared).ok)
            assert(#prepared.createdReferences==1)
            local ref=prepared.createdReferences[1]
            pending:DiscardInlinePreparation(prepared)
            assert(pending.PayloadJson==original and cycleRecords[ref.prefix..':1']==nil)
            assert(coldRecords().futurePreservedText==recordPadding)
        ''')

    def test_small_terminal_body_stays_inline_when_detaching_cannot_pay_for_itself(self):
        self.lua.execute('''
            recordMove('tiny');flushBuffer()
            local data=pending:CreateWorkingCopy()
            data.jobs['AUTO:S01'].state='SETTLEMENT';data.jobs['AUTO:S01'].result={status='COMPLETE'}
            pending:ReplaceData(data)
            local before=#cycleIo
            local prepared=pending:PrepareInlineCheckpointsForPersistence()
            assert(prepared.ok and pending:PrepareSettledInline(prepared).ok)
            assert(#prepared.createdReferences==0 and #cycleIo==before)
        ''')

    def test_record_limit_does_not_rewrite_an_unchanged_full_chain(self):
        self.lua.execute('''
            for i=1,8 do recordMove('r'..i);flushBuffer() end
            local s=bufferSession()
            local before=#cycleIo
            local prepared=_LiveAutoExplorationApplicationLogic:PrepareSession(owner,s)
            assert(prepared.ok and prepared.unpublishedRecord==nil)
            assert(#cycleIo==before)
        ''')

    def test_writer_rollback_retains_reader_and_complete_logical_records(self):
        self.lua.execute('''
            recordMove('before');flushBuffer()
            local refs=recordBodies(bufferSession())
            _LiveAutoExplorationApplicationLogic.RunRecordWritesEnabled=false
            assert(#coldRecords().run.decisionTrace==1)
            recordMove('after');flushBuffer()
            local restored=coldRecords()
            assert(bufferJob().liveCheckpoint.kind=='LIVE_INLINE_V2')
            assert(#restored.run.decisionTrace==2 and restored.run.parties.P02.lastCombatReplay.events[1].damage==17)
            assert(restored.runRecordManifest==nil)
            for _,ref in ipairs(refs)do assert(cycleRecords[ref.prefix..':1']==nil)end
        ''')

    def test_uncertain_terminal_owner_keeps_detached_body_for_recovery(self):
        self.prepare_large_completed_checkpoint()
        self.lua.execute('''
            local write=cycleStorage.TransactSetAndWait
            cycleStorage.TransactSetAndWait=function(self,values)
                local code,keys=write(self,values)
                return 1000004,keys
            end
            assert(not commitTerminalOwner().ok)
            assert(not manager.RequestReady)
            cycleStorage.TransactSetAndWait=write
            manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
            local restored=coldRecords()
            assert(bufferJob().state=='SETTLEMENT' and bufferJob().liveCheckpoint.kind==nil)
            assert(restored.futurePreservedText==recordPadding and #restored.run.decisionTrace==1)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
