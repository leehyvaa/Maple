"""Offline export validation; supplied coverage/quiescence assertions are not native proof."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/probes'))
from credit_checkpoint_inventory import (ACTIVE_RUN_CODEC, ACTIVE_RUN_CODEC_V2, ACTIVE_RUN_CODEC_V3,
                                         INLINE_KIND, INLINE_MAX_BODY_BYTES, PREFIX,
                                         decode_inline_live_checkpoint, required_domains, scan_inventory,
                                         unique_object)


def item(name, child=None):
    ref = {'prefix': PREFIX + name, 'count': 1, 'bytes': 4001}
    return {'reference': ref, 'storedChunkBytes': [4001],
            'value': {'schemaVersion': 1, **({'battleReplayCheckpoint': child} if child else {})}}


def legacy_checkpoint_case(*, inline=False):
    # Explicit historical checkpoint input, passed through retained authored
    # storage/codec readers. No deleted live-auto writer is restored or modeled.
    from types import SimpleNamespace
    sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
    import exploration_checkpoint_archive_regression as archive
    from checkpoint_decode_failure_regression import connect_actual_codec
    archive.CheckpointArchiveRegression.setUpClass()
    case = SimpleNamespace(h=archive.CheckpointArchiveRegression.h,
                           lua=archive.CheckpointArchiveRegression.lua)
    archive.CheckpointArchiveRegression.setUp(case)
    connect_actual_codec(case.h)
    case.lua.globals().inventoryInlineFixture = inline
    case.lua.execute('''
        local storage=_ExplorationCheckpointStorageLogic
        local first=storage:Save(owner,{schemaVersion=1,replays={{replay={cues={}}}}})
        local tail=storage:Save(owner,{schemaVersion=1,replays={{replay={cues={}}}}})
        assert(first.ok and tail.ok)
        inventoryLegacySession={schemaVersion=1,jobId='auto:inventory',steps=0,
            run={runId='auto:inventory',playerPartyId='P01',parties={P01={partyId='P01'}}},
            normalized={schemaVersion=1},summary={schemaVersion=1,playerMoveCount=0,rivalMoveCount=0,
                nodeResolutionCount=0,miniGameCount=0,eventCount=0,combatCount=0,encounterCount=0,
                cooperationCount=0,rivalBattleCount=0,obstacleRetryCount=0},
            savedBattleReplayCount=2,battleReplaySegments={{firstReplayIndex=1,replayCount=1,
                reference=first.reference}},battleReplayCheckpoint=tail.reference}
        local reference=nil
        if not inventoryInlineFixture then
            local main=storage:Save(owner,inventoryLegacySession)
            assert(main.ok)
            reference=main.reference
        end
        pending={CreateWorkingCopy=function() return {schemaVersion=1,jobs={['AUTO:S01']={
            jobId=inventoryLegacySession.jobId,liveCheckpoint=reference}}} end}
        records.PendingJobs=_HttpService:JSONEncode(pending:CreateWorkingCopy())
        cycleRecords=records
        runState={PayloadJson=_HttpService:JSONEncode({schemaVersion=1})}
        characters={PayloadJson=_HttpService:JSONEncode({schemaVersion=1})}
    ''')
    return case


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
        # Retained authored checkpoint storage over explicit legacy compatibility
        # input and native-shaped storage ports; unrelated account roots are empty.
        case = legacy_checkpoint_case()
        lua = case.lua
        lua.execute('''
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

    def test_retained_inline_reader_decodes_hidden_replay_refs_and_fails_closed_on_bad_wire(self):
        # Encode explicit historical input through the retained real codecs and
        # compare product/offline readers; the removed writer is not a fixture.
        case = legacy_checkpoint_case(inline=True)
        lua = case.lua
        lua.execute('''
            inventoryInlineJob=pending:CreateWorkingCopy().jobs['AUTO:S01']
            local current=_ExplorationCheckpointStorageLogic:EncodeValue(inventoryLegacySession)
            assert(current.ok)
            inventoryInlineJob.liveCheckpoint={kind='LIVE_INLINE_V1',body=current.storedJson}
            assert(inventoryInlineJob.liveCheckpoint.kind=='LIVE_INLINE_V1')
            inventoryInlineV4PendingJson=_HttpService:JSONEncode({schemaVersion=1,jobs={['AUTO:S01']=inventoryInlineJob}})
            inventoryCandidate=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,unused='candidate'}).reference
            local descriptor=_PersistencePayloadDescriptorCatalogLogic:ActiveRun()
            local previous=_PersistenceTextKeyCodecLogic:EncodePayload(_HttpService:JSONEncode(inventoryLegacySession),
                {domainKey='ActiveRun',codecId='ACTIVE_RUN_TEXT_KEYS_3',schemaVersion=descriptor.schemaVersion})
            assert(previous.ok)
            inventoryInlineV3Job=copy(inventoryInlineJob)
            inventoryInlineV3Job.liveCheckpoint={kind='LIVE_INLINE_V1',body=previous.storedJson}
            assert(inventoryInlineV3Job.liveCheckpoint.kind=='LIVE_INLINE_V1')
            inventoryInlineV3PendingJson=_HttpService:JSONEncode({schemaVersion=1,jobs={['AUTO:S01']=inventoryInlineV3Job}})
        ''')

        def value(expression):
            return json.loads(lua.eval('_HttpService:JSONEncode(' + expression + ')'))

        records = value('cycleRecords')
        roots = {name: {'schemaVersion': 1} for name in required_domains()}
        roots['PendingJobs'] = json.loads(lua.globals().inventoryInlineV4PendingJson)
        inline_job = value('inventoryInlineJob')
        inline = inline_job['liveCheckpoint']
        self.assertEqual(set(inline), {'kind', 'body'})
        self.assertEqual(inline['kind'], INLINE_KIND)
        self.assertLessEqual(len(inline['body'].encode('utf-8')), INLINE_MAX_BODY_BYTES)
        self.assertEqual(json.loads(inline['body'])['storageCodec'], ACTIVE_RUN_CODEC)
        lua.execute('inventoryInlineDecoded=_ExplorationCheckpointCodecLogic:DecodeInlineCheckpoint('
                    'inventoryInlineJob.liveCheckpoint,inventoryInlineJob.jobId)')
        authored_decoded = value('inventoryInlineDecoded')
        self.assertTrue(authored_decoded['ok'], authored_decoded.get('code'))
        self.assertEqual(authored_decoded['value']['jobId'], inline_job['jobId'])
        self.assertEqual(authored_decoded['value']['run'].get('runId'), inline_job['jobId'])
        decoded_inline = decode_inline_live_checkpoint(inline, inline_job)
        self.assertEqual(decoded_inline['jobId'], inline_job['jobId'])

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

        # Reader-first rollout can intentionally emit v3 while the registry descriptor remains v4.
        # The product decoder accepts that previous codec, so the offline reachability reader must too.
        v3_job = value('inventoryInlineV3Job')
        v3_inline = v3_job['liveCheckpoint']
        self.assertEqual(set(v3_inline), {'kind', 'body'})
        self.assertEqual(json.loads(v3_inline['body'])['storageCodec'], ACTIVE_RUN_CODEC_V3)
        decoded_v3 = decode_inline_live_checkpoint(v3_inline, v3_job)
        self.assertEqual(decoded_v3['jobId'], v3_job['jobId'])
        v3_export = deepcopy(export)
        v3_export['roots']['PendingJobs'] = json.loads(lua.globals().inventoryInlineV3PendingJson)
        v3_report = scan_inventory(v3_export)
        self.assertTrue(v3_report['ok'], v3_report['errors'])
        self.assertEqual(v3_report['reviewCandidatePrefixes'], [candidate['prefix']])

        # Legacy v2 is reader-only in the product, but old inline evidence can still carry it.
        # Re-encode the actual authored logical session through the authored v2 text-key codec and
        # require both the product decoder and the offline inventory decoder to accept the same body.
        lua.globals().inventoryV3Body = v3_inline['body']
        lua.execute('''
            local currentDescriptor=_PersistenceDomainRegistryLogic:GetDescriptor(_PersistenceDomainRegistryLogic.ActiveRunKey)
            local logical=_PersistencePayloadCodecLogic:DecodePayload(inventoryV3Body,currentDescriptor)
            assert(logical.ok,logical.code)
            local v2=_PersistenceTextKeyCodecLogic:EncodePayload(logical.logicalJson,
                {domainKey='ActiveRun',codecId='ACTIVE_RUN_TEXT_KEYS_2',schemaVersion=currentDescriptor.schemaVersion})
            assert(v2.ok,v2.code)
            inventoryInlineV2={kind='LIVE_INLINE_V1',body=v2.storedJson}
            inventoryInlineV2Decoded=_ExplorationCheckpointCodecLogic:DecodeInlineCheckpoint(
                inventoryInlineV2,inventoryInlineV3Job.jobId)
        ''')
        v2_inline = value('inventoryInlineV2')
        self.assertEqual(json.loads(v2_inline['body'])['storageCodec'], ACTIVE_RUN_CODEC_V2)
        authored_v2 = value('inventoryInlineV2Decoded')
        self.assertTrue(authored_v2['ok'], authored_v2.get('code'))
        self.assertEqual(decode_inline_live_checkpoint(v2_inline, v3_job)['jobId'], v3_job['jobId'])

        def corrupt(mutator):
            source = deepcopy(export)
            job = source['roots']['PendingJobs']['jobs']['AUTO:S01']
            mutator(job['liveCheckpoint'])
            result = scan_inventory(source)
            self.assertFalse(result['ok'])
            self.assertEqual(result['reviewCandidatePrefixes'], [])
            self.assertIn('INVALID_INLINE_LIVE_CHECKPOINT', {row['code'] for row in result['errors']})

        corrupt(lambda checkpoint: checkpoint.__setitem__('extra', True))

        def unknown_codec(checkpoint):
            wrapper = json.loads(checkpoint['body']); wrapper['storageCodec'] = 'ACTIVE_RUN_TEXT_KEYS_UNKNOWN'
            checkpoint['body'] = json.dumps(wrapper, ensure_ascii=False, separators=(',', ':'))
        corrupt(unknown_codec)

        def bad_fingerprint(checkpoint):
            wrapper = json.loads(checkpoint['body']); wrapper['aliasFingerprint'] += 1
            checkpoint['body'] = json.dumps(wrapper, ensure_ascii=False, separators=(',', ':'))
        corrupt(bad_fingerprint)

        corrupt(lambda checkpoint: checkpoint.__setitem__('body', 'x' * (INLINE_MAX_BODY_BYTES + 1)))

        def too_deep(checkpoint):
            wrapper = json.loads(checkpoint['body'])
            child = wrapper['payload']
            for _ in range(66):
                child['futureNested'] = {}; child = child['futureNested']
            checkpoint['body'] = json.dumps(wrapper, ensure_ascii=False, separators=(',', ':'))
        corrupt(too_deep)

        # A codec-valid hidden manifest that names nine physical chunks is never allowed to make
        # any of those chunks (or an unrelated body) a deletion candidate.
        refs = [
            {'prefix': PREFIX + 'eight', 'count': 8, 'bytes': 8},
            {'prefix': PREFIX + 'tail-nine', 'count': 1, 'bytes': 1},
        ]
        summary = {'schemaVersion': 1, 'playerMoveCount': 0, 'rivalMoveCount': 0,
                   'nodeResolutionCount': 0, 'miniGameCount': 0, 'eventCount': 0,
                   'combatCount': 0, 'encounterCount': 0, 'cooperationCount': 0,
                   'rivalBattleCount': 0, 'obstacleRetryCount': 0}
        hidden = {'schemaVersion': 1, 'jobId': 'auto:inline-inventory',
                  'run': {'runId': 'auto:inline-inventory', 'playerPartyId': 'P01',
                          'parties': {'P01': {'partyId': 'P01'}}}, 'summary': summary,
                  'normalized': {'schemaVersion': 1}, 'steps': 0,
                  'savedBattleReplayCount': 2,
                  'battleReplaySegments': [{'firstReplayIndex': 1, 'replayCount': 1,
                                            'reference': refs[0]}],
                  'battleReplayCheckpoint': refs[1]}
        http = lua.globals()._HttpService
        encoded = storage.EncodeValue(storage, http.JSONDecode(http, json.dumps(hidden, separators=(',', ':'))))
        self.assertTrue(encoded.ok, encoded.code)
        bad_roots = {name: {'schemaVersion': 1} for name in required_domains()}
        bad_roots['PendingJobs']['job'] = {'jobId': hidden['jobId'],
                                           'liveCheckpoint': {'kind': INLINE_KIND, 'body': encoded.storedJson}}
        chunk_entries = [
            {'reference': refs[0], 'storedChunkBytes': [1] * 8, 'value': {'schemaVersion': 1}},
            {'reference': refs[1], 'storedChunkBytes': [1], 'value': {'schemaVersion': 1}},
        ]
        bad_export = {'schemaVersion': 1, 'roots': bad_roots, 'checkpoints': chunk_entries,
                      'inventoryComplete': True, 'auxiliaryReferenceCoverageComplete': True,
                      'writersAndReadersQuiescent': True}
        bad_report = scan_inventory(bad_export)
        self.assertFalse(bad_report['ok'])
        self.assertEqual(bad_report['reviewCandidatePrefixes'], [])
        self.assertIn('INVALID_REPLAY_MANIFEST', {row['code'] for row in bad_report['errors']})


if __name__ == '__main__':
    unittest.main(verbosity=2)
