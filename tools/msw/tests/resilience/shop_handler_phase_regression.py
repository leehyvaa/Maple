"""Actual shop RPC/dispatch/account queue/application/UoW composition.

Uses the existing roster product fixture and explicit atomic-save outcome port.
This proves prewrite/post-application/response behavior for CASH_ROSTER_SLOT and
read-only projection, not native UNKNOWN/partial ACK or every shop product kind.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.lifecycle import roster_expansion_scout_claim_regression as roster_fixture


class ShopHandlerPhases(unittest.TestCase):
    def setUp(self):
        roster_fixture.RosterExpansionScoutClaimRegression.setUp(self)
        self.h.load_class('PlayerSaveCoordinatorComponent', {
            'RunAccountOperation', 'CaptureRequestState', 'RestoreFailedRequest',
            'GetBlockedDomains', 'NoteRequestException', 'RecordRequestCompletion', 'IsRequestSuppressed'})
        self.lua.execute('''
            rosterFixture(20);_UtilLogic.ElapsedSeconds=1;expectedErrorCount=0
            owner.Id='shop-evidence';manager._T={};manager.RequestReady=true
            coordinator.Entity=owner;coordinator.Closing=false;coordinator.OperationInProgress=false
            setmetatable(coordinator,{__index=_PlayerSaveCoordinatorComponent})
            coordinator.DomainGenerations={Resources=7,Characters=6,Inventory=5,PendingJobs=4}
            coordinator.SavedDomainGenerations={Resources=3,Characters=2,Inventory=1,PendingJobs=0}
            coordinator.GetStorageKeys=function()return {'Resources','Characters','Inventory','PendingJobs'}end
            _PersistenceDomainRegistryLogic.GetDescriptor=function(_,key)
                local names={Resources='script.PlayerResourceComponent',Characters='script.CharacterDataComponent',
                    Inventory='script.PlayerInventoryComponent',PendingJobs='script.PendingJobComponent'}
                return {componentType=names[key],maxBytes=200000,warnBytes=100000}
            end
            _PersistenceDomainRegistryLogic.IsOperationUnavailable=function()return domainBlocked end
            _OperationalRequestApplicationLogic.IsRequestAllowed=function()return featureEnabled end
            _OperatorRestrictionLogic={Check=function()return restriction end}
            _ResiliencePolicyLogic=_ResiliencePolicyLogic or {} -- Released a23 has no resilience flags.
            _ResiliencePolicyLogic.IsEnabled=function()return recoveryEnabled end
            _PersistenceRuntimePolicyCatalogLogic.GetRequestRateLimitSpec=function()return {maxCalls=100,refillPerSecond=100}end
            _PersistenceRuntimePolicyCatalogLogic.GetClientLoadPollPolicy=function()return {}end
            _DataStorageService=setmetatable({},{__index=function()error('NATIVE_IO_OUTSIDE_ATOMIC_PORT')end})
            _UserService.GetUserEntityByUserId=function(_,user)return user=='test-user' and owner or nil end
            _ResilienceReportLogic={RecordCounter=function()end,ObserveResponse=function()end,
                Record=function(_,entity,event)table.insert(reports,event)end}
            domainBlocked=false;featureEnabled=true;restriction='OK';recoveryEnabled=true;reports={};blockedCalls=0
            manager.CapturePersistenceFailure=function()end
            manager.BlockUnsafeSaves=function()blockedCalls=blockedCalls+1 end
            bridge={Entity=owner,_T={},ValidateCaller=function(_,user,id)
                assert(user=='test-user' and type(id)=='string');return 'OK'end}
            components['script.GameRequestBridgeComponent']=bridge
            responses={};completed={};senderUserId='test-user'
            bridge.FinalizeObservedResult=function(_,ok)table.insert(completed,ok)end
            bridge.SendLegacyResult=function(_,operation,ok,code)
                table.insert(responses,{operation=operation,ok=ok,code=code})end
            bridge.SendApplicationResult=function(_,operation,result,user)
                assert(user=='test-user')
                if replyFault=='THROW'then error('synthetic post-application reply fault')end
                if replyDelay then _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+replyDelay end
                if replyFault~='DROP'then table.insert(responses,{operation=operation,result=result,ok=result.ok,code=result.code})end
            end
            function invoke_shop(id)
                _GameRequestBridgeSeasonLogic:RequestGetShop(bridge,id or 'shop-read-001')
            end
            function invoke_purchase(id,quantity)
                _GameRequestBridgeSeasonLogic:RequestPurchaseShopProduct(bridge,rosterProduct.productId,quantity or 1,id)
            end
            function assert_queue_clean()
                assert(not coordinator.OperationInProgress and not coordinator.WriteInProgress)
                assert(next(_GameRequestBridgeSupportLogic._T.requestQueues or {})==nil)
                assert(bridge._T.authorizedRequestId=='' and bridge._T.activeOperation=='')
                assert(manager.RequestReady and manager.LoadSucceeded and blockedCalls==0)
            end
        ''')

    def tearDown(self):
        logs = list(self.lua.globals().security_error_logs.values())
        self.assertEqual(int(self.lua.globals().expectedErrorCount), len(logs))
        self.assertTrue(all(message == 'DE-PERSIST ACCOUNT_OPERATION_EXCEPTION reason=RequestPurchaseShopProduct errorType=string'
                            for message in logs), logs)

    def test_repeated_exception_suppression_is_a_bounded_cool_down_not_a_session_lock(self):
        self.lua.execute('''
            for i=1,3 do coordinator:NoteRequestException('PurchaseShop') end
            assert(coordinator:IsRequestSuppressed('PurchaseShop') and not coordinator:IsRequestSuppressed('GetShop'))
            local reported=0;for _,r in ipairs(reports)do if r.code=='REQUEST_FAILURE_SUPPRESSED' then reported=reported+1 end end
            assert(reported==1)
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+59.9
            assert(coordinator:IsRequestSuppressed('PurchaseShop'))
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+0.1
            assert(not coordinator:IsRequestSuppressed('PurchaseShop'),'suppression must expire after 60 s')
            coordinator:NoteRequestException('PurchaseShop')
            assert(not coordinator:IsRequestSuppressed('PurchaseShop'),'expiry starts a fresh failure window')
            coordinator:NoteRequestException('PurchaseShop');coordinator:NoteRequestException('PurchaseShop')
            assert(coordinator:IsRequestSuppressed('PurchaseShop'))
        ''')

    def test_shop_read_rpc_is_memory_only_and_preserves_dirty_payload_with_flags_off_and_on(self):
        self.lua.execute('''
            local before=payloads()
            for _,enabled in ipairs({false,true})do
                recoveryEnabled=enabled;invoke_shop()
                assert(responses[#responses].ok and saveAttempts==0)
                for key,raw in pairs(before)do assert(payloads()[key]==raw)end
                assert(coordinator.DomainGenerations.Resources==7 and coordinator.SavedDomainGenerations.Resources==3)
                assert_queue_clean()
            end
        ''')

    def test_purchase_rpc_rejects_foreign_integer_domain_flag_and_restriction_before_save(self):
        self.lua.execute('''
            local before=payloads();local id=newPurchaseId('original')
            senderUserId='foreign';invoke_purchase(id)
            senderUserId='test-user';invoke_purchase(id,1.5)
            assert(#responses==0 and saveAttempts==0)
            domainBlocked=true;invoke_purchase(id);assert(responses[#responses].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            domainBlocked=false;featureEnabled=false;invoke_purchase(id);assert(responses[#responses].code=='FEATURE_DISABLED')
            featureEnabled=true;restriction='RESTRICTION_UNAVAILABLE';invoke_purchase(id)
            assert(responses[#responses].code=='RESTRICTION_UNAVAILABLE' and saveAttempts==0)
            for key,raw in pairs(before)do assert(payloads()[key]==raw)end
            assert_queue_clean()
        ''')

    def test_purchase_rpc_definite_save_rejection_preserves_original_id_and_rights(self):
        self.lua.execute('''
            local before=payloads();local id=newPurchaseId('original')
            failedReason='SHOP_PURCHASE';invoke_purchase(id)
            assert(not responses[#responses].ok and saveAttempts==1 and commits==0)
            for key,raw in pairs(before)do assert(payloads()[key]==raw)end
            assert_queue_clean()
            failedReason='';invoke_purchase(id)
            assert(responses[#responses].ok and saveAttempts==2 and commits==1 and capacity()==16)
            assert(resources:GetData().wallet.dimension_crystal==15);assertSaved();assert_queue_clean()
            invoke_purchase(id)
            assert(responses[#responses].ok and commits==1 and capacity()==16)
            assert(resources:GetData().wallet.dimension_crystal==15);assert_queue_clean()
        ''')

    def test_committed_purchase_reply_exception_drop_and_delay_never_undo_or_repeat_effect(self):
        self.lua.execute('''
            local id=newPurchaseId('original');local unrelated=pending.PayloadJson
            expectedErrorCount=1;replyFault='THROW';invoke_purchase(id)
            assert(commits==1 and saveAttempts==1 and capacity()==16)
            assert(resources:GetData().wallet.dimension_crystal==15 and pending.PayloadJson==unrelated)
            assert(completed[#completed]==false and #reports==1);assertSaved();assert_queue_clean()
            replyFault='DROP';invoke_purchase(id)
            assert(commits==1 and saveAttempts==1 and completed[#completed]==true);assert_queue_clean()
            replyFault=nil
            for _,delay in ipairs({3,10,30})do
                replyDelay=delay;invoke_purchase(id)
                assert(responses[#responses].ok and completed[#completed]==true)
                assert(commits==1 and saveAttempts==1 and capacity()==16)
                assert(resources:GetData().wallet.dimension_crystal==15 and pending.PayloadJson==unrelated)
                assert_queue_clean()
            end
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
