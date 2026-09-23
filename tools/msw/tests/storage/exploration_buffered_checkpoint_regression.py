"""Server-memory progress and durable recovery using authored UoW/coordinator/storage.

Native storage/clock and the non-combat scheduler are explicit host ports. These
tests discard RAM to model recovery; they do not claim to crash an MSW server.
"""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
import credit_exploration_cycle_probe as probe


class BufferedExplorationRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.replays = probe.produce_replays(1, 3)

    def setUp(self):
        self.case = probe.prepare_cycle(self.replays, inline=True, buffered=True, fixed=True)
        self.lua = self.case.lua
        self.lua.execute('''
            function bufferJob()return pending:CreateWorkingCopy().jobs['AUTO:S01']end
            function bufferSession()
                local result=_LiveAutoExplorationApplicationLogic:LoadSession(owner,bufferJob())
                assert(result.ok,result.code);return result.value
            end
            function bufferMove(id)cyclePhase='MOVE';return cycleCall('AUTO_STEP','',id)end
            function bufferBattle(id)
                cyclePhase='BATTLE';return _HttpService:JSONDecode(cycleCall('AUTO_STEP','',id))
            end
            function flushBuffer()
                assert(coordinator:SaveDirtyAndWait('EXPLORATION_CHECKPOINT'))
            end
            -- This bounded fixture starts from a persisted run, so finish its initial read first.
            bufferSession()
        ''')

    def test_ordinary_progress_and_duplicate_requests_use_no_storage(self):
        self.lua.execute('''
            local before=#cycleIo
            bufferMove('move-1');bufferMove('move-2')
            assert(#cycleIo==before,'ordinary moves performed native I/O')
            assert(bufferSession().steps==2 and coordinator:IsDirty())
            local count=cycleActionCount
            local response=executeAuto('AUTO_STEP','',bufferJob().version,'move-2')
            assert(response.ok and cycleActionCount==count and #cycleIo==before)
            assert(pending._T.liveAutoSessions['auto-1'].buffered)
        ''')

    def test_server_loss_restores_last_saved_run_and_then_allows_progress(self):
        self.lua.execute('''
            bufferMove('saved');flushBuffer()
            local checkpoint=cycleRecords.PendingJobs
            bufferMove('unsaved-1');bufferMove('unsaved-2')
            assert(bufferSession().steps==3 and cycleRecords.PendingJobs==checkpoint)
            cycleReconnect()
            assert(bufferSession().steps==1 and bufferJob().jobId=='auto-1')
            bufferMove('after-recovery');assert(bufferSession().steps==2)
        ''')

    def test_battle_and_ack_are_buffered_without_regenerating_rewards(self):
        self.lua.execute('''
            local before=#cycleIo
            local battle=bufferBattle('battle-1')
            assert(battle.run.pendingBattleId~='' and #cycleIo==before)
            local count=cycleActionCount
            local duplicate=executeAuto('AUTO_STEP','',bufferJob().version,'battle-1')
            assert(duplicate.ok and cycleActionCount==count)
            cycleCall('AUTO_ACK_REPLAY',battle.run.pendingBattleId,'ack-1')
            assert(#cycleIo==before and bufferSession().acknowledgedBattles==1)
            flushBuffer();cycleReconnect()
            assert(bufferSession().acknowledgedBattles==1)
            assert(#bufferSession().run.autoBattleReplays==1 and cycleBattleIndex==1)
        ''')

    def test_failed_preparation_keeps_old_durable_body_and_dirty_memory(self):
        self.lua.execute('''
            bufferMove('first');flushBuffer()
            local old=cycleRecords.PendingJobs
            local records=copy(cycleRecords)
            bufferBattle('new-battle')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function()return 1000005,{}end
            assert(not coordinator:SaveDirtyAndWait('EXPLORATION_CHECKPOINT'))
            cycleStorage.BatchSetAndWait=write
            assert(cycleRecords.PendingJobs==old and coordinator:IsDirty())
            for key,value in pairs(records)do assert(cycleRecords[key]==value)end
            assert(#bufferSession().run.autoBattleReplays==1)
            flushBuffer();cycleReconnect()
            assert(#bufferSession().run.autoBattleReplays==1)
        ''')

    def test_lost_owner_ack_keeps_recovery_bodies_and_blocks_further_writes(self):
        self.lua.execute('''
            bufferBattle('battle')
            local write=cycleStorage.BatchSetAndWait
            cycleStorage.BatchSetAndWait=function(self,values)
                local code,keys=write(self,values)
                if values.PendingJobs then return 1000004,keys end
                return code,keys
            end
            assert(not coordinator:SaveDirtyAndWait('EXPLORATION_CHECKPOINT'))
            assert(not manager.RequestReady and coordinator:IsDirty())
            cycleStorage.BatchSetAndWait=write
            manager.RequestReady=true;manager.LoadComplete=true;manager.LoadSucceeded=true
            cycleReconnect()
            assert(#bufferSession().run.autoBattleReplays==1 and cycleBattleIndex==1)
        ''')

    def test_fixed_fields_changed_after_dispatch_are_preserved_on_cold_load(self):
        self.lua.execute('''
            local session=bufferSession()
            local fixed=session.fixedRunCheckpoint.prefix
            session.run.graph={schemaVersion=1,changed=true,unknownFutureField='keep'}
            session.run.parties.P01.snapshots={{characterId='new',hp=81}}
            pending._T.liveAutoSessions['auto-1'].value=session
            pending._T.liveAutoSessions['auto-1'].buffered=true
            coordinator:MarkDomainDirty('PendingJobs')
            flushBuffer();cycleReconnect()
            local restored=bufferSession()
            assert(restored.fixedRunCheckpoint.prefix==fixed)
            assert(restored.run.graph.changed and restored.run.graph.unknownFutureField=='keep')
            assert(restored.run.parties.P01.snapshots[1].hp==81)
        ''')

    def test_unrelated_business_commit_includes_buffered_exploration(self):
        self.lua.execute('''
            bufferMove('before-business')
            resources.PayloadJson='{"schemaVersion":1,"gold":9}'
            resources.RestorePayload=function(self,raw)self.PayloadJson=raw end
            resources.PrepareForPersistence=function()end
            local work=_PersistenceUnitOfWorkLogic:Begin(owner,{{target=resources,domainKey='Resources'}})
            assert(work.ok,work.code)
            resources.PayloadJson='{"schemaVersion":1,"gold":8}'
            local committed=_PersistenceUnitOfWorkLogic:Commit(work,{reason='BUSINESS_BOUNDARY_TEST'})
            assert(committed.ok and not committed.deferred)
            assert(cycleRecords.Resources==resources.PayloadJson)
            cycleReconnect();assert(bufferSession().steps==1)
        ''')

    def test_missing_fixed_snapshot_fails_closed_without_recreating_the_run(self):
        self.lua.execute('''
            bufferMove('checkpoint');flushBuffer()
            local reference=bufferSession().fixedRunCheckpoint
            cycleRecords[reference.prefix..':1']=nil
            pending._T={}
            local before=#cycleIo
            local loaded=_LiveAutoExplorationApplicationLogic:LoadSession(owner,bufferJob())
            assert(not loaded.ok and loaded.code=='CHECKPOINT_CHUNK_MISSING')
            for index=before+1,#cycleIo do assert(cycleIo[index].method=='BatchGetAndWait')end
            assert(cycleActionCount==1)
        ''')

    def test_takeover_commits_latest_memory_and_releases_fixed_body_after_success(self):
        self.lua.execute('''
            bufferMove('latest-position')
            local turn=bufferSession().run.turn
            local fixed=bufferSession().fixedRunCheckpoint
            local result=executeAuto('AUTO_TAKEOVER','',bufferJob().version,'takeover')
            assert(result.ok,result.code)
            local decoded=_PersistencePayloadCodecLogic:DecodePayload(cycleRecords.ActiveRun,
                _PersistenceDomainRegistryLogic:GetDescriptor('ActiveRun'))
            assert(decoded.ok,decoded.code)
            local active=_HttpService:JSONDecode(decoded.logicalJson)
            assert(active.run.transferredFromAuto and active.run.manual.turn==turn)
            assert(cycleRecords[fixed.prefix..':1']==nil)
            assert(pending:CreateWorkingCopy().jobs['AUTO:S01']==nil)
        ''')

    def test_reserved_takeover_publishes_buffered_battle_and_keeps_confirmed_cache(self):
        self.lua.execute('''
            local battle=bufferBattle('battle-before-reservation')
            assert(executeAuto('AUTO_TAKEOVER','',bufferJob().version,'reserve').ok)
            local cached=pending._T.liveAutoSessions['auto-1']
            assert(not cached.buffered and cached.inlineBody==bufferJob().liveCheckpoint.body)
            local before=#cycleIo
            assert(bufferSession().run.autoBattleReplays[1]~=nil and #cycleIo==before)
            cycleReconnect()
            assert(bufferJob().takeoverRequested and bufferSession().run.autoBattleReplays[1]~=nil)
            assert(executeAuto('AUTO_ACK_REPLAY',battle.run.pendingBattleId,bufferJob().version,'handoff').ok)
            assert(pending:CreateWorkingCopy().jobs['AUTO:S01']==nil)
        ''')

    def test_terminal_result_is_durable_before_its_battle_is_acknowledged(self):
        self.lua.execute('''
            local advance=_AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep
            _AutoExplorationSimulationLogic.SimulateFrozenSnapshotStep=function(self,run,summary,...)
                local result=advance(self,run,summary,...)
                run.parties[run.playerPartyId].state='DEAD'
                return result
            end
            local battle=bufferBattle('terminal-battle')
            assert(bufferSession().finished and not coordinator:IsDirty())
            cycleReconnect()
            assert(bufferSession().finished and bufferSession().run.autoBattleReplays[1]~=nil)
            assert(executeAuto('AUTO_ACK_REPLAY',battle.run.pendingBattleId,bufferJob().version,'terminal-ack').ok)
            cycleReconnect();assert(bufferJob().state=='CLAIMABLE')
        ''')

    def test_backup_graph_includes_v2_fixed_and_replay_chunks(self):
        self.case.h.load_class('PersistenceRecoveryLogic')
        self.lua.execute('''
            bufferBattle('backup-battle');flushBuffer()
            assert(bufferJob().liveCheckpoint.kind=='LIVE_INLINE_V2')
            local context={values=copy(cycleRecords),keys={},visited={},snapshotOnly=true}
            local result=_PersistenceRecoveryLogic:CollectReferences(context,pending:CreateWorkingCopy(),0)
            assert(result.ok,result.code)
            local session=bufferSession()
            assert(context.visited[session.fixedRunCheckpoint.prefix])
            assert(context.visited[session.battleReplayCheckpoint.prefix])
            context={values=copy(cycleRecords),keys={},visited={},snapshotOnly=true}
            context.values[session.fixedRunCheckpoint.prefix..':1']=nil
            assert(not _PersistenceRecoveryLogic:CollectReferences(context,pending:CreateWorkingCopy(),0).ok)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
