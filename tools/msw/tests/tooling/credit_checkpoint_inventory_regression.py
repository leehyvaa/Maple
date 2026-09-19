"""Offline export validation; supplied coverage/quiescence assertions are not native proof."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from credit_checkpoint_inventory import PREFIX, required_domains, scan_inventory, unique_object


def item(name, child=None):
    ref = {'prefix': PREFIX + name, 'count': 1, 'bytes': 4001}
    return {'reference': ref, 'storedChunkBytes': [4001],
            'value': {'schemaVersion': 1, **({'battleReplayCheckpoint': child} if child else {})}}


class CreditCheckpointInventoryRegression(unittest.TestCase):
    def sample(self):
        tail, old, prepared = item('tail'), item('old'), item('prepared')
        main = item('main', tail['reference'])
        roots = {name: {'schemaVersion': 1} for name in required_domains()}
        roots['PendingJobs']['job'] = {'liveCheckpoint': main['reference']}
        return {'schemaVersion': 1, 'roots': roots, 'checkpoints': [main, tail, old, prepared],
                'auxiliaryRoots': [], 'protectedReferences': [prepared['reference']],
                'inventoryComplete': True, 'auxiliaryReferenceCoverageComplete': True,
                'writersAndReadersQuiescent': True}

    def test_live_transitive_and_prepared_pins_are_preserved(self):
        source = self.sample(); before = deepcopy(source)
        report = scan_inventory(source)
        self.assertEqual(report['reviewCandidatePrefixes'], [PREFIX + 'old'])
        self.assertEqual(report['reachableCheckpointCount'], 3)
        self.assertFalse(report['deletionAuthorized'])
        self.assertFalse(report['nativeIoExecuted'])
        self.assertFalse(report['coverageAssertionsVerifiedByTool'])
        self.assertEqual(report['costModel']['oneReadOfExportedChunksGetCredits'], 8)
        self.assertIsNone(report['costModel']['discoveryListCredits'])
        self.assertEqual(source, before)

    def test_history_auxiliary_and_uncertain_references_protect_old_body(self):
        for field in ('auxiliaryRoots', 'protectedReferences'):
            source = self.sample(); old = source['checkpoints'][2]['reference']
            source[field].append({'archive': old} if field == 'auxiliaryRoots' else old)
            self.assertEqual(scan_inventory(source)['reviewCandidatePrefixes'], [])

    def test_incomplete_export_or_active_writer_withholds_every_candidate(self):
        for field in ('inventoryComplete', 'auxiliaryReferenceCoverageComplete', 'writersAndReadersQuiescent'):
            source = self.sample(); source[field] = False
            result = scan_inventory(source)
            self.assertTrue(result['blockers'])
            self.assertEqual(result['reviewCandidatePrefixes'], [])
        source = self.sample(); del source['roots']['RunHistory']
        self.assertTrue(scan_inventory(source)['blockers'])
        self.assertEqual(scan_inventory(source)['reviewCandidatePrefixes'], [])

    def test_missing_live_body_and_inconsistent_metadata_fail_closed(self):
        for mode in ('missing', 'bytes'):
            source = self.sample()
            if mode == 'missing': source['checkpoints'].pop(1)
            else: source['checkpoints'][0]['value']['battleReplayCheckpoint']['bytes'] = 999
            result = scan_inventory(source)
            self.assertFalse(result['ok'])
            self.assertEqual(result['reviewCandidatePrefixes'], [])

    def test_incomplete_chunks_duplicate_prefix_and_false_count_fail_closed(self):
        for mode in ('chunks', 'duplicate', 'boolean'):
            source = self.sample()
            if mode == 'chunks': source['checkpoints'][0]['storedChunkBytes'] = []
            elif mode == 'duplicate': source['checkpoints'].append(deepcopy(source['checkpoints'][0]))
            else: source['checkpoints'][0]['reference']['count'] = True
            result = scan_inventory(source)
            self.assertFalse(result['ok'])
            self.assertEqual(result['reviewCandidatePrefixes'], [])

    def test_encoded_manifest_and_malformed_live_reference_are_not_skipped(self):
        source = self.sample(); source['roots']['RunHistory']['encoded'] = json.dumps(source['checkpoints'][2]['reference'])
        self.assertFalse(scan_inventory(source)['ok'])
        source = self.sample(); source['roots']['PendingJobs']['job']['liveCheckpoint'] = 'broken'
        self.assertFalse(scan_inventory(source)['ok'])

    def test_reference_cycles_terminate_and_deep_input_is_bounded(self):
        source = self.sample()
        source['checkpoints'][1]['value']['next'] = source['checkpoints'][0]['reference']
        self.assertLess(scan_inventory(source)['visitedLogicalNodes'], 100)
        child = source['roots']['PlayerCore']
        for _ in range(66):
            child['nested'] = {}; child = child['nested']
        report = scan_inventory(source)
        self.assertFalse(report['ok'])
        self.assertEqual(report['reviewCandidatePrefixes'], [])

    def test_duplicate_json_root_cannot_hide_live_references(self):
        with self.assertRaises(ValueError):
            json.loads('{"roots":{"PendingJobs":1,"PendingJobs":2}}', object_pairs_hook=unique_object)

    def test_malformed_segment_reference_is_not_treated_as_unreachable_garbage(self):
        source = self.sample()
        source['checkpoints'][0]['value']['battleReplaySegments'] = [
            {'firstReplayIndex': 1, 'replayCount': 1, 'reference': {'prefix': 'wrong', 'count': 1, 'bytes': 1}}]
        report = scan_inventory(source)
        self.assertFalse(report['ok'])
        self.assertEqual(report['reviewCandidatePrefixes'], [])

    def test_extra_reference_fields_cannot_hide_nested_live_reference(self):
        source = self.sample()
        source['roots']['PendingJobs']['job']['liveCheckpoint']['nested'] = source['checkpoints'][2]['reference']
        report = scan_inventory(source)
        self.assertFalse(report['ok'])
        self.assertEqual(report['reviewCandidatePrefixes'], [])

    def test_segmented_main_without_tail_or_total_count_withholds_candidates(self):
        for mode in ('tail', 'count', 'closed-count'):
            source = self.sample()
            main = source['checkpoints'][0]['value']
            main['battleReplaySegments'] = [{'firstReplayIndex': 1, 'replayCount': 1,
                                            'reference': source['checkpoints'][2]['reference']}]
            main['savedBattleReplayCount'] = 2
            if mode == 'tail': del main['battleReplayCheckpoint']
            elif mode == 'count': main['savedBattleReplayCount'] = False
            else: main['savedBattleReplayCount'] = 1
            report = scan_inventory(source)
            self.assertFalse(report['ok'])
            self.assertEqual(report['reviewCandidatePrefixes'], [])

    def test_authored_checkpoint_export_keeps_live_replay_and_marks_only_unpublished_candidate(self):
        # Real SaveSession/checkpoint/codec bodies over the cycle's documented storage
        # ports. The ten unrelated account roots are explicitly empty host inputs.
        import credit_exploration_cycle_probe as cycle
        case = cycle.prepare_cycle(cycle.produce_replays(1, 2))
        lua = case.lua
        lua.execute('''
            cyclePhase='BATTLE';cycleCall('AUTO_STEP','','inventory-battle')
            inventoryCandidate=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,unused='candidate'}).reference
        ''')
        def value(expression):
            return json.loads(lua.eval('_HttpService:JSONEncode(' + expression + ')'))
        records = value('cycleRecords')
        roots = {name: {'schemaVersion': 1} for name in required_domains()}
        roots['PendingJobs'] = json.loads(records['PendingJobs'])
        roots['ActiveRun'] = value('_HttpService:JSONDecode(runState.PayloadJson)')
        roots['Characters'] = value('_HttpService:JSONDecode(characters.PayloadJson)')
        by_prefix = {}
        for key, raw in records.items():
            if key.startswith(PREFIX):
                prefix, index = key.rsplit(':', 1)
                by_prefix.setdefault(prefix, {})[int(index)] = raw
        entries = []
        storage = lua.globals()._ExplorationCheckpointStorageLogic
        for prefix, chunks in by_prefix.items():
            sizes = [len(chunks[i].encode('utf-8')) for i in range(1, len(chunks) + 1)]
            ref = {'prefix': prefix, 'count': len(sizes), 'bytes': sum(sizes)}
            loaded = storage.Load(storage, lua.globals().owner, lua.table_from(ref))
            self.assertTrue(loaded.ok, loaded.code)
            http = lua.globals()._HttpService
            entries.append({'reference': ref, 'storedChunkBytes': sizes,
                            'value': json.loads(http.JSONEncode(http, loaded.value))})
        export = {'schemaVersion': 1, 'roots': roots, 'checkpoints': entries,
                  'inventoryComplete': True, 'auxiliaryReferenceCoverageComplete': True,
                  'writersAndReadersQuiescent': True}
        report = scan_inventory(export)
        candidate = value('inventoryCandidate')
        self.assertTrue(report['ok'], report['errors'])
        self.assertEqual(report['reviewCandidatePrefixes'], [candidate['prefix']])
        export['protectedReferences'] = [candidate]
        self.assertEqual(scan_inventory(export)['reviewCandidatePrefixes'], [])


if __name__ == '__main__':
    unittest.main(verbosity=2)
