"""Producer/collector contracts using synthetic stored inquiry evidence only."""
import base64
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from collector import SupportArchive, support_checksum
from support_download import SupportDownloads
from support_remote import Client


class AutoReceiverContractTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.archive = SupportArchive(self.root / 'support.sqlite')

    def document(self):
        identity = ('support-auto-v1-PUBLISHED-' + 'w' * 32 + '-' + 'p' * 32 + '-'
                    + '12345678-1234-1234-1234-123456789abc')
        bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'synthetic-submission',
                  'archiveSource': 'AUTO_STORED_INQUIRY', 'archiveFormatVersion': 1,
                  'exportMode': 'SUBMISSION', 'inquiry': {'body': 'synthetic frozen evidence'},
                  'constraints': {'automaticCompensationAllowed': False}}
        raw = json.dumps(bundle, separators=(',', ':')).encode()
        return dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1, exportId=identity,
                    ticketId='ticket:synthetic:submission', worldId='w' * 32, environment='PUBLISHED',
                    archiveSource='AUTO_STORED_INQUIRY', archiveFormatVersion=1,
                    bytes=len(raw), checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode())

    def assert_durable_retry_and_download(self, document):
        raw = base64.b64decode(document['bodyBase64'])
        first = self.archive.ingest(document)
        reopened = SupportArchive(self.archive.filename)
        second = reopened.ingest(copy.deepcopy(document))
        self.assertEqual(first, second)
        self.assertEqual(first['ackId'], document['exportId'])
        self.assertEqual(first['sha256'], hashlib.sha256(raw).hexdigest())
        self.assertEqual(first['durability'], 'LOCAL_COMMITTED')
        cases = [row for row in reopened.list(document['worldId'], document['environment'])['cases']
                 if row['exportId'] == document['exportId']]
        self.assertEqual(len(cases), 1)
        self.assertEqual(reopened.file(document['exportId'])[0], raw)
        downloads = SupportDownloads(reopened, 'synthetic-ingest-key-value-32chars')
        query = {key: document[key] for key in ('exportId', 'ticketId', 'worldId', 'environment')}
        token = downloads.issue(query)['downloadToken']
        self.assertEqual(downloads.file(token, 'json')[0], raw)
        self.assertIn(b'synthetic', downloads.file(token, 'html')[0])
        client = Client(dict(origin='https://collector.invalid', token='synthetic-read-key-value-32chars',
                             world=document['worldId'], environment=document['environment']))
        client.request = lambda *a, **kw: (raw, {'ETag': '"' + first['sha256'] + '"'})
        self.assertEqual(client.file(cases[0])[0], raw)
        conflict = dict(document, environment='MAKER' if document['environment'] == 'PUBLISHED' else 'PUBLISHED')
        with self.assertRaisesRegex(ValueError, 'SUPPORT_CONFLICT'):
            reopened.ingest(conflict)
        self.assertEqual(reopened.file(document['exportId'])[0], raw)

    def test_long_automatic_identity_retries_and_downloads_with_existing_scope_checks(self):
        document = self.document()
        self.assertGreater(len(document['exportId']), 80)
        self.assert_durable_retry_and_download(document)
        maximum = dict(document, exportId='support-auto-v1-' + 'x' * 240)
        self.assertEqual(len(maximum['exportId']), 256)
        self.assert_durable_retry_and_download(maximum)
        legacy_body = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'synthetic-legacy',
                       'inquiry': {'body': 'synthetic legacy manual'},
                       'constraints': {'automaticCompensationAllowed': False}}
        raw = json.dumps(legacy_body, separators=(',', ':')).encode()
        legacy = dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                      exportId='0123456789abcdef0123456789abcdef', ticketId='ticket:manual:legacy',
                      worldId='legacy-world', environment='MAKER', bytes=len(raw),
                      checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode())
        self.assert_durable_retry_and_download(legacy)

    def test_manual_length_limit_and_automatic_version_body_bounds_remain_closed(self):
        automatic = self.document()
        for updates in ({'archiveSource': 'MANUAL'}, {'archiveFormatVersion': 2}, {'archiveFormatVersion': True},
                        {'archiveFormatVersion': 1.0}, {'archiveFormatVersion': '1'},
                        {'exportId': 'manual-' + 'x' * 100},
                        {'exportId': 'support-auto-v1-' + 'x' * 242}):
            with self.subTest(updates=list(updates)):
                with self.assertRaises(ValueError):
                    self.archive.ingest(dict(automatic, **updates))
        wrong_body = json.loads(base64.b64decode(automatic['bodyBase64']))
        wrong_body['archiveFormatVersion'] = 2
        raw = json.dumps(wrong_body, separators=(',', ':')).encode()
        with self.assertRaisesRegex(ValueError, 'SUPPORT_BODY'):
            self.archive.ingest(dict(automatic, bodyBase64=base64.b64encode(raw).decode(),
                                     bytes=len(raw), checksum=support_checksum(raw)))
        self.assertEqual(self.archive.list('w' * 32, 'PUBLISHED')['cases'], [])

    @unittest.skipUnless(importlib.util.find_spec('lupa'), 'Requires existing Python+lupa producer harness')
    def test_actual_a_immutable_builder_to_collector_after_ack_loss(self):
        sys.path.insert(0, str(ROOT / 'tools/msw'))
        from mlua_test_harness import create_harness
        h = create_harness()
        h.load_class('SupportInquiryArchiveStorageLogic', {'ExportId', 'FrozenBody'})
        h.load_class('SupportCaseDiscordStorageLogic', {'Base64', 'Checksum'})
        h.lua.execute('''
            local world=string.rep('w',32);local profile=string.rep('p',32)
            local guid='12345678-1234-1234-1234-123456789abc'
            local key='ticket:'..profile..':'..guid
            local ticket={ticketId=key,category='BUG',body='synthetic frozen 한글 evidence',incidentTime='synthetic',
                createdAtUtcMs=100000,clientCapturedAtUtcMs=99000,submissionBuildId='synthetic-build',
                diagnosticFormat=3,diagnosticsCompact='OPEN_MANUAL|OPEN|5|1|0',diagnosticSummary={omittedEvents=0},
                serverEvidence={status='CAPTURED'},serverResponses={status='CAPTURED',rows={{atUtcMs=99900,build='synthetic-build'}}}}
            local worker=_SupportInquiryArchiveStorageLogic;local state={formatVersion=1}
            local first=worker:FrozenBody(ticket,state);assert(first.ok)
            ticket.archive={state='RETRY',attempts=10};_UtilLogic.ElapsedSeconds=999999
            local second=worker:FrozenBody(ticket,state);assert(second.ok and second.raw==first.raw)
            producerDocument=_HttpService:JSONEncode({kind='DE_SUPPORT_CASE_EXPORT',schemaVersion=1,
                exportId=worker:ExportId(key,world,'PUBLISHED'),ticketId=key,worldId=world,environment='PUBLISHED',
                archiveSource='AUTO_STORED_INQUIRY',archiveFormatVersion=1,
                bytes=first.bytes,checksum=first.checksum,bodyBase64=_SupportCaseDiscordStorageLogic:Base64(first.raw)})
        ''')
        self.assert_durable_retry_and_download(json.loads(h.lua.globals().producerDocument))


if __name__ == '__main__':
    unittest.main()
