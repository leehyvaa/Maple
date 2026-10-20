"""Execute common autosave/full-save entry wrappers with explicit native ports.

Reuse the existing storage credit fixture: byte-bucket payloads, domain collection,
native storage/timers and the failure notification are ports. The actual timer,
PDB/hook/coordinator/pipeline chain runs; no Maker scheduler or live DB is used.
"""
from pathlib import Path
import json
import os
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/storage"))
import storage_credit_integration_regression as credit_fixture
import presentation_repair_rollback_regression as released


class PersistenceCommonEntryRegression(unittest.TestCase):
    def setUp(self):
        credit_fixture.StorageCreditIntegrationRegression.setUp(self)
        credit_fixture.StorageCreditIntegrationRegression.install_coordinator(self)
        self.h.load_class("PlayerDBManagerComponent", {
            "EnsureAutosaveTimer", "SaveDirtySerialized", "IsAnyDomainDirty"})
        self.h.load_class("PersistenceCompositionLogic", {"InstallPersistenceHooksLogicPorts"})
        self.lua.execute(r"""
            _PersistenceCompositionLogic:InstallPersistenceHooksLogicPorts()
            manager.Entity=owner;manager.AutosaveTimerId=0;manager.EnsureAutosaveTimer=nil
            timerCalls=0;autosaveCallback=nil
            _TimerService={SetTimerRepeat=function(_,callback,interval,start)
                timerCalls=timerCalls+1
                assert(interval==600 and start==600,'autosave cadence differs from current catalog')
                autosaveCallback=callback;return 55
            end}
        """)

    def test_actual_autosave_timer_and_hooks_skip_clean_and_flush_dirty_once(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            assert(timerCalls==1 and manager.AutosaveTimerId==55)
            manager:EnsureAutosaveTimer();assert(timerCalls==1)
            autosaveCallback();assert(writes==0)
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
            autosaveCallback()
            assert(writes==1 and batchWrites==1 and transactWrites==0 and not coordinator:IsDirty())
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==payloads.PlayerCore)
            assert(sent.PendingJobs==nil and sent.ActiveRun==nil)
            autosaveCallback();assert(writes==1 and timerCalls==1)
        """)

    def test_actual_autosave_partial_ack_preserves_unsaved_generation_for_next_tick(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'});partial=true
            autosaveCallback()
            assert(writes==1 and manager.RequestReady and coordinator:IsDirty())
            assert(coordinator.SavedDomainGenerations.Resources==coordinator.DomainGenerations.Resources)
            assert(coordinator.SavedDomainGenerations.PlayerCore~=coordinator.DomainGenerations.PlayerCore)
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==nil)
            partial=false;autosaveCallback()
            assert(writes==2 and batchWrites==2 and not coordinator:IsDirty())
            assert(sent.Resources==nil and sent.PlayerCore==payloads.PlayerCore)
            assert(stored.Resources==payloads.Resources and stored.PlayerCore==payloads.PlayerCore)
        """)

    def test_actual_autosave_prewrite_rejection_does_not_submit_or_clear_dirty(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            coordinator:MarkDomainDirty('Resources')
            local generation=coordinator.DomainGenerations.Resources
            local acknowledged=coordinator.SavedDomainGenerations.Resources
            local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                return {ok=false,code='PERSISTENCE_DOMAIN_UNAVAILABLE'}
            end
            autosaveCallback()
            assert(writes==0 and coordinator:IsDirty() and manager.RequestReady)
            assert(coordinator.DomainGenerations.Resources==generation
                and coordinator.SavedDomainGenerations.Resources==acknowledged)
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=collect
            autosaveCallback();assert(writes==1 and not coordinator:IsDirty())
        """)

    def test_actual_autosave_late_generation_keeps_newer_memory_dirty(self):
        self.lua.execute(r"""
            manager:EnsureAutosaveTimer()
            coordinator:MarkDomainsDirty({'Resources','PlayerCore'})
            local original=storage.BatchSetAndWait
            local submitted=payloads.PlayerCore
            local before=coordinator.DomainGenerations.PlayerCore
            local previouslySaved=coordinator.SavedDomainGenerations.PlayerCore
            storage.BatchSetAndWait=function(self,values)
                payloads.PlayerCore=payloads.PlayerCore..'newer'
                coordinator:MarkDomainDirty('PlayerCore')
                return original(self,values)
            end
            autosaveCallback()
            assert(writes==1 and stored.PlayerCore==submitted)
            assert(coordinator.SavedDomainGenerations.PlayerCore==previouslySaved)
            assert(coordinator.DomainGenerations.PlayerCore==before+1 and coordinator:IsDirty())
            assert(coordinator.SavedDomainGenerations.Resources==coordinator.DomainGenerations.Resources)
            storage.BatchSetAndWait=original
            autosaveCallback()
            assert(writes==2 and sent.Resources==nil and sent.PlayerCore==payloads.PlayerCore)
            assert(not coordinator:IsDirty() and manager.RequestReady)
        """)

    def test_atomic_dirty_and_explicit_full_snapshot_wrappers_keep_distinct_key_sets(self):
        self.lua.execute(r"""
            assert(coordinator:SaveAtomicAndWait('DIRTY_ONLY') and writes==0)
            coordinator:MarkDomainDirty('Resources')
            assert(coordinator:SaveAtomicAndWait('DIRTY_ONLY') and writes==1)
            assert(sent.Resources==payloads.Resources and sent.PlayerCore==nil
                and sent.PendingJobs==nil and sent.ActiveRun==nil)
            assert(not coordinator:IsDirty())
            assert(coordinator:SaveEveryDomainAtomicAndWait('EXPLICIT_FULL') and writes==2)
            for key,raw in pairs(payloads)do assert(sent[key]==raw and stored[key]==raw,key)end
            assert(not coordinator:IsDirty() and not coordinator.WriteInProgress)
        """)


class PersistenceCommonReleasedEntryRegression(unittest.TestCase):
    """Actual old/current persistence and entry bodies on an already-local copy.

    Reuse the released-source harness, including its explicit unrelated gameplay
    validation/login-hook ports. Resource validation and RunHistory codec run
    authored bodies. No account values are printed or exported.
    """

    @classmethod
    def setUpClass(cls):
        if not os.environ.get('DE_RELEASED_SNAPSHOT'):
            raise unittest.SkipTest('DE_RELEASED_SNAPSHOT must name the approved already-local copy')
        released.PresentationRepairRollbackRegression.setUpClass()
        cls.adapter = released.PresentationRepairRollbackRegression('runTest')

    @classmethod
    def tearDownClass(cls):
        # This suite owns no presentation-repair report output.
        released.PresentationRepairRollbackRegression.old_tree.cleanup()

    def make_entry_case(self, physical, *, old=False, enabled=False):
        case = self.adapter.make_case(physical, old=old)
        for descriptor in case.lua.globals().rewrite_descriptors.values():
            name = str(descriptor.componentType).removeprefix('script.')
            actual = case.h.load_class(name)
            component = case.lua.globals().rewrite_components[str(descriptor.componentType)]
            case.lua.globals().setmetatable(component, case.lua.table_from({'__index': actual}))
        case.h.load_class('PlayerBootstrapLogic', {'OnUserLeave', 'BuildLeaveLeagueHooks'})
        case.h.load_class('PlayerRequestBridgeBootstrapSupportLogic')
        case.h.load_class('PendingJobSupportLogic')
        case.h.load_class('OperatorAccountAuditStorageLogic', {'ReleaseProfile'})
        if not old:
            case.h.load_class('PersistenceWriteRecoveryLogic')
            case.h.load_class('PersistenceRecoveryStepLogic')
        case.lua.globals().commonEnabled = enabled
        case.lua.execute(r"""
            commonFlags={}
            if _ResiliencePolicyLogic~=nil then
                _ResiliencePolicyLogic.IsEnabled=function(_,flag)
                    if commonFlags[flag]~=nil then return commonFlags[flag] end
                    return commonEnabled
                end
            end
            rewrite_manager:LoadAndBootstrap()
            assert(rewrite_manager.RequestReady and rewrite_manager.LoadSucceeded and rewrite_kicks==0)
            commonInitial=copy(rewrite_durable)
            commonTrace={};commonUnexpected=0
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            _UserService.GetUserEntityByUserId=function(_,id)
                assert(id=='rewrite-user');return rewrite_owner
            end
            local storage=rewrite_storages['rewrite-profile']
            local read=storage.BatchGetAndWait
            storage.BatchGetAndWait=function(self,keys)
                local bytes,credits=0,0
                for _,key in ipairs(keys)do
                    local size=#(rewrite_durable[key] or '')
                    bytes=bytes+size;credits=credits+math.max(1,math.ceil(size/4000))
                end
                table.insert(commonTrace,{method='BatchGetAndWait',group='Get',
                    keys=#keys,bytes=bytes,credits=credits})
                return read(self,keys)
            end
            local write=function(method,values,multiplier)
                local keys,bytes,credits={},0,0
                for key,raw in pairs(values)do
                    rewrite_durable[key]=raw;table.insert(keys,key)
                    bytes=bytes+#raw;credits=credits+multiplier*math.max(1,math.ceil(#raw/4000))
                end
                table.insert(commonTrace,{method=method,group='Set',keys=#keys,bytes=bytes,credits=credits})
                return 0,keys
            end
            storage.BatchSetAndWait=function(_,values)return write('BatchSetAndWait',values,1)end
            storage.TransactSetAndWait=function(_,values)return write('TransactSetAndWait',values,2)end
            storage.TransactSetByInfoAndWait=function(_,values)
                local plain={}
                for info,raw in pairs(values)do plain[info.Key]=raw end
                local code,keys=write('TransactSetByInfoAndWait',plain,2)
                local infos={};for _,key in ipairs(keys)do table.insert(infos,{Key=key})end
                return code,infos
            end
            setmetatable(storage,{__index=function(_,method)return function()
                commonUnexpected=commonUnexpected+1;error('unexpected native API: '..method)
            end end})
            commonStorage=storage
            function commonDirtyCore()
                local component=rewrite_components['script.PlayerCoreDataComponent']
                local value=component:GetData()
                value.dataVersion=value.dataVersion+1
                component.PayloadJson=_HttpService:JSONEncode(value)
                rewrite_coordinator:MarkDomainDirty('PlayerCore')
            end
            function commonAutosave()
                local found=0
                for _,timer in ipairs(rewrite_timers)do
                    if timer.kind=='autosave' then found=found+1;timer.callback()end
                end
                assert(found==1,'actual autosave timer missing or duplicated')
            end
            function commonFireRecovery()
                local id=rewrite_coordinator.RecoveryTimerId
                assert(id>0 and rewrite_timers[id]~=nil,'actual recovery timer missing')
                local pending=rewrite_coordinator._T.pendingWriteRecovery
                _UtilLogic.ElapsedSeconds=math.max(_UtilLogic.ElapsedSeconds+10,
                    pending~=nil and pending.nextCheckAt or 0)
                rewrite_timers[id].callback()
            end
            function commonAssertObserved()
                assert(commonUnexpected==0 and #rewrite_unexpected_io==0,'unobserved native I/O')
                assert(rewrite_kicks==0)
            end
        """)
        return case

    def trace(self, case):
        return json.loads(case.lua.eval('_HttpService:JSONEncode(commonTrace)'))

    def run_normal_entries(self, physical, *, old, enabled):
        case = self.make_entry_case(physical, old=old, enabled=enabled)
        case.lua.execute(r"""
            commonAutosave();assert(#commonTrace==0)
            local observed=rewrite_coordinator:RunAccountOperation('RequestCommonRead',false,function()
                return {ok=true,code='OK'}
            end)
            assert(observed.ok and #commonTrace==0)
            commonDirtyCore();commonAutosave()
            assert(#commonTrace==1 and commonTrace[1].method=='BatchSetAndWait')
            assert(not rewrite_coordinator:IsDirty())
            commonDirtyCore()
            local committed=rewrite_coordinator:RunAccountOperation('RequestCommonWrite',false,function()
                local saved=rewrite_coordinator:SaveAtomicKeysAndWait({'PlayerCore'},'COMMON_NORMAL_WRITE')
                return {ok=saved,code=saved and 'OK' or 'SAVE_FAILED'}
            end)
            assert(committed.ok and #commonTrace==2 and not rewrite_coordinator:IsDirty())
            commonDirtyCore()
            _PlayerBootstrapLogic:OnUserLeave({UserId='rewrite-user'})
            assert(#commonTrace==3 and commonTrace[3].method=='BatchSetAndWait')
            assert(rewrite_coordinator.Closing and not rewrite_coordinator:IsDirty())
            assert(not rewrite_manager.RequestReady and not rewrite_manager.LoadComplete)
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)
        return case

    def test_a23_same_autosave_request_and_userleave_workload_credit_is_unchanged(self):
        physical = self.adapter.copied_domains()
        baseline = self.run_normal_entries(physical, old=True, enabled=False)
        expected = self.trace(baseline)
        self.assertEqual(len(expected), 3)
        self.assertEqual(sum(row['credits'] for row in expected), 6)
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                current = self.run_normal_entries(physical, old=False, enabled=enabled)
                self.assertEqual(self.trace(current), expected)
                left = dict(baseline.lua.globals().rewrite_durable.items())
                right = dict(current.lua.globals().rewrite_durable.items())
                self.assertTrue(set(left) == set(right), 'old/current physical key sets differ')
                self.assertTrue(all(json.loads(left[key]) == json.loads(right[key]) for key in left),
                                'old/current normal save semantics differ; private values omitted')
        report = os.environ.get('DE_COMMON_ENTRY_REPORT')
        if report:
            Path(report).write_text(json.dumps({
                'liveBase': released.RELEASE, 'scope': 'representative PlayerCore-only normal writes; engine/gameplay ports',
                'trace': expected, 'candidateFlagOff': expected, 'candidateFlagOn': expected,
                'sdkBilling': 'NOT_RUN', 'maker': 'NOT_RUN'}, indent=2) + '\n', encoding='utf-8')

    def test_new_autosave_and_leave_saved_copy_survives_a23_save_then_new_reload(self):
        physical = self.adapter.copied_domains()
        current = self.run_normal_entries(physical, old=False, enabled=True)
        saved = dict(current.lua.globals().rewrite_durable.items())
        old = self.make_entry_case(saved, old=True)
        self.assertTrue(dict(old.lua.globals().rewrite_durable.items()) == saved,
                        'old reload changed durable data; private values omitted')
        old.lua.execute('commonDirtyCore();commonAutosave();commonAssertObserved()')
        old_saved = dict(old.lua.globals().rewrite_durable.items())
        self.assertTrue(set(old_saved) == set(saved), 'physical key set changed')
        for key in saved:
            if key != 'PlayerCore':
                self.assertTrue(old_saved[key] == saved[key], 'unrelated physical record changed')
        again = self.make_entry_case(old_saved, old=False, enabled=False)
        self.assertTrue(dict(again.lua.globals().rewrite_durable.items()) == old_saved,
                        'new reload changed old-saved data; private values omitted')
        again.lua.execute('commonAutosave();assert(#commonTrace==0);commonAssertObserved()')

    def test_actual_autosave_lost_ack_switches_resume_without_rewrite_or_losing_other_dirty(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=False)
        case.lua.execute(r"""
            local native=commonStorage.BatchSetAndWait
            commonStorage.BatchSetAndWait=function(self,values)
                native(self,values);return 1000004,{}
            end
            commonDirtyCore();commonAutosave()
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery~=nil)
            assert(rewrite_coordinator.RecoveryTimerId==0 and rewrite_manager.RequestReady)
            assert(rewrite_coordinator:GetBlockedDomains().PlayerCore~=nil)
            commonStorage.BatchSetAndWait=native
            local history=rewrite_components['script.RunHistoryComponent']
            local value=history:GetData();value.dataVersion=value.dataVersion+1
            history.PayloadJson=_HttpService:JSONEncode(value)
            rewrite_coordinator:MarkDomainDirty('RunHistory')
            local historyRaw=history.PayloadJson
            local historyGeneration=rewrite_coordinator.DomainGenerations.RunHistory
            commonFlags.RESILIENCE_RECHECK_ENABLED=true
            rewrite_coordinator:OnUpdate(1);commonFireRecovery()
            assert(#commonTrace==2 and commonTrace[2].group=='Get')
            assert(rewrite_coordinator._T.pendingWriteRecovery.confirmed.ok)
            assert(rewrite_coordinator:GetBlockedDomains().PlayerCore~=nil)
            commonFlags.RESILIENCE_LIVE_RELOAD_ENABLED=true
            rewrite_coordinator:OnUpdate(1);commonFireRecovery()
            assert(#commonTrace==2 and rewrite_coordinator._T.pendingWriteRecovery==nil)
            assert(history.PayloadJson==historyRaw and rewrite_coordinator.DomainGenerations.RunHistory==historyGeneration)
            assert(rewrite_coordinator.SavedDomainGenerations.RunHistory~=historyGeneration)
            assert(rewrite_coordinator:GetBlockedDomains().PlayerCore==nil and rewrite_manager.RequestReady)
            commonAutosave();assert(#commonTrace==3 and commonTrace[3].method=='BatchSetAndWait')
            assert(not rewrite_coordinator:IsDirty());commonAssertObserved()
        """)

    def test_actual_autosave_confirmed_postprocess_exception_retries_without_native_io(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=True)
        case.lua.execute(r"""
            local acknowledge=rewrite_coordinator.AcknowledgeSaved
            rewrite_coordinator.AcknowledgeSaved=function()error('synthetic post-ACK exception')end
            commonDirtyCore();commonAutosave()
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery~=nil)
            assert(rewrite_coordinator._T.pendingWriteRecovery.confirmed.ok)
            rewrite_coordinator.AcknowledgeSaved=acknowledge
            commonFireRecovery()
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery==nil)
            assert(not rewrite_coordinator:IsDirty() and rewrite_manager.RequestReady)
            commonAutosave();assert(#commonTrace==1);commonAssertObserved()
        """)

    def test_old_recovery_callback_cannot_overwrite_a_new_confirmed_generation_or_steal_its_timer(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=True)
        case.lua.execute(r"""
            local sequence=0
            _UtilLogic.NewGuid=function()sequence=sequence+1;return string.format('%032x',sequence)end
            local native=commonStorage.BatchSetAndWait
            local function loseAck(self,values)
                native(self,values);return 1000004,{}
            end
            commonStorage.BatchSetAndWait=loseAck
            commonDirtyCore();commonAutosave()
            local first=rewrite_coordinator._T.pendingWriteRecovery
            local oldTimer=rewrite_timers[rewrite_coordinator.RecoveryTimerId]
            assert(first~=nil and oldTimer~=nil and #commonTrace==1)
            -- The game may not submit a later same-domain save while the first is uncertain.
            assert(not rewrite_coordinator:SaveAtomicKeysAndWait({'PlayerCore'},'COMMON_FROZEN_WRITE'))
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery==first)
            commonStorage.BatchSetAndWait=native
            commonFireRecovery()
            assert(rewrite_coordinator._T.pendingWriteRecovery==nil and #commonTrace==2)
            commonDirtyCore();commonAutosave()
            assert(not rewrite_coordinator:IsDirty() and #commonTrace==3)
            local confirmed=copy(rewrite_durable)
            local component=rewrite_components['script.PlayerCoreDataComponent']
            local confirmedMemory=component.PayloadJson
            local confirmedGeneration=rewrite_coordinator.DomainGenerations.PlayerCore
            oldTimer.callback()
            assert(#commonTrace==3 and rewrite_coordinator._T.pendingWriteRecovery==nil)
            assert(component.PayloadJson==confirmedMemory)
            assert(rewrite_coordinator.DomainGenerations.PlayerCore==confirmedGeneration)
            assert(rewrite_coordinator.SavedDomainGenerations.PlayerCore==confirmedGeneration)
            for key,raw in pairs(confirmed)do assert(rewrite_durable[key]==raw,'old callback changed confirmed data')end

            -- A different later pending write owns a different callback, even on this same entity.
            commonStorage.BatchSetAndWait=loseAck
            commonDirtyCore();commonAutosave()
            local nextPending=rewrite_coordinator._T.pendingWriteRecovery
            local nextTimerId=rewrite_coordinator.RecoveryTimerId
            local timerCount=#rewrite_timers
            assert(nextPending~=nil and nextPending~=first and nextPending.incidentId~=first.incidentId)
            oldTimer.callback()
            assert(#commonTrace==4 and rewrite_coordinator._T.pendingWriteRecovery==nextPending)
            assert(rewrite_coordinator.RecoveryTimerId==nextTimerId and #rewrite_timers==timerCount,
                'stale callback stole the newer recovery timer')
            commonStorage.BatchSetAndWait=native
            commonFireRecovery()
            assert(#commonTrace==5 and rewrite_coordinator._T.pendingWriteRecovery==nil)
            assert(not rewrite_coordinator:IsDirty());commonAssertObserved()
        """)

    def test_actual_request_exception_flag_preserves_prior_dirty_and_durable_source(self):
        for enabled in (False, True):
            with self.subTest(enabled=enabled):
                case = self.make_entry_case(self.adapter.copied_domains(), enabled=enabled)
                case.lua.execute(r"""
                    local core=rewrite_components['script.PlayerCoreDataComponent']
                    local beforeCore=core.PayloadJson
                    local history=rewrite_components['script.RunHistoryComponent']
                    local value=history:GetData();value.dataVersion=value.dataVersion+1
                    history.PayloadJson=_HttpService:JSONEncode(value)
                    rewrite_coordinator:MarkDomainDirty('RunHistory')
                    local beforeHistory=history.PayloadJson
                    local generation=rewrite_coordinator.DomainGenerations.RunHistory
                    local result=rewrite_coordinator:RunAccountOperation('RequestCommonException',false,function()
                        commonDirtyCore();error('synthetic before-write exception')
                    end)
                    assert(not result.ok and #commonTrace==0 and rewrite_manager.RequestReady)
                    assert(history.PayloadJson==beforeHistory)
                    assert(rewrite_coordinator.DomainGenerations.RunHistory==generation)
                    assert(rewrite_coordinator.SavedDomainGenerations.RunHistory~=generation)
                    for key,raw in pairs(commonInitial)do assert(rewrite_durable[key]==raw)end
                    if commonEnabled then
                        assert(core.PayloadJson==beforeCore and next(rewrite_coordinator:GetBlockedDomains())==nil)
                    else
                        assert(not rewrite_coordinator:CanWriteDomains({'PlayerCore'}))
                    end
                    assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
                    commonAssertObserved()
                """)

    def test_actual_request_atomic_prewrite_rejection_keeps_prior_dirty_and_source(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=False)
        case.lua.execute(r"""
            commonDirtyCore()
            local generation=rewrite_coordinator.DomainGenerations.PlayerCore
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                return {ok=false,code='PERSISTENCE_DOMAIN_UNAVAILABLE'}
            end
            local result=rewrite_coordinator:RunAccountOperation('RequestCommonRejected',false,function()
                return {ok=rewrite_coordinator:SaveAtomicKeysAndWait({'PlayerCore'},'COMMON_REJECTED_WRITE')}
            end)
            assert(not result.ok and #commonTrace==0 and rewrite_manager.RequestReady)
            assert(rewrite_coordinator.DomainGenerations.PlayerCore==generation and rewrite_coordinator:IsDirty())
            for key,raw in pairs(commonInitial)do assert(rewrite_durable[key]==raw)end
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)

    def test_actual_userleave_keeps_unconfirmed_source_and_late_timer_cannot_write(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=True)
        case.lua.execute(r"""
            local native=commonStorage.BatchSetAndWait
            commonStorage.BatchSetAndWait=function(self,values)
                native(self,values);return 1000004,{}
            end
            commonDirtyCore();commonAutosave()
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery~=nil)
            local pending=rewrite_coordinator._T.pendingWriteRecovery
            local timer=rewrite_timers[rewrite_coordinator.RecoveryTimerId]
            assert(timer~=nil)
            local durable=copy(rewrite_durable)
            _PlayerBootstrapLogic:OnUserLeave({UserId='rewrite-user'})
            assert(rewrite_coordinator.Closing and not rewrite_manager.RequestReady)
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery==pending)
            timer.callback()
            assert(#commonTrace==1 and rewrite_coordinator._T.pendingWriteRecovery==pending)
            for key,raw in pairs(durable)do assert(rewrite_durable[key]==raw)end
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)

    def test_actual_userleave_partial_ack_keeps_unacknowledged_durable_record_and_generation(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=True)
        case.lua.execute(r"""
            commonDirtyCore()
            local history=rewrite_components['script.RunHistoryComponent']
            local value=history:GetData();value.dataVersion=value.dataVersion+1
            history.PayloadJson=_HttpService:JSONEncode(value)
            rewrite_coordinator:MarkDomainDirty('RunHistory')
            local originalHistory=rewrite_durable.RunHistory
            local generation=rewrite_coordinator.DomainGenerations.RunHistory
            commonStorage.BatchSetAndWait=function(_,values)
                assert(rewrite_coordinator.Closing and rewrite_coordinator.WriteInProgress)
                local during=rewrite_coordinator:RunAccountOperation('RequestDuringLeave',true,function()
                    error('new request entered a closing account')
                end)
                assert(during.code=='ACCOUNT_BUSY')
                local count,bytes,credits=0,0,0
                for _,raw in pairs(values)do
                    count=count+1;bytes=bytes+#raw;credits=credits+math.max(1,math.ceil(#raw/4000))
                end
                assert(values.PlayerCore~=nil and values.RunHistory~=nil and count==2)
                table.insert(commonTrace,{method='BatchSetAndWait',group='Set',
                    keys=count,bytes=bytes,credits=credits})
                rewrite_durable.PlayerCore=values.PlayerCore
                return 1000006,{'PlayerCore'}
            end
            _PlayerBootstrapLogic:OnUserLeave({UserId='rewrite-user'})
            assert(#commonTrace==1 and rewrite_coordinator.Closing and not rewrite_manager.RequestReady)
            assert(rewrite_durable.PlayerCore~=commonInitial.PlayerCore)
            assert(rewrite_durable.RunHistory==originalHistory)
            assert(rewrite_coordinator.SavedDomainGenerations.PlayerCore==rewrite_coordinator.DomainGenerations.PlayerCore)
            assert(rewrite_coordinator.SavedDomainGenerations.RunHistory~=generation)
            assert(rewrite_coordinator.DomainGenerations.RunHistory==generation and rewrite_coordinator:IsDirty())
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)

    def test_actual_userleave_post_ack_exception_keeps_commit_for_cold_reload(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=True)
        case.lua.execute(r"""
            commonDirtyCore()
            local expected=rewrite_components['script.PlayerCoreDataComponent']:GetData().dataVersion
            rewrite_coordinator.AcknowledgeSaved=function()error('synthetic leave finalization exception')end
            _PlayerBootstrapLogic:OnUserLeave({UserId='rewrite-user'})
            assert(#commonTrace==1 and commonTrace[1].method=='BatchSetAndWait')
            assert(rewrite_coordinator.Closing and not rewrite_manager.RequestReady)
            assert(_HttpService:JSONDecode(rewrite_durable.PlayerCore).dataVersion==expected)
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)
        durable = dict(case.lua.globals().rewrite_durable.items())
        again = self.make_entry_case(durable, old=False, enabled=False)
        self.assertTrue(dict(again.lua.globals().rewrite_durable.items()) == durable,
                        'cold load changed committed leave data; private values omitted')
        again.lua.execute('commonAutosave();assert(#commonTrace==0);commonAssertObserved()')

    def test_actual_userleave_prewrite_rejection_preserves_every_durable_value(self):
        case = self.make_entry_case(self.adapter.copied_domains(), enabled=False)
        case.lua.execute(r"""
            commonDirtyCore()
            local generation=rewrite_coordinator.DomainGenerations.PlayerCore
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function()
                return {ok=false,code='PERSISTENCE_DOMAIN_UNAVAILABLE'}
            end
            _PlayerBootstrapLogic:OnUserLeave({UserId='rewrite-user'})
            assert(#commonTrace==0 and rewrite_coordinator.Closing and not rewrite_manager.RequestReady)
            for key,raw in pairs(commonInitial)do assert(rewrite_durable[key]==raw)end
            assert(rewrite_coordinator.DomainGenerations.PlayerCore==generation and rewrite_coordinator:IsDirty())
            assert(not rewrite_coordinator.OperationInProgress and not rewrite_coordinator.WriteInProgress)
            commonAssertObserved()
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
