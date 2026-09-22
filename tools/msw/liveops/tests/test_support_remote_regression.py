import json
import base64
from pathlib import Path
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
from http.server import ThreadingHTTPServer

LIVEOPS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIVEOPS))
from collector import Archive, SupportArchive, handler, support_checksum
from support_remote import download


class SupportRemoteTests(unittest.TestCase):
    def test_downloads_json_html_and_resumes_without_credentials_in_state(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            archive = Archive(root / 'liveops.sqlite')
            support = SupportArchive(root / 'support.sqlite')
            bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-one',
                      'inquiry': {'body': '<script>untrusted</script>', 'incidentTime': '5분 전'}}
            body = json.dumps(bundle, ensure_ascii=False, separators=(',', ':'))
            raw = body.encode('utf-8')
            support.ingest(dict(kind='DE_SUPPORT_CASE_EXPORT', schemaVersion=1,
                                exportId='support-export-0001', ticketId='ticket:one',
                                worldId='world', environment='MAKER', bytes=len(raw),
                                checksum=support_checksum(raw), bodyBase64=base64.b64encode(raw).decode()))
            token = 's' * 32
            server = ThreadingHTTPServer(('127.0.0.1', 0),
                                         handler(archive, 'i' * 32, None, support, token))
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            output = root / 'SupportExports'
            config = dict(origin=f'http://127.0.0.1:{server.server_port}', token=token,
                          world='world', environment='MAKER')
            try:
                with patch('support_remote.load_config', return_value=config):
                    first = download(root / 'unused.json', output)
                    second = download(root / 'unused.json', output)
                self.assertEqual((len(first), len(second)), (1, 0))
                self.assertEqual(len(list((output / 'MAKER').glob('*.json'))), 1)
                self.assertEqual(len(list((output / 'MAKER').glob('*.html'))), 1)
                state = (output / '.oracle-fetch.json').read_text(encoding='utf-8')
                self.assertNotIn(token, state)
                self.assertEqual(json.loads(state)['cursor'], 1)
            finally:
                server.shutdown()
                server.server_close()
                thread.join(3)


if __name__ == '__main__':
    unittest.main()
