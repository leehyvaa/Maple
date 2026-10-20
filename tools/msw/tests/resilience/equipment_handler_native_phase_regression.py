"""Actual refine RPC/application/UoW/coordinator under controlled native outcomes.

Reuses current CSV economic rules and actual inventory/resource methods.
Expanded JSON storage layout, native identity/permission/timer/transport and deterministic
random input are explicit ports. This is not a native MSW transaction test.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/economy"))
import engraving_refine_regression as refine_fixture


class EquipmentHandlerNativePhases(unittest.TestCase):
    def setUp(self):
        refine_fixture.EngravingRefineRegression.setUp(self)
        for name in (
            "PlayerSaveCoordinatorComponent", "PlayerDBManagerComponent",
            "PersistenceRecoverySupportLogic", "PersistenceRecoveryStepLogic",
            "PersistenceWriteRecoveryLogic", "LiveOpsJournalStorageLogic",
            "GameRequestBridgeCharacterLogic", "GameRequestBridgeSupportLogic",
            "OperatorRestrictionLogic",
        ):
            self.h.load_class(name)
        self.h.load_class("PersistenceCompositionLogic", {
            "InstallLoadIsolationPorts", "InstallResilienceRecoveryPorts"})
        self.lua.execute(r"""
            _PersistenceCompositionLogic:InstallLoadIsolationPorts()
            _PersistenceCompositionLogic:InstallResilienceRecoveryPorts()
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            _OperationalRequestApplicationLogic.IsRequestAllowed=function(_,operation)
                assert(operation==expectedOperation);return true end
            _OperatorRestrictionLogic.Check=function(_,profile,operation)
                assert(profile=='refine-native-profile' and operation==expectedOperation)
                return 'OK'
            end
            _UtcSchedulePolicyLogic.NowUtcMs=function()return 100000 end
            _UtilLogic.ElapsedSeconds=1
            DateTime={UtcNow={Elapsed=100000}}
            function isvalid(value)return type(value)=='table' and not value.destroyed end
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            timers={};kicks=0
            _TimerService={SetTimerOnce=function(_,callback,seconds)
                assert(seconds>=10);table.insert(timers,callback);return #timers end,
                SetTimerRepeat=function(_,callback,seconds)
                    assert(seconds>=30);return 1000 end,
                ClearTimer=function()end}
            owner.Id='refine-native-owner'
            owner.PlayerComponent={UserId='refine-native-user',ProfileCode='refine-native-profile'}
            _UserService={GetUserEntityByUserId=function(_,id)
                return id==owner.PlayerComponent.UserId and owner or nil end,
                KickUser=function()kicks=kicks+1 end}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Inventory','Resources','Characters'}end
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
            local oldFixture=fixture
            function prepare_native()
                _UtilLogic.ElapsedSeconds=1
                oldFixture()
                manager=setmetatable({_T={},Entity=owner,RequestReady=true,LoadComplete=true,
                    LoadSucceeded=true,IsLoading=false,BuildClientSnapshotJson=function()return '{}'end},
                    {__index=_PlayerDBManagerComponent})
                coordinator=setmetatable({_T={},Entity=owner,WriteInProgress=false,
                    OperationInProgress=false,Closing=false}, {__index=_PlayerSaveCoordinatorComponent})
                coordinator:Initialize()
                durable=payloads()
                expectedOperation='RequestApplyEngravingRefine'
                expectedKeys={Inventory=true,Resources=true,Characters=true}
                coordinator._T.accountLayout.physicalConfirmed=copy(durable)
                writes,reads=0,0;submitted={};responses={};mode='OK';responseFault=nil
                bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id)
                    assert(user==owner.PlayerComponent.UserId)
                    return manager.RequestReady and 'OK' or 'LOAD_NOT_READY'
                end}
                bridge.SendLegacyResult=function(_,operation,ok,code,message,raw,version,user)
                    assert(user==owner.PlayerComponent.UserId)
                    table.insert(responses,{operation=operation,ok=ok,code=code,raw=raw})
                end
                bridge.SendApplicationResult=function(_,operation,result,user)
                    assert(user==owner.PlayerComponent.UserId)
                    if responseFault=='THROW'then error('synthetic response failed after application')end
                    if responseFault=='DROP'then return end
                    table.insert(responses,result)
                end
                bridge.FinalizeObservedResult=function(_,ok)lastObserved=ok end
                _GameRequestBridgeSupportLogic._T={}
                _GameRequestBridgeSupportLogic.AdmitRequest=function()return true end
                senderUserId=owner.PlayerComponent.UserId
            end
            local oldGet=owner.GetComponent
            owner.GetComponent=function(entity,name)
                if name=='script.GameRequestBridgeComponent'then return bridge end
                return oldGet(entity,name)
            end
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile==owner.PlayerComponent.ProfileCode)
                return {
                    TransactSetByInfoAndWait=function(_,tagged)
                        local values,infos={},{}
                        for info,raw in pairs(tagged)do
                            values[info.Key]=raw;table.insert(infos,info)
                        end
                        writes=writes+1;table.insert(submitted,values)
                        for _,key in ipairs({'Inventory','Resources','Characters'})do
                            assert((values[key]~=nil)==(expectedKeys[key]==true),key)
                        end
                        if mode=='ERROR'then return 1000001,{} end
                        if mode=='THROW_BEFORE'then error('synthetic native unknown')end
                        for key,raw in pairs(values)do durable[key]=raw end
                        if mode=='ERROR_COMMITTED'then return 1000001,{} end
                        if mode=='PARTIAL_ACK'then return 0,{infos[1]} end
                        if mode=='EMPTY_ACK'then return 0,{} end
                        if mode=='THROW_COMMITTED'then error('synthetic committed native exception')end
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
            function invoke_refine(action,version)
                _GameRequestBridgeCharacterLogic:RequestApplyEngravingRefine(
                    bridge,'blade',1,false,version or 7,action)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            function assert_once()
                assert(resources:GetData().gold<50000)
                assert(inventory:GetData().stackables.engraving_refine_stone==2)
                assert(rolls==1 and kicks==0 and manager.RequestReady)
                for key,raw in pairs(payloads())do assert(durable[key]==raw,key)end
            end
            prepare_native()
        """)

    def install_mastery(self):
        self.h.load_class("SkillEquipmentApplicationLogic", {"UseMasteryItem", "UseMasteryStones"})
        self.h.load_class("PlayerInventoryComponent", {"UseMasteryItem", "MasterySpendFingerprint"})
        self.h.load_class("SkillMasteryProgressPolicyLogic")
        self.h.load_class("SkillLoadoutPolicyLogic", {"SlotIndex"})
        self.h.load_class("SkillGrowthRuleCatalogLogic")
        self.h.load_class("ItemUseCatalogLogic")
        rows = refine_fixture.catalog_rows("SkillMasteryRuleData.csv")
        self.lua.globals().masteryData = self.lua.table_from({
            "GetRowCount": lambda _: len(rows),
            "GetCell": lambda _, index, key: rows[index - 1].get(key, "")})
        uses = refine_fixture.catalog_rows("ItemUseData.csv")
        self.lua.globals().itemUseData = self.lua.table_from({
            "GetRowCount": lambda _: len(uses),
            "GetCell": lambda _, index, key: uses[index - 1].get(key, "")})
        self.lua.execute(r"""
            local parsed=_SkillGrowthRuleCatalogLogic:ParseSkillMasteryRuleData(
                masteryData,_SkillGrowthRuleCatalogLogic.SystemRules)
            assert(parsed and parsed.masteryLevels)
            _SkillGrowthRuleCatalogLogic.MasteryLevels=parsed.masteryLevels
            local get=_GameDataRepositoryLogic.GetTable
            _GameDataRepositoryLogic.GetTable=function(self,name)
                if name=='ItemUseData'then return itemUseData end
                return get(self,name)
            end
            assert(_ItemUseCatalogLogic:EnsureLoaded())
            function prepare_mastery(legacy)
                prepare_native()
                expectedOperation=legacy and 'RequestUseMasteryStones' or 'RequestUseMasteryItem'
                expectedKeys={Inventory=true,Characters=true}
                local data=characters:CreateWorkingCopy()
                local ch=data.characters[1]
                ch.skillSlots={slot1='skill-one',slot3='skill-three'}
                ch.skillSlotMetadata={
                    slot1={skillId='skill-one',masteryLevel=1,masteryExp=0},
                    slot3={skillId='skill-three',masteryLevel=3,masteryExp=10}}
                characters:ReplaceData(data)
                local inv=inventory:CreateWorkingCopy();inv.stackables.mastery_stone=8;inventory:ReplaceData(inv)
                durable=payloads()
                coordinator._T.accountLayout.physicalConfirmed=copy(durable)
            end
            function invoke_mastery(action,secondVersion,legacy,secondCount)
                local spends={{slot='slot1',count=1,expectedSkillId='skill-one',expectedCharacterVersion=4},
                    {slot='slot3',count=secondCount or 2,expectedSkillId='skill-three',expectedCharacterVersion=secondVersion or 4}}
                if legacy then
                    _GameRequestBridgeCharacterLogic:RequestUseMasteryStones(bridge,'hero',spends,7,action)
                else
                    _GameRequestBridgeCharacterLogic:RequestUseMasteryItem(bridge,'hero','mastery_stone',spends,7,action)
                end
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues)==nil)
            end
            function assert_mastery_once()
                local ch=characters:GetData().characters[1]
                assert(inventory:GetData().stackables.mastery_stone==5)
                assert(ch.skillSlotMetadata.slot1.masteryLevel==2 and ch.skillSlotMetadata.slot1.masteryExp==0)
                assert(ch.skillSlotMetadata.slot3.masteryLevel==3 and ch.skillSlotMetadata.slot3.masteryExp==210)
                assert(rolls==0 and kicks==0 and manager.RequestReady)
                for key,raw in pairs(payloads())do assert(durable[key]==raw,key)end
            end
        """)

    def test_mastery_both_rpc_forms_reject_stale_second_row_before_any_debit(self):
        self.install_mastery()
        for legacy in (False, True):
            self.lua.globals().legacy = legacy
            self.lua.execute(r"""
                prepare_mastery(legacy)
                local before=payloads()
                invoke_mastery('mastery-original',3,legacy)
                assert(not responses[#responses].ok and responses[#responses].code=='VERSION_CONFLICT')
                assert(writes==0 and reads==0);assertPayloads(before)
                assert(next(coordinator:GetBlockedDomains())==nil and manager.RequestReady and kicks==0)
            """)

    def test_mastery_both_rpc_forms_reconcile_original_batch_and_reject_changed_replay(self):
        self.install_mastery()
        for legacy in (False, True):
            for failure in ("OK", "ERROR", "PARTIAL_ACK", "THROW_COMMITTED"):
                with self.subTest(legacy=legacy, failure=failure):
                    self.lua.globals().legacy, self.lua.globals().failure = legacy, failure
                    self.lua.execute(r"""
                        prepare_mastery(legacy);mode=failure
                        local resourcesBefore=resources.PayloadJson
                        invoke_mastery('mastery-original',4,legacy)
                        assert(writes==1 and reads==0 and rolls==0)
                        local expectedWrites=failure=='ERROR' and 2 or 1
                        if failure~='OK'then
                            assert(not responses[#responses].ok and responses[#responses].code=='SAVE_FAILED')
                            local pending=coordinator._T.pendingWriteRecovery
                            assert(pending and pending.reason=='MASTERY_STONE_USE')
                            mode='OK';_UtilLogic.ElapsedSeconds=100
                            coordinator:ResumeWriteRecovery(pending.incidentId)
                            assert(coordinator._T.pendingWriteRecovery==nil and reads==1)
                        else assert(responses[#responses].ok)end
                        assert(writes==expectedWrites and resources.PayloadJson==resourcesBefore)
                        assert_mastery_once()
                        local before=payloads()
                        invoke_mastery('mastery-original',4,legacy)
                        assert(responses[#responses].ok and writes==expectedWrites)
                        assertPayloads(before)
                        invoke_mastery('mastery-original',4,legacy,1)
                        assert(responses[#responses].code=='REQUEST_CONFLICT' and writes==expectedWrites)
                        assertPayloads(before)
                        for _,values in ipairs(submitted)do
                            for key,raw in pairs(submitted[1])do assert(values[key]==raw)end
                        end
                    """)

    def test_mastery_both_rpc_forms_restore_partial_plan_and_keep_postcommit_authority(self):
        self.install_mastery()
        for legacy in (False, True):
            for phase in ("PREWRITE", "COMMITTED_PROJECTION", "RESPONSE_THROW", "RESPONSE_DROP"):
                with self.subTest(legacy=legacy, phase=phase):
                    self.lua.globals().legacy, self.lua.globals().phase = legacy, phase
                    self.lua.execute(r"""
                        prepare_mastery(legacy)
                        local before=payloads()
                        local apply=_SkillMasteryProgressPolicyLogic.ApplySlotMastery
                        local snapshot=manager.BuildClientSnapshotJson
                        local appliedSlots=0
                        if phase=='PREWRITE'then
                            _SkillMasteryProgressPolicyLogic.ApplySlotMastery=function(self,ch,slot,amount)
                                if slot=='slot3'then error('synthetic second mastery slot exception')end
                                appliedSlots=appliedSlots+1
                                return apply(self,ch,slot,amount)
                            end
                        elseif phase=='COMMITTED_PROJECTION'then
                            manager.BuildClientSnapshotJson=function()error('synthetic mastery snapshot exception')end
                        else responseFault=phase=='RESPONSE_THROW' and 'THROW' or 'DROP' end
                        invoke_mastery('mastery-original',4,legacy)
                        assert(#responses==0 and reads==0 and rolls==0)
                        if phase=='PREWRITE'then
                            assert(appliedSlots==1 and writes==0);assertPayloads(before)
                        else assert(writes==1);assert_mastery_once()end
                        assert(next(coordinator:GetBlockedDomains())==nil and coordinator._T.pendingWriteRecovery==nil)
                        _SkillMasteryProgressPolicyLogic.ApplySlotMastery=apply
                        manager.BuildClientSnapshotJson=snapshot;responseFault=nil
                        invoke_mastery('mastery-original',4,legacy)
                        assert(responses[#responses].ok and writes==1 and reads==0)
                        assert_mastery_once()
                    """)

    def test_mastery_both_rpc_forms_pause_recheck_without_losing_the_frozen_batch(self):
        self.install_mastery()
        for legacy in (False, True):
            self.lua.globals().legacy = legacy
            self.lua.execute(r"""
                _ResiliencePolicyLogic.IsEnabled=function()return true end
                prepare_mastery(legacy);mode='PARTIAL_ACK'
                invoke_mastery('mastery-original',4,legacy)
                local pending=coordinator._T.pendingWriteRecovery
                local timer=timers[#timers]
                assert(pending and timer and writes==1 and reads==0)
                local frozen=copy(pending.values)
                _ResiliencePolicyLogic.IsEnabled=function(_,flag)return flag~='RESILIENCE_RECHECK_ENABLED' end
                _UtilLogic.ElapsedSeconds=100;timer()
                assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==pending)
                for key,raw in pairs(frozen)do assert(pending.values[key]==raw)end
                assert(coordinator:GetBlockedDomains().Inventory and manager.RequestReady and kicks==0)
                _ResiliencePolicyLogic.IsEnabled=function()return true end
                coordinator:ScheduleWriteRecovery();timers[#timers]()
                assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
                assert_mastery_once()
            """)

    def test_refine_normal_native_commit_and_duplicate_keep_one_draw_one_debit(self):
        self.lua.execute(r"""
            invoke_refine('refine-original')
            assert(#responses==1 and responses[1].ok,writes..':'..tostring(responses[1] and responses[1].code))
            assert(writes==1 and reads==0);assert_once()
            local before=payloads()
            invoke_refine('refine-original')
            assert(responses[#responses].ok and writes==1 and reads==0)
            assertPayloads(before);assert_once()
        """)

    def test_refine_prewrite_exception_restores_prior_dirty_progress_without_native_calls(self):
        self.lua.execute(r"""
            local data=resources:CreateWorkingCopy();data.gold=50007;resources:ReplaceData(data)
            coordinator:MarkDomainDirty('Resources')
            local generation=coordinator.DomainGenerations.Resources
            local acknowledged=coordinator.SavedDomainGenerations.Resources
            local before=payloads()
            local original=_SkillEconomyCatalogLogic.RollEngravingTier
            _SkillEconomyCatalogLogic.RollEngravingTier=function()error('synthetic roll exception after debit')end
            invoke_refine('refine-original')
            _SkillEconomyCatalogLogic.RollEngravingTier=original
            assert(#responses==0 and writes==0 and reads==0 and rolls==0)
            assertPayloads(before)
            assert(resources:GetData().gold==50007 and durable.Resources~=resources.PayloadJson)
            assert(coordinator.DomainGenerations.Resources==generation
                and coordinator.SavedDomainGenerations.Resources==acknowledged)
            assert(next(coordinator:GetBlockedDomains())==nil and manager.RequestReady and kicks==0)
        """)

    def test_refine_native_uncertainty_reconciles_exact_payloads_without_reroll(self):
        for mode in ("ERROR", "ERROR_COMMITTED", "PARTIAL_ACK", "EMPTY_ACK", "THROW_COMMITTED"):
            with self.subTest(mode=mode):
                self.lua.execute("prepare_native()")
                self.lua.globals().mode = mode
                self.lua.execute(r"""
                    invoke_refine('refine-original')
                    assert(not responses[#responses].ok and responses[#responses].code=='SAVE_FAILED')
                    assert(writes==1 and reads==0 and rolls==1 and manager.RequestReady)
                    local pending=coordinator._T.pendingWriteRecovery
                    assert(pending and pending.reason=='ENGRAVING_REFINE')
                    local before=payloads()
                    invoke_refine('different-request')
                    assert(responses[#responses].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
                    assert(writes==1 and rolls==1);assertPayloads(before)
                    local expectedWrites=mode=='ERROR' and 2 or 1
                    mode='OK';_UtilLogic.ElapsedSeconds=100
                    coordinator:ResumeWriteRecovery(pending.incidentId)
                    assert(coordinator._T.pendingWriteRecovery==nil)
                    assert(writes==expectedWrites and reads==1 and rolls==1)
                    assert(next(coordinator:GetBlockedDomains())==nil)
                    for _,values in ipairs(submitted)do
                        for key,raw in pairs(submitted[1])do assert(values[key]==raw,'native replay was recomputed')end
                    end
                    assert_once()
                    before=payloads();invoke_refine('refine-original')
                    assert(responses[#responses].ok and writes==expectedWrites and rolls==1)
                    assertPayloads(before)
                """)

    def test_refine_native_exception_before_commit_never_replays_until_late_value_proof(self):
        self.lua.execute(r"""
            mode='THROW_BEFORE';invoke_refine('refine-original')
            local pending=coordinator._T.pendingWriteRecovery
            assert(pending and writes==1 and rolls==1)
            mode='OK';_UtilLogic.ElapsedSeconds=100
            coordinator:ResumeWriteRecovery(pending.incidentId)
            assert(coordinator._T.pendingWriteRecovery==pending and writes==1 and reads==1)
            for key,raw in pairs(submitted[1])do durable[key]=raw end
            _UtilLogic.ElapsedSeconds=1000;coordinator:ResumeWriteRecovery(pending.incidentId)
            assert(coordinator._T.pendingWriteRecovery==nil and writes==1 and reads==2)
            assert_once()
        """)

    def test_refine_postcommit_response_exception_keeps_confirmed_value_and_receipt(self):
        for failure in ("THROW", "DROP"):
            with self.subTest(failure=failure):
                self.lua.execute("prepare_native()")
                self.lua.globals().responseFault = failure
                self.lua.execute(r"""
                    invoke_refine('refine-original')
                    assert(#responses==0 and writes==1 and reads==0 and rolls==1)
                    assert(coordinator._T.pendingWriteRecovery==nil)
                    assert(next(coordinator:GetBlockedDomains())==nil);assert_once()
                    responseFault=nil
                    local before=payloads();invoke_refine('refine-original')
                    assert(responses[#responses].ok and writes==1 and reads==0 and rolls==1)
                    assertPayloads(before)
                """)

    def test_refine_committed_projection_exception_keeps_authority_and_duplicate_is_free(self):
        self.lua.execute(r"""
            local original=manager.BuildClientSnapshotJson
            manager.BuildClientSnapshotJson=function()error('synthetic committed projection exception')end
            invoke_refine('refine-original')
            assert(#responses==0 and writes==1 and reads==0 and rolls==1)
            assert(coordinator._T.pendingWriteRecovery==nil and next(coordinator:GetBlockedDomains())==nil)
            assert_once()
            manager.BuildClientSnapshotJson=original
            local before=payloads();invoke_refine('refine-original')
            assert(responses[#responses].ok and writes==1 and reads==0 and rolls==1)
            assertPayloads(before)
        """)

    def test_refine_recheck_switch_off_holds_original_intent_then_on_resumes_once(self):
        self.lua.execute(r"""
            mode='PARTIAL_ACK';invoke_refine('refine-original')
            local pending=coordinator._T.pendingWriteRecovery
            local timer=timers[#timers]
            assert(pending and timer and writes==1 and reads==0)
            local frozen=copy(pending.values)
            _ResiliencePolicyLogic.IsEnabled=function(_,flag)return flag~='RESILIENCE_RECHECK_ENABLED' end
            _UtilLogic.ElapsedSeconds=100;timer()
            assert(reads==0 and writes==1 and coordinator._T.pendingWriteRecovery==pending)
            for key,raw in pairs(frozen)do assert(pending.values[key]==raw)end
            assert(coordinator:GetBlockedDomains().Inventory and manager.RequestReady and kicks==0)
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            coordinator:ScheduleWriteRecovery()
            timers[#timers]()
            assert(reads==1 and writes==1 and coordinator._T.pendingWriteRecovery==nil)
            assert_once()
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
