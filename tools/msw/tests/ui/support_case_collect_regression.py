"""Exercise the actual client case-page collector without engine UI rendering."""
import sys
import re
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'tools/msw'))
from mlua_test_harness import create_harness


class CaseCollectTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SupportInquiryUILogic', {'GetPolicy','CollectCasePage','ShowCaseExport','RequestCase','Submit','OnSubmissionResult'})
        self.lua = self.h.lua
        self.lua.execute('''
            view=_SupportInquiryUILogic; view._T.caseParts={}; controls={}; requested=0; status=''
            view.ScreenRoot={Enable=true,EnabledInHierarchy=true}
            _UserService={LocalPlayer={Id='player-entity',PlayerComponent={UserId='user',ProfileCode='profile'}}}
            _UIScreenStateLogic={CurrentScreen='SUPPORT',Navigate=function() end}
            _UITransitionStatusLogic={IsIdle=function() return true end}
            view.Control=function(_,path)
                controls[path]=controls[path] or {TextGUIRendererInputComponent={},TextGUIRendererComponent={}}
                return controls[path]
            end
            view.Copy=function(_,key) return key end
            view.Status=function(_,key) status=key end
            authoredRequestCase=view.RequestCase
            view.RequestCase=function(_,offset) assert(offset==1); requested=requested+1 end
            raw='{"kind":"DE_SUPPORT_CASE","schemaVersion":1,"caseId":"example"}'
        ''')

    def test_collects_before_exposing_one_complete_json(self):
        self.lua.execute('''
            view:CollectCasePage({page=1,total=2,token='T',text=string.sub(raw,1,20)})
            assert(requested==1 and controls['Inbox/Export/Text']==nil)
            view:CollectCasePage({page=2,total=2,token='T',text=string.sub(raw,21)})
            assert(status=='loaded' and view._T.caseParts==nil)
            assert(controls['Inbox/Export/Text'].TextGUIRendererInputComponent.Text==raw)
            assert(not controls['Inbox/Export/Next'].Enable)
        ''')

    def test_mixed_token_and_wrong_order_fail_without_partial_output(self):
        self.lua.execute('''
            view:CollectCasePage({page=1,total=2,token='T',text=string.sub(raw,1,20)})
            view:CollectCasePage({page=2,total=2,token='OTHER',text=string.sub(raw,21)})
            assert(status=='failed' and view._T.caseParts==nil and controls['Inbox/Export/Text']==nil)
            view._T.caseParts={}
            view:CollectCasePage({page=2,total=2,token='T',text=raw})
            assert(status=='failed' and view._T.caseParts==nil)
        ''')

    def test_limits_and_invalid_json_fail(self):
        self.lua.execute('''
            view:CollectCasePage({page=1,total=101,token='T',text=raw})
            assert(status=='failed' and requested==0)
            view._T.caseParts={}
            view:CollectCasePage({page=1,total=1,token='T',text='broken JSON'})
            assert(status=='failed' and controls['Inbox/Export/Text']==nil)
        ''')

    def test_default_export_requests_oracle_and_frozen_submission(self):
        self.lua.execute('''
            view.SelectedTicket={}; view.SelectedTicketId='ticket:fixture'; view.RequestId=''
            view.Request=function(_,action,raw) query=_HttpService:JSONDecode(raw); assert(action=='READ') end
            authoredRequestCase(view,0)
            assert(query.kind=='CASE' and query.delivery=='ORACLE' and query.mode=='SUBMISSION')
            assert(view._T.caseParts==nil)
        ''')

    def test_submit_freezes_incident_and_clock_on_retry(self):
        self.lua.execute('''
            local v=_SupportInquiryUILogic; local incident={Text='약 5분 전'}; local body={Text='fixture'}
            v.Control=function(_,path) return {TextGUIRendererInputComponent=path=='Form/Body' and body or incident} end
            v.InboxMode=false;v.RequestId='';v.SubmissionJson='';v.NoticeAccepted=false;v.AttachDiagnostics=false
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 100000 end}
            _UtilLogic.NewGuid=function() return 'fixed-request-id' end
            local captures=0
            _SupportDiagnosticLogic={Capture=function() captures=captures+1;return {compact='',rows={}} end}
            v.SendSubmissionPart=function() end;v.RefreshForm=function() end
            v:Submit();assert(captures==0 and v.SubmissionJson=='')
            v.NoticeAccepted=true
            v:Submit()
            local raw=v.SubmissionJson; local p=_HttpService:JSONDecode(raw)
            assert(p.incidentTime=='약 5분 전' and p.clientCapturedAtUtcMs==100000)
            assert(p.noticeVersion==7 and p.attachDiagnostics==true and captures==1)
            incident.Text='changed';_UtcSchedulePolicyLogic.NowUtcMs=function() return 200000 end
            v:Submit();assert(v.SubmissionJson==raw and captures==1)
        ''')

    def test_progress_distinguishes_oracle_storage_from_pc_download(self):
        self.lua.execute('''
            _UtilLogic.ElapsedSeconds=1
            view:ShowCaseExport({id='export-id',ticketId='ticket:fixture',state='SENDING',sent=1,total=4})
            assert(view._T.caseExport~=nil and status=='case_sending')
            view:ShowCaseExport({id='export-id',ticketId='ticket:fixture',state='STORED',sent=1,total=1,
                downloadUrl='https://archive.example/support/download#abc.def'})
            assert(view._T.caseExport==nil and status=='case_sent')
            assert(controls['Inbox/Export/Text'].TextGUIRendererInputComponent.Text=='https://archive.example/support/download#abc.def')
            view:ShowCaseExport({id='export-id',ticketId='ticket:fixture',state='STORED',sent=1,total=1})
            assert(status=='case_failed')
            assert(not controls['Inbox/Export/Next'].Enable)
        ''')

    def test_rate_refusal_releases_draft_but_uncertain_failure_keeps_identity(self):
        source=(Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua').read_text(encoding='utf-8')
        body=re.search(r'^\thandler OnResult\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$',source,re.M|re.S).group(1)
        self.lua.globals()._SupportInquiryUILogic.OnResult=self.lua.eval('function(self,event)\n'+body+'\nend')
        self.lua.execute('''
            view.ScreenRoot={Enable=true,EnabledInHierarchy=true};view.InboxMode=false
            _UIScreenStateLogic.CurrentScreen='SUPPORT'
            assert(view:VisibleSubmissionForm(), 'fixture must model the active native inquiry form')
            view.NoticeAccepted=true;view.Category='BUG'
            local body=view:Control('Form/Body').TextGUIRendererInputComponent
            local incident=view:Control('Form/IncidentTime').TextGUIRendererInputComponent
            body.Text='original';incident.Text='5 minutes ago'
            local responseCode='SUPPORT_UNAVAILABLE'
            _UIPresentationEventBusLogic={
                DecodePresentationEnvelope=function() return {clientActionId='request',ok=false,code=responseCode,payloadJson='{}'} end,
                DecodeObject=function() return {} end}
            view.RefreshForm=function() end
            view.SubmitRequestId='request';view.SubmissionId='original-id';view.SubmissionJson='frozen-original'
            view._T.submissionOwner=view:LocalSubmissionOwner()
            local event={Topic='REQUEST_RESULT',Action='SupportInquirySUBMIT',PayloadJson='{}'}
            view:OnResult(event)
            assert(status=='unconfirmed' and view.SubmissionId=='original-id' and view.SubmissionJson=='frozen-original')
            responseCode='RATE_LIMITED';view.SubmitRequestId='request'
            view._T.uploadNextAt=123;view._T.uploadPart=2
            view:OnResult(event)
            assert(status=='rate_limited' and view.SubmissionJson=='' and view.SubmissionId=='')
            assert(view._T.uploadNextAt==nil and view._T.uploadPart==nil)
            assert(body.Text=='original' and incident.Text=='5 minutes ago' and view.NoticeAccepted)
            body.Text='edited';view.Category='FEEDBACK'
            _UtilLogic.NewGuid=function() return 'new-submission-id' end
            _UtcSchedulePolicyLogic={NowUtcMs=function()return 200000 end}
            _SupportDiagnosticLogic={Capture=function()return {compact='',rows={}} end}
            view.SendSubmissionPart=function() end
            view:Submit()
            local submitted=_HttpService:JSONDecode(view.SubmissionJson)
            assert(view.SubmissionId=='new-submission-id' and submitted.body=='edited' and submitted.category=='FEEDBACK')
        ''')

    def test_revoked_access_resets_even_during_export(self):
        source=(Path(__file__).resolve().parents[4] / 'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua').read_text(encoding='utf-8')
        body=re.search(r'^\thandler OnResult\(UIPresentationEvent event\)\s*\n(.*?)^\tend\s*$',source,re.M|re.S).group(1)
        self.lua.globals()._SupportInquiryUILogic.OnResult=self.lua.eval('function(self,event)\n'+body+'\nend')
        self.lua.execute('''
            view=_SupportInquiryUILogic
            view.ScreenRoot={Enable=true}; view.RequestId='request'; view.RequestAction='READ'
            view._T.caseExport={id='pending'}
            _UIPresentationEventBusLogic={
                DecodePresentationEnvelope=function() return {clientActionId='request',ok=false,code='FORBIDDEN',payloadJson='{}'} end,
                DecodeObject=function() return {} end}
            reset=false
            view.ResetSession=function() reset=true; view._T.caseExport=nil end
            view.Status=function(_,key) status=key end
            view:OnResult({Topic='REQUEST_RESULT',Action='SupportInquiryREAD',PayloadJson='{}'})
            assert(reset and status=='forbidden' and view._T.caseExport==nil)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
