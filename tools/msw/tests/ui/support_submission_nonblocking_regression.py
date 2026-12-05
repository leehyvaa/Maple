"""Actual client methods with held response ports; no Maker, network or storage."""
import re
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
from mlua_test_harness import create_harness


class SubmissionNonblockingTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('UIRequestWaitLogic')
        self.h.load_class('SupportInquiryUILogic', {
            'Submit', 'SendSubmissionPart', 'Request', 'OnSubmissionResult',
            'OnUpdate', 'ResetSession', 'OnEndPlay', 'LocalSubmissionOwner', 'ConsumeSubmissionStatus'})
        self.lua = self.h.lua
        source = (ROOT / 'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua').read_text(encoding='utf-8')
        body = re.search(r'^\thandler OnResult\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$',
                         source, re.M | re.S).group(1)
        self.lua.globals()._SupportInquiryUILogic.OnResult = self.lua.eval('function(self,event)\n' + body + '\nend')
        self.lua.execute('''
            view=_SupportInquiryUILogic; controls={}; sent={}; navigations={}; notices={}; shownStatus=''
            player={Id='entity-one',PlayerComponent={UserId='user-one',ProfileCode='profile-one'},
                GetComponent=function() return {fixture=true} end}
            _UserService={LocalPlayer=player}
            view.ScreenRoot={Enable=true,EnabledInHierarchy=true};view.NoticeAccepted=true
            view.Control=function(_,path)
                controls[path]=controls[path] or {TextGUIRendererInputComponent={},TextGUIRendererComponent={},
                    ButtonComponent={Enable=true},UITransformComponent={}}
                return controls[path]
            end
            view.Copy=function(_,key) return key end
            view.Status=function(_,key) shownStatus=key end
            view.RefreshForm=function() end
            view.SetDetails=function() end;view.RenderRows=function() end
            _UIScreenStateLogic={CurrentScreen='SUPPORT',Navigate=function(_,action)
                table.insert(navigations,action)
            end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            _NoticePopupLogic={ShowNotice=function(_,notice) table.insert(notices,notice);return true end}
            _GameRequestBridgeSupportInquiryLogic={
                RequestSubmitSupportInquiry=function(_,bridge,raw,id)
                    table.insert(sent,{kind='SUBMIT',raw=raw,id=id})
                end,
                RequestListSupportInquiries=function(_,bridge,raw,id)
                    table.insert(sent,{kind='LIST',raw=raw,id=id})
                end,
                RequestReadSupportInquiry=function(_,bridge,raw,id)
                    table.insert(sent,{kind='READ',raw=raw,id=id})
                end}
            _UIPresentationEventBusLogic={DecodePresentationEnvelope=function(_,topic,action,raw)
                return _HttpService:JSONDecode(raw)
            end,DecodeObject=function(_,raw) return _HttpService:JSONDecode(raw) end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 100000 end}
            _UtilLogic.ElapsedSeconds=0
            waiters=_UIRequestWaitLogic;waiters:OnEndPlay();recoveryEnabled=true
            waiters:RegisterPolicyPort({enabled=function()return recoveryEnabled end})
            _SupportDiagnosticLogic={Capture=function() return {compact=string.rep('A',18000),rows={}} end}
            view:Control('Form/Body').TextGUIRendererInputComponent.Text='synthetic inquiry'
            view:Control('Form/IncidentTime').TextGUIRendererInputComponent.Text='synthetic incident'
            function reply(id,payload,ok,code)
                view:OnResult({Topic='REQUEST_RESULT',Action='SupportInquirySUBMIT',
                    PayloadJson=_HttpService:JSONEncode({clientActionId=id,ok=ok~=false,code=code or 'OK',
                        payloadJson=_HttpService:JSONEncode(payload)})})
            end
            function hide()
                view:ResetSession()
                view.ScreenRoot.Enable=false;view.ScreenRoot.EnabledInHierarchy=false
                _UIScreenStateLogic.CurrentScreen='MANUAL'
            end
        ''')

    def test_held_upload_does_not_own_view_request_and_continues_after_close_without_recapture(self):
        self.lua.execute('''
            local originalCapture=_SupportDiagnosticLogic.Capture;local captures=0
            _SupportDiagnosticLogic.Capture=function() captures=captures+1;return originalCapture() end
            view:Submit();local frozen=view.SubmissionJson;local submissionId=view.SubmissionId
            assert(#sent==1 and view.SubmitRequestId==sent[1].id and view.RequestId=='')
            local first=_HttpService:JSONDecode(sent[1].raw)
            assert(first.part==1 and first.total==3 and first.header.body=='synthetic inquiry')
            hide();assert(view.SubmitRequestId==sent[1].id and view.SubmissionJson==frozen)
            -- An unrelated control remains serviceable while the response port is held.
            local gameplayActions=0;local gameplayControl=function() gameplayActions=gameplayActions+1 end
            gameplayControl();view:OnUpdate(0.1);gameplayControl()
            assert(gameplayActions==2 and #sent==1 and #navigations==0 and #notices==0)
            reply(sent[1].id,{upload={part=1}})
            _UtilLogic.ElapsedSeconds=1;view:OnUpdate(0.1)
            assert(#sent==2 and view.SubmitRequestId==sent[2].id)
            local second=_HttpService:JSONDecode(sent[2].raw)
            assert(second.part==2 and second.submissionId==submissionId and second.header==nil)
            reply(sent[2].id,{upload={part=2}})
            _UtilLogic.ElapsedSeconds=2;view:OnUpdate(0.1)
            local third=_HttpService:JSONDecode(sent[3].raw)
            assert(third.part==3 and third.submissionId==submissionId)
            assert(view.SubmissionJson==frozen and captures==1 and #navigations==0)
            reply(sent[3].id,{ticketId='ticket:synthetic'})
            assert(view.SubmissionJson=='' and view.SubmitRequestId=='' and view._T.pendingReceipt~=nil)
            assert(#navigations==0 and #notices==0 and _UIScreenStateLogic.CurrentScreen=='MANUAL')
            view:OnUpdate(0.1);assert(view._T.pendingReceipt~=nil and #notices==0)
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME';view:OnUpdate(0.1)
            assert(#notices==1 and view._T.pendingReceipt==nil and #navigations==0)
            view:OnUpdate(0.1);assert(#notices==1)
        ''')

    def test_hidden_submission_and_operator_list_have_independent_response_ownership(self):
        self.lua.execute('''
            view:Submit();local submitId=view.SubmitRequestId
            hide();view.InboxMode=true;view.ScreenRoot.Enable=true;view.ScreenRoot.EnabledInHierarchy=true
            _UIScreenStateLogic.CurrentScreen='SUPPORT_INBOX'
            view:Request('LIST','');local listId=view.RequestId
            assert(listId~='' and listId~=submitId and view.SubmitRequestId==submitId)
            reply('wrong-request',{ticketId='wrong-ticket'})
            assert(view.SubmitRequestId==submitId and view.RequestId==listId)
            reply(submitId,{ticketId='ticket:synthetic'})
            assert(view.SubmitRequestId=='' and view.RequestId==listId and view._T.pendingReceipt~=nil)
            assert(#navigations==0 and #notices==0 and _UIScreenStateLogic.CurrentScreen=='SUPPORT_INBOX')
            view:OnResult({Topic='REQUEST_RESULT',Action='SupportInquiryLIST',
                PayloadJson=_HttpService:JSONEncode({clientActionId=listId,ok=true,code='OK',
                    payloadJson=_HttpService:JSONEncode({rows={{ticketId='ticket:other'}},cursor=''})})})
            assert(view.RequestId=='' and #view.Rows==1 and view.Rows[1].ticketId=='ticket:other')
            assert(#navigations==0)
        ''')

    def test_hidden_timeout_preserves_original_identity_without_retry_and_accepts_late_ack(self):
        self.lua.execute('''
            view:Submit();local firstId=view.SubmitRequestId;local raw=view.SubmissionJson;local id=view.SubmissionId
            hide();_UtilLogic.ElapsedSeconds=10;waiters:Advance(10);view:OnUpdate(0.1)
            assert(view.SubmitRequestId=='' and view.SubmissionJson==raw and view.SubmissionId==id)
            view.ScreenRoot.Enable=true;view.ScreenRoot.EnabledInHierarchy=true;_UIScreenStateLogic.CurrentScreen='SUPPORT'
            view:Submit()
            assert(#sent==1 and view.SubmissionJson==raw and view.SubmissionId==id)
            reply(firstId,{ticketId='late-ticket'})
            assert(view.SubmissionJson=='' and #navigations==0 and #notices==0)
            waiters:Advance(10);assert(#sent==1)
        ''')

    def test_native_owner_change_and_teardown_drop_private_submission_without_receipt_or_send(self):
        self.lua.execute('''
            view:Submit();local request=view.SubmitRequestId
            hide();reply(request,{upload={part=1}})
            player.Id='entity-two';player.PlayerComponent.UserId='user-two'
            _UtilLogic.ElapsedSeconds=1;view:OnUpdate(0.1)
            assert(view.SubmissionJson=='' and view.SubmitRequestId=='' and view._T.uploadNextAt==nil)
            assert(view:Control('Form/Body').TextGUIRendererInputComponent.Text=='')
            reply(request,{ticketId='old-player-ticket'})
            assert(#sent==1 and #notices==0 and #navigations==0)
            view.SubmissionJson='private';view.SubmissionId='old';view.SubmitRequestId='in-flight'
            view._T.pendingReceipt={};view._T.receiptOwner=view:LocalSubmissionOwner()
            view:OnEndPlay()
            assert(view.SubmissionJson=='' and view.SubmitRequestId=='' and view._T.pendingReceipt==nil)
        ''')

    def test_pending_receipt_waits_for_safe_home_and_is_canceled_on_owner_change(self):
        self.lua.execute('''
            view:Submit();local request=view.SubmitRequestId;hide()
            reply(request,{ticketId='ticket:synthetic'})
            view:OnUpdate(0.1);assert(#notices==0 and view._T.pendingReceipt~=nil)
            _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
            _UITransitionStatusLogic.IsIdle=function() return false end
            view:OnUpdate(0.1);assert(#notices==0)
            player.PlayerComponent.UserId='new-user';view:OnUpdate(0.1)
            assert(view._T.pendingReceipt==nil and #notices==0 and #navigations==0)
        ''')

    def test_absent_identity_pauses_without_losing_upload_then_same_account_new_entity_continues(self):
        self.lua.execute('''
            view:Submit();local raw=view.SubmissionJson;local id=view.SubmissionId
            hide();reply(view.SubmitRequestId,{upload={part=1}})
            _UserService.LocalPlayer=nil;_UtilLogic.ElapsedSeconds=1;view:OnUpdate(0.1)
            assert(#sent==1 and view.SubmissionJson==raw and view._T.uploadNextAt~=nil)
            player.Id='entity-after-map-transition';_UserService.LocalPlayer=player
            view:OnUpdate(0.1)
            assert(#sent==2 and view.SubmissionJson==raw and view.SubmissionId==id)
            assert(_HttpService:JSONDecode(sent[2].raw).part==2)
        ''')

    def test_visible_success_closes_only_current_idle_inquiry_and_closing_transition_is_not_redirected(self):
        self.lua.execute('''
            view:Submit();reply(view.SubmitRequestId,{ticketId='ticket:visible'})
            assert(#navigations==1 and navigations[1]=='OPEN_PRODUCT_HOME')
            view.NoticeAccepted=true;view:Control('Form/Body').TextGUIRendererInputComponent.Text='next inquiry'
            view:Submit();_UITransitionStatusLogic.IsIdle=function() return false end
            reply(view.SubmitRequestId,{ticketId='ticket:closing'})
            assert(#navigations==1 and #notices==0)
        ''')


if __name__ == '__main__':
    unittest.main()
