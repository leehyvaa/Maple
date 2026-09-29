"""Archive ownership transfer without rewriting immutable live battle chunks."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import auto_archive_retention_reference_regression as fixture


class AutoArchiveReplayReuseRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.AutoArchiveRetentionReferenceRegression.setUpClass()
        cls.h, cls.lua = fixture.AutoArchiveRetentionReferenceRegression.h, fixture.AutoArchiveRetentionReferenceRegression.lua

    def setUp(self):
        fixture.AutoArchiveRetentionReferenceRegression.setUp(self)
        self.h.classes.pop('AutoSnapshotRetentionLogic', None)
        self.h.load_class('AutoSnapshotRetentionLogic')
        self.lua.execute('''
            replay={winner='PARTY',events={{kind='HIT',damage=17}},text=string.rep('recorded',3000)}
            local saved=_ExplorationCheckpointStorageLogic:Save(owner,{schemaVersion=1,jobId=archive.explorationId,
                replays={{partyId='P01',replay=replay}}})
            assert(saved.ok);replayRef=saved.reference
            archive.replay={playerPartyId='P01',parties={P01={lastCombatReplay=copy(replay)}},
                battleReplays={{partyId='P01',replay=copy(replay)}}}
            archive.liveReplayManifest={schemaVersion=1,jobId=archive.explorationId,replayCount=1,
                parts={{firstReplayIndex=1,replayCount=1,reference=replayRef}}}
        ''')

    def test_compact_archive_cold_load_reconstructs_both_replay_views(self):
        self.lua.execute('''
            local saved=_AutoSnapshotRetentionLogic:SaveArchive(owner,archive)
            assert(saved.ok and saved.sharedReplayChunks)
            local physical=manifests[archive.storageKey]
            assert(physical.schemaVersion==4 and physical.replay.battleReplays==nil)
            assert(physical.replay.parties==nil or physical.replay.parties.P01==nil
                or physical.replay.parties.P01.lastCombatReplay==nil)
            assert(#_HttpService:JSONEncode(physical)<#_HttpService:JSONEncode(archive))
            local loaded=_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)
            assert(loaded and loaded.schemaVersion==2 and loaded.liveReplayManifest==nil)
            assert(loaded.replay.battleReplays[1].replay.events[1].damage==17)
            assert(loaded.replay.parties.P01.lastCombatReplay.text==replay.text)
        ''')

    def test_wrong_manifest_identity_cannot_publish_or_delete_foreign_replays(self):
        self.lua.execute('''
            archive.liveReplayManifest.jobId='foreign'
            assert(not _AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(manifests[archive.storageKey]==nil)
        ''')

    def test_archive_expiry_releases_shared_chunks_and_keeps_existing_missing_contract(self):
        self.lua.execute('''
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey))
            local deleted=_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey)
            assert(deleted.ok,deleted.code)
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)==nil)
            local replay=_ExplorationCheckpointStorageLogic:Load(owner,replayRef)
            assert(not replay.ok)
        ''')

    def test_chunked_archive_reuses_history_and_retries_failed_deletion(self):
        self.lua.execute('''
            archive.detail={large=string.rep('상세',60000)}
            assert(_AutoSnapshotRetentionLogic:SaveArchive(owner,archive).ok)
            assert(manifests[archive.storageKey].schemaVersion==3)
            local loaded=_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)
            assert(loaded and loaded.detail.large==archive.detail.large)
            assert(loaded.replay.battleReplays[1].replay.events[1].damage==17)
            failDelete=true
            assert(not _AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey).ok)
            assert(manifests[archive.storageKey]~=nil)
            failDelete=false
            assert(_AutoSnapshotRetentionLogic:DeleteArchive(owner,archive.storageKey).ok)
            assert(manifests[archive.storageKey]==nil and next(records)==nil)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
