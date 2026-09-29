"""Identity collisions must fail closed without weakening analytics privacy."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analytics_contracts import ContractError
from analytics_store import import_documents, meta_map, open_ready


SECRET = 'identity-conflict-synthetic-key-32'
PRIVATE_PROFILE = 'PRIVATE_IDENTITY_PROFILE_QZ918'


def event(subject=PRIVATE_PROFILE, when=100):
    return {
        'event_name': 'account_created', 'event_version': 1,
        'event_id': 'identity-event', 'source_authority': 'SERVER_COMMITTED',
        'subject_ref': subject, 'occurred_at_utc_ms': when,
        'payload': {'created_at_utc_ms': 100},
    }


def batch(identity, entry=None, boot='identity-boot'):
    return {
        'kind': 'DE_ANALYTICS_BATCH', 'schemaVersion': 1, 'batchId': identity,
        'worldId': 'identity-world', 'environment': 'MAKER', 'producerBootId': boot,
        'events': [entry or event()],
    }


def account_export():
    return {
        'kind': 'DE_ACCOUNT_EXPORT', 'schemaVersion': 1,
        'worldId': 'identity-world', 'environment': 'MAKER',
        'profileCode': PRIVATE_PROFILE, 'exportId': 'same-export',
        'observedAtUtcMs': 100, 'complete': True,
        'domains': {
            'Characters': {'data': {'characters': {
                'c1': {'characterId': PRIVATE_PROFILE + ':character', 'level': 1},
            }}},
            'Inventory': {'data': {'items': {
                'e1': {'itemInstanceId': PRIVATE_PROFILE + ':equipment', 'powerScore': 10},
            }}},
            'RunHistory': {'data': {'entries': {
                'r1': {'runId': PRIVATE_PROFILE + ':run', 'dungeonId': 'test-dungeon',
                       'settlementOutcome': 'SUCCESS'},
            }}},
            'PrivateSave': {'data': {'note': 'PRIVATE_SAVE_DOMAIN_QZ918'}},
        },
    }


class AnalyticsIdentityConflictRegressionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def test_document_identity_compares_valid_stored_semantics_and_preserves_ready(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            with self.subTest(profile=profile):
                exact = batch('same-document')
                duplicate_path = self.root / f'{profile}-duplicate.sqlite'
                imported = import_documents(
                    duplicate_path, [exact, copy.deepcopy(exact)], profile, SECRET, as_of=200)
                self.assertEqual(imported['counts']['duplicate'], 1)
                self.assertEqual(imported['counts']['conflict'], 0)
                db = open_ready(duplicate_path)
                try:
                    raw = db.execute('SELECT body_json FROM raw_records').fetchone()[0]
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0], 1)
                    if profile == 'ANALYTICS':
                        self.assertNotIn(PRIVATE_PROFILE, raw)
                    else:
                        self.assertIn(PRIVATE_PROFILE, raw)
                finally:
                    db.close()

                invalid = copy.deepcopy(exact)
                invalid['events'][0]['payload']['created_at_utc_ms'] = 'invalid-time'
                with self.assertRaises(ContractError) as invalid_raised:
                    import_documents(
                        self.root / f'{profile}-invalid-duplicate.sqlite',
                        [exact, invalid], profile, SECRET, as_of=200)
                self.assertEqual(invalid_raised.exception.code, 'FIELD_TYPE')

                ready_path = self.root / f'{profile}-preserved.sqlite'
                baseline = import_documents(
                    ready_path, [batch('ready-document')], profile, SECRET, as_of=150)
                changed = batch('same-document', event(when=101))
                with self.assertRaises(ContractError) as raised:
                    import_documents(
                        ready_path, [exact, changed], profile, SECRET, as_of=200)
                self.assertEqual(raised.exception.code, 'DOCUMENT_CONFLICT')
                preserved = open_ready(ready_path)
                try:
                    self.assertEqual(meta_map(preserved)['package_id'], baseline['package_id'])
                    self.assertEqual(preserved.execute('SELECT COUNT(*) FROM events').fetchone()[0], 1)
                finally:
                    preserved.close()

    def test_event_identity_compares_semantics_across_distinct_batches(self):
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            with self.subTest(profile=profile):
                unchanged = event()
                duplicate_path = self.root / f'{profile}-event-duplicate.sqlite'
                imported = import_documents(
                    duplicate_path,
                    [batch('batch-a', unchanged), batch('batch-b', copy.deepcopy(unchanged))],
                    profile, SECRET, as_of=200)
                self.assertEqual(imported['counts']['duplicate'], 1)
                db = open_ready(duplicate_path)
                try:
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM events').fetchone()[0], 1)
                    self.assertEqual(db.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0], 2)
                finally:
                    db.close()

                repacked_path = self.root / f'{profile}-event-repacked.sqlite'
                repacked = import_documents(
                    repacked_path,
                    [batch('repack-a', unchanged, boot='wrapper-boot-a'),
                     batch('repack-b', copy.deepcopy(unchanged), boot='wrapper-boot-b')],
                    profile, SECRET, as_of=200)
                self.assertEqual(repacked['counts']['duplicate'], 1)
                repacked_db = open_ready(repacked_path)
                try:
                    self.assertEqual(repacked_db.execute('SELECT COUNT(*) FROM events').fetchone()[0], 1)
                    self.assertEqual(repacked_db.execute('SELECT COUNT(*) FROM raw_records').fetchone()[0], 2)
                finally:
                    repacked_db.close()

                changed_subject = event(subject='OTHER_PRIVATE_IDENTITY_PROFILE_QZ918')
                with self.assertRaises(ContractError) as raised:
                    import_documents(
                        self.root / f'{profile}-event-conflict.sqlite',
                        [batch('batch-c', unchanged), batch('batch-d', changed_subject)],
                        profile, SECRET, as_of=200)
                self.assertEqual(raised.exception.code, 'EVENT_CONFLICT')

                explicit_a = event()
                explicit_a['producer_boot_id'] = 'explicit-event-boot-a'
                explicit_b = copy.deepcopy(explicit_a)
                explicit_b['producer_boot_id'] = 'explicit-event-boot-b'
                with self.assertRaises(ContractError) as producer_raised:
                    import_documents(
                        self.root / f'{profile}-event-producer-conflict.sqlite',
                        [batch('batch-e', explicit_a, boot='wrapper-same'),
                         batch('batch-f', explicit_b, boot='wrapper-same')],
                        profile, SECRET, as_of=200)
                self.assertEqual(producer_raised.exception.code, 'EVENT_CONFLICT')

    def assert_export_conflict_preserves_ready(self, changed):
        original = account_export()
        for profile in ('ANALYTICS', 'OWNER_INSPECTION'):
            with self.subTest(profile=profile):
                path = self.root / f'{profile}-export.sqlite'
                import_documents(path, [original], profile, SECRET)
                before = path.read_bytes()
                with self.assertRaises(ContractError) as raised:
                    import_documents(path, [original, changed], profile, SECRET)
                self.assertEqual(raised.exception.code, 'DOCUMENT_CONFLICT')
                self.assertEqual(path.read_bytes(), before)
                if profile == 'ANALYTICS':
                    for artifact in self.root.glob(f'{path.name}*'):
                        for private in (PRIVATE_PROFILE, 'PRIVATE_SAVE_DOMAIN_QZ918', SECRET):
                            self.assertNotIn(private.encode(), artifact.read_bytes())

    def test_changed_character_level_under_same_export_id_is_not_a_duplicate(self):
        changed = account_export()
        changed['domains']['Characters']['data']['characters']['c1']['level'] = 99
        self.assert_export_conflict_preserves_ready(changed)

    def test_changed_equipment_under_same_export_id_is_not_a_duplicate(self):
        changed = account_export()
        changed['domains']['Inventory']['data']['items']['e1']['powerScore'] = 999
        self.assert_export_conflict_preserves_ready(changed)

    def test_changed_run_outcome_under_same_export_id_is_not_a_duplicate(self):
        changed = account_export()
        changed['domains']['RunHistory']['data']['entries']['r1']['settlementOutcome'] = 'DEFEAT'
        self.assert_export_conflict_preserves_ready(changed)

    def test_identical_account_export_retry_stays_private_and_idempotent(self):
        document = account_export()
        original = copy.deepcopy(document)
        retry = dict(reversed(list(copy.deepcopy(document).items())))
        path = self.root / 'export-retry.sqlite'
        result = import_documents(path, [document, retry], 'ANALYTICS', SECRET)
        self.assertEqual(result['counts']['accepted'], 1)
        self.assertEqual(result['counts']['duplicate'], 1)
        db = open_ready(path)
        try:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM account_snapshots').fetchone()[0], 1)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM collection_items').fetchone()[0], 2)
            self.assertEqual(db.execute('SELECT COUNT(*) FROM runs').fetchone()[0], 1)
            raw = json.loads(db.execute('SELECT body_json FROM raw_records').fetchone()[0])
            self.assertNotIn('domains', raw)
        finally:
            db.close()
        self.assertEqual(document, original)
        self.assertEqual(retry, original)
        for private in (PRIVATE_PROFILE, 'PRIVATE_SAVE_DOMAIN_QZ918', SECRET):
            self.assertNotIn(private.encode(), path.read_bytes())

    def test_new_export_id_retains_changed_collection_facts(self):
        first = account_export()
        second = copy.deepcopy(first)
        second['exportId'] = 'next-export'
        second['observedAtUtcMs'] = 200
        second['domains']['Characters']['data']['characters']['c1']['level'] = 99
        second['domains']['Inventory']['data']['items']['e1']['powerScore'] = 999
        path = self.root / 'export-new-id.sqlite'
        result = import_documents(path, [first, second], 'ANALYTICS', SECRET)
        self.assertEqual(result['counts']['accepted'], 2)
        self.assertEqual(result['counts']['duplicate'], 0)
        db = open_ready(path)
        try:
            self.assertEqual(db.execute('SELECT COUNT(*) FROM account_snapshots').fetchone()[0], 2)
            facts = [tuple(row) for row in db.execute(
                'SELECT item_kind,sort_value FROM collection_items ORDER BY item_kind,sort_value')]
            self.assertEqual(facts, [('character', 1), ('character', 99),
                                     ('equipment', 10), ('equipment', 999)])
        finally:
            db.close()


if __name__ == '__main__':
    unittest.main()
