"""Automatic receipts run the production manual settlement view and retain fenced ACK ownership."""
import unittest
import reward_settlement_presentation_regression as receipts
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue


class AutoSettlementRoute(unittest.TestCase):
    def setUp(self):
        receipts.RewardSettlementRegression.setUp(self)
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('AutoRequestRecoveryLogic')
        self.h.load_class('ManualExplorationRequestViewPolicyLogic', {'FormatAutoRequestError'})
        self.h.load_class('AutoExplorationUILogic', {'ShowSettlement', 'ShowFinalSettlementRetry',
            'OwnsFinalSettlement', 'IsPresentationActive', 'TrackAutoRequest'})
        self.lua = self.h.lua
        source = (receipts.ROOT / 'RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua').read_text(encoding='utf-8-sig')
        source = source.replace('handler OnAutoExplorationRequestResult(', 'method void OnAutoExplorationRequestResult(')
        body = next(body for name, _, body in method_bodies(source) if name == 'OnAutoExplorationRequestResult')
        self.h.classes['AutoExplorationUILogic']['OnAutoExplorationRequestResult'] = self.lua.eval(
            'function(self,event)\n' + lower_continue(lower_compound_assignments(body)) + '\nend')
        self.lua.execute('''
            a=_AutoExplorationUILogic;a.ScreenRoot=entity();a.WaitingText=entity();a.DirectiveText={};a.CloseButton={Enable=true}
            _UIRequestWaitLogic:OnEndPlay();_UIRequestWaitLogic:RegisterPolicyPort({enabled=function()return true end})
            proofCount=0;retryNotice=nil;_GameRequestBridgeObservedResultLogic={RequestObservedResult=function()proofCount=proofCount+1 end}
            a.ClearTimer=function()end;a.GetBridge=function()return {}end
            _UIPresentationEventBusLogic={DecodeObject=function(_,json)return _HttpService:JSONDecode(json)end}
            _UIPresentationEventBusLogic.DecodePresentationEnvelope=function(_,topic,action,json)return _HttpService:JSONDecode(json)end
            _IllustratedLoadingLogic={Mode=''}
            _PostSettlementGrowthQueueLogic={BeginWithLoadWithOptions=function()growth=growth+1 end}
            _UITransitionLogic={Generation=7};_UIScreenStateLogic.CurrentScreen='REWARD_SUMMARY'
            _UtilLogic.NewGuid=function()return 'ack' end
            _GameRequestBridgeExplorationLogic={RequestAcknowledgeAutoExploration=function(_,bridge,squad,job,id)
                ackCount=ackCount+1;lastAck={squad=squad,job=job,id=id}end}
            _NoticePopupLogic={ShowNotice=function(_,notice)retryNotice=notice;return true end}
            ackCount=0;growth=0
            function showAuto(failed)
                local cargo=lostReceipt().cargo;cargo.items=nil;cargo.lostRows=nil
                a:ShowSettlement(_HttpService:JSONEncode({gold=1600,job={jobId='J',state='SETTLEMENT',
                    squadId='S1',dungeonId='D',result={settlement={cargo=cargo},
                    report={summary={outcomeCode=failed and 'FAILED' or 'SUCCESS',exitCode='FORMAL_PORT'}}}}}))
            end
        ''')

    def test_success_and_failure_use_receipt_without_claiming_again(self):
        self.lua.execute('''
            for _,failed in ipairs({false,true})do
                showAuto(failed)
                assert(not a.ScreenRoot.Enable and a:OwnsFinalSettlement() and a:IsPresentationActive())
                assert(v.PresentationMode=='FINAL_SETTLEMENT' and v.SettlementPayload.failed==failed)
                assert(v.SettlementPayload.previousGold==1000 and v.SettlementPayload.newGold==1600)
                assert(v.SettlementPayload.cargo.gold==600 and ackCount==0)
            end
            v:Confirm();advance(.2);v:Confirm()
            assert(ackCount==1 and lastAck.squad=='S1' and lastAck.job=='J')
            a:ReturnToSquad();assert(ackCount==1,'duplicate confirm resent the ACK')
            assert(a:OwnsFinalSettlement(),'closing receipt lost in-flight ACK ownership')
            assert(growth==0)
            a:OnAutoExplorationRequestResult({Topic='REQUEST_RESULT',Action='AcknowledgeAuto',
                PayloadJson=_HttpService:JSONEncode({ok=true,clientActionId=lastAck.id,
                    payloadJson=_HttpService:JSONEncode({job={state='NONE',squadId='S1'},saveOk=true})})})
            assert(growth==1 and not a.AutoAckInFlight)
        ''')

    def test_replaced_receipt_cannot_ack_or_retry_another_visit(self):
        self.lua.execute('''
            showAuto(false);local callback=v.OnSettlementCompleted
            a:ShowFinalSettlementRetry('REQUEST_TIMEOUT');assert(retryNotice==nil)
            _UITransitionLogic.Generation=8
            callback();a:RequestAutomaticRecovery()
            assert(ackCount==0 and not a:IsPresentationActive())
        ''')

    def test_legacy_empty_squad_field_keeps_frozen_identity(self):
        self.lua.execute('''
            showAuto(false)
            local job=a.Job;job.squadId='';job.snapshot={squadId='legacy-squad'}
            a:ShowSettlement(_HttpService:JSONEncode({job=job}))
            v:Confirm();advance(.2);v:Confirm()
            assert(ackCount==1 and lastAck.squad=='legacy-squad' and lastAck.job=='J')
        ''')

    def test_ack_recovery_preserves_original_without_manual_retry_or_acquisition_replay(self):
        self.lua.execute('''
            showAuto(false);v:Confirm();advance(.2);v:Confirm()
            local acquiredCount=#acquired
            a.AutoAckInFlight=false
            a:ShowFinalSettlementRetry('SAVE_FAILED');a:ShowFinalSettlementRetry('SAVE_FAILED')
            _UIRequestWaitLogic:Advance(2)
            assert(ackCount==1 and proofCount==1 and retryNotice==nil and #acquired==acquiredCount)
            assert(v.PresentationMode=='IMMEDIATE_REWARD' and v.CurrentSummary==nil)
        ''')

    def test_league_ack_continuation_does_not_open_a_second_receipt(self):
        self.lua.execute('''
            showAuto(false);local old=v.SettlementPayload
            a:ShowSettlement(_HttpService:JSONEncode({continueAfterLeagueAck=true,returnHomeAfterAutoAck=true,
                job=a.Job}))
            assert(ackCount==1 and v.SettlementPayload==old and a.ReturnHomeAfterAutoAck)
        ''')


if __name__ == '__main__':
    unittest.main()
