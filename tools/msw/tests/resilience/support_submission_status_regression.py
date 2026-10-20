"""Exact inquiry ACK and failure-only durable witness proof; local synthetic storage ports only."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw'))
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import support_inquiry_regression as support_fixture


class SupportSubmissionStatusTests(unittest.TestCase):
    def setUp(self):
        support_fixture.SupportInquiryTests.setUp(self)
        self.h.load_class('GameRequestBridgeSupportInquiryLogic')
        self.lua.execute('''
          bridge={Entity=owner,_T=owner._T};channel=_GameRequestBridgeSupportInquiryLogic
          _RequestPayloadCodecLogic={DecodeRequestJson=function(_,raw)return _HttpService:JSONDecode(raw)end}
          _DataStorageService=setmetatable({},{__index=function()error('NO_NATIVE_STORAGE')end})
          function query(id,part,submission)
            return channel:SubmissionStatus(bridge,{kind='SUBMISSION_STATUS',requestId=id or request,
              submissionId=submission or request,part=part or 0}).submissionStatus
          end
          function submit()
            return channel:Process(bridge,'SUBMIT',_HttpService:JSONEncode(data),request)
          end
          function uncertainWrite(_,ticket)
            writes=writes+1;tickets[ticket.ticketId]=ticket
            return {ok=false,code='DELIVERY_UNCONFIRMED'}
          end
        ''')

    def test_normal_submit_records_metadata_and_status_adds_zero_storage_calls(self):
        self.lua.execute('''
          local result=submit();assert(result.ok and reads==1 and writes==1)
          local status=query();assert(status.known and status.ticketId==result.ticketId and reads==1 and writes==1)
          local row=bridge._T.supportSubmissionObservations.rows[request]
          assert(row.body==nil and row.input==nil and row.diagnosticsCompact==nil and owner._T.supportPendingWitness==nil)
          assert(channel:Process(bridge,'READ',_HttpService:JSONEncode({kind='SUBMISSION_STATUS',
            requestId=request,submissionId=request,part=0}),'query').submissionStatus.known)
          assert(reads==1 and writes==1)
          owner.PlayerComponent.ProfileCode='different'
          assert(not query().known and reads==1 and writes==1)
        ''')

    def test_part_ack_requires_exact_actor_submission_request_and_part(self):
        self.lua.execute('''
          local raw=_HttpService:JSONEncode({kind='SUPPORT_UPLOAD',submissionId=request,part=2,total=3,text='private'})
          channel:RememberSubmission(bridge,raw,'part-request',{ok=true,code='OK',upload={part=2,total=3}})
          local status=query('part-request',2);assert(status.known and status.upload.part==2 and status.ticketId==nil)
          assert(not query('foreign',2).known and not query('part-request',1).known)
          assert(not query('part-request',2,'different-submission-0000').known)
          local other={Entity=owner,_T={}}
          assert(not channel:SubmissionStatus(other,{submissionId=request,requestId='part-request',part=2}).submissionStatus.known)
          assert(reads==0 and writes==0)
        ''')

    def test_unknown_commit_uses_exact_sanitized_witness_once_and_never_resubmits(self):
        self.lua.execute('''
          _SupportInquiryStorageLogic.Write=uncertainWrite
          local result=submit();assert(not result.ok and reads==1 and writes==1 and owner._T.supportPendingWitness~=nil)
          local status=query();assert(status.known and status.ticketId==result.ticketId and reads==2 and writes==1)
          assert(owner._T.supportPendingWitness==nil)
          query();assert(reads==2 and writes==1)
        ''')

    def test_missing_or_changed_witness_never_means_not_submitted_and_caps_reads_at_two(self):
        self.lua.execute('''
          _SupportInquiryStorageLogic.Write=uncertainWrite
          local result=submit();local original=tickets[result.ticketId];tickets[result.ticketId]=nil
          assert(not query().known and reads==2)
          tickets[result.ticketId]=original;original.incidentTime='different'
          assert(not query().known and reads==3)
          original.incidentTime=''
          for i=1,10 do assert(not query().known)end
          assert(reads==3 and writes==1 and owner._T.supportPendingWitness~=nil)
        ''')

    def test_changed_native_owner_never_reads_another_profiles_witness(self):
        self.lua.execute('''
          _SupportInquiryStorageLogic.Write=uncertainWrite;submit()
          owner.PlayerComponent.ProfileCode='replacement'
          assert(not query().known and reads==1 and writes==1)
        ''')

    def test_observation_cache_is_bounded_and_expired_proof_does_not_read_storage(self):
        self.lua.execute('''
          for i=1,70 do
            channel:RememberSubmission(bridge,_HttpService:JSONEncode({kind='SUPPORT_UPLOAD',submissionId=request,part=i,total=70}),
              'part-'..i,{ok=true,code='OK',upload={part=i,total=70}})
          end
          local cache=bridge._T.supportSubmissionObservations;assert(#cache.order==64 and cache.rows['part-1']==nil)
          assert(query('part-70',70).known)
          now=now+300001;assert(not query('part-70',70).known and reads==0 and writes==0)
        ''')


if __name__=='__main__':unittest.main()
