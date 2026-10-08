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
                    downloadToken='abc.def',expiresAtMs=300000,transportOrigin='https://archive.example'} end,
                Send=function(_,document) deliveredDocument=document return transportResult end}
            _LiveOpsTransportStorageLogic.SendWithReceipt=function(_,document)
                if not _LiveOpsTransportStorageLogic:Send(document) then return {ok=false,code='ARCHIVE_DEFERRED'} end
                return {ok=true,ackId=document.exportId,transportOrigin='https://archive.example'}
            end
            _LiveOpsTransportStorageLogic.RequestBound=function(_,route,document,origin)
                assert(origin=='https://archive.example')
                return _LiveOpsTransportStorageLogic:Request(route,document)
            end
            now=1000
            _UtcSchedulePolicyLogic={NowUtcMs=function() return now end}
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

    def test_queue_expiry_during_configuration_and_authorization_creates_no_job(self):
        self.lua.execute('''
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            for _, stage in ipairs({'configuration', 'authorization'}) do
                now=1000; sender._T.jobs=nil
                local accessCalls=0
                _OperatorAuthorizationLogic.CanReadSupportCase=function(_,user)
                    accessCalls=accessCalls+1
                    if stage=='authorization' and accessCalls==2 then now=1001 end
                    return user=='operator'
                end
                _LiveOpsTransportStorageLogic.Configuration=function(...)
                    if stage=='configuration' then now=1001 end
                    return configuration(...)
                end
                local result=sender:Queue('operator','ticket:x','{}',1001)
                assert(not result.ok and result.code=='CASE_EXPIRED',stage)
                assert(next(sender._T.jobs or {})==nil,stage)
            end
        ''')

    def test_process_expiry_during_configuration_and_authorization_never_calls_send(self):
        self.lua.execute('''
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            for _, stage in ipairs({'configuration', 'authorization'}) do
                now=1000; sender._T.jobs=nil
                _LiveOpsTransportStorageLogic.Configuration=configuration
                _OperatorAuthorizationLogic.CanReadSupportCase=function(_,user) return user=='operator' end
                local result=sender:Queue('operator','ticket:x','{}',1001)
                local job=sender._T.jobs[result.caseExport.id]
                local accessCalls=0
                _OperatorAuthorizationLogic.CanReadSupportCase=function(_,user)
                    accessCalls=accessCalls+1
                    if stage=='authorization' and accessCalls==2 then now=1001 end
                    return user=='operator'
                end
                _LiveOpsTransportStorageLogic.Configuration=function(...)
                    if stage=='configuration' then now=1001 end
                    return configuration(...)
                end
                local sends,links=0,0
                _LiveOpsTransportStorageLogic.Send=function() sends=sends+1 return true end
                _LiveOpsTransportStorageLogic.Request=function() links=links+1 return {ok=false} end
                sender:Process(job)
                assert(job.state=='FAILED' and job.code=='EXPIRED_OR_FORBIDDEN' and job.raw==nil,stage)
                assert(sends==0 and links==0 and job.downloadUrl==nil,stage)
            end
        ''')

    def install_authored_transport_with_mock_http(self):
        # Only the native HTTP and configuration ports are replaced. No external call occurs.
        self.h.load_class('LiveOpsTransportStorageLogic', {'Request', 'Send', 'RequestBound', 'SendStoredInquiryArchive'})
        self.lua.execute('''
            configurationCalls=0; expireAtConfigurationCall=0; revokeAtConfigurationCall=0
            operatorAllowed=true
            _OperatorAuthorizationLogic.CanReadSupportCase=function(_,user)
                return operatorAllowed and user=='operator'
            end
            ingestPosts=0; linkPosts=0; mockLinkReady=true
            HttpContentType={ApplicationJson=1}
            _LiveOpsTransportStorageLogic.Configuration=function()
                configurationCalls=configurationCalls+1
                if configurationCalls==expireAtConfigurationCall then now=1001 end
                if configurationCalls==revokeAtConfigurationCall then operatorAllowed=false end
                return {enabled=true,url='https://archive.example',token='fixture-only-token'}
            end
            _HttpService.PostAndWait=function(_,url,raw,contentType,headers)
                assert(contentType==HttpContentType.ApplicationJson)
                assert(headers.Authorization=='Bearer fixture-only-token')
                local document=_HttpService:JSONDecode(raw)
                assert(document.caseActorUserId==nil, 'server actor must never enter archive wire data')
                if string.sub(url,-7)=='/ingest' then
                    ingestPosts=ingestPosts+1
                    return _HttpService:JSONEncode({ok=true,ackId=document.exportId or document.eventId})
                end
                assert(string.sub(url,-21)=='/support/exports/link')
                linkPosts=linkPosts+1
                if not mockLinkReady then return _HttpService:JSONEncode({ok=false}) end
                return _HttpService:JSONEncode({ok=true,exportId=document.exportId,ticketId=document.ticketId,
                    downloadToken='abc.def',expiresAtMs=now+1000})
            end
        ''')

    def test_actual_request_blocks_expiry_during_ingest_and_link_configuration(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            for _, configurationCall in ipairs({3,4}) do
                now=1000; sender._T.jobs=nil; configurationCalls=0
                ingestPosts=0; linkPosts=0; expireAtConfigurationCall=configurationCall
                local result=sender:Queue('operator','ticket:x','{}',1001)
                local job=sender._T.jobs[result.caseExport.id]
                sender:Process(job)
                assert(job.state=='FAILED' and job.code=='EXPIRED_OR_FORBIDDEN' and job.raw==nil)
                assert(job.downloadUrl==nil and linkPosts==0)
                assert(ingestPosts==(configurationCall==3 and 0 or 1))
            end
        ''')

    def test_actual_request_blocks_revocation_during_ingest_and_link_configuration(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            for _, configurationCall in ipairs({3,4}) do
                now=1000; sender._T.jobs=nil; configurationCalls=0; operatorAllowed=true
                ingestPosts=0; linkPosts=0; revokeAtConfigurationCall=configurationCall
                local result=sender:Queue('operator','ticket:x','{}',9999999)
                local job=sender._T.jobs[result.caseExport.id]
                sender:Process(job)
                assert(now<job.expires, 'revocation must be tested before expiry')
                assert(job.state=='FAILED' and job.code=='EXPIRED_OR_FORBIDDEN' and job.raw==nil)
                assert(job.downloadUrl==nil and linkPosts==0)
                assert(ingestPosts==(configurationCall==3 and 0 or 1))
            end
        ''')

    def test_actual_request_requires_case_actor_and_preserves_normal_case_send(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            local document={kind='DE_SUPPORT_CASE_EXPORT',exportId='fixture',expiresAtUtcMs=9999999}
            assert(_LiveOpsTransportStorageLogic:Request('ingest',document).code=='FORBIDDEN')
            for _, actor in ipairs({'','intruder',42}) do
                document.caseActorUserId=actor
                assert(_LiveOpsTransportStorageLogic:Request('ingest',document).code=='FORBIDDEN')
            end
            assert(ingestPosts==0 and linkPosts==0)
            document.caseActorUserId='operator'
            assert(_LiveOpsTransportStorageLogic:Send(document))
            assert(ingestPosts==1 and linkPosts==0)
            assert(document.caseActorUserId=='operator', 'transport must not mutate its input')
        ''')

    def test_actual_request_rechecks_case_expiry_after_final_authorization_wait(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            _OperatorAuthorizationLogic.CanReadSupportCase=function(_,user)
                now=1001
                return user=='operator'
            end
            local result=_LiveOpsTransportStorageLogic:Request('ingest',
                {kind='DE_SUPPORT_CASE_EXPORT',exportId='fixture',caseActorUserId='operator',expiresAtUtcMs=1001})
            assert(not result.ok and result.code=='CASE_EXPIRED')
            assert(ingestPosts==0 and linkPosts==0)
        ''')

    def test_actual_request_normal_duplicate_and_archived_link_retry(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            local first=sender:Queue('operator','ticket:x','{}',9999999)
            local duplicate=sender:Queue('operator','ticket:x','{}',9999999)
            assert(first.ok and duplicate.caseExport.id==first.caseExport.id)
            local job=sender._T.jobs[first.caseExport.id]
            mockLinkReady=false
            sender:Process(job)
            assert(job.archived and job.state=='SENDING' and ingestPosts==1 and linkPosts==1)
            assert(sender:Queue('operator','ticket:x','{}',9999999).caseExport.id==first.caseExport.id)
            mockLinkReady=true
            sender:Process(job)
            assert(job.state=='STORED' and job.raw==nil and job.downloadUrl~=nil)
            assert(ingestPosts==1 and linkPosts==2)
        ''')

    def test_transient_configuration_preserves_raw_identity_without_http_or_attempt_spend(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            local queued=sender:Queue('operator','ticket:x','{}',9999999)
            local job=sender._T.jobs[queued.caseExport.id]
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            _LiveOpsTransportStorageLogic.Configuration=function()return {status='UNAVAILABLE'}end
            sender:Process(job)
            assert(job.state=='QUEUED' and job.code=='TRANSPORT_CONFIG_UNAVAILABLE')
            assert(job.raw=='{}' and job.id==queued.caseExport.id and job.attempts==0)
            assert(ingestPosts==0 and linkPosts==0 and job.nextAt>_UtilLogic.ElapsedSeconds)
            _LiveOpsTransportStorageLogic.Configuration=configuration
            sender:Process(job)
            assert(job.state=='STORED' and ingestPosts==1 and linkPosts==1)
        ''')

    def test_ingest_origin_revalidation_publishes_link_from_actual_ack_origin(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            _LiveOpsTransportStorageLogic.Configuration=function(...)
                local config=configuration(...)
                if configurationCalls>=3 then config.url='https://second.example' end
                return config
            end
            local post=_HttpService.PostAndWait;urls={}
            _HttpService.PostAndWait=function(self,url,...)
                table.insert(urls,url);return post(self,url,...)
            end
            local queued=sender:Queue('operator','ticket:x','{}',9999999)
            local job=sender._T.jobs[queued.caseExport.id];sender:Process(job)
            assert(job.state=='STORED' and job.archivedOrigin=='https://second.example')
            assert(urls[1]=='https://second.example/ingest' and urls[2]=='https://second.example/support/exports/link')
            assert(job.downloadUrl=='https://second.example/support/download#abc.def')
        ''')

    def test_link_destination_change_defers_without_wrong_link_or_reusing_old_ack(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            _LiveOpsTransportStorageLogic.Configuration=function(...)
                local config=configuration(...)
                if configurationCalls>=4 then config.url='https://second.example' end
                return config
            end
            local queued=sender:Queue('operator','ticket:x','{}',9999999)
            local job=sender._T.jobs[queued.caseExport.id];sender:Process(job)
            assert(job.state=='SENDING' and job.code=='TRANSPORT_DESTINATION_CHANGED')
            assert(not job.archived and job.raw=='{}' and job.downloadUrl==nil)
            assert(ingestPosts==1 and linkPosts==0 and job.attempts==0)
            sender:Process(job)
            assert(job.state=='STORED' and ingestPosts==2 and linkPosts==1)
            assert(job.downloadUrl=='https://second.example/support/download#abc.def')
        ''')

    def test_actual_request_case_deadline_is_fail_closed_and_other_archives_are_preserved(self):
        self.install_authored_transport_with_mock_http()
        self.lua.execute('''
            for _, expiresAt in ipairs({'invalid',0,1000,0/0,math.huge,-math.huge}) do
                local result=_LiveOpsTransportStorageLogic:Request('ingest',
                    {kind='DE_SUPPORT_CASE_EXPORT',exportId='fixture',caseActorUserId='operator',expiresAtUtcMs=expiresAt})
                assert(not result.ok and result.code=='CASE_EXPIRED')
            end
            assert(_LiveOpsTransportStorageLogic:Request('ingest',
                {kind='DE_SUPPORT_CASE_EXPORT',exportId='fixture'}).code=='CASE_EXPIRED')
            assert(_LiveOpsTransportStorageLogic:Request('support/exports/link',
                {exportId='fixture',ticketId='ticket:x'}).code=='CASE_EXPIRED')
            assert(ingestPosts==0 and linkPosts==0)
            assert(_LiveOpsTransportStorageLogic:Send({kind='DE_LIVEOPS_EVENT',eventId='fixture-event'}))
            assert(ingestPosts==1 and linkPosts==0)
        ''')

    def test_duplicate_queue_expired_during_configuration_is_rejected(self):
        self.lua.execute('''
            local first=sender:Queue('operator','ticket:x','{}',1001)
            local job=sender._T.jobs[first.caseExport.id]
            local configuration=_LiveOpsTransportStorageLogic.Configuration
            _LiveOpsTransportStorageLogic.Configuration=function(...)
                now=1001; return configuration(...)
            end
            local duplicate=sender:Queue('operator','ticket:x','{}',1001)
            assert(not duplicate.ok and duplicate.code=='CASE_EXPIRED')
            assert(sender._T.jobs[first.caseExport.id]==job and job.state=='QUEUED')
        ''')

    def test_final_authorization_wait_cannot_publish_an_expired_link(self):
        self.lua.execute('''
            local result=sender:Queue('operator','ticket:x','{}',1001)
            local job=sender._T.jobs[result.caseExport.id]
            local accessCalls=0
            _OperatorAuthorizationLogic.CanReadSupportCase=function()
                accessCalls=accessCalls+1
                if accessCalls==4 then now=1001 end
                return true
            end
            sender:Process(job)
            assert(job.state=='FAILED' and job.code=='EXPIRED_OR_FORBIDDEN' and job.raw==nil)
            assert(job.downloadUrl==nil)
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
