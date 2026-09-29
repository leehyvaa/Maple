"""Offline report integrity and untrusted inquiry handling."""
import html
import base64
import hashlib
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'liveops'))
from support_case_html import render, save_report


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.json_text = []
        self.in_json = False

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        if tag == 'pre' and dict(attrs).get('id') == 'case-json':
            self.in_json = True

    def handle_endtag(self, tag):
        if tag == 'pre':
            self.in_json = False

    def handle_data(self, text):
        if self.in_json:
            self.json_text.append(text)


class ReportTests(unittest.TestCase):
    def fixture(self):
        return {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': '../../CON:한글',
                'inquiry': {'body': '</pre><script>alert(1)</script><img src="https://example.com"> 한글'},
                'clientTimeline': [{'evidenceId': 'C1'}], 'serverResponses': {'rows': ['S1']},
                'newUnknownField': {'preserved': True}}

    def test_untrusted_text_is_inert_and_all_fields_survive(self):
        bundle = self.fixture()
        page, _ = render(bundle)
        parser = Tags()
        parser.feed(page)
        self.assertFalse({'img', 'iframe', 'object'} & set(parser.tags))
        self.assertEqual(parser.tags.count('script'), 1)
        script = page.split('<script>', 1)[1].split('</script>', 1)[0]
        digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", page)
        self.assertNotIn('alert(1)', script)
        self.assertEqual(json.loads(''.join(parser.json_text)), bundle)
        self.assertIn(html.escape(json.dumps(bundle['inquiry']['body'], ensure_ascii=False)), page)
        self.assertIn('미포함 / 미조회', page)

    def test_incident_estimate_is_escaped_and_time_filter_keeps_original(self):
        bundle = self.fixture()
        bundle['inquiry']['incidentTime'] = '<img src=x> 약 5분 전'
        bundle['clientCapturedAtUtcMs'] = 1700000000000
        page, _ = render(bundle)
        self.assertIn('&lt;img src=x&gt; 약 5분 전', page)
        self.assertIn('id="apply-range"', page)
        self.assertIn('id="save-selection"', page)
        parser = Tags(); parser.feed(page)
        self.assertEqual(json.loads(''.join(parser.json_text)), bundle)

    def test_filename_stays_inside_directory_and_changed_export_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            bundle = self.fixture()
            first = save_report(bundle, directory)
            self.assertEqual(first.parent, Path(directory).resolve())
            self.assertEqual(first, save_report(bundle, directory))
            bundle['serverResponses']['rows'].append('S2')
            second = save_report(bundle, directory)
            self.assertNotEqual(first, second)
            self.assertTrue(first.exists() and second.exists())
            self.assertEqual(len(list(Path(directory).iterdir())), 2)

    def test_invalid_input_produces_no_report(self):
        with tempfile.TemporaryDirectory() as directory:
            for bundle in [None, {}, {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 2}]:
                with self.assertRaises(ValueError):
                    save_report(bundle, directory)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == '__main__':
    unittest.main()
