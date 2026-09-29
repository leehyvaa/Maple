"""Run the authored mLua support export against the Oracle support archive contract."""
import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw'))
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from mlua_test_harness import create_harness
from collector import SupportArchive, support_checksum


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.h = create_harness()
        self.h.load_class('SupportCaseDiscordStorageLogic')
        self.lua = self.h.lua
        self.lua.execute('''
            sender=_SupportCaseDiscordStorageLogic
            _UtilLogic.ElapsedSeconds=1
            _UtilLogic.NewGuid=function() return '01234567-89ab-cdef-0123-456789abcdef' end
            _OperatorAuthorizationLogic={CanReadSupportCase=function(_,u) return u=='operator' end}
            transportEnabled=true; transportResult=true
            _LiveOpsTransportStorageLogic={
                Configuration=function() return transportEnabled and {enabled=true,url='https://archive.example'} or {} end,
                Request=function(_,route,doc) return {ok=true,exportId=doc.exportId,ticketId=doc.ticketId,
                    downloadToken='abc.def',expiresAtMs=300000} end,
                Send=function(_,document) deliveredDocument=document return transportResult end}
            _UtcSchedulePolicyLogic={NowUtcMs=function() return 1000 end}
            Environment={WorldId='ce68c2b7c6484eaa9b7651ffbf40fccb',IsPublishedPlay=function() return false end}
        ''')

    def bundle(self):
        return {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-fixture',
                'inquiry': {'body': '한글🙂' * 1000}, 'serverResponses': {'status': 'OK'}}

    def test_checksum_matches_server_for_utf8_bytes(self):
        for text in ['', 'f', 'fo', 'foo', '한글🙂', '한글🙂' * 900]:
            self.lua.globals().sample = text
            self.assertEqual(self.lua.eval('sender:Checksum(sample)'), support_checksum(text.encode('utf-8')))
            self.assertEqual(base64.b64decode(self.lua.eval('sender:Base64(sample)')), text.encode('utf-8'))

    def test_actual_mlua_document_is_accepted_and_separate(self):
        raw = json.dumps(self.bundle(), ensure_ascii=False, separators=(',', ':'))
        self.lua.globals().sample = raw
        self.lua.execute('''
            result=sender:Queue('operator','ticket:fixture:1234567890123456',sample,9999999)
            assert(result.ok)
            job=sender._T.jobs[result.caseExport.id]
            documentJson=_HttpService:JSONEncode(sender:Document(job))
        ''')
        document = json.loads(self.lua.eval('documentJson'))
        with tempfile.TemporaryDirectory() as directory:
            archive = SupportArchive(Path(directory) / 'support.sqlite')
            first = archive.ingest(document)
            self.assertEqual(first['ackId'], document['exportId'])
            self.assertEqual(archive.ingest(document)['sha256'], first['sha256'])
            listed = archive.list(document['worldId'], 'MAKER')
            self.assertEqual((len(listed['cases']), listed['cases'][0]['caseId']), (1, 'case-fixture'))
            downloaded, status = archive.file(document['exportId'])
            self.assertEqual(json.loads(downloaded), self.bundle())
            self.assertEqual(status['sha256'], first['sha256'])

    def test_success_retry_configuration_and_access_states(self):
        self.lua.execute('''
            assert(not sender:Queue('intruder','ticket:x','{}',9999999).ok)
            transportEnabled=false
            assert(sender:Queue('operator','ticket:x','{}',9999999).code=='ARCHIVE_NOT_CONFIGURED')
            transportEnabled=true
            local first=sender:Queue('operator','ticket:x','{}',9999999)
            assert(sender:Queue('operator','ticket:x','{}',9999999).caseExport.id==first.caseExport.id)
            assert(sender:Queue('operator','ticket:x','{"changed":true}',9999999).code=='EXPORT_BUSY')
            assert(sender._T.jobs[first.caseExport.id].raw=='{}')
            assert(sender:Queue('operator','ticket:y','{}',9999999).code=='EXPORT_BUSY')
            assert(not sender:Status('intruder','ticket:x',first.caseExport.id).ok)
            job=sender._T.jobs[first.caseExport.id]
            transportResult=false
            sender:Process(job); assert(job.state=='SENDING' and job.attempts==1 and job.raw~=nil)
            assert(sender:Queue('operator','ticket:x','{"changed":true}',9999999).code=='EXPORT_BUSY')
            assert(sender._T.jobs[first.caseExport.id].raw=='{}')
            assert(sender:Queue('operator','ticket:x','{}',9999999).caseExport.id==first.caseExport.id)
            transportResult=true
            sender:Process(job); assert(job.state=='STORED' and job.raw==nil)
            local view=sender:View(job)
            assert(view.caseExport.state=='STORED' and view.caseExport.sent==1 and view.caseExport.total==1)
            assert(view.caseExport.downloadUrl=='https://archive.example/support/download#abc.def')
            assert(not sender:Status('operator','ticket:y',first.caseExport.id).ok)
        ''')

    def test_permission_revoked_during_upload_never_issues_link(self):
        self.lua.execute('''
            local result=sender:Queue('operator','ticket:x','{}',9999999)
            _LiveOpsTransportStorageLogic.Send=function()
                _OperatorAuthorizationLogic.CanReadSupportCase=function() return false end
                return true
            end
            _LiveOpsTransportStorageLogic.Request=function() error('must not issue') end
            local job=sender._T.jobs[result.caseExport.id]
            sender:Process(job)
            assert(job.state=='FAILED' and job.downloadUrl==nil)
        ''')

    def test_link_retry_does_not_upload_again_and_wrong_case_is_rejected(self):
        self.lua.execute('''
            local result=sender:Queue('operator','ticket:x','{}',9999999)
            local request=_LiveOpsTransportStorageLogic.Request
            _LiveOpsTransportStorageLogic.Request=function() return {ok=false} end
            local job=sender._T.jobs[result.caseExport.id]
            sender:Process(job)
            assert(job.archived and job.state=='SENDING' and job.downloadUrl==nil)
            _LiveOpsTransportStorageLogic.Send=function() error('duplicate upload') end
            _LiveOpsTransportStorageLogic.Request=function(_,route,doc)
                local response=request(nil,route,doc); response.ticketId='ticket:y'; return response
            end
            sender:Process(job); assert(job.state=='SENDING' and job.downloadUrl==nil)
            _LiveOpsTransportStorageLogic.Request=request
            sender:Process(job); assert(job.state=='STORED' and job.downloadUrl~=nil)
            _UtcSchedulePolicyLogic.NowUtcMs=function() return 400000 end
            assert(sender:Status('operator','ticket:x',job.id).code=='CASE_EXPIRED')
        ''')

    def test_conflicting_retry_fails_closed(self):
        raw = json.dumps(self.bundle(), ensure_ascii=False, separators=(',', ':'))
        checksum = support_checksum(raw.encode())
        document = dict(schemaVersion=1, kind='DE_SUPPORT_CASE_EXPORT', exportId='export-identity-0001',
                        ticketId='ticket:a', worldId='world', environment='PUBLISHED',
                        bytes=len(raw.encode()), checksum=checksum,
                        bodyBase64=base64.b64encode(raw.encode()).decode())
        with tempfile.TemporaryDirectory() as directory:
            archive = SupportArchive(Path(directory) / 'support.sqlite')
            archive.ingest(document)
            changed = dict(document, ticketId='ticket:b')
            with self.assertRaisesRegex(ValueError, 'SUPPORT_CONFLICT'):
                archive.ingest(changed)


if __name__ == '__main__':
    unittest.main(verbosity=2)
