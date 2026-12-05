"""Actual inquiry UI plus deadline SDK; only transport/native UI ports are synthetic."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/ui'))
import support_submission_nonblocking_regression as fixture
from mlua_test_harness import method_bodies, lower_compound_assignments


class SupportInquiryWaitTests(unittest.TestCase):
    def setUp(self):
        fixture.SubmissionNonblockingTests.setUp(self)
        self.h.load_class('SupportInquiryUILogic', {'ShowCaseExport'})
        self.lua.execute('''
          function advance(seconds)
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds+seconds
            waiters:Advance(seconds);view:OnUpdate(seconds)
          end
          function statusReply(id,proof)
            view:OnResult({Topic='REQUEST_RESULT',Action='SupportInquiryREAD',PayloadJson=_HttpService:JSONEncode({
              clientActionId=id,ok=true,code='OK',payloadJson=_HttpService:JSONEncode({submissionStatus=proof})})})
          end
          function readReply(action,id,payload,ok)
            view:OnResult({Topic='REQUEST_RESULT',Action='SupportInquiry'..action,PayloadJson=_HttpService:JSONEncode({
              clientActionId=id,ok=ok~=false,code='OK',payloadJson=_HttpService:JSONEncode(payload)})})
          end
        ''')

    def test_off_releases_display_by_two_and_lock_at_ten_without_automatic_replay(self):
        self.lua.execute('''
          recoveryEnabled=false;view.NoticeExpanded=true;view.CategoryExpanded=true
          view:Submit();local original=sent[1];local frozen=view.SubmissionJson;local submission=view.SubmissionId
          advance(2);assert(view._T.submitWait.background and not view.NoticeExpanded and not view.CategoryExpanded)
          assert(shownStatus=='unconfirmed')
          advance(8);assert(view.SubmitRequestId=='' and view._T.submitWait==nil,'OFF must not hold the form for the session')
          advance(100);assert(#sent==1 and view.SubmissionJson==frozen and shownStatus=='unconfirmed')
          view:Submit();assert(#sent==2 and sent[2].kind=='SUBMIT')
          assert(sent[2].raw==original.raw and view.SubmissionId==submission,'explicit recheck re-sends the frozen identity')
          assert(#navigations==0 and #notices==0)
        ''')

    def test_unknown_status_has_two_queries_then_unlocks_same_identity_recheck(self):
        # The server dedups a repeated submission identity (stored ticket / idempotent parts), so an exhausted
        # proof must hand control back to the player instead of locking the form for the whole session.
        self.lua.execute('''
          view:Submit();local original=sent[1];local frozen=view.SubmissionJson;local submission=view.SubmissionId
          advance(10);advance(2);assert(#sent==2 and sent[2].kind=='READ')
          local query=_HttpService:JSONDecode(sent[2].raw)
          assert(query.kind=='SUBMISSION_STATUS' and query.requestId==original.id and query.part==1)
          statusReply(sent[2].id,{known=false});advance(2);assert(#sent==3)
          statusReply(sent[3].id,{known=false});advance(100)
          assert(#sent==3 and view._T.submitWait==nil and view.SubmissionJson==frozen,'no automatic replay')
          for i=2,#sent do assert(sent[i].kind=='READ' and not string.find(sent[i].raw,'synthetic inquiry',1,true))end
          view:Submit();assert(#sent==4 and sent[4].kind=='SUBMIT' and sent[4].raw==original.raw)
          assert(view.SubmissionId==submission and view.SubmissionJson==frozen)
        ''')

    def test_failed_reply_with_unknown_proof_does_not_lock_submit_for_session(self):
        self.lua.execute('''
          view:Submit();local original=sent[1]
          view:OnSubmissionResult({clientActionId=original.id,ok=false,code='SUPPORT_UNAVAILABLE',payloadJson='{}'})
          advance(2);statusReply(sent[2].id,{known=false});advance(2);statusReply(sent[3].id,{known=false});advance(2)
          assert(view._T.submitWait==nil and view.SubmitRequestId=='' and view._T.uploadNextAt==nil)
          view:Submit();assert(sent[#sent].kind=='SUBMIT' and sent[#sent].raw==original.raw)
        ''')

    def test_exact_part_proof_advances_only_next_part_and_rejects_foreign_identity(self):
        self.lua.execute('''
          view:Submit();local original=sent[1];local submission=view.SubmissionId
          advance(10);advance(2)
          statusReply(sent[2].id,{known=true,submissionId=submission,requestId='foreign',part=1,upload={part=1,total=3}})
          assert(view._T.uploadPart==1);advance(2)
          statusReply(sent[3].id,{known=true,submissionId=submission,requestId=original.id,part=1,upload={part=1,total=3}})
          assert(view._T.submitWait==nil and view._T.uploadPart==2)
          advance(1);assert(#sent==4 and sent[4].kind=='SUBMIT')
          local part=_HttpService:JSONDecode(sent[4].raw);assert(part.part==2 and part.submissionId==submission)
          assert(view._T.submitWait.background and #navigations==0)
        ''')

    def test_native_ack_cancels_queued_status_and_late_receipt_never_redirects_reopened_form(self):
        self.lua.execute('''
          view:Submit();local id=sent[1].id;advance(10)
          hide();view.ScreenRoot.Enable=true;view.ScreenRoot.EnabledInHierarchy=true;_UIScreenStateLogic.CurrentScreen='SUPPORT'
          reply(id,{ticketId='ticket:late'});advance(2)
          assert(#sent==1 and view._T.submitWait==nil and view._T.pendingReceipt~=nil and #navigations==0)
        ''')

    def test_plain_reader_keeps_rows_and_bounds_recovery_without_reopening_closed_visit(self):
        self.lua.execute('''
          view.InboxMode=true;view.Rows={{ticketId='known'}};view:Request('LIST','')
          local first=sent[1].id;assert(view.Rows[1].ticketId=='known')
          advance(2);assert(view.RequestId=='' and view._T.inquiryRead.id==first)
          advance(8);advance(2);assert(#sent==2)
          advance(10);advance(2);assert(#sent==3)
          advance(10);advance(100);assert(#sent==3 and view._T.inquiryRead.exhausted)
          hide();readReply('LIST',sent[3].id,{rows={{ticketId='late'}},cursor=''})
          assert(#view.Rows==0 and #navigations==0)
        ''')

    def test_initial_external_export_is_never_recreated_after_missing_ack(self):
        self.lua.execute('''
          view.InboxMode=true;view:Request('READ',_HttpService:JSONEncode({kind='CASE',ticketId='ticket:one',export=true}))
          advance(2);assert(view.RequestId=='');advance(8);advance(100)
          assert(#sent==1 and view._T.inquiryRead.exhausted and #navigations==0)
        ''')

    def test_new_reader_cancels_previous_visit_and_ignores_old_result(self):
        self.lua.execute('''
          view.InboxMode=true;view:Request('LIST','');local old=sent[1].id
          advance(2);view:Request('LIST','next-cursor');local current=sent[2].id
          readReply('LIST',old,{rows={{ticketId='wrong'}},cursor=''})
          assert(view._T.inquiryRead.id==current)
          readReply('LIST',current,{rows={{ticketId='correct'}},cursor=''})
          advance(100);assert(view.Rows[1].ticketId=='correct' and #sent==2 and view._T.inquiryRead==nil)
        ''')

    def test_native_teardown_cancels_all_read_and_submit_observers(self):
        self.lua.execute('''
          view:Submit();advance(10);view.InboxMode=true;view:Request('LIST','');view:OnEndPlay()
          advance(100);assert(#sent==2 and view._T.submitWait==nil and view._T.inquiryRead==nil)
          assert(next(waiters.PendingReads)==nil and #navigations==0)
        ''')

    def test_known_export_keeps_original_job_and_has_two_status_reads_without_nested_retry(self):
        self.lua.execute('''
          view.InboxMode=true;view.SelectedTicketId='ticket:one'
          view:ShowCaseExport({id='export:original',ticketId='ticket:one',state='SENDING',sent=0,total=2})
          recoveryEnabled=false;advance(35);assert(#sent==0)
          recoveryEnabled=true;advance(0);assert(#sent==1)
          local query=_HttpService:JSONDecode(sent[1].raw);assert(query.exportId=='export:original')
          readReply('READ',sent[1].id,{},false)
          assert(view._T.caseExport.id=='export:original');advance(35);assert(#sent==2)
          advance(10);advance(100);assert(#sent==2 and view._T.caseExport.id=='export:original')
        ''')

    def restore_authored_method(self, name):
        source = (ROOT/'RootDesk/MyDesk/Support/UI/SupportInquiryUILogic.mlua').read_text(encoding='utf-8')
        _, params, body = next(row for row in method_bodies(source) if row[0] == name)
        args = ','.join(['self'] + [p.strip().split()[-1] for p in params.split(',') if p.strip()])
        self.lua.globals().view[name] = self.lua.eval('function('+args+')\n'+lower_compound_assignments(body)+'\nend')

    def test_actual_status_consumer_exception_cannot_skip_original_submission_or_fake_completion(self):
        self.restore_authored_method('Status')
        self.lua.execute('''
          recoveryEnabled=false
          _SupportDiagnosticLogic.Capture=function()return {compact='',rows={}}end
          view:Control('Status').TextGUIRendererComponent=setmetatable({},{__newindex=function()error('STATUS_TEXT_FAILURE')end})
          assert(pcall(function()view:Submit()end),'status presentation suppressed original submission')
          assert(#sent==1);local original=sent[1].id;local frozen=view.SubmissionJson
          advance(2);advance(8);advance(100)
          assert(#sent==1 and view.SubmissionJson==frozen and view._T.submitWait==nil)
          -- The explicit recheck re-sends the same single-part identity; the server answers it from the stored ticket.
          view:Submit();assert(#sent==2 and sent[2].id==original and view._T.submitWait.id==original)
          assert(pcall(function()reply(original,{ticketId='ticket:confirmed'})end))
          assert(view.SubmissionJson=='' and view._T.submitWait==nil and view._T.pendingReceipt.dedupKey=='ticket:confirmed')
          assert(#sent==2)
        ''')

    def test_actual_list_render_exception_clears_reader_and_keeps_authoritative_rows(self):
        self.restore_authored_method('RenderRows')
        self.lua.execute('''
          view.InboxMode=true;recoveryEnabled=false
          controls['Inbox/Row1']=setmetatable({TextGUIRendererComponent={}},{__newindex=function()error('ROW_ENABLE_FAILURE')end})
          assert(pcall(function()view:Request('LIST','')end),'old-list rendering suppressed read')
          assert(#sent==1);local id=sent[1].id
          assert(pcall(function()readReply('LIST',id,{rows={{ticketId='confirmed',category='BUG',createdAtUtcMs=1}},cursor=''})end))
          assert(view.RequestId=='' and view._T.inquiryRead==nil and view.Rows[1].ticketId=='confirmed')
          advance(100);assert(#sent==1 and next(waiters.PendingReads)==nil)
        ''')

    def test_confirmed_receipt_popup_exception_retains_receipt_without_submission_replay(self):
        self.lua.execute('''
          view:Submit();local id=sent[1].id
          hide();reply(id,{ticketId='ticket:confirmed'})
          _UIScreenStateLogic.CurrentScreen='PRODUCT_HOME'
          local original=_NoticePopupLogic.ShowNotice
          _NoticePopupLogic.ShowNotice=function()error('RECEIPT_CONSUMER_FAILURE')end
          assert(pcall(function()advance(1)end))
          assert(view._T.pendingReceipt.dedupKey=='ticket:confirmed' and view.SubmissionJson=='')
          assert(#sent==1 and #notices==0)
          _NoticePopupLogic.ShowNotice=original;advance(1);advance(100)
          assert(view._T.pendingReceipt==nil and #notices==1 and #sent==1)
        ''')


if __name__=='__main__':unittest.main()
