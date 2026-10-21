"""Mailbox view ownership, action concurrency and failure recovery.

Executes the authored client controller with UI widgets, network sends and event
decoding as ports. No DataStorage or reward-grant methods are invoked.
"""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness, method_bodies, lower_compound_assignments


class MailboxRequestStateRegression(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('UIScreenCoordinatorLogic', {'InstallResilienceWaitPorts'})
        self.h.load_class("MailboxUILogic")
        self.h.load_class("PresentationCopyCatalogLogic")
        self.lua = self.h.lua
        source = (ROOT / "RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua").read_text(encoding="utf-8-sig")
        for handler in ("OnMailboxRequestResult", "OnMailboxObserved"):
            source = source.replace("handler " + handler + "(", "method void " + handler + "(")
            name, _, body = next(row for row in method_bodies(source) if row[0] == handler)
            self.lua.globals()._MailboxUILogic[name] = self.lua.eval(
                "function(self,event)\n" + lower_compound_assignments(body) + "\nend")
        self.lua.execute("""
            ui = _MailboxUILogic
            ui._T = {mailVisit=1,mailListReady=true}
            ui.CurrentSource="GENERAL"
            ui.Mails={}
            ui.AttachmentRows={}
            ui.MailCellIndexes={}
            ui.MailCellBindings={}
            ui.ScreenRoot={Enable=true}
            function button() return {Enable=true,Entity={Enable=true}} end
            ui.ReadButton,ui.ClaimButton,ui.ClaimAllButton=button(),button(),button()
            ui.StatusText,ui.MetaText,ui.DetailText={Text=""},{Text=""},{Text=""}
            ui.MailRecyclerEntity=nil
            ui.AttachmentGrid=nil
            bridge={}
            ui.GetBridge=function() return bridge end
            sends={read=0,claim=0,claimAll=0,query=0}
            _GameRequestBridgeFeatureLogic={
                RequestGetGeneralMail=function() sends.query=sends.query+1 end,
                RequestReadGeneralMail=function() sends.read=sends.read+1 end,
                RequestClaimGeneralMail=function() sends.claim=sends.claim+1 end,
                RequestClaimAllGeneralMail=function() sends.claimAll=sends.claimAll+1 end
            }
            _GameRequestBridgeMarketLogic={
                RequestGetMarketMailbox=function() sends.query=sends.query+1 end,
                RequestReadMarketMail=function() sends.read=sends.read+1 end
            }
            _PresentationCopyCatalogLogic.Text=function(_,key) return key end
            _SupportDiagnosticLogic={ObserveTab=function() end,
                BeginRequest=function(_,operation,id) return id end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            _UIScreenRequestSessionLogic={GetOperationsPolicy=function()return {UI_REQUEST_TIMEOUT_SECONDS=10}end}
            _ResiliencePolicyLogic={IsClientWaitRecoveryEnabled=function()return true end}
            _UIScreenCoordinatorLogic:InstallResilienceWaitPorts()
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)
                return _HttpService:JSONDecode(raw)
            end,DecodeObject=function(_,raw)
                return _HttpService:JSONDecode(raw)
            end}
            function seed()
                ui.Mails={{mailId="general-1",title="General",sender="System",message="body",
                    expiresAtUtcMs=999999,state="UNREAD",claimed=false,read=false,
                    attachmentJson='{"items":{"gold":25}}'}}
                ui.SelectedIndex=1
                ui._T.mailListReady=true
                ui:Render()
            end
            function response(operation,id,ok,code)
                local payload={requestId=id}
                if ok then payload.mails=ui.Mails end
                local envelope={ok=ok,code=code or "OK",payloadJson=_HttpService:JSONEncode(payload)}
                ui:OnMailboxRequestResult({Topic="REQUEST_RESULT",Action=operation,
                    PayloadJson=_HttpService:JSONEncode(envelope)})
            end
            function pendingId(operation) return ui._T.mailRequests[operation].requestId end
            seed()
        """)

    def test_switch_clears_old_source_before_query_response(self):
        self.lua.execute('ui:SelectSource("MARKET")')
        self.assertEqual(len(self.lua.globals().ui.Mails), 0)
        self.assertEqual(self.lua.globals().ui.SelectedIndex, 0)
        self.assertFalse(self.lua.globals().ui.ClaimAllButton.Entity.Enable)

    def test_paid_attachment_uses_server_grade_and_keeps_legacy_frozen_compatibility(self):
        self.lua.execute('''
            _GrowthItemCatalogLogic={GetSnapshot=function()return {}end,
                ItemIconRuid=function()return 'fixture-icon'end,ItemName=function(_,_,id)return id end}
            local mail={mailId='mail:campaign:example',attachmentJson='{"paidDimensionCrystal":10}',paidCrystalAttachment=true}
            local rows=ui:BuildAllAttachmentRows(mail)
            assert(#rows==1 and rows[1].amount==10 and rows[1].label:find('paid:dimension_crystal',1,true))
            assert(ui:AttachmentSummary(rows):find('asset_paid_crystal',1,true))
            local overlay=ui:CollectClaimedAttachments({mail},{})
            assert(#overlay==1 and overlay[1].itemId=='paid:dimension_crystal' and overlay[1].name:find('asset_paid_crystal',1,true))
            mail.claimed=true;mail.paidCrystalAttachment=false
            rows=ui:BuildAllAttachmentRows(mail)
            assert(not rows[1].label:find('paid:',1,true),'legacy free claim was relabeled as paid')
            assert(ui:AttachmentSummary(rows):find('asset_free_crystal',1,true))
            mail.paidCrystalAttachment=nil;mail.payloadKind='FROZEN';mail.operatorOperationId='approved'
            assert(ui:BuildAllAttachmentRows(mail)[1].label:find('paid:dimension_crystal',1,true))
        ''')

    def test_reopen_and_failed_query_do_not_restore_old_mail(self):
        self.lua.execute('ui:Open(); response("GetGeneralMail",pendingId("GetGeneralMail"),false,"FEATURE_DISABLED")')
        self.assertEqual(len(self.lua.globals().ui.Mails), 0)
        self.assertFalse(self.lua.globals().ui.ClaimAllButton.Entity.Enable)

    def test_read_failure_restores_retry_button(self):
        self.lua.execute('ui:MarkRead(); response("ReadGeneralMail",pendingId("ReadGeneralMail"),false,"STORAGE_WRITE_FAILED")')
        self.assertTrue(self.lua.globals().ui.ReadButton.Entity.Enable)
        self.assertTrue(self.lua.globals().ui.ReadButton.Enable)
        self.assertIn("STORAGE_WRITE_FAILED", self.lua.globals().ui.StatusText.Text)

    def test_multiple_claim_clicks_and_claim_all_send_one_request(self):
        self.lua.execute('ui:ClaimAttachment(); ui:ClaimAttachment(); ui:ClaimAllAttachments(); ui:MarkRead()')
        self.assertEqual(self.lua.globals().sends.claim, 1)
        self.assertEqual(self.lua.globals().sends.claimAll, 0)
        self.assertEqual(self.lua.globals().sends.read, 0)
        self.assertFalse(self.lua.globals().ui.ClaimButton.Enable)

    def test_busy_selection_and_localization_render_keep_actions_disabled(self):
        self.lua.execute('ui:ClaimAllAttachments(); ui:SelectMail(1); ui:Render()')
        self.assertFalse(self.lua.globals().ui.ReadButton.Enable)
        self.assertFalse(self.lua.globals().ui.ClaimButton.Enable)
        self.assertFalse(self.lua.globals().ui.ClaimAllButton.Enable)

    def test_successful_query_enables_actions_and_failure_releases_busy(self):
        self.lua.execute('''
            ui:Refresh()
            local id=pendingId("GetGeneralMail")
            ui:ClaimAllAttachments()
            assert(sends.claimAll==0)
            response("GetGeneralMail",id,true,"OK")
            ui:SelectMail(1)
            ui:ClaimAttachment()
            response("ClaimGeneralMail",pendingId("ClaimGeneralMail"),false,"INVENTORY_FULL")
            ui:ClaimAttachment()
        ''')
        self.assertEqual(self.lua.globals().sends.claim, 2)

    def test_late_reply_from_previous_visit_is_ignored(self):
        self.lua.execute('''
            ui:MarkRead()
            local oldId=pendingId("ReadGeneralMail")
            ui:SelectSource("MARKET")
            response("ReadGeneralMail",oldId,true,"OK")
        ''')
        self.assertEqual(len(self.lua.globals().ui.Mails), 0)
        self.assertEqual(self.lua.globals().ui.CurrentSource, "MARKET")

    def test_duplicate_reply_is_consumed_once(self):
        self.lua.execute('''
            ui:MarkRead()
            local id=pendingId("ReadGeneralMail")
            response("ReadGeneralMail",id,true,"OK")
            local accepted=ui._T.mailAcceptedSerial
            response("ReadGeneralMail",id,false,"OLD_FAILURE")
            assert(ui._T.mailAcceptedSerial==accepted)
        ''')
        self.assertNotIn("OLD_FAILURE", self.lua.globals().ui.StatusText.Text)

    def test_absent_bridge_does_not_hide_read_button_or_create_busy_state(self):
        self.lua.execute('bridge=nil; ui:MarkRead()')
        self.assertTrue(self.lua.globals().ui.ReadButton.Entity.Enable)
        self.assertEqual(self.lua.globals().sends.read, 0)

    def test_lost_claim_retains_identity_and_reserves_last_read_for_confirmation(self):
        self.lua.execute('''
            ui:ClaimAttachment();local old=pendingId('ClaimGeneralMail')
            _UIRequestWaitLogic:Advance(2);assert(ui.StatusText.Text=='ui.support.loading')
            _UIRequestWaitLogic:Advance(8);_UIRequestWaitLogic:Advance(2)
            assert(sends.claim==1 and sends.query==1 and not ui:CanSendMailboxAction())
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(100)
            assert(sends.query==1 and sends.claim==1,'unbounded automatic recovery')
            assert(ui._T.mailPendingIntents.GENERAL.requestId==old)
            ui:ObserveMailboxConfirmation(old,'MARKET_BID_DEBIT','ACCOUNT')
            assert(ui._T.mailPendingIntents.GENERAL~=nil)
            ui:ObserveMailboxConfirmation(old,'GENERAL_MAIL_CLAIM','ACCOUNT')
            _UIRequestWaitLogic:Advance(2);assert(sends.query==2)
            ui.Mails[1].claimed=true
            response('GetGeneralMail',pendingId('GetGeneralMail'),true,'OK')
            assert(ui:CanSendMailboxAction())
        ''')

    def install_proof_port(self):
        self.lua.execute('''
            proofs={};guid=0
            _UtilLogic=_UtilLogic or {};_UtilLogic.NewGuid=function()guid=guid+1;return 'g'..guid end
            _UtilLogic.ElapsedSeconds=100
            _GameRequestBridgeObservedResultLogic={RequestObservedResult=function(_,b,op,id,q)
                table.insert(proofs,{operation=op,id=id,query=q})end}
            function proven(row,ok,code)ui:OnMailboxObserved({Operation=row.operation,RequestId=row.id,
                QueryId=row.query,Known=true,Ok=ok,Code=code or 'OK'})end
        ''')

    def test_dropped_claim_asks_final_result_once_and_known_answer_releases_tab(self):
        # A request dropped before admission gets no reply; the tab must not stay locked for the session.
        self.install_proof_port()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimGeneralMail')
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(10)
            assert(#proofs==1 and proofs[1].id==id and proofs[1].operation=='ClaimGeneralMail')
            assert(not ui:CanSendMailboxAction())
            ui:OnMailboxObserved({Operation='ClaimGeneralMail',RequestId=id,QueryId='other',Known=true,Ok=false})
            assert(ui._T.mailPendingIntents.GENERAL~=nil)
            local reads=sends.query
            proven(proofs[1],false,'REQUEST_NOT_STARTED')
            assert(ui._T.mailPendingIntents.GENERAL==nil)
            _UIRequestWaitLogic:Advance(2);assert(sends.query==reads+1 and sends.claim==1)
            response('GetGeneralMail',pendingId('GetGeneralMail'),true,'OK')
            assert(ui:CanSendMailboxAction())
        ''')

    def test_uncertain_claim_reply_queries_and_final_rejection_releases_immediately(self):
        self.install_proof_port()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimGeneralMail')
            response('ClaimGeneralMail',id,false,'SAVE_FAILED')
            assert(#proofs==1 and ui._T.mailPendingIntents.GENERAL~=nil)
            proven(proofs[1],true)
            assert(ui._T.mailPendingIntents.GENERAL==nil)
            ui._T.mailListReady=true;ui._T.mailRequests={}
            ui:ClaimAttachment();id=pendingId('ClaimGeneralMail')
            response('ClaimGeneralMail',id,false,'REQUEST_TEMPORARILY_UNAVAILABLE')
            assert(#proofs==1 and ui._T.mailPendingIntents.GENERAL==nil)
        ''')

    def test_unknown_proof_is_requeried_on_frames_and_tab_switch_and_fenced_is_final(self):
        self.install_proof_port()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimGeneralMail')
            response('ClaimGeneralMail',id,false,'MAIL_CLAIM_SAVE_FAILED')
            assert(#proofs==1 and ui._T.mailPendingIntents.GENERAL~=nil,'any *SAVE_FAILED code is uncertain')
            ui:OnMailboxObserved({Operation=proofs[1].operation,RequestId=id,QueryId=proofs[1].query,Known=false,Ok=false})
            ui:OnUpdate(.1);assert(#proofs==1)
            _UtilLogic.ElapsedSeconds=130;ui:OnUpdate(.1);assert(#proofs==2 and proofs[2].id==id)
            _UtilLogic.ElapsedSeconds=160;ui:SelectSource('MARKET');ui:SelectSource('GENERAL');assert(#proofs==3)
            proven(proofs[3],false,'REQUEST_NOT_STARTED');assert(ui._T.mailPendingIntents.GENERAL==nil)
            ui.Mails={{mailId='general-2',claimed=false}};ui.SelectedIndex=1;ui._T.mailListReady=true;ui._T.mailRequests={}
            ui:ClaimAttachment();id=pendingId('ClaimGeneralMail')
            response('ClaimGeneralMail',id,false,'REQUEST_FENCED')
            assert(#proofs==3 and ui._T.mailPendingIntents.GENERAL==nil)
        ''')

    def test_successful_recovery_read_releases_guard_and_resets_budget(self):
        self.lua.execute('''
            ui:MarkRead();_UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            response('GetGeneralMail',pendingId('GetGeneralMail'),true,'OK')
            ui:SelectMail(1);assert(ui:CanSendMailboxAction())
            ui:MarkRead();_UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            assert(sends.query==2 and sends.read==2)
        ''')

    def prepare_market_refund_mail(self):
        self.lua.execute('''
            ui.CurrentSource='MARKET'
            ui.Mails={{mailId='refund:listing:operation',title='Refund',message='Outbid',sender='Market',
                claimable=true,attachmentJson='{"items":{"gold":3000}}'}}
            ui.SelectedIndex=1
            _GameRequestBridgeMarketLogic.RequestClaimMarketAcquisition=function(_,_,entitlementId)
                sends.claim=sends.claim+1;sends.entitlementId=entitlementId
            end
            overlays={}
            _RewardAcquireOverlayLogic={Show=function(_,entries,operation)
                table.insert(overlays,{entries=entries,operation=operation})
            end}
            function marketResponse(operation,id,mails)
                ui:OnMailboxRequestResult({Topic='REQUEST_RESULT',Action=operation,
                    PayloadJson=_HttpService:JSONEncode({ok=true,code='OK',payloadJson=
                        _HttpService:JSONEncode({requestId=id,mailbox={mails=mails}})})})
            end
            ui:Render()
        ''')

    def test_refund_mail_claim_uses_entitlement_and_shows_gold_once(self):
        self.prepare_market_refund_mail()
        self.lua.execute('''
            assert(ui.ClaimButton.Entity.Enable and not ui.ReadButton.Entity.Enable)
            ui:ClaimAttachment();ui:ClaimAttachment()
            assert(sends.claim==1 and sends.entitlementId=='refund:listing:operation')
            local id=pendingId('ClaimMarketAcquisition')
            marketResponse('ClaimMarketAcquisition',id,{})
            marketResponse('ClaimMarketAcquisition',id,{})
            assert(#ui.Mails==0 and #overlays==1)
            local entries=overlays[1].entries
            assert(#entries==1 and entries[1].itemId=='gold' and entries[1].amount==3000)
        ''')

    def test_market_claim_requires_shared_business_proof_and_uses_reserved_read(self):
        self.prepare_market_refund_mail()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimMarketAcquisition')
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2);_UIRequestWaitLogic:Advance(10)
            assert(sends.claim==1 and sends.query==1 and ui._T.mailPendingIntents.MARKET~=nil)
            ui:ObserveMailboxConfirmation(id,'MARKET_ACQUIRE','ACCOUNT')
            assert(ui._T.mailPendingIntents.MARKET~=nil)
            ui:ObserveMailboxConfirmation('other','MARKET_ACQUIRE','MARKET_ENTITLEMENTS')
            assert(sends.query==1)
            ui:ObserveMailboxConfirmation(id,'MARKET_ACQUIRE','MARKET_ENTITLEMENTS')
            _UIRequestWaitLogic:Advance(2);assert(sends.query==2 and sends.claim==1)
            marketResponse('GetMarketMailbox',pendingId('GetMarketMailbox'),{})
            assert(ui._T.mailPendingIntents.MARKET==nil and #overlays==0)
        ''')

    def test_proof_after_source_change_does_not_replace_current_tab_or_query(self):
        self.prepare_market_refund_mail()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimMarketAcquisition')
            ui:SelectSource('GENERAL');local reads=sends.query
            ui:ObserveMailboxConfirmation(id,'MARKET_ACQUIRE','MARKET_ENTITLEMENTS')
            assert(ui.CurrentSource=='GENERAL' and sends.query==reads and #ui.Mails==0)
            assert(ui._T.mailPendingIntents.MARKET==nil and #overlays==0)
        ''')

    def test_off_keeps_finite_mail_cleanup_and_resumes_confirmed_read_once_on(self):
        self.lua.execute('''
            local enabled=false
            _ResiliencePolicyLogic.IsClientWaitRecoveryEnabled=function()return enabled end
            ui:ClaimAttachment();local id=pendingId('ClaimGeneralMail')
            _UIRequestWaitLogic:Advance(2);assert(ui.StatusText.Text=='ui.support.loading')
            _UIRequestWaitLogic:Advance(8);assert(sends.query==0 and sends.claim==1)
            ui:ObserveMailboxConfirmation(id,'GENERAL_MAIL_CLAIM','ACCOUNT')
            assert(sends.query==0)
            enabled=true;ui:OnUpdate(.1);_UIRequestWaitLogic:Advance(2);ui:OnUpdate(.1)
            assert(sends.query==1 and sends.claim==1)
        ''')

    def test_mixed_claim_all_does_not_duplicate_member_reveal_in_item_overlay(self):
        self.prepare_market_refund_mail()
        self.lua.execute('''
            table.insert(ui.Mails,{mailId='acquire:member',claimable=true,
                attachmentJson='{"character":{"name":"Won member"}}'})
            ui:ClaimAllAttachments()
            assert(sends.claim==1 and sends.entitlementId=='')
            marketResponse('ClaimMarketAcquisition',pendingId('ClaimMarketAcquisition'),{})
            assert(#overlays==1 and #overlays[1].entries==1)
            assert(overlays[1].entries[1].itemId=='gold')
        ''')

    def test_refresh_after_lost_refund_claim_does_not_replay_reward_animation(self):
        self.prepare_market_refund_mail()
        self.lua.execute('''
            ui:ClaimAttachment();local id=pendingId('ClaimMarketAcquisition')
            _UIRequestWaitLogic:Advance(10);_UIRequestWaitLogic:Advance(2)
            assert(sends.claim==1 and sends.query==1)
            marketResponse('GetMarketMailbox',pendingId('GetMarketMailbox'),{})
            marketResponse('ClaimMarketAcquisition',id,{})
            _UIRequestWaitLogic:Advance(2)
            marketResponse('GetMarketMailbox',pendingId('GetMarketMailbox'),{})
            assert(#ui.Mails==0 and #overlays==0 and ui:CanSendMailboxAction())
        ''')


if __name__ == "__main__":
    unittest.main()
