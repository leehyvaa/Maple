"""Old ActiveRun wire -> invasion clock backfill -> save -> reload, without live DB access."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools/msw/tests/storage'))
import active_run_packed_credit_regression as codec_fixture


class InvasionStorageRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        codec_fixture.ActiveRunPackedCreditRegression.setUpClass()

    def setUp(self):
        self.fixture = codec_fixture.ActiveRunPackedCreditRegression('runTest')
        self.fixture.setUp()
        self.h, self.lua = self.fixture.h, self.fixture.lua
        for name in ('MasterDataValueLogic', 'DimensionalInvasionDomainLogic', 'SharedBossEncounterDomainLogic'):
            self.h.load_class(name)
        self.h.load_class('PlayerRunStateComponent', {'BuildPersistenceData', 'EncodeData'})

    def test_all_released_text_wires_and_packed_wrappers_keep_existing_progress_and_receipts(self):
        legacy = {'schemaVersion': 1, 'version': 8, 'state': 'ACTIVE_WAITING_INPUT',
            'memberIds': ['C1'], 'appliedOps': {'claim-old': {'amount': 1, 'completed': True}},
            'run': {'runId': 'saved-invasion', 'manual': {
                'seed': 7, 'state': 'ACTIVE', 'elapsedTicks': 100, 'playerPartyId': 'P',
                'parties': {'P': {'partyId': 'P', 'state': 'ACTIVE', 'nodeId': 'B',
                    'snapshots': [{'characterId': 'C1', 'hp': 72, 'currentHpBp': 7200}],
                    'recoveredResources': {'schemaVersion': 2, 'dimension_crystal_fragment': 29, 'low_ore': 51},
                    'pendingActivity': {'kind': 'MINING', 'claimToken': 'earned-job', 'progress': 3},
                    'rewardReceipts': {'already-paid': {'quantity': 1, 'completed': True}}}},
                'partyOrder': ['P'], 'nodeStates': {'A': {'cooldownReadyTick': 0}},
                'graph': {'nodeOrder': ['A', 'B'], 'adjacency': {'A': ['B'], 'B': ['A']}},
                'frozenNodeLayout': {'A': {'nodeType': 'REST'}, 'B': {'nodeType': 'FARMING'}},
                'environment': {'invasionActive': True, 'invasionStartTick': 1, 'erodedNodes': {'A': 1},
                    'erosionRevision': 1, 'centralGateOpen': True, 'portOpenTick': 360,
                    'bossDefeated': True, 'bossSession': {'status': 'VICTORY', 'receipt': {'id': 'old-kill'}},
                    'dimensionalBoss': {'defeated': True, 'hp': 0},
                    'bossEncounters': {'main': {'bossKind': 'MAIN', 'state': 'DEFEATED',
                        'settlementReceipt': {'id': 'earned-main', 'rewardRows': {'P': [{'quantity': 1}]}}}}}}}}
        original = json.dumps(legacy, ensure_ascii=False, separators=(',', ':'))
        expected = copy.deepcopy(legacy)
        interval = int(self.lua.eval("_ExplorationRuleCatalogLogic:GetInteger('INVASION_EROSION_INTERVAL_TICKS')"))
        expected['run']['manual']['environment']['invasionNextSpreadTick'] = 100 + interval
        for codec in (codec_fixture.V3, codec_fixture.V4, codec_fixture.V5):
            self.fixture.raw = original
            wire = self.fixture.text_encode(codec)
            for stored in (wire, self.fixture.force_pack(wire)):
                with self.subTest(codec=codec, packed=stored != wire):
                    decoded = self.fixture.decode_current(stored)
                    self.assertTrue(decoded.ok, decoded.code)
                    self.assertEqual(json.loads(str(decoded.logicalJson)), legacy)
                    self.lua.globals().oldRunRaw = str(decoded.logicalJson)
                    self.lua.execute('''
                        upgraded=_HttpService:JSONDecode(oldRunRaw)
                        assert(_DimensionalInvasionDomainLogic:Advance(upgraded.run.manual).ok)
                        persisted=_PlayerRunStateComponent:EncodeData(upgraded,'MANUAL_COMMAND')
                        assert(persisted~='')
                        local saved=_ExplorationCheckpointStorageLogic:Save(owner,_HttpService:JSONDecode(persisted))
                        assert(saved.ok)
                        local restored=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
                        assert(restored.ok)
                        assert(_DimensionalInvasionDomainLogic:Advance(restored.value.run.manual).ok)
                        reloaded=_HttpService:JSONEncode(restored.value)
                    ''')
                    self.assertEqual(json.loads(str(self.lua.globals().reloaded)), expected)
                    # Additive display state must survive the released wire/checkpoint path without touching receipts.
                    self.lua.execute("""
                        local restored={value=_HttpService:JSONDecode(reloaded)}
                        restored.value.run.manual.environment.latestDungeonIncident='HIDDEN_BOSS_UNSEALED'
                        local payload=_PlayerRunStateComponent:EncodeData(restored.value,'MANUAL_COMMAND')
                        local savedAgain=_ExplorationCheckpointStorageLogic:Save(owner,_HttpService:JSONDecode(payload))
                        assert(savedAgain.ok)
                        local loadedAgain=_ExplorationCheckpointStorageLogic:Load(owner,savedAgain.reference)
                        assert(loadedAgain.ok)
                        incidentReloaded=_HttpService:JSONEncode(loadedAgain.value)
                    """)
                    with_incident = copy.deepcopy(expected)
                    with_incident['run']['manual']['environment']['latestDungeonIncident'] = 'HIDDEN_BOSS_UNSEALED'
                    self.assertEqual(json.loads(str(self.lua.globals().incidentReloaded)), with_incident)
                    self.assertEqual(json.loads(str(self.fixture.decode_current(stored).logicalJson)), legacy,
                                     'reading and upgrading rewrote the original record')


if __name__ == '__main__':
    unittest.main(verbosity=2)
