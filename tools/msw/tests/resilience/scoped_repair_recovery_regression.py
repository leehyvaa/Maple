"""Native-boundary repair recovery; real planner/layout/current and released account copy."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'storage'))
import scoped_presentation_repair_regression as fixture


class ScopedRepairRecovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ScopedPresentationRepair.setUpClass()

    @classmethod
    def tearDownClass(cls):
        fixture.ScopedPresentationRepair.tearDownClass()

    def setUp(self):
        self.fixture = fixture.ScopedPresentationRepair()
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        for name in ('PersistenceRecoveryStepLogic', 'PersistenceWriteRecoveryLogic'):
            self.h.load_class(name)
        self.h.load_class('LiveOpsJournalStorageLogic', {'Write', 'ReadRecoveryValues', 'Balances'})
        self.h.load_class('PlayerSaveCoordinatorComponent', {
            'SubmitScopedRepair', 'ResumeWriteRecovery', 'OnUpdate', 'ScheduleWriteRecovery'})
        self.h.load_class('PlayerDBManagerComponent', {'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery'})
        self.lua.execute('''
            local save = rewrite_coordinator
            for name, fn in pairs(_PlayerSaveCoordinatorComponent) do
                if type(fn)=='function' then save[name]=fn end
            end
            rewrite_manager.HoldUnconfirmedWrite=_PlayerDBManagerComponent.HoldUnconfirmedWrite
            rewrite_manager.ResumeConfirmedWriteRecovery=_PlayerDBManagerComponent.ResumeConfirmedWriteRecovery
            rewrite_manager.EnsureAutosaveTimer=function()end
            save.RecoveryTimerId=0;save.Closing=false;save.OperationInProgress=false;save.WriteInProgress=false
            repair_flags={};_ResiliencePolicyLogic.IsEnabled=function(_,flag)return repair_flags[flag]~=false end
            repair_mode='ACK';repair_store=true;repair_calls=0;repair_values={};repair_pushes=0
            _UtilLogic.ElapsedSeconds=0
            _GameRequestBridgeSessionLogic={NotifyProfileRecovered=function()repair_pushes=repair_pushes+1 end}
            local storage=rewrite_storages['rewrite-profile']
            storage.TransactSetAndWait=function(_,values)
                repair_calls=repair_calls+1;table.insert(repair_values,copy(values))
                local keys={}
                for key,raw in pairs(values) do
                    if repair_store then rewrite_durable[key]=raw end
                    table.insert(keys,key)
                end
                if repair_mode=='THROW' then error('injected native uncertainty') end
                if repair_mode=='ACK' then return 0,keys end
                return 1000001,{}
            end
            function repair_assert_released()
                assert(not _PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
                assert(rewrite_coordinator._T.pendingWriteRecovery==nil)
                assert(rewrite_coordinator:CanWriteDomains({'Resources'}))
                assert(rewrite_manager.RequestReady and rewrite_kicks==0 and repair_pushes==1)
                assert(not rewrite_coordinator.WriteInProgress)
            end
            function repair_tick()
                local pending=save._T.pendingWriteRecovery
                _UtilLogic.ElapsedSeconds=pending.nextCheckAt
                pending.rounds=pending.rounds+1
                save:ResumeWriteRecovery(pending.incidentId)
            end
        ''')

    def test_acknowledged_repair_has_no_extra_read_and_preserves_other_dirty_state(self):
        self.lua.execute('''
            rewrite_coordinator.DomainGenerations.Inventory=7;rewrite_coordinator.SavedDomainGenerations.Inventory=5
            assert(_PersistenceDomainRegistryLogic:IsolateForLoad(rewrite_owner,'GeneralMail','OTHER'))
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            local result=rewrite_coordinator:SubmitScopedRepair(plan);assert(result.ok,result.code)
            repair_assert_released()
            assert(repair_calls==1 and rewrite_reads==1)
            assert(rewrite_coordinator.DomainGenerations.Inventory==7 and rewrite_coordinator.SavedDomainGenerations.Inventory==5)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'GeneralMail'))
            assert(rewrite_durable[plan.quarantineKey]==plan.before[plan.physical.mapping.Resources])
        ''')

    def test_lost_ack_reconciles_with_switches_off_after_submission(self):
        self.lua.execute('''
            repair_mode='LOST'
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            assert(not rewrite_coordinator:SubmitScopedRepair(plan).ok)
            assert(repair_calls==1 and rewrite_reads==1 and repair_pushes==0)
            assert(not rewrite_coordinator:CanWriteDomains({'Resources'}))
            plan.physical.values[plan.physical.mapping.Resources]='caller-mutated'
            repair_flags.RESILIENCE_REPAIR_AUDIO_V1_ENABLED=false
            repair_flags.RESILIENCE_REPAIR_DISPLAY_V1_ENABLED=false
            repair_flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            repair_tick();repair_assert_released()
            assert(repair_calls==1 and rewrite_reads==2)
        ''')

    def test_known_uncommitted_retry_uses_same_strings_once(self):
        self.lua.execute('''
            repair_mode='LOST';repair_store=false
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            assert(not rewrite_coordinator:SubmitScopedRepair(plan).ok)
            repair_mode='ACK';repair_store=true
            repair_tick();repair_assert_released()
            assert(repair_calls==2 and rewrite_reads==2)
            for key,raw in pairs(repair_values[1])do assert(repair_values[2][key]==raw)end
        ''')

    def test_exception_does_not_authorize_replay_and_late_original_releases(self):
        self.lua.execute('''
            repair_mode='THROW';repair_store=false
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            assert(not rewrite_coordinator:SubmitScopedRepair(plan).ok)
            for i=1,4 do repair_tick() end
            assert(repair_calls==1 and rewrite_reads==5 and rewrite_kicks==0 and repair_pushes==0)
            for key,raw in pairs(repair_values[1]) do rewrite_durable[key]=raw end
            repair_tick();repair_assert_released()
            assert(repair_calls==1 and rewrite_reads==6)
        ''')

    def test_policy_enable_schedules_one_background_probe_without_frame_io(self):
        self.lua.execute('''
            repair_flags.RESILIENCE_REPAIR_AUDIO_V1_ENABLED=false
            repair_flags.RESILIENCE_REPAIR_DISPLAY_V1_ENABLED=false
            rewrite_coordinator:OnUpdate(1)
            assert(repair_calls==0 and rewrite_coordinator._T.scopedRepairProbe==nil)
            repair_flags.RESILIENCE_REPAIR_AUDIO_V1_ENABLED=true
            repair_flags.RESILIENCE_REPAIR_DISPLAY_V1_ENABLED=true
            rewrite_coordinator:OnUpdate(1)
            assert(repair_calls==0 and rewrite_reads==1 and rewrite_coordinator._T.scopedRepairProbe~=nil)
            _PersistenceRecoverySupportLogic:TryScopedRepair(rewrite_coordinator:BuildPersistenceContext());repair_assert_released()
            assert(repair_calls==1)
        ''')

    def test_independent_request_started_during_planning_defers_without_losing_probe(self):
        self.lua.execute('''
            local port=_PersistenceResiliencePortLogic.ResilienceRecoveryPort
            local original=port.plan
            port.plan=function(owner)
                local result=original(owner)
                rewrite_coordinator.OperationInProgress=true
                return result
            end
            rewrite_coordinator:OnUpdate(1)
            _PersistenceRecoverySupportLogic:TryScopedRepair(rewrite_coordinator:BuildPersistenceContext())
            assert(repair_calls==0 and rewrite_coordinator._T.scopedRepairProbe~=nil)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
            rewrite_coordinator.OperationInProgress=false;port.plan=original
            _PersistenceRecoverySupportLogic:TryScopedRepair(rewrite_coordinator:BuildPersistenceContext())
            repair_assert_released();assert(repair_calls==1)
        ''')

    def test_leave_during_native_repair_does_not_publish_or_resume_account(self):
        self.lua.execute('''
            local storage=rewrite_storages['rewrite-profile']
            local native=storage.TransactSetAndWait
            storage.TransactSetAndWait=function(self,values)
                local code,keys=native(self,values)
                rewrite_coordinator.Closing=true
                return code,keys
            end
            local plan=repair_logic:BuildPlan(rewrite_owner).plan
            local result=rewrite_coordinator:SubmitScopedRepair(plan)
            assert(not result.ok and result.code=='REPAIR_CLOSING')
            assert(repair_calls==1 and repair_pushes==0 and not rewrite_coordinator.WriteInProgress)
            assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(rewrite_owner,'Resources'))
            assert(rewrite_coordinator._T.pendingWriteRecovery.confirmed.ok)
            assert(rewrite_durable[plan.quarantineKey]==plan.before[plan.physical.mapping.Resources])
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
