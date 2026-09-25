"""Owned inline live checkpoints: real codec/coordinator/UoW, explicit host I/O ports.

The cycle fixture's scheduler/account collection are ports, not native/full-flow
proof. Every assertion keeps the same commands, public results and durable ACK.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import credit_exploration_cycle_probe as probe


class LiveInlineCheckpointCreditRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replays = probe.produce_replays(1, 2)

    def setUp(self):
        self.case = probe.prepare_cycle(self.replays)
        self.case.h.classes.pop("ManualProgressionCargoSupportLogic", None)
        self.case.h.load_class("ManualProgressionCargoSupportLogic")
        self.case.h.classes.pop("ExplorationCheckpointCodecLogic", None)
        self.case.h.load_class("ExplorationCheckpointCodecLogic")
        self.case.h.classes.pop("LiveExplorationCheckpointStorageLogic", None)
        self.case.h.load_class("LiveExplorationCheckpointStorageLogic")
        self.lua = self.case.lua
        self.lua.execute('''
            _LiveExplorationCheckpointStorageLogic.InlineSessionWritesEnabled=true
            function inlineJob() return pending:CreateWorkingCopy().jobs['AUTO:S01'] end
            function inlineSession()
                local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,inlineJob())
                assert(loaded.ok,loaded.code);return loaded.value
            end
            function inlineMove(action)
                cyclePhase='MOVE';return cycleCall('AUTO_STEP','',action)
            end
            function inlineBattle(action)
                cyclePhase='BATTLE'
                return _HttpService:JSONDecode(cycleCall('AUTO_STEP','',action))
            end
            function prepareLargeOtherJob()
                local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'}})
                assert(work.ok)
                local data=pending:CreateWorkingCopy()
                -- Boundary-only input, never used as a claimed gameplay compression sample.
                data.lifecyclePadding=string.rep('x',64000)
                data.dataVersion=data.dataVersion+1
                pending:ReplaceData(data)
                return work
            end
            function restoreTestConnection()
                manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
                cyclePhase='RECONNECT';cycleReconnect()
            end
            function prepareTwoInlineJobs()
                -- Synthetic multi-job boundary fixture; not a production-rate sample.
                inlineMove('two-job-initial')
                local data=pending:CreateWorkingCopy()
                local second=copy(data.jobs['AUTO:S01'])
                local decoded=_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(
                    second.liveCheckpoint,second.jobId)
                assert(decoded.ok)
                second.jobId='auto-2';second.squadId='S02';second.snapshot.squadId='S02'
                decoded.value.jobId=second.jobId;decoded.value.run.runId=second.jobId
                second.liveCheckpoint={kind='LIVE_INLINE_V1',
                    body=_ExplorationCheckpointStorageLogic:EncodeValue(decoded.value).storedJson}
                data.jobs['AUTO:S02']=second
                pending:ReplaceData(data)
                assert(pending:ValidatePayload())
                assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
                return second
            end
            function beginTwoJobOverflow()
                local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=pending,domainKey='PendingJobs'}})
                assert(work.ok)
                local data=pending:CreateWorkingCopy()
                data.boundaryFill=''
                data.boundaryFill=string.rep('x',cycleDescriptors.PendingJobs.warnBytes+1-#_HttpService:JSONEncode(data))
                data.dataVersion=data.dataVersion+1
                pending:ReplaceData(data)
                assert(#pending.PayloadJson>cycleDescriptors.PendingJobs.warnBytes)
                return work,data
            end
        ''')

    def value(self, expression):
        return json.loads(self.lua.eval('_HttpService:JSONEncode(' + expression + ')'))

    def test_small_step_has_one_durable_owner_write_and_no_new_main(self):
        self.lua.execute('''
            cyclePhase='MOVE'
            local old=inlineJob().liveCheckpoint
            local before=#cycleIo
            cycleCall('AUTO_STEP','','inline-first')
            local job=inlineJob()
            assert(job.liveCheckpoint.kind=='LIVE_INLINE_V1','inline writer was not used')
            assert(job.liveCheckpoint.prefix==nil and type(job.liveCheckpoint.body)=='string')
            assert(cycleRecords[old.prefix..':1']==nil,'migration did not clean the old main')
            local writes=0
            for index=before+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' then
                    writes=writes+1
                    for key in pairs(event.values) do assert(key=='PendingJobs') end
                end
            end
            assert(writes==1 and #cycleRecords.PendingJobs<=4000)
            local start=#cycleIo
            cycleCall('AUTO_STEP','','inline-second')
            assert(#cycleIo==start+1 and cycleIo[#cycleIo].method=='BatchSetAndWait')
            assert(inlineSession().steps==2)
            cyclePhase='RECONNECT';start=#cycleIo;cycleReconnect()
            assert(#cycleIo==start+1,'cold reconnect still read a separate main')
            assert(inlineSession().steps==2)
        ''')

    def test_small_inline_selection_encodes_the_final_owner_only_once(self):
        self.lua.execute('''
            local data=pending:CreateWorkingCopy()
            local job=data.jobs['AUTO:S01']
            local original=job.liveCheckpoint
            local session=inlineSession()
            local encode=_HttpService.JSONEncode
            local ownerEncodes=0
            _HttpService.JSONEncode=function(self,value)
                if value==data then ownerEncodes=ownerEncodes+1 end
                return encode(self,value)
            end
            local saved=_LiveAutoExplorationApplicationLogic:SaveSessionForJob(owner,session,data,job)
            _HttpService.JSONEncode=encode
            assert(saved.ok and saved.reference.kind=='LIVE_INLINE_V1')
            assert(ownerEncodes==1,'small owner was serialized twice for a provably weaker size bound')
            assert(job.liveCheckpoint==original,'selection leaked a temporary owner reference')
            local decoded=_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(saved.reference,job.jobId)
            assert(decoded.ok and decoded.value.run.runId==session.run.runId)
            local prepared=_HttpService:JSONDecode(saved.ownerJson)
            assert(prepared.jobs['AUTO:S01'].liveCheckpoint.body==saved.reference.body)
        ''')

    def test_large_other_jobs_still_use_the_exact_omitted_reference_budget(self):
        self.lua.execute('''
            local data=pending:CreateWorkingCopy()
            -- Size-boundary fixture only; this padding is not a real-workload saving sample.
            data.otherJobBoundary=string.rep('x',8000)
            local job=data.jobs['AUTO:S01']
            local original=job.liveCheckpoint
            local session=inlineSession()
            local encode=_HttpService.JSONEncode
            local ownerEncodes=0
            _HttpService.JSONEncode=function(self,value)
                if value==data then ownerEncodes=ownerEncodes+1 end
                return encode(self,value)
            end
            local saved=_LiveAutoExplorationApplicationLogic:SaveSessionForJob(owner,session,data,job)
            _HttpService.JSONEncode=encode
            assert(saved.ok and saved.reference.kind=='LIVE_INLINE_V1')
            assert(ownerEncodes==2,'large unrelated jobs must use the exact conservative comparison')
            assert(job.liveCheckpoint==original)
            local actual=_HttpService:JSONDecode(saved.ownerJson)
            assert(actual.otherJobBoundary==data.otherJobBoundary)
            job.liveCheckpoint=nil
            local withoutReference=#_HttpService:JSONEncode(data)
            job.liveCheckpoint=original
            assert(math.ceil(#saved.ownerJson/4000)<=math.max(1,math.ceil(withoutReference/4000))
                +math.max(1,math.ceil(#saved.reference.body/4000)))
        ''')

    def test_owner_failure_does_not_publish_or_delete_old_checkpoint(self):
        self.lua.execute('''
            local before=pending.PayloadJson
            local reference=inlineJob().liveCheckpoint
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                if values.PendingJobs then return 1000005,{} end
                return write(self,values)
            end
            cyclePhase='MOVE'
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'failed-owner')
            assert(not result.ok and result.code=='SAVE_FAILED' and result.payloadJson=='')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            assert(cycleRecords[reference.prefix..':1'] and cycleActionCount==1)
            assert(not manager.RequestReady and cycleBlocked=='ATOMIC_COMMIT_UNCERTAIN')
        ''')

    def _assert_lost_owner_ack_recovers_same_battle_without_second_execution(self):
        self.lua.execute('''
            local before=pending.PayloadJson
            local old=inlineJob().liveCheckpoint
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs then return 1000004,keys end
                return code,keys
            end
            cyclePhase='BATTLE'
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'lost-battle')
            assert(not result.ok and pending.PayloadJson==before and cycleRecords.PendingJobs~=before)
            assert(cycleRecords[old.prefix..':1'],'old main deleted before definite owner ACK')
            cycleStorage.BatchSetAndWait=write
            restoreTestConnection()
            assert(inlineJob().liveCheckpoint.kind=='LIVE_INLINE_V1')
            assert(#inlineSession().run.autoBattleReplays==1 and cycleBattleIndex==1)
            local start=#cycleIo
            result=executeAuto('AUTO_STEP','',inlineJob().version,'lost-battle')
            assert(result.ok and #cycleIo==start and cycleBattleIndex==1)
            assert(pending:ValidatePayload())
        ''')

    def test_lost_owner_ack_recovers_same_battle_without_second_execution(self):
        self._assert_lost_owner_ack_recovers_same_battle_without_second_execution()

    def test_partial_replay_ack_never_reaches_owner_commit(self):
        self.lua.execute('''
            inlineMove('first')
            local before=pending.PayloadJson
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                assert(values.PendingJobs==nil,'owner was attempted before full replay ACK')
                return code,{}
            end
            cyclePhase='BATTLE';DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'partial-replay')
            assert(not result.ok and result.code=='CHECKPOINT_SAVE_FAILED')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_new_replay_pre_owner_collection_failure_discards_unpublished_body(self):
        self.lua.execute('''
            -- Start from an inline owner with no physical main so any checkpoint left below is the
            -- newly prepared replay body from this failed command, not a pre-existing authority.
            inlineMove('first')
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
            local before=pending.PayloadJson
            local witness=coordinator:GetAtomicOwnerWriteWitness()
            local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,entity,keys)
                return {ok=false,code='INJECTED_COLLECTION_FAILURE',key='PendingJobs'}
            end
            cyclePhase='BATTLE';DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'pre-owner-replay-failure')
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=collect
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(coordinator:GetAtomicOwnerWriteWitness()==witness,'collection failure crossed owner submit boundary')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            local replaySets,ownerWrites,replayDeletes=0,0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' and event.values.PendingJobs==nil then replaySets=replaySets+1 end
                if event.values.PendingJobs~=nil then ownerWrites=ownerWrites+1 end
                if event.method=='BatchDeleteAndWait' then replayDeletes=replayDeletes+1 end
            end
            assert(replaySets==1 and ownerWrites==0,'fixture did not stop after replay preparation')
            assert(replayDeletes==1,'unpublished replay was not discarded before owner submit')
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_new_replay_pre_owner_handle_failure_discards_unpublished_body(self):
        self.lua.execute('''
            inlineMove('first')
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
            local before=pending.PayloadJson
            local witness=coordinator:GetAtomicOwnerWriteWitness()
            local getStorage=_DataStorageService.GetUserDataStorage
            local handleCalls=0
            _DataStorageService.GetUserDataStorage=function(self,profile)
                handleCalls=handleCalls+1
                -- First lookup is the replay prewrite. Fail the coordinator's later owner lookup,
                -- before its native owner BatchSet/Transact call can be attempted.
                if handleCalls==2 then error('injected owner handle failure') end
                return getStorage(self,profile)
            end
            cyclePhase='BATTLE';DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'pre-owner-handle-failure')
            _DataStorageService.GetUserDataStorage=getStorage
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(coordinator:GetAtomicOwnerWriteWitness()==witness,'handle failure crossed owner submit boundary')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            local replaySets,ownerWrites,replayDeletes=0,0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' and event.values.PendingJobs==nil then replaySets=replaySets+1 end
                if event.values.PendingJobs~=nil then ownerWrites=ownerWrites+1 end
                if event.method=='BatchDeleteAndWait' then replayDeletes=replayDeletes+1 end
            end
            assert(handleCalls>=2 and replaySets==1 and ownerWrites==0,'fixture did not fail at owner handle lookup')
            assert(replayDeletes==1,'pre-owner handle failure leaked the unpublished replay')
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_new_replay_native_owner_exception_preserves_unpublished_body(self):
        self.lua.execute('''
            inlineMove('first')
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
            local before=pending.PayloadJson
            local witness=coordinator:GetAtomicOwnerWriteWitness()
            local write=cycleStorage.BatchSetAndWait
            local ownerCalls=0
            cycleStorage.BatchSetAndWait=function(self,values)
                if values.PendingJobs~=nil then ownerCalls=ownerCalls+1;error('injected native owner exception') end
                return write(self,values)
            end
            cyclePhase='BATTLE';DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_STEP','',inlineJob().version,'native-owner-exception')
            cycleStorage.BatchSetAndWait=write
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(ownerCalls==1 and coordinator:GetAtomicOwnerWriteWitness()~=witness,
                'native owner call did not advance the ownership witness')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            assert(not manager.RequestReady and cycleBlocked=='SAVE_EXCEPTION')
            local replaySets,replayDeletes=0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' and event.values.PendingJobs==nil then replaySets=replaySets+1 end
                if event.method=='BatchDeleteAndWait' then replayDeletes=replayDeletes+1 end
            end
            assert(replaySets==1 and replayDeletes==0,'attempted owner outcome deleted a possibly owned replay')
            local retained=0
            for key in pairs(cycleRecords) do
                if string.find(key,'exploration-checkpoint:',1,true) then retained=retained+1 end
            end
            assert(retained==1,'attempted owner outcome did not retain the fresh replay for recovery')
        ''')

    def test_inline_cold_replay_read_failure_preserves_prior_cache(self):
        self.lua.execute('''
            local response=inlineBattle('first-battle')
            local before=pending._T.liveAutoSessions['auto-1']
            local job=inlineJob()
            local value=_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(job.liveCheckpoint,job.jobId).value
            local ref=value.battleReplayCheckpoint
            value.steps=value.steps+1 -- Different exact body forces a cold decode; no cache hash shortcut.
            job.liveCheckpoint.body=_ExplorationCheckpointStorageLogic:EncodeValue(value).storedJson
            cycleRecords[ref.prefix..':1']=nil
            local result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
            assert(not result.ok and result.code=='CHECKPOINT_CHUNK_MISSING')
            assert(pending._T.liveAutoSessions['auto-1']==before and cycleBattleIndex==1)
        ''')

    def test_unknown_mixed_or_malformed_inline_references_fail_without_io(self):
        self.lua.execute('''
            inlineMove('first')
            local good=inlineJob().liveCheckpoint
            local variants={
                {kind='LIVE_INLINE_V2',body=good.body},
                {kind='LIVE_INLINE_V1',body=good.body,prefix='exploration-checkpoint:other',count=1,bytes=1},
                {kind='LIVE_INLINE_V1',body=false},
                {kind='LIVE_INLINE_V1',body=string.rep('x',32769)},
                {kind='LIVE_INLINE_V1',body='{'},
                {body=good.body}}
            for _,reference in ipairs(variants) do
                local data=pending:CreateWorkingCopy();data.jobs['AUTO:S01'].liveCheckpoint=reference
                local before=#cycleIo
                local result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,data.jobs['AUTO:S01'])
                assert(not result.ok and #cycleIo==before)
                pending:ReplaceData(data)
                assert(not pending:ValidatePayload() and #cycleIo==before)
            end
        ''')

    def test_inline_identity_counters_and_manifest_are_validated_before_save(self):
        self.lua.execute('''
            inlineMove('first')
            local job=inlineJob()
            local decoded=_LiveAutoExplorationApplicationLogic:DecodeInlineCheckpoint(job.liveCheckpoint,job.jobId)
            assert(decoded.ok)
            local variants={}
            for _,field in ipairs({'steps','acknowledgedBattles','savedBattleReplayCount','noProgressRepeat'}) do
                local value=copy(decoded.value);value[field]=false;table.insert(variants,value)
            end
            local value=copy(decoded.value);value.jobId='other';table.insert(variants,value)
            value=copy(decoded.value);value.run.runId=nil;table.insert(variants,value)
            value=copy(decoded.value);value.run.runId='other';table.insert(variants,value)
            value=copy(decoded.value);value.summary.playerMoveCount=-1;table.insert(variants,value)
            value=copy(decoded.value);value.finished='false';table.insert(variants,value)
            value=copy(decoded.value);value.savedBattleReplayCount=1;table.insert(variants,value)
            for _,bad in ipairs(variants) do
                local data=pending:CreateWorkingCopy()
                data.jobs['AUTO:S01'].liveCheckpoint={kind='LIVE_INLINE_V1',
                    body=_ExplorationCheckpointStorageLogic:EncodeValue(bad).storedJson}
                pending:ReplaceData(data)
                local before=#cycleIo
                assert(not pending:ValidatePayload() and #cycleIo==before)
                assert(not coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
                assert(#cycleIo==before,'invalid inline state reached native owner save')
            end
        ''')

    def test_compatible_writer_rollback_reads_inline_and_then_externalizes(self):
        self.lua.execute('''
            inlineMove('first')
            _LiveExplorationCheckpointStorageLogic.InlineSessionWritesEnabled=false
            cyclePhase='RECONNECT';cycleReconnect()
            assert(inlineSession().steps==1)
            inlineMove('second')
            assert(inlineJob().liveCheckpoint.kind==nil and inlineJob().liveCheckpoint.prefix)
            cyclePhase='RECONNECT';cycleReconnect()
            assert(inlineSession().steps==2)
            cycleCleanup()
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_takeover_failure_and_retry_keep_economy_and_replay_ownership(self):
        self.lua.execute('''
            local response=inlineBattle('first-battle')
            cyclePhase='ACK';cycleCall('AUTO_ACK_REPLAY',response.run.pendingBattleId,'ack')
            local before=pending.PayloadJson
            local ref=inlineSession().battleReplayCheckpoint
            local write=cycleStorage.TransactSetAndWait
            cycleStorage.TransactSetAndWait=function()return 1000005,{} end
            local result=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'handoff')
            assert(not result.ok and pending.PayloadJson==before and cycleRecords[ref.prefix..':1'])
            cycleStorage.TransactSetAndWait=write
            restoreTestConnection()
            result=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'handoff')
            assert(result.ok and inlineJob()==nil and cycleRecords[ref.prefix..':1']==nil)
            local active=_HttpService:JSONDecode(runState.PayloadJson)
            assert(active.run.transferredFromAuto and active.run.entryChargeOperationId=='charged-once')
            assert(active.run.manual.runId=='auto-1' and cycleBattleIndex==1)
        ''')

    def test_pending_battle_takeover_reservation_is_one_fully_acked_pending_batch_only(self):
        self.lua.execute('''
            local response=inlineBattle('reservation-battle')
            local battleId=response.run.pendingBattleId
            assert(battleId~='')
            local beforeRun=runState.PayloadJson
            local beforeCharacters=characters.PayloadJson
            local beforeSession=inlineSession()
            local beforeRef=copy(inlineJob().liveCheckpoint)
            local beforeActionCount=cycleActionCount
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'reserve-handoff')
            assert(result.ok,result.code)
            local job=inlineJob()
            assert(job~=nil and job.takeoverRequested==true and job.pendingBattleId==battleId)
            assert(job.entryEnergyOperationId=='charged-once')
            assert(runState.PayloadJson==beforeRun and characters.PayloadJson==beforeCharacters,
                'reservation changed takeover economy/locks before replay ACK')
            assert(cycleActionCount==beforeActionCount,'reservation advanced simulation')
            local afterSession=inlineSession()
            assert(afterSession.steps==beforeSession.steps
                and afterSession.acknowledgedBattles==beforeSession.acknowledgedBattles
                and afterSession.savedBattleReplayCount==beforeSession.savedBattleReplayCount)
            assert(job.liveCheckpoint.kind==beforeRef.kind and job.liveCheckpoint.body==beforeRef.body,
                'reservation rewrote the checkpoint')
            local batches,transacts,checkpointWrites,checkpointDeletes=0,0,0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' then
                    if event.values.PendingJobs~=nil then
                        batches=batches+1
                        local keyCount=0;for key in pairs(event.values) do assert(key=='PendingJobs');keyCount=keyCount+1 end
                        assert(keyCount==1)
                    else checkpointWrites=checkpointWrites+1 end
                elseif event.method=='TransactSetAndWait' or event.method=='TransactSetByInfoAndWait' then transacts=transacts+1
                elseif event.method=='BatchDeleteAndWait' then checkpointDeletes=checkpointDeletes+1 end
            end
            assert(batches==1 and transacts==0,'reservation was not the reviewed one-key batch')
            assert(checkpointWrites==0 and checkpointDeletes==0,'reservation touched checkpoint storage')
            local durable=_HttpService:JSONDecode(cycleRecords.PendingJobs).jobs['AUTO:S01']
            assert(durable.takeoverRequested==true and durable.lastLiveAction=='reserve-handoff',
                'reservation returned success without a complete durable owner ACK')
        ''')

    def test_pending_battle_takeover_reservation_uncertain_batch_blocks_and_keeps_replay(self):
        self.lua.execute('''
            local response=inlineBattle('reservation-timeout-battle')
            local replayRef=copy(inlineSession().battleReplayCheckpoint)
            assert(replayRef and replayRef.prefix and cycleRecords[replayRef.prefix..':1'])
            local before=pending.PayloadJson
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs~=nil then return 1000004,keys end
                return code,keys
            end
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'reserve-timeout')
            cycleStorage.BatchSetAndWait=write
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(pending.PayloadJson==before,'uncertain reservation did not rollback the local owner draft')
            assert(not manager.RequestReady and cycleBlocked=='ATOMIC_COMMIT_UNCERTAIN')
            assert(cycleRecords[replayRef.prefix..':1'],'uncertain reservation deleted a live replay reference')
            local ownerBatches,transacts,deletes=0,0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='BatchSetAndWait' and event.values.PendingJobs~=nil then ownerBatches=ownerBatches+1 end
                if event.method=='TransactSetAndWait' or event.method=='TransactSetByInfoAndWait' then transacts=transacts+1 end
                if event.method=='BatchDeleteAndWait' then deletes=deletes+1 end
            end
            assert(ownerBatches==1 and transacts==0 and deletes==0)
            local afterIo=#cycleIo
            result=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'reserve-after-timeout')
            assert(not result.ok and #cycleIo==afterIo,'unsafe session accepted a follow-up reservation write')
            assert(cycleRecords[replayRef.prefix..':1'])
        ''')

    def test_reserved_takeover_ack_performs_real_multikey_transact_and_then_cleans_replay(self):
        self.lua.execute('''
            local response=inlineBattle('reservation-handoff-battle')
            local battleId=response.run.pendingBattleId
            local replayRef=copy(inlineSession().battleReplayCheckpoint)
            assert(replayRef and replayRef.prefix)
            local reserved=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'reserve-before-ack')
            assert(reserved.ok and inlineJob().takeoverRequested==true)
            local ioBefore=#cycleIo
            local result=executeAuto('AUTO_ACK_REPLAY',battleId,inlineJob().version,'ack-real-handoff')
            assert(result.ok,result.code)
            assert(inlineJob()==nil,'ACK did not consume the reserved auto job')
            local transacts,ownerBatches,checkpointSets,checkpointDeletes=0,0,0,0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                if event.method=='TransactSetByInfoAndWait' then
                    transacts=transacts+1
                    local count,journals=0,0
                    for key in pairs(event.values) do
                        if string.sub(key,1,11)=='opsjournal:' then
                            journals=journals+1
                        else
                            assert(key=='PendingJobs' or key=='ActiveRun' or key=='Characters')
                            count=count+1
                        end
                    end
                    assert(count==3 and journals==1,'real takeover lost a transactional participant or journal')
                elseif event.method=='BatchSetAndWait' then
                    if event.values.PendingJobs~=nil then ownerBatches=ownerBatches+1
                    else checkpointSets=checkpointSets+1 end
                elseif event.method=='BatchDeleteAndWait' then checkpointDeletes=checkpointDeletes+1 end
            end
            assert(transacts==1 and ownerBatches==0 and checkpointSets==0,
                'ACK handoff stopped using the multi-key transaction')
            assert(checkpointDeletes==1 and cycleRecords[replayRef.prefix..':1']==nil,
                'replay cleanup did not wait for confirmed real takeover')
            local active=_HttpService:JSONDecode(runState.PayloadJson)
            assert(active.run.transferredFromAuto and active.run.entryChargeOperationId=='charged-once')
            assert(active.run.manual.runId=='auto-1')
        ''')

    def test_repeated_pending_takeover_with_new_action_is_noop_only_after_version_and_active_run_validation(self):
        self.lua.execute('''
            local response=inlineBattle('reservation-repeat-battle')
            assert(response.run.pendingBattleId~='')
            local first=executeAuto('AUTO_TAKEOVER','',inlineJob().version,'reserve-first')
            assert(first.ok and inlineJob().takeoverRequested==true)
            local version=inlineJob().version
            local exact=pending.PayloadJson
            local sessionBefore=_HttpService:JSONEncode(inlineSession())
            local actionCount=cycleActionCount
            local ioBefore=#cycleIo

            local stale=executeAuto('AUTO_TAKEOVER','',version-1,'reserve-stale-version')
            assert(not stale.ok and stale.code=='VERSION_CONFLICT')
            assert(pending.PayloadJson==exact and #cycleIo==ioBefore)

            local activeBefore=runState.PayloadJson
            local active=_HttpService:JSONDecode(activeBefore);active.state='RUNNING'
            runState:RestorePayload(_HttpService:JSONEncode(active))
            local conflict=executeAuto('AUTO_TAKEOVER','',version,'reserve-active-conflict')
            assert(not conflict.ok and conflict.code=='ACTIVE_RUN_EXISTS')
            assert(pending.PayloadJson==exact and #cycleIo==ioBefore)
            runState:RestorePayload(activeBefore)

            local repeated=executeAuto('AUTO_TAKEOVER','',version,'reserve-new-action')
            assert(repeated.ok,repeated.code)
            assert(pending.PayloadJson==exact,'equivalent repeated reservation mutated owner state')
            assert(#cycleIo==ioBefore,'equivalent repeated reservation issued storage I/O')
            assert(_HttpService:JSONEncode(inlineSession())==sessionBefore and cycleActionCount==actionCount)
            assert(inlineJob().version==version and inlineJob().lastLiveAction=='reserve-first')
        ''')

    def test_terminal_cleanup_and_public_projection_never_expose_inline_body(self):
        self.lua.execute('''
            local response=inlineBattle('first')
            local projected=pending:ProjectAutoJobForClient(inlineJob(),{includeReplay=true})
            assert(projected.liveCheckpoint==nil and projected.seed==nil)
            assert(not string.find(_HttpService:JSONEncode(projected),'LIVE_INLINE',1,true))
            assert(not string.find(_HttpService:JSONEncode(response),'LIVE_INLINE',1,true))
            cycleCleanup()
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_later_other_job_growth_externalizes_before_atomic_owner_save(self):
        self.lua.execute('''
            inlineMove('first')
            local steps=inlineSession().steps
            local work=prepareLargeOtherJob()
            assert(#pending.PayloadJson>65536,'boundary input did not cross the owner limit')
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'})
            assert(result.ok,'inline data reduced capacity for an unrelated valid job')
            assert(#cycleRecords.PendingJobs<=65536 and inlineJob().liveCheckpoint.kind==nil)
            assert(#pending:CreateWorkingCopy().lifecyclePadding==64000)
            assert(inlineSession().steps==steps)
            cyclePhase='RECONNECT';cycleReconnect()
            assert(inlineSession().steps==steps)
        ''')

    def test_multi_job_spill_stops_after_a_proven_cheaper_owner_fits(self):
        # Boundary-only two-job input, not a gameplay throughput or compression sample.
        # Both writer modes must preserve exact logical values and all unrelated data.
        for mode in ('atomic', 'dirty'):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().spillMode = mode
                self.lua.execute('''
                    local second=prepareTwoInlineJobs()
                    local data=pending:CreateWorkingCopy()
                    pending._T={} -- compare both sides from their actual durable bytes, not a warm draft
                    local before={}
                    for key,job in pairs(data.jobs) do
                        if type(job)=='table' then
                            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                            assert(loaded.ok);before[key]=loaded.value
                        end
                    end
                    local descriptor=cycleDescriptors.PendingJobs
                    local work
                    work,data=beginTwoJobOverflow()
                    local ioBefore=#cycleIo
                    if spillMode=='atomic' then
                        assert(_PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'}).ok)
                    else
                        coordinator:MarkDomainDirty('PendingJobs')
                        assert(coordinator:SaveDirtyAndWait('PERIODIC'))
                    end
                    local prepared,ownerWrites,writeCredits,journalCredits=0,0,0,0
                    for index=ioBefore+1,#cycleIo do
                        local event=cycleIo[index]
                        local transactional=event.method=='TransactSetAndWait' or event.method=='TransactSetByInfoAndWait'
                        local multiplier=transactional and 2 or 1
                        if event.method=='BatchSetAndWait' or transactional then
                            for key,bytes in pairs(event.values) do
                                -- cycleIo retains final UTF-8 byte counts, not payload strings.
                                writeCredits=writeCredits+multiplier*math.max(1,math.ceil(bytes/4000))
                                if string.sub(key,1,11)=='opsjournal:' then
                                    journalCredits=journalCredits+multiplier*math.max(1,math.ceil(bytes/4000))
                                end
                            end
                            if event.values.PendingJobs then ownerWrites=ownerWrites+1
                            else prepared=prepared+1 end
                        end
                    end
                    assert(prepared==1,'unnecessary second checkpoint prepared after the owner already fits')
                    assert(ownerWrites==1 and #cycleRecords.PendingJobs<=descriptor.warnBytes)
                    local decodedOwner=_PersistencePayloadCodecLogic:DecodePayload(
                        cycleRecords.PendingJobs,cycleDescriptors.PendingJobs)
                    assert(decodedOwner.ok,decodedOwner.code)
                    local persisted=_HttpService:JSONDecode(decodedOwner.logicalJson)
                    assert(persisted.jobs['AUTO:S01'].liveCheckpoint.prefix)
                    assert(persisted.jobs['AUTO:S02'].liveCheckpoint.body==second.liveCheckpoint.body,
                        'untouched inline job changed its exact authoritative body')
                    assert(persisted.boundaryFill==data.boundaryFill)
                    -- A conservative all-external lower bound includes BOTH body writes;
                    -- no invented GUID/reference bytes may manufacture the saving.
                    local without=copy(data)
                    local bodyCredits=0
                    for _,job in pairs(without.jobs) do
                        if type(job)=='table' then
                            bodyCredits=bodyCredits+math.max(1,math.ceil(#job.liveCheckpoint.body/4000))
                            job.liveCheckpoint=nil
                        end
                    end
                    local multiplier=spillMode=='atomic' and 2 or 1
                    local lower=bodyCredits+multiplier*math.max(1,math.ceil(#_HttpService:JSONEncode(without)/4000))+journalCredits
                    assert(writeCredits<=lower,'fewer calls increased modeled Set credits')
                    pending._T={}
                    partialSpillBefore=before;partialSpillAfter={}
                    for key,job in pairs(persisted.jobs) do
                        if type(job)=='table' then
                            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                            assert(loaded.ok)
                            partialSpillAfter[key]=loaded.value
                        end
                    end
                ''')
                # JSON object member order is not game state; array order, scalar types
                # and EVERY field remain part of this exact canonical comparison.
                self.assertEqual(probe.canonical(self.value('partialSpillAfter')),
                                 probe.canonical(self.value('partialSpillBefore')))

    def test_partial_spill_rejects_a_later_malformed_job_before_any_io(self):
        self.lua.execute('''
            prepareTwoInlineJobs()
            beginTwoJobOverflow()
            local data=pending:CreateWorkingCopy()
            data.jobs['AUTO:S02'].liveCheckpoint.kind='LIVE_INLINE_V2'
            pending:ReplaceData(data)
            local before=pending.PayloadJson
            local durable=cycleRecords.PendingJobs
            local ioBefore=#cycleIo
            local prepared=pending:PrepareInlineCheckpointsForPersistence()
            assert(not prepared.ok and prepared.code=='CHECKPOINT_REFERENCE_INVALID')
            assert(#cycleIo==ioBefore,'an invalid retained job caused avoidable checkpoint I/O')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs==durable)
            assert(inlineJob().liveCheckpoint.kind=='LIVE_INLINE_V1')
        ''')

    def test_partial_spill_uncertain_owner_retains_physical_and_inline_recovery(self):
        self.lua.execute('''
            local second=prepareTwoInlineJobs()
            local before=pending.PayloadJson
            local work,data=beginTwoJobOverflow()
            local write=cycleStorage.TransactSetAndWait
            cycleStorage.TransactSetAndWait=function(self,values)
                local code,keys=write(self,values)
                return 1000004,keys -- owner committed, acknowledgement lost
            end
            local ioBefore=#cycleIo
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'})
            cycleStorage.TransactSetAndWait=write
            assert(not result.ok and pending.PayloadJson==before and cycleRecords.PendingJobs~=before)
            assert(not manager.RequestReady and cycleBlocked=='ATOMIC_COMMIT_UNCERTAIN')
            local decodedOwner=_PersistencePayloadCodecLogic:DecodePayload(
                cycleRecords.PendingJobs,cycleDescriptors.PendingJobs)
            assert(decodedOwner.ok,decodedOwner.code)
            local stored=_HttpService:JSONDecode(decodedOwner.logicalJson)
            local physical=stored.jobs['AUTO:S01'].liveCheckpoint
            assert(physical.prefix and cycleRecords[physical.prefix..':1'])
            assert(stored.jobs['AUTO:S02'].liveCheckpoint.body==second.liveCheckpoint.body)
            local prepared=0
            for index=ioBefore+1,#cycleIo do
                local event=cycleIo[index]
                assert(event.method~='BatchDeleteAndWait','uncertain owner deleted a possibly owned main')
                if event.method=='BatchSetAndWait' and event.values.PendingJobs==nil then prepared=prepared+1 end
            end
            assert(prepared==1)
            restoreTestConnection()
            assert(pending:CreateWorkingCopy().boundaryFill==data.boundaryFill)
            for _,job in pairs(pending:CreateWorkingCopy().jobs) do
                if type(job)=='table' then
                    local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                    assert(loaded.ok and loaded.value.jobId==job.jobId and loaded.value.steps==1)
                end
            end
        ''')

    def test_partial_spill_requires_credit_proof_not_just_owner_capacity(self):
        self.lua.execute('''
            prepareTwoInlineJobs()
            local data=pending:CreateWorkingCopy()
            -- Tune only unrelated test padding until retaining one inline job fits
            -- warnBytes but would raise the 2x owner bill by more than its body cost.
            local raw1=data.jobs['AUTO:S01'].liveCheckpoint.body
            local raw2=data.jobs['AUTO:S02'].liveCheckpoint.body
            local physical=_ExplorationCheckpointStorageLogic:SaveEncoded(owner,raw1)
            assert(physical.ok)
            local omitted=copy(data)
            omitted.jobs['AUTO:S01'].liveCheckpoint=nil
            omitted.jobs['AUTO:S02'].liveCheckpoint=nil
            local candidate=copy(data)
            candidate.jobs['AUTO:S01'].liveCheckpoint=physical.reference
            omitted.boundaryFill='';candidate.boundaryFill='';data.boundaryFill=''
            local baseCandidate=#_HttpService:JSONEncode(candidate)
            local baseOmitted=#_HttpService:JSONEncode(omitted)
            local baseOriginal=#_HttpService:JSONEncode(data)
            local minimumFill=cycleDescriptors.PendingJobs.warnBytes+1-baseOriginal
            local selected=nil
            -- Only 4k credit-boundary candidates, never thousands of large encodes.
            for bucket=0,20 do
                local bytes=math.max(minimumFill,bucket*4000+1-baseCandidate)
                local candidateBytes=baseCandidate+bytes
                local omittedBytes=baseOmitted+bytes
                if bytes>=0 and candidateBytes<=cycleDescriptors.PendingJobs.warnBytes
                    and 2*math.ceil(candidateBytes/4000)>2*math.max(1,math.ceil(omittedBytes/4000))
                        +math.max(1,math.ceil(#raw2/4000)) then selected=string.rep('x',bytes);break end
            end
            assert(selected~=nil,'credit-boundary fixture did not find the intended stricter case')
            data.boundaryFill=selected
            pending:ReplaceData(data)
            local before=#cycleIo
            local result=pending:PrepareInlineCheckpointsForPersistence()
            assert(result.ok)
            local created=0
            for index=before+1,#cycleIo do
                if cycleIo[index].method=='BatchSetAndWait' then created=created+1 end
            end
            assert(created==2,'partial spill bypassed its conservative credit proof')
            for _,job in pairs(pending:CreateWorkingCopy().jobs) do
                if type(job)=='table' then assert(job.liveCheckpoint.prefix) end
            end
        ''')

    def test_overflow_prewrite_failure_keeps_original_inline_owner(self):
        self.lua.execute('''
            inlineMove('first')
            local before=pending.PayloadJson
            local work=prepareLargeOtherJob()
            cycleStorage.BatchSetAndWait=function()return 1000005,{} end
            local calls=#cycleIo
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'})
            assert(not result.ok and pending.PayloadJson==before and cycleRecords.PendingJobs==before)
            assert(inlineJob().liveCheckpoint.kind=='LIVE_INLINE_V1')
            for index=calls+1,#cycleIo do
                assert(cycleIo[index].method~='TransactSetAndWait' and cycleIo[index].method~='TransactSetByInfoAndWait')
            end
        ''')

    def test_overflow_owner_uncertainty_retains_the_prepared_main_for_recovery(self):
        self.lua.execute('''
            inlineMove('first')
            local before=pending.PayloadJson
            local work=prepareLargeOtherJob()
            local write=cycleStorage.TransactSetAndWait
            cycleStorage.TransactSetAndWait=function(self,values)
                local code,keys=write(self,values);return 1000004,keys
            end
            local result=_PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'})
            assert(not result.ok and pending.PayloadJson==before and cycleRecords.PendingJobs~=before)
            local decodedOwner=_PersistencePayloadCodecLogic:DecodePayload(
                cycleRecords.PendingJobs,cycleDescriptors.PendingJobs)
            assert(decodedOwner.ok,decodedOwner.code)
            local persisted=_HttpService:JSONDecode(decodedOwner.logicalJson).jobs['AUTO:S01'].liveCheckpoint
            assert(persisted.prefix and cycleRecords[persisted.prefix..':1'])
            cycleStorage.TransactSetAndWait=write
            restoreTestConnection()
            assert(inlineSession().steps==1 and #pending:CreateWorkingCopy().lifecyclePadding==64000)
        ''')

    def test_yielded_overflow_preparation_does_not_overwrite_a_later_dirty_mutation(self):
        self.lua.execute('''
            inlineMove('first')
            prepareLargeOtherJob()
            coordinator:MarkDomainDirty('PendingJobs')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs==nil then
                    local data=pending:CreateWorkingCopy();data.concurrentMutation='preserve-me'
                    pending:ReplaceData(data);coordinator:MarkDomainDirty('PendingJobs')
                end
                return code,keys
            end
            assert(not coordinator:SaveDirtyAndWait('PERIODIC'))
            assert(pending:CreateWorkingCopy().concurrentMutation=='preserve-me')
            assert(inlineJob().liveCheckpoint.kind=='LIVE_INLINE_V1' and coordinator:IsDirty())
        ''')

    def test_pre_owner_validation_failure_discards_only_unpublished_spill(self):
        for mode in ('atomic-false', 'atomic-throw', 'dirty-false', 'dirty-limit'):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().failureMode = mode
                self.lua.execute('''
                    inlineMove('first')
                    local durable=cycleRecords.PendingJobs
                    local work=prepareLargeOtherJob()
                    local draft=pending.PayloadJson
                    if failureMode=='dirty-limit' then
                        coordinator.BuildByteReport=function()
                            return {overLimitKey='PendingJobs',overLimitKeys={'PendingJobs'},byKey='injected'}
                        end
                    else
                        _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                            assert(inlineJob().liveCheckpoint.prefix,'overflow did not prepare a physical body')
                            if failureMode=='atomic-throw' then error('validation fault') end
                            return {ok=false,code='INJECTED_COLLECTION_FAILURE'}
                        end
                    end
                    local before=#cycleIo
                    if string.sub(failureMode,1,6)=='atomic' then
                        assert(not _PersistenceUnitOfWorkLogic:Commit(work,{reason='FACILITY_UPGRADE'}).ok)
                        assert(pending.PayloadJson==durable)
                    else
                        coordinator:MarkDomainDirty('PendingJobs')
                        assert(not coordinator:SaveDirtyAndWait('PERIODIC'))
                        assert(pending.PayloadJson==draft and coordinator:IsDirty())
                    end
                    assert(cycleRecords.PendingJobs==durable)
                    assert(inlineJob().liveCheckpoint.kind=='LIVE_INLINE_V1')
                    local prepared,deleted=0,0
                    for index=before+1,#cycleIo do
                        local event=cycleIo[index]
                        assert(not event.values.PendingJobs,'owner write occurred after validation failed')
                        if event.method=='BatchSetAndWait' then prepared=prepared+1 end
                        if event.method=='BatchDeleteAndWait' then deleted=deleted+1 end
                    end
                    assert(prepared==1 and deleted==1)
                    for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
                ''')

    def test_dirty_spill_timeout_does_not_acknowledge_or_continue_the_session(self):
        self.lua.execute('''
            inlineMove('first')
            prepareLargeOtherJob();coordinator:MarkDomainDirty('PendingJobs')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs then return 1000004,keys end
                return code,keys
            end
            assert(not coordinator:SaveDirtyAndWait('PERIODIC'))
            assert(coordinator:IsDirty() and not manager.RequestReady)
            assert(cycleBlocked=='BATCH_COMMIT_UNCERTAIN')
            local decodedOwner=_PersistencePayloadCodecLogic:DecodePayload(
                cycleRecords.PendingJobs,cycleDescriptors.PendingJobs)
            assert(decodedOwner.ok,decodedOwner.code)
            local ref=_HttpService:JSONDecode(decodedOwner.logicalJson).jobs['AUTO:S01'].liveCheckpoint
            assert(ref.prefix and cycleRecords[ref.prefix..':1'])
            local before=#cycleIo
            assert(not coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
            assert(#cycleIo==before)
        ''')

    def test_positive_validation_cache_is_exact_bounded_and_not_authority_for_changed_inputs(self):
        self.lua.execute('''
            inlineMove('first')
            pending._T.inlineCheckpointValidation=nil
            local decode=_ExplorationCheckpointCodecLogic.DecodeInlineCheckpoint
            local calls=0
            _ExplorationCheckpointCodecLogic.DecodeInlineCheckpoint=function(self,ref,id)
                calls=calls+1;return decode(self,ref,id)
            end
            assert(pending:ValidatePayload() and pending:ValidatePayload() and calls==1)
            local reference=copy(inlineJob().liveCheckpoint)
            reference.extra={prefix='exploration-checkpoint:hidden',count=1,bytes=1}
            assert(not pending:ValidateInlineCheckpoint(reference,'auto-1') and calls==1)
            reference.extra=nil
            assert(not pending:ValidateInlineCheckpoint(reference,'another-job') and calls==2)
            reference.body='{'
            assert(not pending:ValidateInlineCheckpoint(reference,'auto-1') and calls==3)
            local cache=pending._T.inlineCheckpointValidation
            local count=0;for key in pairs(cache) do assert(key=='kind' or key=='body' or key=='jobId');count=count+1 end
            assert(count==3 and cache.kind=='LIVE_INLINE_V1' and #cache.body<=49152)
            reference=copy(inlineJob().liveCheckpoint);reference.kind='LIVE_INLINE_V2'
            assert(not pending:ValidateInlineCheckpoint(reference,'auto-1') and calls==4)
            assert(pending:ValidatePayload() and calls==4)
        ''')

    def test_compressed_large_logical_body_inlines_and_cold_restores_exact_retained_text(self):
        self.lua.execute('''
            _PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=true
            local job=inlineJob()
            local session=inlineSession()
            session.retainedText=string.rep('x',33000)
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
            pending._T={}
            inlineMove('compressed-large-body')
            local reference=inlineJob().liveCheckpoint
            assert(reference.kind=='LIVE_INLINE_V1' and #reference.body<=32768)
            restoreTestConnection()
            assert(inlineSession().retainedText==string.rep('x',33000))
        ''')

    def test_extended_body_keeps_one_owner_ack_and_survives_writer_rollback_cold_load(self):
        # Size-boundary fixture only. Actual gameplay costs are measured by the full-flow probe.
        self.lua.execute('''
            _PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=false
            local job=inlineJob()
            local session=inlineSession()
            session.retainedText=string.rep('x',33000)
            session.retainedUnknown={flag=false,zero=0,list={1,2,3}}
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
            pending._T={}
            local before=#cycleIo
            inlineMove('extended-inline')
            local ref=inlineJob().liveCheckpoint
            assert(ref.kind=='LIVE_INLINE_V1' and #ref.body>32768 and #ref.body<=49152)
            assert(#pending.PayloadJson<=cycleDescriptors.PendingJobs.warnBytes)
            local writes=0
            for index=before+1,#cycleIo do
                if cycleIo[index].method=='BatchSetAndWait' then writes=writes+1 end
            end
            assert(writes==1,'extended checkpoint did not use the single durable owner')
            _LiveExplorationCheckpointStorageLogic.InlineSessionBodyLimitBytes=32768
            _LiveExplorationCheckpointStorageLogic.InlineSessionWritesEnabled=false
            pending._T={}
            local restored=inlineSession()
            assert(restored.retainedText==session.retainedText)
            assert(restored.retainedUnknown.flag==false and restored.retainedUnknown.zero==0)
            assert(restored.retainedUnknown.list[3]==3)
            assert(pending:ValidatePayload(),'reader was incorrectly tied to writer rollback')
            -- A positive cached witness must never bypass the hard reader bound.
            assert(not pending:ValidateInlineCheckpoint({kind='LIVE_INLINE_V1',
                body=string.rep('x',49153)},job.jobId))
            inlineMove('extended-rollback')
            assert(inlineJob().liveCheckpoint.prefix~=nil)
            assert(inlineSession().retainedText==session.retainedText)
        ''')

    def test_extended_body_respects_final_owner_capacity_with_unrelated_jobs(self):
        self.lua.execute('''
            _PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=false
            local job=inlineJob()
            local session=inlineSession()
            session.retainedText=string.rep('x',33000)
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            local data={schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job},
                unrelatedReceipt=string.rep('r',17000)}
            pending:ReplaceData(data)
            assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
            pending._T={}
            inlineMove('extended-capacity')
            assert(inlineJob().liveCheckpoint.prefix~=nil,'whole-owner limit was bypassed')
            assert(pending:CreateWorkingCopy().unrelatedReceipt==data.unrelatedReceipt)
            assert(inlineSession().retainedText==session.retainedText)
            assert(#pending.PayloadJson<=cycleDescriptors.PendingJobs.warnBytes)
        ''')

    def test_extended_body_lost_ack_keeps_recovery_and_does_not_repeat_battle(self):
        self.lua.execute('''
            _PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=false
            local job=inlineJob()
            local session=inlineSession()
            session.retainedText=string.rep('x',33000)
            job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
            assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
            pending._T={}
        ''')
        self._assert_lost_owner_ack_recovers_same_battle_without_second_execution()
        self.lua.execute('''
            assert(#inlineJob().liveCheckpoint.body>32768)
            assert(#inlineSession().retainedText==33000)
        ''')

    def test_oversized_or_unbound_session_falls_back_without_changing_its_state(self):
        for mode in ('large-body', 'missing-run-id'):
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().fallbackMode = mode
                self.lua.execute('''
                    local job=inlineJob()
                    local session=inlineSession()
                    if fallbackMode=='large-body' then
                        -- Exercise the wire-size limit independently of lossless compression.
                        _PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes=false
                        session.retainedText=string.rep('x',49153)
                    else session.run.runId=nil end
                    job.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
                    pending:ReplaceData({schemaVersion=1,dataVersion=1,jobs={['AUTO:S01']=job}})
                    assert(coordinator:SaveAtomicKeysAndWait({'PendingJobs'},'AUTO_STEP'))
                    pending._T={}
                    inlineMove('fallback')
                    assert(inlineJob().liveCheckpoint.prefix and inlineJob().liveCheckpoint.kind==nil)
                    local restored=inlineSession()
                    if fallbackMode=='large-body' then assert(#restored.retainedText==49153)
                    else assert(restored.run.runId==nil) end
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
