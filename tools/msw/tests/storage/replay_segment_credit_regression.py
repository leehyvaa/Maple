"""Bounded immutable replay segments through authored live/coordinator/checkpoint paths.

Distinct replay inputs are produced by authored combat loops over the existing
unit/catalog fixture. Native JSON/storage/clock, non-combat scheduler effects and
domain collection remain explicit ports. No prior test methods or native play run.
"""
import hashlib
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
import credit_exploration_cycle_probe as probe


class ReplaySegmentCreditRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replays = probe.produce_replays(20000, 12)
        cls.small_replays = probe.produce_replays(1, 2)

    def setUp(self):
        self.case = probe.prepare_cycle(self.replays)
        self.lua = self.case.lua
        self.lua.execute('''
            function advanceBattle(index,ack)
                cyclePhase='BATTLE'
                local raw=cycleCall('AUTO_STEP','','battle-'..index)
                local response=_HttpService:JSONDecode(raw)
                if ack then
                    cyclePhase='ACK'
                    assert(cycleCall('AUTO_ACK_REPLAY',response.run.pendingBattleId,'ack-'..index))
                end
                return response
            end
            function currentJob()return pending:CreateWorkingCopy().jobs['AUTO:S01'] end
            function currentSession()
                local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,currentJob())
                assert(loaded.ok,loaded.code);return loaded.value
            end
            function assertReferencesPresent(references)
                for _,ref in ipairs(references) do
                    for index=1,ref.count do assert(cycleRecords[ref.prefix..':'..index]) end
                end
            end
            function assertSameRecords(before)
                for key,raw in pairs(before) do assert(cycleRecords[key]==raw,'prior record changed: '..key) end
                for key in pairs(cycleRecords) do assert(before[key]~=nil,'unpublished orphan retained: '..key) end
            end
            function tryBattle(index)
                cyclePhase='BATTLE'
                DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+2000
                return executeAuto('AUTO_STEP','',currentJob().version,'battle-'..index)
            end
        ''')

    def value(self, expression):
        return json.loads(self.lua.eval('_HttpService:JSONEncode(' + expression + ')'))

    def test_large_prefix_is_reused_and_reconnect_batches_all_parts(self):
        self.lua.execute('''
            advanceBattle(1,true)
            advanceBattle(2,true)
            local first=currentSession().battleReplayCheckpoint
            assert(first.bytes>=_LiveExplorationCheckpointStorageLogic.ReplaySegmentThresholdBytes,
                'authored replay prefix must cross the production threshold before promotion')
            local original=cycleRecords[first.prefix..':1']
            advanceBattle(3,false)
            local session=currentSession()
            assert(#session.battleReplaySegments==1)
            assert(session.battleReplaySegments[1].reference.prefix==first.prefix)
            assert(cycleRecords[first.prefix..':1']==original)
            local before=#cycleIo
            cyclePhase='RECONNECT';cycleReconnect()
            assert(#cycleIo-before==3,'account + main + one replay batch expected')
            assert(#cycleIo[#cycleIo].keys==2)
            local recovered=currentSession()
            assert(#recovered.run.autoBattleReplays==3 and recovered.savedBattleReplayCount==3)
            assert(cycleBattleIndex==3)
        ''')
        actual = self.value('currentSession().run.autoBattleReplays')
        for index, entry in enumerate(actual):
            self.assertEqual(entry['replay'], self.replays[index])

    def test_small_histories_keep_cumulative_format(self):
        self.lua.globals().cycleReplays = self.lua.table_from(self.small_replays, recursive=True)
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true)
            local session=currentSession()
            assert(session.battleReplaySegments==nil)
            local archive=_ExplorationCheckpointStorageLogic:Load(owner,session.battleReplayCheckpoint)
            assert(archive.ok and #archive.value.replays==2)
        ''')

    def test_new_main_failure_keeps_committed_refs_and_metadata(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local before=pending.PayloadJson
            local session=currentSession()
            local references=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
            local oldMain=currentJob().liveCheckpoint
            local recordsBefore=copy(cycleRecords)
            local cacheBefore=pending._T.liveAutoSessions['auto-1']
            local write=cycleStorage.BatchSetAndWait
            local calls=0
            cycleStorage.BatchSetAndWait=function(self,values)
                calls=calls+1
                if calls==2 then return 1000005,{} end
                return write(self,values)
            end
            local result=tryBattle(2)
            assert(not result.ok and result.code=='CHECKPOINT_SAVE_FAILED')
            assert(pending.PayloadJson==before and currentJob().liveCheckpoint.prefix==oldMain.prefix)
            assertReferencesPresent(references)
            assert(cycleRecords[oldMain.prefix..':1'])
            assert(session.battleReplaySegments==nil and session.savedBattleReplayCount==1)
            assert(pending._T.liveAutoSessions['auto-1']==cacheBefore)
            assert(cacheBefore.value.battleReplaySegments==nil and cacheBefore.value.savedBattleReplayCount==1)
            assertSameRecords(recordsBefore)
        ''')

    def test_tail_incomplete_ack_cleans_only_unpublished_candidate(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local before=pending.PayloadJson
            local references=_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession())
            local recordsBefore=copy(cycleRecords)
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code=write(self,values)
                return code,{}
            end
            local start=#cycleIo
            local result=tryBattle(2)
            assert(not result.ok and result.code=='CHECKPOINT_SAVE_FAILED')
            assert(pending.PayloadJson==before)
            assertReferencesPresent(references)
            assertSameRecords(recordsBefore)
            assert(cycleIo[#cycleIo].method=='BatchDeleteAndWait')
        ''')

    def test_lost_owner_commit_ack_recovers_exact_written_session(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local before=pending.PayloadJson
            local references=_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession())
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs then return 1000004,keys end
                return code,keys
            end
            local result=tryBattle(2)
            assert(not result.ok and result.code=='SAVE_FAILED')
            assert(not manager.RequestReady and cycleBlocked=='ATOMIC_COMMIT_UNCERTAIN')
            assert(pending.PayloadJson==before and cycleRecords.PendingJobs~=before)
            assertReferencesPresent(references)
            cycleStorage.BatchSetAndWait=write
            manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
            cyclePhase='RECONNECT';cycleReconnect()
            assert(#currentSession().run.autoBattleReplays==2 and cycleBattleIndex==2)
            local beforeRetry=#cycleIo
            local repeated=tryBattle(2)
            assert(repeated.ok and #cycleIo==beforeRetry and cycleBattleIndex==2)
        ''')

    def test_manifest_order_and_duplicate_reference_reject_before_replay_read(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true);advanceBattle(3,true)
            local good=currentSession()
            assert(#good.battleReplaySegments==1)
            local bad=copy(good)
            bad.battleReplaySegments[1].firstReplayIndex=2
            local before=#cycleIo
            local rejected=_LiveAutoExplorationApplicationLogic:LoadSegmentedReplays(owner,bad)
            assert(not rejected.ok and rejected.code=='CHECKPOINT_REPLAY_MISMATCH' and #cycleIo==before)
            bad=copy(good)
            bad.battleReplayCheckpoint=bad.battleReplaySegments[1].reference
            rejected=_LiveAutoExplorationApplicationLogic:LoadSegmentedReplays(owner,bad)
            assert(not rejected.ok and #cycleIo==before)
        ''')

    def test_wrong_part_identity_or_missing_bytes_does_not_replace_cache(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true);advanceBattle(3,true)
            local session=currentSession()
            local previous=pending._T.liveAutoSessions['auto-1']
            local key=session.battleReplaySegments[1].reference.prefix..':1'
            local original=cycleRecords[key]
            cycleRecords[key]=nil
            local copyJob=copy(currentJob())
            -- An equivalent freshly written main reference forces a real cold lookup.
            copyJob.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            local result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,copyJob)
            assert(not result.ok and result.code=='CHECKPOINT_CHUNK_MISSING')
            assert(pending._T.liveAutoSessions['auto-1']==previous)
            cycleRecords[key]=original
            local archive=_ExplorationCheckpointStorageLogic:Load(owner,session.battleReplayCheckpoint).value
            archive.jobId='another-owner-run'
            session.battleReplayCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,archive).reference
            copyJob.liveCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,session).reference
            result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,copyJob)
            assert(not result.ok and result.code=='CHECKPOINT_REPLAY_MISMATCH')
            assert(pending._T.liveAutoSessions['auto-1']==previous)
        ''')

    def test_consolidation_retains_all_history_and_eight_chunk_bound(self):
        boundary_replays = probe.produce_replays(20000, 18)
        self.lua.globals().cycleReplays = self.lua.table_from(boundary_replays, recursive=True)
        self.lua.execute('''
            consolidated=false
            for index=1,18 do
                local oldRefs=_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession())
                advanceBattle(index,true)
                local session=currentSession()
                local references=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
                local collected=_ExplorationCheckpointStorageLogic:CollectReferenceKeys(references)
                assert(collected.ok and #collected.keys<=8)
                assert(#session.run.autoBattleReplays==index)
                assertReferencesPresent(references)
                local retained={}
                for _,ref in ipairs(references) do retained[ref.prefix]=true end
                for _,ref in ipairs(oldRefs) do
                    if not retained[ref.prefix] then
                        for part=1,ref.count do assert(cycleRecords[ref.prefix..':'..part]==nil) end
                    end
                end
                if index>2 and session.battleReplaySegments==nil then consolidated=true end
                local before=#cycleIo
                cyclePhase='RECONNECT';cycleReconnect()
                assert(#cycleIo-before==3)
                assert(#cycleIo[#cycleIo].keys==#collected.keys)
                if #collected.keys==8 then readAtEight=true end
            end
            assert(consolidated,'the bounded compaction branch was not reached')
            assert(readAtEight,'one-batch recovery was not tested at the eight-key bound')
        ''')
        self.assertEqual([entry['replay'] for entry in self.value('currentSession().run.autoBattleReplays')],
                         boundary_replays)

    def test_takeover_failure_retains_parts_then_success_removes_only_after_commit(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true)
            local references=_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession())
            local save=cycleStorage.TransactSetAndWait
            cycleStorage.TransactSetAndWait=function()return 1000005,{} end
            local jobBefore=pending.PayloadJson
            local result=executeAuto('AUTO_TAKEOVER','',currentJob().version,'handoff')
            assert(not result.ok and pending.PayloadJson==jobBefore)
            assert(cycleBlocked=='ATOMIC_COMMIT_UNCERTAIN','the native commit branch was not exercised')
            assertReferencesPresent(references)
            cycleStorage.TransactSetAndWait=save
            manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
            result=executeAuto('AUTO_TAKEOVER','',currentJob().version,'handoff')
            assert(result.ok and currentJob()==nil,tostring(result.code))
            for _,ref in ipairs(references) do
                for i=1,ref.count do assert(cycleRecords[ref.prefix..':'..i]==nil) end
            end
            local active=_HttpService:JSONDecode(runState.PayloadJson)
            assert(active.run.transferredFromAuto and active.run.entryChargeOperationId=='charged-once')
            assert(active.run.manual.turn==3 and cycleBattleIndex==2)
        ''')

    def test_terminal_cleanup_and_reference_validation_are_bounded(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true)
            local session=currentSession()
            local refs=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
            local calls=#cycleIo
            assert(not _ExplorationCheckpointStorageLogic:DeleteMany(owner,{refs[1],refs[1]}))
            assert(#cycleIo==calls)
            cycleCleanup()
            for key in pairs(cycleRecords) do assert(not string.find(key,'exploration-checkpoint:',1,true)) end
        ''')

    def test_reader_compatible_rollback_preserves_history_and_rewrites_one_full_archive(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true);advanceBattle(3,true)
            assert(currentSession().battleReplaySegments~=nil)
            _LiveExplorationCheckpointStorageLogic.ReplaySegmentsEnabled=false
            cyclePhase='RECONNECT';cycleReconnect()
            advanceBattle(4,true)
            assert(currentSession().battleReplaySegments==nil)
            cyclePhase='RECONNECT';cycleReconnect()
            assert(#currentSession().run.autoBattleReplays==4)
        ''')
        self.assertEqual([entry['replay'] for entry in self.value('currentSession().run.autoBattleReplays')], self.replays[:4])

    def test_partial_replay_page_and_oversized_manifest_fail_without_cleanup(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true);advanceBattle(3,true)
            local session=currentSession()
            local refs=_LiveAutoExplorationApplicationLogic:ReplayReferences(session)
            local before=#cycleIo
            local invalid={copy(refs[1]),copy(refs[2])}
            invalid[1].count=5;invalid[2].count=4
            assert(not _ExplorationCheckpointStorageLogic:LoadMany(owner,invalid).ok)
            assert(#cycleIo==before)
            local get=cycleStorage.BatchGetAndWait
            cycleStorage.BatchGetAndWait=function(self,keys)
                local code,pages=get(self,keys)
                local rows=pages:GetCurrentPageDatas()
                return code,{IsLastPage=false,GetCurrentPageDatas=function()return {rows[1]} end,
                    LoadNextPageAndWait=function()return 1000005 end,
                    MoveToNextPageAndWait=function()error('a failed page cannot advance') end}
            end
            local result=_LiveAutoExplorationApplicationLogic:LoadSegmentedReplays(owner,session)
            assert(not result.ok and result.code=='CHECKPOINT_LOAD_FAILED')
            assertReferencesPresent(refs)
            for index=before+1,#cycleIo do assert(cycleIo[index].method~='BatchDeleteAndWait') end
        ''')

    def test_same_workload_preserves_results_and_reduces_large_replay_writes(self):
        for label, rows in [('small', self.small_replays), ('large', self.replays[:8])]:
            before = probe.cycle(rows, baseline=True)
            after = probe.cycle(rows)
            self.assertEqual(before['logicalSha256'], after['logicalSha256'])
            self.assertEqual(before['publicRepliesSha256'], after['publicRepliesSha256'])
            self.assertEqual(before['commandCount'], after['commandCount'])
            if label == 'small':
                self.assertEqual(before['totals'], after['totals'])
            else:
                self.assertLess(after['totals']['Set'], before['totals']['Set'])
                self.assertLessEqual(after['totals']['Delete'], before['totals']['Delete'])
                self.assertLessEqual(after['totals']['nativeCalls'], before['totals']['nativeCalls'])
            print('REPLAY_CYCLE_COMPARISON ' + json.dumps({'input': label, 'before': before, 'after': after}, sort_keys=True))

    def test_generated_frozen_session_preserves_map_state_and_full_storage_cycle(self):
        initial = probe.produce_frozen_session()
        before = probe.cycle(self.replays[:4], baseline=True, initial_session=initial)
        after = probe.cycle(self.replays[:4], initial_session=initial)
        self.assertEqual(before['logicalSha256'], after['logicalSha256'])
        self.assertEqual(before['publicRepliesSha256'], after['publicRepliesSha256'])
        self.assertEqual(before['commandCount'], after['commandCount'])
        self.assertLess(after['totals']['Set'], before['totals']['Set'])
        self.assertLessEqual(after['totals']['Delete'], before['totals']['Delete'])
        print('REPLAY_CYCLE_COMPARISON ' + json.dumps({'input': 'frozen-generated', 'before': before, 'after': after}, sort_keys=True))

    def test_main_exception_keeps_original_failure_and_cleans_unpublished_bodies(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local recordsBefore=copy(cycleRecords)
            local write=cycleStorage.BatchSetAndWait
            local calls=0
            cycleStorage.BatchSetAndWait=function(self,values)
                calls=calls+1
                local code,keys=write(self,values)
                if calls==2 then error({kind='private-main-storage-error'}) end
                return code,keys
            end
            local result=coordinator:RunAccountOperation('AUTO_STEP',false,function()return tryBattle(2) end)
            assert(not result.ok and result.code=='ACCOUNT_OPERATION_EXCEPTION')
            assert(not manager.RequestReady and cycleBlocked=='ACCOUNT_OPERATION_EXCEPTION')
            assertSameRecords(recordsBefore)
        ''')

    def test_candidate_cleanup_failure_cannot_hide_original_main_failure(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local before=pending.PayloadJson
            local refs=_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession())
            local write=cycleStorage.BatchSetAndWait
            local calls=0
            cycleStorage.BatchSetAndWait=function(self,values)
                calls=calls+1
                if calls==2 then return 1000005,{} end
                return write(self,values)
            end
            cycleStorage.BatchDeleteAndWait=function()error('cleanup unavailable') end
            local result=tryBattle(2)
            assert(not result.ok and result.code=='CHECKPOINT_SAVE_FAILED')
            assert(pending.PayloadJson==before)
            assertReferencesPresent(refs)
        ''')

    def test_invalid_main_reference_metadata_is_rejected_before_native_read(self):
        self.lua.execute('''
            local original=currentJob().liveCheckpoint
            for _,bytes in ipairs({0,-1,1.5,280001,math.huge}) do
                local reference=copy(original);reference.bytes=bytes
                local before=#cycleIo
                local result=_ExplorationCheckpointStorageLogic:Load(owner,reference)
                assert(not result.ok and result.code=='CHECKPOINT_REFERENCE_INVALID')
                assert(#cycleIo==before)
            end
            for _,reference in ipairs({false,1,{prefix=original.prefix,count=1},
                {prefix=original.prefix..string.rep('x',100),count=1,bytes=1}}) do
                local before=#cycleIo
                local result=_ExplorationCheckpointStorageLogic:Load(owner,reference)
                assert(not result.ok and result.code=='CHECKPOINT_REFERENCE_INVALID' and #cycleIo==before)
            end
        ''')

    def test_existing_cumulative_checkpoint_cold_loads_with_either_writer_mode(self):
        baseline = probe.prepare_cycle(self.replays[:2], baseline=True)
        lua = baseline.lua
        lua.execute('''
            for index=1,2 do
                cyclePhase='BATTLE'
                local response=_HttpService:JSONDecode(cycleCall('AUTO_STEP','','old-battle-'..index))
                cyclePhase='ACK';cycleCall('AUTO_ACK_REPLAY',response.run.pendingBattleId,'old-ack-'..index)
            end
            local preserved=copy(cycleRecords)
            for _,enabled in ipairs({false,true}) do
                _LiveExplorationCheckpointStorageLogic.ReplaySegmentsEnabled=enabled
                cyclePhase='RECONNECT';cycleReconnect()
                local restored=_HttpService:JSONDecode(cycleSessionJson())
                assert(restored.battleReplaySegments==nil and #restored.run.autoBattleReplays==2)
                for key,raw in pairs(preserved) do assert(cycleRecords[key]==raw) end
                for key in pairs(cycleRecords) do assert(preserved[key]) end
            end
        ''')

    def test_single_reference_delete_validates_shape_and_complete_ack(self):
        self.lua.execute('''
            local storage=_ExplorationCheckpointStorageLogic
            local before=#cycleIo
            for _,reference in ipairs({false,1,'not-a-reference',
                {prefix='exploration-checkpoint:'..string.rep('x',80),count=1}}) do
                local executed,result=pcall(function()return storage:Delete(owner,reference)end)
                assert(executed and result==false,'malformed reference threw or was accepted')
            end
            assert(#cycleIo==before)
            local reference=currentJob().liveCheckpoint
            local native=cycleStorage.BatchDeleteAndWait
            cycleStorage.BatchDeleteAndWait=function()return 0,{} end
            assert(storage:Delete(owner,reference)==false,'incomplete delete ACK was treated as success')
            assertReferencesPresent({reference})
            cycleStorage.BatchDeleteAndWait=native
            assert(storage:Delete(owner,reference)==true)
            assert(storage:Delete(owner,reference)==true and storage:Delete(owner,nil)==true)
        ''')

    def test_invalid_reference_bytes_and_failed_owner_load_never_delete_main(self):
        self.lua.execute('''
            local source=currentJob().liveCheckpoint
            local before=#cycleIo
            for _,bytes in ipairs({false,0,-1,1.5,source.count*280000+1}) do
                local bad=copy(source);bad.bytes=bytes
                assert(_ExplorationCheckpointStorageLogic:Delete(owner,bad)==false)
            end
            local bad=copy(source);bad.bytes=nil
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,bad)==false)
            assert(#cycleIo==before,'invalid metadata reached native delete')
            local other=copy(currentSession());other.jobId='other-job'
            local saved=_ExplorationCheckpointStorageLogic:Save(owner,other)
            assert(saved.ok)
            local badJob=copy(currentJob());badJob.liveCheckpoint=saved.reference
            local recordsBefore=copy(cycleRecords)
            _LiveAutoExplorationApplicationLogic:DeleteSession(owner,badJob)
            assertSameRecords(recordsBefore)
        ''')

    def test_last_player_replay_body_is_reused_and_restored_as_independent_value(self):
        self.lua.execute('''
            advanceBattle(1,true);advanceBattle(2,true)
            local main=_ExplorationCheckpointStorageLogic:Load(owner,currentJob().liveCheckpoint).value
            assert(main.playerLastCombatReplayIndex==2,'confirmed duplicate replay still stored in main')
            assert(main.run.parties[main.run.playerPartyId].lastCombatReplay==nil)
            cyclePhase='RECONNECT';cycleReconnect()
            local restored=currentSession()
            local party=restored.run.parties[restored.run.playerPartyId]
            assert(party.lastCombatReplay~=nil and restored.playerLastCombatReplayIndex==nil)
            assert(party.lastCombatReplay~=restored.run.autoBattleReplays[2].replay)
            local original=restored.run.autoBattleReplays[2].replay.cues[1].kind
            party.lastCombatReplay.cues[1].kind='LOCAL_MUTATION'
            assert(restored.run.autoBattleReplays[2].replay.cues[1].kind==original)
        ''')
        self.assertEqual(self.value('currentSession().run.parties.P01.lastCombatReplay'), self.replays[1])

    def test_nonidentical_party_replay_is_never_replaced_by_archive(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local session=currentSession()
            session.run.parties.P01.lastCombatReplay.cues[1].kind='DIFFERENT_RESULT'
            local saved=_LiveAutoExplorationApplicationLogic:SaveSession(owner,session)
            assert(saved.ok)
            local main=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference).value
            assert(main.playerLastCombatReplayIndex==nil)
            assert(main.run.parties.P01.lastCombatReplay.cues[1].kind=='DIFFERENT_RESULT')
            local changedJob=copy(currentJob());changedJob.liveCheckpoint=saved.reference
            local restored=_LiveAutoExplorationApplicationLogic:LoadSession(owner,changedJob)
            assert(restored.ok and restored.value.run.parties.P01.lastCombatReplay.cues[1].kind=='DIFFERENT_RESULT')
            assert(restored.value.run.autoBattleReplays[1].replay.cues[1].kind~='DIFFERENT_RESULT')
        ''')

    def test_body_reuse_writer_rollback_reads_existing_binding_then_writes_inline(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local main=_ExplorationCheckpointStorageLogic:Load(owner,currentJob().liveCheckpoint).value
            assert(main.playerLastCombatReplayIndex==1)
            _LiveExplorationCheckpointStorageLogic.ReplayBodyReuseEnabled=false
            _LiveExplorationCheckpointStorageLogic.ReplaySegmentsEnabled=false
            cyclePhase='RECONNECT';cycleReconnect()
            advanceBattle(2,true)
            main=_ExplorationCheckpointStorageLogic:Load(owner,currentJob().liveCheckpoint).value
            assert(main.playerLastCombatReplayIndex==nil and main.battleReplaySegments==nil)
            assert(main.run.parties.P01.lastCombatReplay~=nil)
            cyclePhase='RECONNECT';cycleReconnect()
            assert(#currentSession().run.autoBattleReplays==2)
        ''')
        self.assertEqual(self.value('currentSession().run.parties.P01.lastCombatReplay'), self.replays[1])

    def test_invalid_body_binding_cannot_publish_cache_or_fetch_replay(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local source=_ExplorationCheckpointStorageLogic:Load(owner,currentJob().liveCheckpoint).value
            local cache=pending._T.liveAutoSessions['auto-1']
            for _,index in ipairs({false,'1',0,-1,1.5,2}) do
                local bad=copy(source);bad.playerLastCombatReplayIndex=index
                bad.run.parties.P01.lastCombatReplay=nil
                local stored=_ExplorationCheckpointStorageLogic:Save(owner,bad)
                assert(stored.ok)
                local job=copy(currentJob());job.liveCheckpoint=stored.reference
                local before=#cycleIo
                local result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,job)
                assert(not result.ok and result.code=='CHECKPOINT_REPLAY_MISMATCH')
                assert(#cycleIo==before+1,'invalid binding fetched replay data')
                assert(pending._T.liveAutoSessions['auto-1']==cache)
            end
        ''')

    def test_failed_postcommit_delete_preserves_success_and_reports_remaining_keys(self):
        self.lua.execute('''
            advanceBattle(1,true)
            local oldMain=currentJob().liveCheckpoint
            local del=cycleStorage.BatchDeleteAndWait
            cycleStorage.BatchDeleteAndWait=function()return 1000005,{} end
            advanceBattle(2,true)
            assert(currentSession().savedBattleReplayCount==2 and manager.RequestReady)
            assert(cycleRecords[oldMain.prefix..':1'],'fault input did not retain deferred garbage')
            cyclePhase='RECONNECT';cycleReconnect()
            assert(#currentSession().run.autoBattleReplays==2)
            cycleStorage.BatchDeleteAndWait=del
            -- No automatic durable GC is claimed: retry the known obsolete reference
            -- explicitly and verify that current main and replay owners are unaffected.
            assert(_ExplorationCheckpointStorageLogic:Delete(owner,oldMain))
            assert(cycleRecords[oldMain.prefix..':1']==nil)
            assertReferencesPresent(_LiveAutoExplorationApplicationLogic:ReplayReferences(currentSession()))
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
