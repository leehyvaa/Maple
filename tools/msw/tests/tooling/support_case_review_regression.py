import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/liveops'))
from support_case_review import assemble, review, write_packet


class CasePacketTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.bundle = {'kind': 'DE_SUPPORT_CASE', 'schemaVersion': 1, 'caseId': 'case-one',
                       'serverEvidence': {'status': 'PARTIAL', 'records': [], 'unmatchedReferences': ['r1']},
                       'payment': {'status': 'NOT_FOUND'}, 'reproduction': {'status': 'ARCHIVE_NOT_RETAINED'}}

    def file(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
        return path

    def parts(self):
        raw = json.dumps(self.bundle, ensure_ascii=False)
        return [dict(kind='DE_SUPPORT_CASE_PART', token='token', part=i+1, total=2, text=text)
                for i, text in enumerate([raw[:40], raw[40:]])]

    def test_out_of_order_parts_assemble_and_duplicate_same_is_safe(self):
        a, b = self.parts()
        self.assertEqual(assemble([self.file('b', b), self.file('a', a), self.file('dup', a)]), self.bundle)

    def test_missing_mixed_and_conflicting_parts_are_rejected(self):
        a, b = self.parts()
        with self.assertRaises(ValueError):
            assemble([self.file('a', a)])
        with self.assertRaises(ValueError):
            assemble([self.file('a', a), self.file('b', dict(b, token='other'))])
        with self.assertRaises(ValueError):
            assemble([self.file('a', a), self.file('b', b), self.file('bad', dict(a, text='changed'))])

    def test_missing_receipt_does_not_authorize_compensation(self):
        result = review(self.bundle)
        self.assertFalse(result['automaticCompensationAllowed'])
        self.assertEqual(result['defaultIfNoConclusiveEvidence'], 'INSUFFICIENT_EVIDENCE')
        self.assertEqual(result['assessments'], [])

    def test_unicode_and_fixture_are_preserved_without_execution(self):
        self.bundle['reproduction'] = {'status': 'REPLAY_DATA_LOADED', 'archive': {'seed': 123, 'decisionTrace': [{'command': '한글'}]}}
        loaded = assemble([self.file('case.json', self.bundle)])
        result = write_packet(loaded, self.root / 'packet')
        self.assertFalse(result['deterministicResimulationVerified'])
        fixture = json.loads((self.root / 'packet/replay-fixture.json').read_text(encoding='utf-8'))
        self.assertEqual(fixture['reproduction']['archive']['decisionTrace'][0]['command'], '한글')
        self.assertTrue((self.root / 'packet/LLM_REVIEW.md').exists())

    def test_unknown_schema_is_not_silently_reinterpreted(self):
        with self.assertRaises(ValueError):
            assemble([self.file('future', dict(self.bundle, schemaVersion=2))])


if __name__ == '__main__':
    unittest.main(verbosity=2)
