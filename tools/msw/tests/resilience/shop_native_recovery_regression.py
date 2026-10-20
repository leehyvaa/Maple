"""Shop RPC -> real application/domain/UoW/coordinator/write pipeline/recovery.

The released CASH_ROSTER_SLOT product and its actual debit/right arithmetic run.
Engine IO/timer, serialization collection, wallet flush preparation and response
presentation are explicit host ports. Native tagged transaction strings, journal,
ACK sets and confirmation reads are retained and counted; no live storage access.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import shop_handler_phase_regression as shop_ports


class ShopNativeRecovery(unittest.TestCase):
    def setUp(self):
        shop_ports.ShopHandlerPhases.setUp(self)
        for name in ('PlayerSaveCoordinatorComponent', 'PersistenceWriteRecoveryLogic',
                     'PersistenceRecoveryStepLogic', 'LiveOpsJournalStorageLogic',
                     'OperatorOperationReceiptLogic'):
            self.h.load_class(name)
        self.h.load_class('PlayerDBManagerComponent', {
            'HoldUnconfirmedWrite', 'ResumeConfirmedWriteRecovery', 'CapturePersistenceFailure',
            'BlockUnsafeSaves', 'HandleTerminalLoadFailure'})
        self.lua.execute('''
            coordinator=_PlayerSaveCoordinatorComponent
            coordinator.Entity=owner;coordinator._T={};components['script.PlayerSaveCoordinatorComponent']=coordinator
            manager.Entity=owner;manager._T={};manager.BlockUnsafeSaves=nil
            manager.CapturePersistenceFailure=nil;manager.UnsafeSession=false
            manager.AutosaveTimerId=0;manager.TerminalNoticeTimerId=0
            setmetatable(manager,{__index=_PlayerDBManagerComponent})
            manager.EnsureAutosaveTimer=function()end
            flags={};_ResiliencePolicyLogic.IsEnabled=function(_,id)return flags[id]~=false end
            _ResilienceRequestDomainPolicyLogic={DomainsForOperation=function(_,reason)
                return {known=true,reads={'Resources','Characters','Inventory'},writes={'Resources','Characters','Inventory'}}end}
            _PersistenceIncidentLogic={Begin=function()return 'synthetic-shop-incident'end,Notify=function()end,Record=function()end}
            _PersistenceDomainRegistryLogic.GetStorageKeys=function()return {'Resources','Characters','Inventory','PendingJobs'}end
            _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
                assert(entity==owner);local values={}
                for _,key in ipairs(keys)do
                    values[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson
                end
                return {ok=true,values=values}
            end
            _PersistenceDomainRegistryLogic.DecodePayloads=function(_,values,keys)
                local decoded={};for _,key in ipairs(keys)do
                    if values[key]~=nil then assert(type(_HttpService:JSONDecode(values[key]))=='table')end
                    decoded[key]=values[key]
                end
                return {ok=true,values=decoded}
            end
            resources.PrepareForPersistence=function()end -- Flush/catalog normalization boundary, not purchase arithmetic.
            manager.MarkDomainsDirty=function(_,keys)coordinator:MarkDomainsDirty(keys)end
            manager.SaveDomainsAtomicAndWait=function(_,keys,reason)return coordinator:SaveAtomicKeysAndWait(keys,reason)end
            writes=0;reads=0;getKeys=0;getBytes=0;setBytes=0;setCredits=0;getCredits=0
            stored={};submissions={};nativeMode='ACK';commitNative=true;confirmCode=0
            for _,key in ipairs(_PersistenceDomainRegistryLogic:GetStorageKeys())do
                stored[key]=components[_PersistenceDomainRegistryLogic:GetDescriptor(key).componentType].PayloadJson
            end
            storage={}
            DataStorageKeyInfo=function(key,version,tag)return {Key=key,Version=version,Tag=tag}end
            storage.TransactSetByInfoAndWait=function(_,tagged)
                writes=writes+1;local values,infos={},{}
                for info,raw in pairs(tagged)do
                    values[info.Key]=raw;table.insert(infos,info)
                    setBytes=setBytes+#raw;setCredits=setCredits+2*math.max(1,math.ceil(#raw/4000))
                    if commitNative then stored[info.Key]=raw end
                end
                table.insert(submissions,values)
                if nativeMode=='THROW'then error('synthetic native lost response')end
                if nativeMode=='PARTIAL_ACK'then return 0,{{Key='Resources'}}end
                if nativeMode~='ACK'then return tonumber(nativeMode),{}end
                return 0,infos
            end
            storage.TransactSetAndWait=function(_,values)
                local tagged={};for key,raw in pairs(values)do tagged[DataStorageKeyInfo(key,'','')]=raw end
                return storage:TransactSetByInfoAndWait(tagged)
            end
            storage.BatchSetAndWait=function()error('SHOP_MULTI_DOMAIN_MUST_BE_ATOMIC')end
            storage.BatchGetAndWait=function(_,keys)
                reads=reads+1;getKeys=getKeys+#keys;local rows={}
                for _,key in ipairs(keys)do
                    local raw=stored[key];getBytes=getBytes+#(raw or '')
                    getCredits=getCredits+math.max(1,math.ceil(#(raw or '')/4000))
                    if raw~=nil then table.insert(rows,{KeyInfo={Key=key,Version='known'},Value=raw})end
                end
                if confirmCode~=0 then return confirmCode,nil end
                return 0,{IsLastPage=true,GetCurrentPageDatas=function()return rows end}
            end
            _DataStorageService={GetUserDataStorage=function(_,profile)
                assert(profile==owner.PlayerComponent.ProfileCode);return storage end}
            _TimerService={SetTimerOnce=function(_,callback,delay)scheduled={callback=callback,delay=delay};return 1 end,
                ClearTimer=function()end}
            wait=function(seconds)_UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds end
            coordinator._T.accountLayout={bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)}
            coordinator:Initialize()
            local older=inventory:CreateWorkingCopy();older.priorDeferredProgress=true;inventory:ReplaceData(older)
            coordinator.DomainGenerations.Inventory=9;coordinator.SavedDomainGenerations.Inventory=4
            originalIndependent=inventory.PayloadJson
            function tick()
                local recovery=coordinator._T.pendingWriteRecovery;assert(recovery~=nil)
                _UtilLogic.ElapsedSeconds=recovery.nextCheckAt;recovery.rounds=recovery.rounds+1
                coordinator:ResumeWriteRecovery(recovery.incidentId)
            end
            function assert_original_progress()
                assert(inventory.PayloadJson==originalIndependent)
                assert(coordinator.DomainGenerations.Inventory==9 and coordinator.SavedDomainGenerations.Inventory==4)
                assert(manager.RequestReady and manager.LoadComplete and manager.LoadSucceeded and not manager.UnsafeSession)
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
            end
            function assert_shop_once()
                assert(resources:GetData().wallet.dimension_crystal==15 and capacity()==16)
                assert(stored.Resources==resources.PayloadJson and stored.Characters==characters.PayloadJson)
                assert(coordinator._T.pendingWriteRecovery==nil);assert_original_progress()
            end
        ''')

    def tearDown(self):
        shop_ports.ShopHandlerPhases.tearDown(self)

    def test_normal_rpc_uses_one_native_atomic_transaction_and_no_confirmation_read(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');invoke_purchase(id)
            assert(responses[#responses].ok and writes==1 and reads==0);assert_shop_once()
            local count=0;for key in pairs(submissions[1])do count=count+1 end
            assert(count==3 and submissions[1].Resources and submissions[1].Characters)
            assert(setCredits==6 and setBytes>0)
            invoke_purchase(id);assert(writes==1 and reads==0);assert_shop_once()
        ''')

    def test_unknown_committed_rpc_blocks_same_id_until_one_read_proves_original_transaction(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');local before=resources.PayloadJson
            nativeMode='1000001';invoke_purchase(id)
            assert(not responses[#responses].ok and writes==1 and reads==0)
            local frozen=coordinator._T.pendingWriteRecovery;assert(frozen~=nil)
            assert(resources.PayloadJson==before and capacity()==15)
            assert(not coordinator:CanWriteDomains({'Resources','Characters'}) and coordinator:CanWriteDomains({'PendingJobs'}))
            for i=1,3 do invoke_purchase(id);assert(writes==1 and reads==0 and coordinator._T.pendingWriteRecovery==frozen)end
            nativeMode='ACK';tick();assert_shop_once()
            assert(writes==1 and reads==1 and getKeys==3 and getCredits==3)
            invoke_purchase(id);assert(writes==1 and reads==1);assert_shop_once()
        ''')

    def test_known_uncommitted_rpc_reuses_frozen_prices_ids_and_strings(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='1000001';commitNative=false
            invoke_purchase(id);assert(writes==1 and reads==0)
            rosterProduct.price=999;nativeMode='ACK';commitNative=true
            tick();assert_shop_once();assert(writes==2 and reads==1)
            for key,raw in pairs(submissions[1])do assert(submissions[2][key]==raw)end
            assert(setCredits==12)
        ''')

    def test_incomplete_atomic_ack_requires_full_proof_before_publishing_success(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='PARTIAL_ACK';invoke_purchase(id)
            assert(not responses[#responses].ok and writes==1 and reads==0)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            nativeMode='ACK';tick();assert_shop_once();assert(writes==1 and reads==1)
            invoke_purchase(id);assert(writes==1 and reads==1);assert_shop_once()
        ''')

    def test_native_exception_waits_for_late_original_commit_without_blind_replay(self):
        self.lua.execute('''
            local id=newPurchaseId('native-original');nativeMode='THROW';commitNative=false
            invoke_purchase(id);assert(writes==1 and reads==0)
            for i=1,3 do tick();assert(writes==1 and coordinator._T.pendingWriteRecovery~=nil)end
            for key,raw in pairs(submissions[1])do stored[key]=raw end
            tick();assert_shop_once();assert(writes==1)
        ''')

    def test_recovery_switches_off_preserve_pending_then_on_confirms_without_new_purchase(self):
        self.lua.execute('''
            flags.RESILIENCE_RECHECK_ENABLED=false;flags.RESILIENCE_ROLLFORWARD_ENABLED=false
            flags.RESILIENCE_LIVE_RELOAD_ENABLED=false
            nativeMode='1000001';local id=newPurchaseId('native-original');invoke_purchase(id)
            local original=coordinator._T.pendingWriteRecovery
            assert(writes==1 and reads==0 and original~=nil)
            coordinator:OnUpdate(10);assert(scheduled==nil and reads==0)
            flags.RESILIENCE_RECHECK_ENABLED=true;tick()
            assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==original)
            flags.RESILIENCE_ROLLFORWARD_ENABLED=true;flags.RESILIENCE_LIVE_RELOAD_ENABLED=true
            tick();assert_shop_once();assert(writes==1 and reads==1)
        ''')

    def test_confirmed_native_write_survives_reply_exception_with_no_second_charge(self):
        self.lua.execute('''
            expectedErrorCount=1;replyFault='THROW'
            local id=newPurchaseId('native-original');invoke_purchase(id)
            assert(writes==1 and reads==0 and completed[#completed]==false);assert_shop_once()
            replyFault=nil;invoke_purchase(id)
            assert(writes==1 and reads==0 and responses[#responses].ok);assert_shop_once()
        ''')

    def test_failed_confirmation_read_never_means_the_original_purchase_was_not_committed(self):
        self.lua.execute('''
            nativeMode='1000001';invoke_purchase(newPurchaseId('native-original'))
            local original=coordinator._T.pendingWriteRecovery;confirmCode=1000006
            tick();assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==original)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert_original_progress()
            confirmCode=0;tick();assert_shop_once();assert(writes==1 and reads==2)
        ''')

    def test_closing_owner_keeps_original_pending_proof_without_background_io(self):
        self.lua.execute('''
            nativeMode='1000001';invoke_purchase(newPurchaseId('native-original'))
            local original=coordinator._T.pendingWriteRecovery;coordinator.Closing=true
            tick();assert(writes==1 and reads==0 and coordinator._T.pendingWriteRecovery==original)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert_original_progress()
        ''')

    def test_application_prewrite_exception_restores_request_and_keeps_older_dirty_inventory(self):
        self.lua.execute('''
            expectedErrorCount=1
            _CommerceEntitlementDomainLogic.FindShopProduct=function()error('synthetic product lookup exception')end
            invoke_purchase(newPurchaseId('native-original'))
            assert(writes==0 and reads==0 and #reports==1 and completed[#completed]==false)
            assert(capacity()==15 and resources:GetData().wallet.dimension_crystal==20)
            assert(coordinator._T.pendingWriteRecovery==nil);assert_original_progress()
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
