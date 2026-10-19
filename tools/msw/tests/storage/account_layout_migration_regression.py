"""Account bundle conversion and cold recovery through the authored bootstrap."""
import json
import unittest
from account_layout_lifecycle_regression import AccountLayoutFixture, bootstrap_case, load_once


class AccountLayoutMigrationRegression(AccountLayoutFixture):
    def test_starter_growth_rebase_survives_bootstrap_failure_retry_and_cold_login(self):
        from tools.msw.tests.lifecycle.starter_fixed_stats_regression import KEYS, OLD, NEW
        legacy = self.legacy_stores()
        data = json.loads(self.initial['_logical']['Characters'])
        data.pop('starterStatsRevision')
        for row in data['characters']:
            row.pop('starterStatsRevision')
            row.update(level=9, exp=11, promotion=0)
            row['stats'] = {k: v + 2 for k, v in zip(KEYS, OLD[row['characterId']])}
            row['ability'] = 54
        legacy[self.namespace]['Characters'] = json.dumps(data)
        # Both uncertain write outcomes must converge without adding the growth a second time.
        for after_commit in (False, True):
            failed = load_once(bootstrap_case(legacy), failure={'method': 'TransactSetAndWait',
                'phase': 'BOOTSTRAP_COMMIT', 'code': 1000004, 'afterCommit': after_commit})
            self.assertFalse(failed['requestReady'])
            _, migrated = self.loaded(failed['_stores'])
            actual = json.loads(migrated['_logical']['Characters'])
            self.assertEqual(actual['starterStatsRevision'], 1)
            for before, row in zip(data['characters'], actual['characters']):
                self.assertEqual(row['stats'], {k: v + 2 for k, v in zip(KEYS, NEW[row['characterId']])})
                self.assertEqual(row['ability'], 44)
                omit = {'stats', 'ability', 'starterStatsRevision'}
                self.assertEqual({k: v for k, v in before.items() if k not in omit},
                                 {k: v for k, v in row.items() if k not in omit})
            self.assertEqual(json.loads(migrated['_logical']['Inventory']),
                             json.loads(self.initial['_logical']['Inventory']))
            _, cold = self.loaded(migrated['_stores'])
            self.assertEqual(json.loads(cold['_logical']['Characters']), actual)
            self.assertFalse(any(e['method'].startswith('Transact') for e in cold['_events']))

    def test_existing_starter_revision_persists_and_cold_login_does_not_reapply(self):
        legacy = self.legacy_stores()
        characters = json.loads(self.initial['_logical']['Characters'])
        characters.pop('starterRosterRevision')
        characters['characters'] = [row for row in characters['characters']
                                    if row['characterId'] != 'char-mage']
        for row in characters['characters']:
            row['appearance'].pop('starterCostumeId', None)
        characters['characters'][0]['name'] = '기존 대장'
        before = {row['characterId']: {k: v for k, v in row.items() if k != 'appearance'}
                  for row in characters['characters']}
        legacy[self.namespace]['Characters'] = json.dumps(characters, ensure_ascii=False)

        _, migrated = self.loaded(legacy)
        actual = json.loads(migrated['_logical']['Characters'])
        self.assertEqual(actual['starterRosterRevision'], 1)
        rows = {row['characterId']: row for row in actual['characters']}
        self.assertEqual(set(rows), {'char-guardian', 'char-scout', 'char-mage'})
        for character_id, preserved in before.items():
            self.assertEqual({k: v for k, v in rows[character_id].items() if k != 'appearance'},
                             preserved)
        self.assertEqual({row['appearance']['starterCostumeId'] for row in rows.values()},
                         {'starter-paladin-202610', 'starter-bowmaster-202610',
                          'starter-ice-lightning-202610'})
        self.assertEqual(json.loads(migrated['_logical']['Inventory']),
                         json.loads(self.initial['_logical']['Inventory']))
        _, again = self.loaded(migrated['_stores'])
        self.assertEqual(json.loads(again['_logical']['Characters']), actual)
        self.assertFalse(any(e['method'].startswith('Transact') for e in again['_events']))

    def test_legacy_migration_preserves_exact_originals_before_one_transaction(self):
        legacy = self.legacy_stores()
        case, result = self.loaded(legacy)
        events = result['_events']
        writes = [i for i, event in enumerate(events) if event['phase'] == 'BOOTSTRAP_COMMIT'
                  and event['method'] == 'TransactSetAndWait']
        self.assertEqual(len(writes), 1)
        manifests = [i for i, event in enumerate(events) if any(key.startswith('recovery:') for key in event['keys'])
                     and event['method'] == 'SetAndWait']
        self.assertEqual(len(manifests), 1)
        self.assertLess(manifests[0], writes[0])
        key = 'recovery:' + str(case.lua.globals()._PersistenceRecoveryLogic.ReleaseId)
        manifest = json.loads(result['_stored'][key])
        self.assertEqual(len(manifest['roots']), 13)
        for entry in manifest['entries']:
            self.assertEqual(result['_stored'][entry['backupKey']], legacy[self.namespace][entry['sourceKey']])
        # Old member keys intentionally remain, but the new anchor owns reads.
        self.assertEqual(result['_stored']['Resources'], legacy[self.namespace]['Resources'])
        _, again = self.loaded(result['_stores'])
        self.assert_logical_equal(again['_logical'], result['_logical'])
        self.assertFalse(any(e['method'].startswith('Transact') for e in again['_events']))


    def test_migration_timeout_before_and_after_commit_blocks_then_cold_recovers(self):
        for after in (False, True):
            with self.subTest(after_commit=after):
                case = bootstrap_case(self.legacy_stores())
                failed = load_once(case, failure={'method': 'TransactSetAndWait',
                    'phase': 'BOOTSTRAP_COMMIT', 'code': 1000004, 'afterCommit': after})
                self.assertFalse(failed['requestReady'])
                self.assertTrue(failed['unsafeSession'])
                self.assertEqual(failed['terminalReason'], 'BOOTSTRAP_WRITE_1000004')
                _, recovered = self.loaded(failed['_stores'])
                self.assert_logical_equal(recovered['_logical'], self.initial['_logical'])


    def test_corrupt_bundle_with_complete_stale_keys_cannot_hydrate_or_write(self):
        stores = self.legacy_stores()
        bundle = json.loads(self.initial['_stored']['PlayerCore'])
        del bundle['domains']['Resources']
        stores[self.namespace]['PlayerCore'] = json.dumps(bundle)
        failed = load_once(bootstrap_case(stores))
        self.assertFalse(failed['requestReady'])
        self.assertIn('ACCOUNT_BUNDLE', failed['terminalReason'])
        self.assertFalse(any('Set' in e['method'] for e in failed['_events']))


if __name__ == '__main__':
    unittest.main(verbosity=2)
