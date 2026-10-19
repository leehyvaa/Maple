"""Account bundle conversion and cold recovery through the authored bootstrap."""
import json
import copy
import unittest
from account_layout_lifecycle_regression import AccountLayoutFixture, bootstrap_case, load_once


class AccountLayoutMigrationRegression(AccountLayoutFixture):
    def test_returning_account_keeps_custom_appearance_growth_and_missing_starter_after_cold_save(self):
        from pathlib import Path
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
        from tools.msw.balance.power_host import PowerHost
        host = PowerHost(Path(__file__).resolve().parents[4], verify_each_snapshot=False, gates={})
        generation = host.load("CharacterGenerationCatalogLogic")
        characters = json.loads(self.initial['_logical']['Characters'])
        for index, row in enumerate(characters['characters']):
            # The pre-feature format has saved random/custom RUIDs and earned stats, no starter marker.
            row['appearance'] = host.plain(generation.BuildAppearance(generation, 917 + index, None, None, None))
            row['stats'] = {key: value + 2 for key, value in row['stats'].items()}
            row['ability'] = sum(row['stats'].values())
            row['level'] = 9
            row['exp'] = 11
            row['baseName'] = 'saved-' + str(index)
            row['nameSource'] = 'CUSTOM'
            row['displayName'] = 'saved-' + str(index)
        # A sold/retired starter is absent; an independently recruited member occupies that roster slot.
        characters['characters'][2]['characterId'] = 'recruit-existing'
        legacy = self.legacy_stores()
        for key, raw in self.initial['_domains'].items():
            legacy[self.namespace][key] = raw.replace('char-mage', 'recruit-existing')
        legacy[self.namespace]['Characters'] = json.dumps(characters, ensure_ascii=False)
        case, loaded = self.loaded(legacy)
        actual = json.loads(loaded['_logical']['Characters'])
        self.assertEqual(actual, characters)
        self.assertNotIn('char-mage', {row['characterId'] for row in actual['characters']})
        # A confirmed save and a genuinely cold reconnect use the same production codecs and bootstrap.
        case.lua.execute("assert(coordinator:SaveDirtyAndWait('PERIODIC_5M_SERIALIZED'))")
        from account_layout_lifecycle_regression import plain
        _, cold = self.loaded(plain(case, case.lua.globals().bootStores))
        self.assertEqual(json.loads(cold['_logical']['Characters']), characters)
        for key in ('Inventory', 'PendingJobs', 'ActiveRun'):
            self.assertEqual(json.loads(cold['_logical'][key]), json.loads(loaded['_logical'][key]))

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
