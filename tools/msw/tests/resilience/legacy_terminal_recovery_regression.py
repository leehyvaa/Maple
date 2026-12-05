"""Real coordinator and native-boundary ports for loaded legacy-terminal recovery."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
import legacy_terminal_migration_regression as fixture


class LegacyTerminalRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.LegacyTerminalMigration.setUpClass()

    @classmethod
    def tearDownClass(cls):
        fixture.LegacyTerminalMigration.tearDownClass()

    def setUp(self):
        self.fixture = fixture.LegacyTerminalMigration()
        self.fixture.setUp()
        self.case = self.fixture.scoped_case(with_auto=True)
        self.h, self.lua = self.case.h, self.case.lua
        for name in ('PersistenceRecoveryStepLogic', 'PersistenceWriteRecoveryLogic', 'ResilienceScopedRepairLogic',
                     'PersistenceRecoverySupportLogic'):
            self.h.load_class(name)
        self.h.load_class('LiveOpsJournalStorageLogic', {'Write', 'ReadRecoveryValues', 'Balances'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {
            'SubmitScopedRepair', 'ResumeWriteRecovery', 'OnUpdate', 'ScheduleWriteRecovery'})
        self.h.load_class('PlayerDBManagerComponent', {'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery'})
        self.lua.execute('''
            -- The existing account entity is a native port; bind all authored loader methods, not test implementations.
            local save=rewrite_coordinator
            for name,fn in pairs(_PlayerSaveCoordinatorComponent)do if type(fn)=='function' then save[name]=fn end end
            rewrite_manager.HoldUnconfirmedWrite=_PlayerDBManagerComponent.HoldUnconfirmedWrite
            rewrite_manager.ResumeConfirmedWriteRecovery=_PlayerDBManagerComponent.ResumeConfirmedWriteRecovery
            rewrite_manager.EnsureAutosaveTimer=function()end
            save.RecoveryTimerId=0;save.Closing=false;save.OperationInProgress=false;save.WriteInProgress=false
            recovery_flags={};_ResiliencePolicyLogic.IsEnabled=function(_,flag)return recovery_flags[flag]~=false end
            recovery_mode='ACK';recovery_store=true;recovery_calls=0;recovery_values={};recovery_pushes=0
            _UtilLogic.ElapsedSeconds=0
            _GameRequestBridgeSessionLogic={NotifyProfileRecovered=function()recovery_pushes=recovery_pushes+1 end}
            local storage=rewrite_storages['rewrite-profile']
            storage.TransactSetAndWait=function(_,values)
                assert(rewrite_manager.RequestReady and not rewrite_manager.IsLoading)
                recovery_calls=recovery_calls+1;table.insert(recovery_values,copy(values))
                local keys={}
                for key,raw in pairs(values)do if recovery_store then rewrite_durable[key]=raw end;table.insert(keys,key)end
                if recovery_mode=='THROW' then error('injected native write exception')end
                if recovery_mode=='ACK' then return 0,keys end
                return 1000001,{}
            end
            function legacy_assert_released()
                assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'ActiveRun'))
                assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'PendingJobs'))
                assert(rewrite_coordinator._T.pendingWriteRecovery==nil and not rewrite_coordinator.WriteInProgress)
                assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_kicks==0 and recovery_pushes==1)
            end
            function legacy_tick()
                local pending=save._T.pendingWriteRecovery
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt;pending.rounds=pending.rounds+1
                save:ResumeWriteRecovery(pending.incidentId)
            end
        ''')

    def test_ack_preserves_other_dirty_memory_and_existing_unrelated_barrier(self):
        self.lua.execute('''
            rewrite_coordinator.DomainGenerations.GeneralMail=8;rewrite_coordinator.SavedDomainGenerations.GeneralMail=6
            assert(_PersistenceDomainRegistryLogic:IsolateForLoad(rewrite_owner,'League','OTHER'))
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            local result=rewrite_coordinator:SubmitScopedRepair(built.plan);assert(result.ok,result.code)
            legacy_assert_released()
            assert(recovery_calls==1 and rewrite_reads==2)
            assert(rewrite_coordinator.DomainGenerations.GeneralMail==8 and rewrite_coordinator.SavedDomainGenerations.GeneralMail==6)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'League'))
            assert(not rewrite_coordinator:CanWriteDomains({'ActiveRun'}),'League dependency barrier must remain')
        ''')

    def test_lost_ack_uses_frozen_transaction_after_writer_off(self):
        self.lua.execute('''
            recovery_mode='LOST'
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            local plan=built.plan
            assert(not rewrite_coordinator:SubmitScopedRepair(plan).ok)
            assert(recovery_calls==1 and rewrite_reads==2 and recovery_pushes==0)
            plan.physical.values[plan.physical.keys[1]]='caller mutation'
            recovery_flags.RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED=false
            recovery_flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            legacy_tick();legacy_assert_released()
            assert(recovery_calls==1 and rewrite_reads==3)
        ''')

    def test_known_uncommitted_replay_sends_identical_header_drafts_and_raw_copies(self):
        self.lua.execute('''
            recovery_mode='LOST';recovery_store=false
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            assert(not rewrite_coordinator:SubmitScopedRepair(built.plan).ok)
            recovery_mode='ACK';recovery_store=true
            legacy_tick();legacy_assert_released()
            assert(recovery_calls==2 and rewrite_reads==3)
            for key,raw in pairs(recovery_values[1])do assert(recovery_values[2][key]==raw)end
        ''')

    def test_unknown_native_throw_never_replays_and_late_original_commit_recovers(self):
        self.lua.execute('''
            recovery_mode='THROW';recovery_store=false
            local built=migration:BuildScopedPlan(rewrite_owner);assert(built.ok,built.code)
            assert(not rewrite_coordinator:SubmitScopedRepair(built.plan).ok)
            for i=1,4 do legacy_tick()end
            assert(recovery_calls==1 and rewrite_reads==6 and rewrite_kicks==0 and recovery_pushes==0)
            for key,raw in pairs(recovery_values[1])do rewrite_durable[key]=raw end
            legacy_tick();legacy_assert_released()
            assert(recovery_calls==1 and rewrite_reads==7)
        ''')

    def test_verified_on_schedules_actual_timer_without_frame_io_and_recovers_same_session(self):
        self.lua.execute('''
            recovery_flags.RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED=false
            rewrite_coordinator:OnUpdate(1)
            assert(recovery_calls==0 and rewrite_reads==1 and rewrite_coordinator._T.scopedRepairProbe==nil)
            local before=#rewrite_timers
            recovery_flags.RESILIENCE_LEGACY_TERMINAL_MIGRATION_ENABLED=true
            rewrite_coordinator:OnUpdate(1)
            assert(recovery_calls==0 and rewrite_reads==1 and rewrite_coordinator._T.scopedRepairProbe~=nil)
            assert(#rewrite_timers==before+1)
            local timer=rewrite_timers[#rewrite_timers]
            _UtilLogic.ElapsedSeconds=rewrite_coordinator._T.scopedRepairProbe.nextCheckAt;timer.callback()
            legacy_assert_released();assert(recovery_calls==1 and rewrite_reads==2)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
