"""Manual command/replay semantics with explicit native persistence ports."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
import manual_command_response_regression as fixture


class ManualBufferedReplayRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ManualCommandResponseRegression.setUpClass()

    def setUp(self):
        self.case = fixture.ManualCommandResponseRegression()
        self.case.setUp()
        self.lua = self.case.lua
        self.lua.execute('coordinator.BufferExplorationEnabled=true')

    def test_battle_response_is_authoritative_without_a_native_write(self):
        result, payload = self.case.command()
        self.case.assert_public_success(result, payload)
        self.lua.execute('''
            assert(save_calls==0 and next(replay_records)==nil)
            local data=runState:GetData()
            local replay=_ExplorationBattleReplayPersistenceLogic:Load(owner,data.run)
            assert(replay.ok and replay.replay.winner=='PARTY' and replay_read_calls==0)
            assert(_ExplorationBattleReplayPersistenceLogic:FlushPending(owner).ok)
            assert(replay_records[data.run.pendingBattle.storageKey])
        ''')

    def test_buffered_ack_keeps_replay_referenced_by_last_checkpoint(self):
        self.case.command()
        self.lua.execute('''
            assert(_ExplorationBattleReplayPersistenceLogic:FlushPending(owner).ok)
            local checkpoint=runState.PayloadJson
            local battle=runState:GetData().run.pendingBattle
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=actualApplyManualCommand
            local ack=_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','ACK_BATTLE_REPLAY',battle.battleId,5,'ack')
            assert(ack.ok and save_calls==0 and replay_records[battle.storageKey])
            runState:RestorePayload(checkpoint);runState._T={}
            local restored=_ExplorationBattleReplayPersistenceLogic:Load(owner,runState:GetData().run)
            assert(restored.ok and restored.replay.winner=='PARTY')
        ''')

    def test_failed_replay_flush_does_not_drop_memory_and_retries_same_record(self):
        self.case.command()
        self.lua.execute('''
            local key=runState:GetData().run.pendingBattle.storageKey
            replay_save_ok=false
            assert(not _ExplorationBattleReplayPersistenceLogic:FlushPending(owner).ok)
            assert(runState._T.bufferedBattleReplay.needsSave and next(replay_records)==nil)
            local replay=_ExplorationBattleReplayPersistenceLogic:Load(owner,runState:GetData().run)
            assert(replay.ok and replay_read_calls==0)
            replay_save_ok=true
            assert(_ExplorationBattleReplayPersistenceLogic:FlushPending(owner).ok)
            assert(replay_records[key] and not runState._T.bufferedBattleReplay.needsSave)
        ''')

    def test_retired_replay_deletes_only_after_owner_confirmation(self):
        self.case.command()
        self.lua.execute('''
            assert(_ExplorationBattleReplayPersistenceLogic:FlushPending(owner).ok)
            local battle=runState:GetData().run.pendingBattle
            _PlayerRunStateSupportLogic.SupportApplyManualCommand=actualApplyManualCommand
            local ack=_ManualExplorationApplicationLogic:ManualCommand(owner,'run-1','ACK_BATTLE_REPLAY',battle.battleId,5,'ack')
            assert(ack.ok and replay_records[battle.storageKey])
            -- This port models the coordinator's confirmed ActiveRun acknowledgement.
            saved_payload=runState.PayloadJson
            _ExplorationBattleReplayPersistenceLogic:DeleteRetired(owner)
            assert(replay_records[battle.storageKey]==nil)
            assert(runState:GetData().run.manual.parties.P01.recoveredResources.gold==7)
        ''')

if __name__ == '__main__':
    unittest.main(verbosity=2)
