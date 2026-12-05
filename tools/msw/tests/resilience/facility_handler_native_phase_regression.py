"""Facility RPCs execute real economic code and persistence under native port faults.

Current CSV rules and the original facility fixture supply the account shape.
Expanded JSON layout, native identity/admission/timer/storage/transport and the
client snapshot are explicit ports. No Maker or published storage is exercised.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/lifecycle"))
import facility_upgrade_retry_regression as facility_fixture


class FacilityHandlerNativePhases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = facility_fixture.h
        cls.lua = cls.h.lua
        for name in (
            "PlayerSaveCoordinatorComponent", "PlayerDBManagerComponent",
            "PersistenceRecoverySupportLogic", "PersistenceRecoveryStepLogic",
            "PersistenceWriteRecoveryLogic", "LiveOpsJournalStorageLogic",
            "GameRequestBridgeFacilityLogic", "GameRequestBridgeSupportLogic",
            "OperatorRestrictionLogic",
        ):
            cls.h.load_class(name)
        cls.h.load_class("PersistenceCompositionLogic", {
            "InstallLoadIsolationPorts", "InstallResilienceRecoveryPorts"})
        cls.lua.execute(r"""
            _PersistenceCompositionLogic:InstallLoadIsolationPorts()
            _PersistenceCompositionLogic:InstallResilienceRecoveryPorts()
            _OperationalRequestApplicationLogic.IsRequestAllowed=function(_,operation)
                assert(operation==expectedOperation);return true end
            _OperatorRestrictionLogic.Check=function(_,profile,operation)
                assert(profile=='facility-native-profile' and operation==expectedOperation)
                return 'OK'
            end
            _UtcSchedulePolicyLogic.NowUtcMs=function()return 100000 end
            function isvalid(value)return type(value)=='table' and not value.destroyed end
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            _TimerService={SetTimerOnce=function(_,callback,seconds)
                assert(seconds>=10);table.insert(timers,callback);return #timers end,
                SetTimerRepeat=function(_,callback,seconds)assert(seconds>=30);return 1000 end,
                ClearTimer=function()end}
            owner.Id='facility-native-owner'
            owner.PlayerComponent={UserId='facility-native-user',ProfileCode='facility-native-profile'}
            _UserService={GetUserEntityByUserId=function(_,id)
                return id==owner.PlayerComponent.UserId and owner or nil end,
                KickUser=function()kicks=kicks+1 end}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()
                return {'PendingJobs','Resources','Inventory','Characters'}end
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values)return {ok=true,values=values}end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                assert(entity==owner)
                local values={}
                for _,key in ipairs(keys)do
                    local descriptor=_PersistenceDomainRegistryLogic:GetDescriptor(key)
                    values[key]=owner:GetComponent(descriptor.componentType).PayloadJson
                end
                return {ok=true,values=values}
            end
            function prepare_native(operation)
                fixture()
                timers={};kicks=0;writes=0;reads=0;submitted={};responses={}
                mode='OK';responseFault=nil;_UtilLogic.ElapsedSeconds=1
                _ResiliencePolicyLogic.IsEnabled=function()return true end
                manager=setmetatable({_T={},Entity=owner,RequestReady=true,LoadComplete=true,
                    LoadSucceeded=true,IsLoading=false,BuildClientSnapshotJson=function()return '{}'end},
                    {__index=_PlayerDBManagerComponent})
                coordinator=setmetatable({_T={},Entity=owner,WriteInProgress=false,
                    OperationInProgress=false,Closing=false},{__index=_PlayerSaveCoordinatorComponent})
                components['script.PlayerDBManagerComponent']=manager
                components['script.PlayerSaveCoordinatorComponent']=coordinator
                coordinator:Initialize()
                durable=payloads()
                coordinator._T.accountLayout.physicalConfirmed=copy(durable)
                expectedOperation=operation or 'RequestUpgradeLifecycleFacility'
                bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id)
                    assert(user==owner.PlayerComponent.UserId)
                    return manager.RequestReady and 'OK' or 'LOAD_NOT_READY'
                end}
                components['script.GameRequestBridgeComponent']=bridge
                bridge.SendLegacyResult=function(_,operation,ok,code,message,raw,version,user)
                    assert(user==owner.PlayerComponent.UserId)
                    table.insert(responses,{operation=operation,ok=ok,code=code,raw=raw})
                end
                bridge.SendApplicationResult=function(_,operation,result,user)
                    assert(user==owner.PlayerComponent.UserId)
                    if responseFault=='THROW'then error('synthetic response transport exception')end
                    if responseFault=='DROP'then return end
                    table.insert(responses,result)
                end
                bridge.FinalizeObservedResult=function(_,ok)lastObserved=ok end
                _GameRequestBridgeSupportLogic._T={}
                _GameRequestBridgeSupportLogic.AdmitRequest=function()return true end
                senderUserId=owner.PlayerComponent.UserId
            end
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile==owner.PlayerComponent.ProfileCode)
                return {
                    TransactSetByInfoAndWait=function(_,tagged)
                        local values,infos={},{}
                        for info,raw in pairs(tagged)do values[info.Key]=raw;table.insert(infos,info)end
                        writes=writes+1;table.insert(submitted,values)
                        assert(values.PendingJobs)
                        if expectedOperation=='RequestUpgradeLifecycleFacility' then
                            local journals=0
                            for key in pairs(values)do
                                if string.sub(key,1,11)=='opsjournal:'then journals=journals+1 end
                            end
                            assert(values.Resources and journals==1)
                        end
                        if mode=='ERROR'then return 1000001,{}end
                        if mode=='THROW_BEFORE'then error('synthetic native unresolved exception')end
                        for key,raw in pairs(values)do durable[key]=raw end
                        if mode=='ERROR_COMMITTED'then return 1000001,{}end
                        if mode=='PARTIAL_ACK'then return 0,{infos[1]}end
                        if mode=='EMPTY_ACK'then return 0,{}end
                        if mode=='THROW_COMMITTED'then error('synthetic native committed exception')end
                        assert(mode=='OK');return 0,infos
                    end,
                    BatchGetAndWait=function(_,keys)
                        reads=reads+1;local rows={}
                        for _,key in ipairs(keys)do
                            if durable[key]~=nil then table.insert(rows,{KeyInfo={Key=key},Value=durable[key]})end
                        end
                        return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
                    end
                }
            end}
            function invoke_upgrade(action)
                _GameRequestBridgeFacilityLogic:RequestUpgradeLifecycleFacility(bridge,'scout',action)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            function invoke_instructor(action,releasing)
                if releasing then
                    _GameRequestBridgeFacilityLogic:RequestUnassignLifecycleInstructor(
                        bridge,starter.characterId,action)
                else
                    _GameRequestBridgeFacilityLogic:RequestAssignLifecycleInstructor(
                        bridge,'INSTRUCTOR_1',starter.characterId,action)
                end
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            function prepare_instructor(releasing)
                prepare_native('RequestAssignLifecycleInstructor')
                if releasing then
                    invoke_instructor('initial-assignment',false)
                    assert(responses[#responses].ok)
                    expectedOperation='RequestUnassignLifecycleInstructor'
                    writes=0;reads=0;submitted={};responses={}
                end
            end
            function assert_links(assigned)
                local state=pending:GetData().lifecycle
                assert(state.instructors.INSTRUCTOR_1.assignedCharacterId==(assigned and starter.characterId or ''))
                assert(state.assignments[starter.characterId]==(assigned and 'INSTRUCTOR_1' or nil))
                assert(characters:GetData().characters[1].instructorId==(assigned and 'INSTRUCTOR_1' or ''))
            end
            function invoke_scout(action,cancelling)
                if cancelling then
                    _GameRequestBridgeFacilityLogic:RequestCancelLifecycleJob(bridge,'JOB_1',action)
                else
                    _GameRequestBridgeFacilityLogic:RequestStartLifecycleJob(bridge,'SCOUT','1',action)
                end
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            function prepare_scout(cancelling)
                prepare_native('RequestStartLifecycleJob')
                if cancelling then
                    invoke_scout('initial-scout',false)
                    assert(responses[#responses].ok)
                    expectedOperation='RequestCancelLifecycleJob'
                    writes=0;reads=0;submitted={};responses={}
                end
            end
            function assert_scout(cancelling)
                local state=pending:GetData().lifecycle
                assert(state.nextSequence==1)
                assert(state.jobs.JOB_1.state==(cancelling and 'CANCELLED' or 'RUNNING'))
                assert(resources:GetData().wallet.scout_ticket==(cancelling and 1 or 0))
            end
            function assert_authority()
                assert(manager.RequestReady and manager.LoadSucceeded and kicks==0)
                for key,raw in pairs(payloads())do assert(raw==durable[key],key)end
            end
        """)

    def setUp(self):
        self.lua.execute("prepare_native()")

    def test_upgrade_commits_current_cost_and_duplicate_once(self):
        self.lua.execute(r"""
            local before=copy(resources:GetData())
            local level=pending:GetData().lifecycle.facilities.scout
            local costs=_FacilityLogic:GetFacilityUpgradeCost('scout',level)
            invoke_upgrade('upgrade-original')
            assert(#responses==1 and responses[1].ok,tostring(responses[1] and responses[1].code))
            assert(writes==1 and reads==0)
            assert(pending:GetData().lifecycle.facilities.scout==level+1)
            for key,value in pairs(costs)do
                assert(key=='gold' and resources:GetData().gold==before.gold-value
                    or key~='gold' and resources:GetData().wallet[key]==before.wallet[key]-value,key)
            end
            assert_authority()
            local after=payloads();invoke_upgrade('upgrade-original')
            assert(responses[#responses].ok and writes==1 and reads==0)
            assertUnchanged(after)
        """)

    def test_upgrade_unknown_reconciles_frozen_cost_and_receipt_without_second_level(self):
        for failure in ("ERROR", "ERROR_COMMITTED", "PARTIAL_ACK", "EMPTY_ACK", "THROW_COMMITTED"):
            with self.subTest(failure=failure):
                self.lua.execute("prepare_native()")
                self.lua.globals().failure = failure
                self.lua.execute(r"""
                    mode=failure;invoke_upgrade('upgrade-original')
                    assert(not responses[#responses].ok and responses[#responses].code=='SAVE_FAILED')
                    assert(writes==1 and reads==0 and manager.RequestReady and kicks==0)
                    local recovery=coordinator._T.pendingWriteRecovery
                    assert(recovery and recovery.reason=='LIFECYCLE_FACILITY_UPGRADE')
                    local expectedWrites=failure=='ERROR' and 2 or 1
                    local frozen=copy(recovery.values)
                    local before=payloads()
                    invoke_upgrade('new-request')
                    assert(responses[#responses].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
                    assertUnchanged(before);assert(writes==1)
                    mode='OK';_UtilLogic.ElapsedSeconds=100
                    coordinator:ResumeWriteRecovery(recovery.incidentId)
                    assert(reads==1 and writes==expectedWrites and coordinator._T.pendingWriteRecovery==nil)
                    assert(next(coordinator:GetBlockedDomains())==nil)
                    for _,batch in ipairs(submitted)do
                        for key,raw in pairs(frozen)do assert(batch[key]==raw,'upgrade was recalculated')end
                    end
                    assert(pending:GetData().lifecycle.facilities.scout==2)
                    assert(pending:GetData().lifecycle.appliedOps['upgrade-original']==true)
                    assert_authority()
                    before=payloads();invoke_upgrade('upgrade-original')
                    assert(responses[#responses].ok and writes==expectedWrites and reads==1)
                    assertUnchanged(before)
                """)

    def test_upgrade_native_throw_waits_for_late_proof_without_replay(self):
        self.lua.execute(r"""
            mode='THROW_BEFORE';invoke_upgrade('upgrade-original')
            local recovery=coordinator._T.pendingWriteRecovery
            assert(recovery and writes==1 and reads==0)
            mode='OK';_UtilLogic.ElapsedSeconds=100
            coordinator:ResumeWriteRecovery(recovery.incidentId)
            assert(coordinator._T.pendingWriteRecovery==recovery and reads==1 and writes==1)
            for key,raw in pairs(submitted[1])do durable[key]=raw end
            _UtilLogic.ElapsedSeconds=1000
            coordinator:ResumeWriteRecovery(recovery.incidentId)
            assert(coordinator._T.pendingWriteRecovery==nil and reads==2 and writes==1)
            assert(pending:GetData().lifecycle.facilities.scout==2);assert_authority()
        """)

    def test_upgrade_prewrite_and_confirmed_response_faults_preserve_the_right_state(self):
        for phase in ("PREWRITE", "COMMITTED_PROJECTION", "RESPONSE_THROW", "RESPONSE_DROP"):
            with self.subTest(phase=phase):
                self.lua.execute("prepare_native()")
                self.lua.globals().phase = phase
                self.lua.execute(r"""
                    local data=resources:CreateWorkingCopy();data.gold=data.gold+7;resources:ReplaceData(data)
                    coordinator:MarkDomainDirty('Resources')
                    local before=payloads()
                    local generation=coordinator.DomainGenerations.Resources
                    local acknowledged=coordinator.SavedDomainGenerations.Resources
                    local replace=pending.RestorePayload
                    local snapshot=manager.BuildClientSnapshotJson
                    local tentative=false
                    if phase=='PREWRITE'then
                        pending.RestorePayload=function(self,raw)
                            replace(self,raw);pending.RestorePayload=replace;tentative=true
                            assert(resources.PayloadJson~=before.Resources,'exception was before the debit')
                            error('synthetic pending and wallet mutation exception before storage')
                        end
                    elseif phase=='COMMITTED_PROJECTION'then
                        manager.BuildClientSnapshotJson=function()error('synthetic upgrade snapshot exception')end
                    else responseFault=phase=='RESPONSE_THROW' and 'THROW' or 'DROP'end
                    invoke_upgrade('upgrade-original')
                    assert(#responses==0 and reads==0)
                    if phase=='PREWRITE'then
                        assert(tentative and writes==0);assertUnchanged(before)
                        assert(coordinator.DomainGenerations.Resources==generation
                            and coordinator.SavedDomainGenerations.Resources==acknowledged)
                    else assert(writes==1);assert_authority()end
                    assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
                    pending.RestorePayload=replace;manager.BuildClientSnapshotJson=snapshot;responseFault=nil
                    invoke_upgrade('upgrade-original')
                    assert(responses[#responses].ok and writes==1 and reads==0)
                    assert(pending:GetData().lifecycle.facilities.scout==2)
                    assert_authority()
                """)

    def test_upgrade_recheck_off_preserves_intent_then_on_reconciles_once(self):
        self.lua.execute(r"""
            mode='PARTIAL_ACK';invoke_upgrade('upgrade-original')
            local recovery=coordinator._T.pendingWriteRecovery
            local frozen=copy(recovery.values)
            local timer=timers[#timers];assert(timer)
            _ResiliencePolicyLogic.IsEnabled=function(_,flag)return flag~='RESILIENCE_RECHECK_ENABLED'end
            _UtilLogic.ElapsedSeconds=100;timer()
            assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==recovery)
            for key,raw in pairs(frozen)do assert(recovery.values[key]==raw)end
            assert(coordinator:GetBlockedDomains().PendingJobs and manager.RequestReady and kicks==0)
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            coordinator:ScheduleWriteRecovery();timers[#timers]()
            assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
            assert_authority()
        """)

    def test_instructor_both_rpc_forms_reconcile_links_and_receipts_once(self):
        for releasing in (False, True):
            for failure in ("OK", "ERROR", "PARTIAL_ACK", "THROW_COMMITTED"):
                with self.subTest(releasing=releasing, failure=failure):
                    self.lua.globals().releasing, self.lua.globals().failure = releasing, failure
                    self.lua.execute(r"""
                        prepare_instructor(releasing);mode=failure
                        local resourcesBefore,inventoryBefore=resources.PayloadJson,inventory.PayloadJson
                        invoke_instructor('instructor-original',releasing)
                        assert(writes==1 and reads==0)
                        local expectedWrites=failure=='ERROR' and 2 or 1
                        if failure~='OK'then
                            assert(not responses[#responses].ok and responses[#responses].code=='SAVE_FAILED')
                            local recovery=coordinator._T.pendingWriteRecovery;assert(recovery)
                            mode='OK';_UtilLogic.ElapsedSeconds=100
                            coordinator:ResumeWriteRecovery(recovery.incidentId)
                            assert(coordinator._T.pendingWriteRecovery==nil and reads==1)
                        else assert(responses[#responses].ok)end
                        assert(writes==expectedWrites)
                        assert(resources.PayloadJson==resourcesBefore and inventory.PayloadJson==inventoryBefore)
                        assert_links(not releasing);assert_authority()
                        local before=payloads();invoke_instructor('instructor-original',releasing)
                        assert(responses[#responses].ok and writes==expectedWrites);assertUnchanged(before)
                        for _,values in ipairs(submitted)do
                            for key,raw in pairs(submitted[1])do assert(values[key]==raw,'instructor links were recalculated')end
                        end
                    """)

    def test_instructor_both_rpc_forms_restore_tentative_links_or_preserve_committed_links(self):
        for releasing in (False, True):
            for phase in ("PREWRITE", "COMMITTED_PROJECTION", "RESPONSE_THROW", "RESPONSE_DROP"):
                with self.subTest(releasing=releasing, phase=phase):
                    self.lua.globals().releasing, self.lua.globals().phase = releasing, phase
                    self.lua.execute(r"""
                        prepare_instructor(releasing)
                        local before=payloads()
                        local replace=pending.RestorePayload
                        local snapshot=manager.BuildClientSnapshotJson
                        local tentative=false
                        if phase=='PREWRITE'then
                            pending.RestorePayload=function(self,raw)
                                replace(self,raw);pending.RestorePayload=replace;tentative=true
                                assert(characters.PayloadJson~=before.Characters)
                                error('synthetic instructor link exception before storage')
                            end
                        elseif phase=='COMMITTED_PROJECTION'then
                            manager.BuildClientSnapshotJson=function()error('synthetic instructor snapshot exception')end
                        else responseFault=phase=='RESPONSE_THROW' and 'THROW' or 'DROP'end
                        invoke_instructor('instructor-original',releasing)
                        assert(#responses==0 and reads==0)
                        if phase=='PREWRITE'then
                            assert(tentative and writes==0);assertUnchanged(before);assert_links(releasing)
                        else assert(writes==1);assert_links(not releasing);assert_authority()end
                        assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
                        pending.RestorePayload=replace;manager.BuildClientSnapshotJson=snapshot;responseFault=nil
                        invoke_instructor('instructor-original',releasing)
                        assert(responses[#responses].ok and writes==1 and reads==0)
                        assert_links(not releasing);assert_authority()
                    """)

    def test_instructor_both_rpc_forms_pause_recheck_then_resume_original_links(self):
        for releasing in (False, True):
            self.lua.globals().releasing = releasing
            self.lua.execute(r"""
                prepare_instructor(releasing);mode='PARTIAL_ACK'
                invoke_instructor('instructor-original',releasing)
                local recovery=coordinator._T.pendingWriteRecovery
                local frozen=copy(recovery.values)
                local timer=timers[#timers];assert(timer)
                _ResiliencePolicyLogic.IsEnabled=function(_,flag)return flag~='RESILIENCE_RECHECK_ENABLED'end
                _UtilLogic.ElapsedSeconds=100;timer()
                assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==recovery)
                for key,raw in pairs(frozen)do assert(recovery.values[key]==raw)end
                assert(coordinator:GetBlockedDomains().Characters and manager.RequestReady and kicks==0)
                _ResiliencePolicyLogic.IsEnabled=function()return true end
                coordinator:ScheduleWriteRecovery();timers[#timers]()
                assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
                assert_links(not releasing);assert_authority()
            """)

    def test_scout_start_and_cancel_reconcile_original_cost_and_refund_once(self):
        for cancelling in (False, True):
            for failure in ("OK", "ERROR", "PARTIAL_ACK", "THROW_COMMITTED"):
                with self.subTest(cancelling=cancelling, failure=failure):
                    self.lua.globals().cancelling, self.lua.globals().failure = cancelling, failure
                    self.lua.execute(r"""
                        prepare_scout(cancelling);mode=failure
                        local charactersBefore,inventoryBefore=characters.PayloadJson,inventory.PayloadJson
                        invoke_scout('scout-original',cancelling)
                        assert(writes==1 and reads==0)
                        local expectedWrites=failure=='ERROR' and 2 or 1
                        if failure~='OK'then
                            assert(not responses[#responses].ok and responses[#responses].code=='SAVE_FAILED')
                            local recovery=coordinator._T.pendingWriteRecovery;assert(recovery)
                            mode='OK';_UtilLogic.ElapsedSeconds=100
                            coordinator:ResumeWriteRecovery(recovery.incidentId)
                            assert(coordinator._T.pendingWriteRecovery==nil and reads==1)
                        else assert(responses[#responses].ok)end
                        assert(writes==expectedWrites)
                        assert(characters.PayloadJson==charactersBefore and inventory.PayloadJson==inventoryBefore)
                        assert_scout(cancelling);assert_authority()
                        local before=payloads();invoke_scout('scout-original',cancelling)
                        assert(responses[#responses].ok and writes==expectedWrites);assertUnchanged(before)
                        for _,values in ipairs(submitted)do
                            for key,raw in pairs(submitted[1])do assert(values[key]==raw,'scout cost/refund was recalculated')end
                        end
                    """)

    def test_scout_start_and_cancel_restore_tentative_cost_or_preserve_confirmed_job(self):
        for cancelling in (False, True):
            for phase in ("PREWRITE", "COMMITTED_PROJECTION", "RESPONSE_THROW", "RESPONSE_DROP"):
                with self.subTest(cancelling=cancelling, phase=phase):
                    self.lua.globals().cancelling, self.lua.globals().phase = cancelling, phase
                    self.lua.execute(r"""
                        prepare_scout(cancelling)
                        local before=payloads()
                        local replace=pending.RestorePayload
                        local snapshot=manager.BuildClientSnapshotJson
                        local tentative=false
                        if phase=='PREWRITE'then
                            pending.RestorePayload=function(self,raw)
                                replace(self,raw);pending.RestorePayload=replace;tentative=true
                                assert(resources.PayloadJson~=before.Resources)
                                error('synthetic scout transition exception before storage')
                            end
                        elseif phase=='COMMITTED_PROJECTION'then
                            manager.BuildClientSnapshotJson=function()error('synthetic scout snapshot exception')end
                        else responseFault=phase=='RESPONSE_THROW' and 'THROW' or 'DROP'end
                        invoke_scout('scout-original',cancelling)
                        assert(#responses==0 and reads==0)
                        if phase=='PREWRITE'then
                            assert(tentative and writes==0);assertUnchanged(before)
                        else assert(writes==1);assert_scout(cancelling);assert_authority()end
                        assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
                        pending.RestorePayload=replace;manager.BuildClientSnapshotJson=snapshot;responseFault=nil
                        invoke_scout('scout-original',cancelling)
                        assert(responses[#responses].ok and writes==1 and reads==0)
                        assert_scout(cancelling);assert_authority()
                    """)

    def test_scout_start_and_cancel_pause_recheck_without_duplicate_allocation_or_refund(self):
        for cancelling in (False, True):
            self.lua.globals().cancelling = cancelling
            self.lua.execute(r"""
                prepare_scout(cancelling);mode='PARTIAL_ACK'
                invoke_scout('scout-original',cancelling)
                local recovery=coordinator._T.pendingWriteRecovery
                local frozen=copy(recovery.values)
                local timer=timers[#timers];assert(timer)
                _ResiliencePolicyLogic.IsEnabled=function(_,flag)return flag~='RESILIENCE_RECHECK_ENABLED'end
                _UtilLogic.ElapsedSeconds=100;timer()
                assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==recovery)
                for key,raw in pairs(frozen)do assert(recovery.values[key]==raw)end
                assert(coordinator:GetBlockedDomains().PendingJobs and manager.RequestReady and kicks==0)
                _ResiliencePolicyLogic.IsEnabled=function()return true end
                coordinator:ScheduleWriteRecovery();timers[#timers]()
                assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
                assert_scout(cancelling);assert_authority()
            """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
