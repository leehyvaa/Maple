"""Tutorial RPC/application -> actual account coordinator and native RAM boundary.

The three existing tutorial mutations use their authored bodies, including the
existing no-currency starter marker. The shop fixture supplies the real account
write/recovery pipeline and explicit synthetic collection/catalog/engine ports.
This is not a claim about Maker, all tutorial catalog rows, or old-reader cost.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from tools.msw.tests.resilience import shop_native_recovery_regression as native_ports


class TutorialHandlerPhases(unittest.TestCase):
    KINDS = ('PROGRESS', 'GRANT', 'INTRO')

    def setUp(self):
        native_ports.ShopNativeRecovery.setUp(self)
        self.h.load_class('TutorialProgressSupportLogic')
        self.h.load_class('GameRequestBridgeTutorialLogic')
        self.h.load_class('GameRequestBridgeSupportLogic', {'DispatchTrackedMutation'})
        self.lua.execute('''
            _UIPresentationFeatureCatalogLogic={
                BuildTutorialCatalog=function()return {stepIndexById={['FIXTURE:A']=1,['FIXTURE:B']=2}}end,
                BuildIntroCardCatalog=function()return {cardsByKey={FIXTURE_CARD={}}}end}
            _LiveOpsAnalyticsLogic={RecordCommitted=function()end}
            local data=resources:CreateWorkingCopy()
            data.tutorialState={schemaVersion=1,flowId='FIXTURE',stepId='A',completed=false,
                skipped=false,grantGeneration=1,rewardGranted=false,seenCards={PRIOR_CARD=true}}
            resources:ReplaceData(data)
            stored.Resources=resources.PayloadJson
            coordinator._T.accountLayout.confirmed.Resources=resources.PayloadJson
            coordinator._T.accountLayout.physicalConfirmed.Resources=resources.PayloadJson
            tutorialBefore=resources.PayloadJson
            tutorialWallet=copy(resources:GetData().wallet)
            tutorialReceipts=copy(resources:GetData().appliedOps)
            tracked={};replyMode='ACK';phaseErrors=0
            bridge.SendTrackedResult=function(_,operation,ok,code,message,payload,version,id,user)
                assert(user==owner.PlayerComponent.UserId and id=='tutorial-original')
                local result={operation=operation,ok=ok,code=code,payloadJson=payload,id=id,version=version}
                if replyMode=='THROW'then error('synthetic tutorial response exception')end
                if replyMode=='DELAY'then delayedTutorial=result;return end
                if replyMode~='DROP'then table.insert(tracked,result)end
            end
            function tutorialInvoke(kind)
                if kind=='PROGRESS'then
                    _GameRequestBridgeTutorialLogic:RequestPersist(bridge,'FIXTURE','B',false,false,1,'tutorial-original')
                elseif kind=='GRANT'then
                    _GameRequestBridgeTutorialLogic:RequestGrantStarterBundle(bridge,1,'tutorial-original')
                else
                    _GameRequestBridgeTutorialLogic:RequestMarkIntroCardSeen(bridge,'FIXTURE_CARD','tutorial-original')
                end
            end
            local function sameValue(left,right)
                if type(left)~=type(right)then return false end
                if type(left)~='table'then return left==right end
                for key,value in pairs(left)do if not sameValue(value,right[key])then return false end end
                for key in pairs(right)do if left[key]==nil then return false end end
                return true
            end
            function tutorialAssertOnce(kind)
                local value=resources:GetData()
                assert(sameValue(value.wallet,tutorialWallet),'tutorial changed wallet')
                assert(sameValue(value.appliedOps,tutorialReceipts),'tutorial changed economic receipts')
                assert(value.tutorialState.seenCards.PRIOR_CARD)
                if kind=='PROGRESS'then assert(value.tutorialState.stepId=='B')
                elseif kind=='GRANT'then assert(value.tutorialState.rewardGranted)
                else assert(value.tutorialState.seenCards.FIXTURE_CARD)end
                assert(stored.Resources==resources.PayloadJson)
                assert_original_progress();assert_queue_clean()
            end
        ''')

    def tearDown(self):
        self.assertEqual(self.lua.globals().unexpectedNative, 0)
        errors = list(self.lua.globals().security_error_logs.values())
        self.assertEqual(len(errors), self.lua.globals().phaseErrors)
        allowed = {
            'DE-PERSIST ACCOUNT_OPERATION_EXCEPTION reason=' + method + ' errorType=string'
            for method in ('RequestPersist', 'RequestGrantStarterBundle', 'RequestMarkIntroCardSeen')
        }
        self.assertTrue(all(error in allowed for error in errors), errors)

    def each(self, body):
        for kind in self.KINDS:
            with self.subTest(kind=kind):
                self.setUp()
                self.lua.globals().tutorialKind = kind
                self.lua.execute(body)
                self.tearDown()

    def test_each_rpc_normal_and_duplicate_keep_original_identity_without_economic_effect(self):
        self.each('''
            tutorialInvoke(tutorialKind)
            assert(#tracked==1 and tracked[1].ok and writes==1 and reads==0)
            tutorialAssertOnce(tutorialKind)
            local committed=resources.PayloadJson
            tutorialInvoke(tutorialKind)
            assert(#tracked==2 and tracked[2].ok and writes==1 and reads==0)
            assert(resources.PayloadJson==committed);tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_rejects_foreign_domain_disabled_and_operator_restriction_before_write(self):
        self.each('''
            senderUserId='foreign';tutorialInvoke(tutorialKind)
            assert(#tracked==0 and writes==0)
            senderUserId=owner.PlayerComponent.UserId
            domainBlocked=true;tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='PERSISTENCE_DOMAIN_UNAVAILABLE')
            domainBlocked=false;featureEnabled=false;tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='FEATURE_DISABLED')
            featureEnabled=true;restriction='RESTRICTION_UNAVAILABLE';tutorialInvoke(tutorialKind)
            assert(tracked[#tracked].code=='RESTRICTION_UNAVAILABLE')
            assert(resources.PayloadJson==tutorialBefore and writes==0 and reads==0)
            assert_original_progress();assert_queue_clean()
        ''')

    def test_each_rpc_prewrite_exception_preserves_prior_same_domain_and_independent_dirty(self):
        self.each('''
            local data=resources:CreateWorkingCopy();data.priorDeferredTutorial='KEEP'
            resources:ReplaceData(data);coordinator:MarkDomainDirty('Resources')
            local before=resources.PayloadJson
            local generation=coordinator.DomainGenerations.Resources
            local apply=resources.ApplySupportPayload
            resources.ApplySupportPayload=function(self,value)
                apply(self,value);error('synthetic tutorial prewrite exception')
            end
            phaseErrors=1;tutorialInvoke(tutorialKind)
            assert(writes==0 and reads==0 and resources.PayloadJson==before)
            assert(coordinator.DomainGenerations.Resources==generation)
            assert(stored.Resources==tutorialBefore)
            assert_original_progress();assert_queue_clean()
        ''')

    def test_each_rpc_unknown_commit_and_incomplete_ack_confirm_without_second_business_write(self):
        for mode in ('1000001', 'PARTIAL_ACK', 'THROW'):
            with self.subTest(mode=mode):
                self.each('''
                    nativeMode=''' + repr(mode) + '''
                    tutorialInvoke(tutorialKind)
                    assert(writes==1 and reads==0 and not tracked[#tracked].ok)
                    assert(coordinator._T.pendingWriteRecovery~=nil and resources.PayloadJson==tutorialBefore)
                    assert(manager.RequestReady and manager.LoadSucceeded and manager.LoadComplete)
                    nativeMode='ACK';tick()
                    assert(writes==1 and reads==1);tutorialAssertOnce(tutorialKind)
                    tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==1 and reads==1)
                    tutorialAssertOnce(tutorialKind)
                ''')

    def test_each_rpc_known_uncommitted_recovery_reuses_frozen_bytes_and_original_state(self):
        self.each('''
            nativeMode='1000001';commitNative=false
            tutorialInvoke(tutorialKind)
            assert(writes==1 and reads==0 and stored.Resources==tutorialBefore)
            nativeMode='ACK';commitNative=true;tick()
            assert(writes==2 and reads==1)
            for key,raw in pairs(submissions[1])do assert(submissions[2][key]==raw,'tutorial replay changed bytes')end
            for key in pairs(submissions[2])do assert(submissions[1][key]~=nil)end
            tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_confirmation_failure_and_flags_keep_original_pending_without_duplicate(self):
        self.each('''
            nativeMode='1000001';tutorialInvoke(tutorialKind)
            local pending=coordinator._T.pendingWriteRecovery
            confirmCode=1000006;tick()
            assert(writes==1 and reads==1 and coordinator._T.pendingWriteRecovery==pending)
            flags.RESILIENCE_RECHECK_ENABLED=false
            local beforeReads=reads;scheduled.callback()
            assert(reads==beforeReads and coordinator._T.pendingWriteRecovery==pending)
            flags.RESILIENCE_RECHECK_ENABLED=true;nativeMode='ACK';confirmCode=0
            coordinator:OnUpdate(1);tick()
            assert(writes==1 and reads==2);tutorialAssertOnce(tutorialKind)
        ''')

    def test_each_rpc_confirmed_write_survives_throw_drop_or_delayed_reply(self):
        for mode in ('THROW', 'DROP', 'DELAY'):
            with self.subTest(mode=mode):
                self.each('''
                    replyMode=''' + repr(mode) + '''
                    phaseErrors=replyMode=='THROW' and 1 or 0
                    tutorialInvoke(tutorialKind)
                    assert(writes==1 and reads==0);tutorialAssertOnce(tutorialKind)
                    assert(#tracked==0)
                    replyMode='ACK';tutorialInvoke(tutorialKind)
                    assert(tracked[#tracked].ok and writes==1 and reads==0)
                    if delayedTutorial~=nil then table.insert(tracked,delayedTutorial)end
                    tutorialAssertOnce(tutorialKind)
                ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
