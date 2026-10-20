"""Actual split storage reconstruction and native-call byte accounting on synthetic 500-row evidence."""
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'tools/msw/tests/storage'))
import support_full_logs_regression as fixture


class SupportSubmissionBlobProofTests(unittest.TestCase):
    def setUp(self):
        fixture.FullLogsTests.setUp(self)
        self.h.load_class('GameRequestBridgeSupportInquiryLogic')
        self.lua.execute('''
          bridge={Entity=owner,_T=session};channel=_GameRequestBridgeSupportInquiryLogic
          io={gets=0,batches=0,keys=0,bytes=0,credits=0};justCommitted=false
          local get=storage.GetAndWait;local batch=storage.BatchGetAndWait;local transact=storage.TransactSetByInfoAndWait
          function charge(key)
            local raw=db[key] or '';io.keys=io.keys+1;io.bytes=io.bytes+#raw
            io.credits=io.credits+math.max(1,math.ceil(#raw/4000))
          end
          storage.GetAndWait=function(s,key)
            io.gets=io.gets+1;charge(key)
            if justCommitted then justCommitted=false;return 1000006,nil end
            return get(s,key)
          end
          storage.BatchGetAndWait=function(s,keys)
            io.batches=io.batches+1;for _,key in ipairs(keys)do charge(key)end
            return batch(s,keys)
          end
          storage.TransactSetByInfoAndWait=function(s,values)
            assert(transact(s,values)==0);justCommitted=true;return 1000001
          end
          function unknownUpload()
            local result
            for i=1,total do
              result=_SupportInquiryApplicationLogic:Upload(owner,session,id,part(i))
              assert(result.ok or i==total)
            end
            assert(not result.ok and result.code=='DELIVERY_UNCONFIRMED' and session.supportPendingWitness~=nil)
            local wire=part(total);wire.submissionId=id
            channel:RememberSubmission(bridge,_HttpService:JSONEncode(wire),'final-part',result)
            return result
          end
          function query()
            return channel:SubmissionStatus(bridge,{submissionId=id,requestId='final-part',part=total}).submissionStatus
          end
          function resetIO()io={gets=0,batches=0,keys=0,bytes=0,credits=0}end
        ''')

    def test_lost_native_ack_full_blob_witness_confirms_with_one_bounded_read_and_no_write(self):
        self.lua.execute('''
          local result=unknownUpload();resetIO();local proof=query()
          assert(proof.known and proof.ticketId==result.ticketId and atomic==1)
          local manifest=_HttpService:JSONDecode(db[result.ticketId]).blob
          assert(io.gets==1 and io.batches==1 and io.keys==manifest.total+1)
          assert(session.supportPendingWitness==nil)
          measured={headerBytes=#db[result.ticketId],blobBytes=manifest.bytes,parts=manifest.total,
            getCalls=io.gets,batchCalls=io.batches,keys=io.keys,bytes=io.bytes,credits=io.credits}
          query();assert(io.gets==1 and io.batches==1 and atomic==1)
        ''')
        measured=self.lua.globals().measured
        print('synthetic support proof: '+', '.join(f'{key}={measured[key]}' for key in
            ['headerBytes','blobBytes','parts','getCalls','batchCalls','keys','bytes','credits']))

    def test_missing_then_checksum_mismatch_caps_two_reads_preserves_witness_and_quota(self):
        self.lua.execute('''
          local result=unknownUpload();local header=_HttpService:JSONDecode(db[result.ticketId])
          local key='supportblob:'..header.blob.id..':2';local original=db[key]
          local quota=db['quota:profile'];resetIO();db[key]=nil
          assert(not query().known and io.gets==1 and io.batches==1)
          db[key]=string.rep('z',#original)
          assert(not query().known and io.gets==2 and io.batches==2)
          db[key]=original
          for i=1,10 do assert(not query().known)end
          assert(io.gets==2 and io.batches==2 and session.supportPendingWitness~=nil)
          assert(atomic==1 and db['quota:profile']==quota)
        ''')


if __name__=='__main__':unittest.main()
