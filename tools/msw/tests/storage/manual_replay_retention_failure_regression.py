"""Failure-path half of the manual replay retention/backlog regression."""
import unittest

import manual_replay_retention_backlog_regression as base


class ManualReplayRetentionFailureRegression(base._ManualReplayRetentionBacklogBase):
    def test_preexisting_near_limit_backlog_is_drained_before_new_history(self):
        self.lua.execute('''
            -- Recreate old persisted history with the real archive/eviction
            -- producers, before claims had their own cleanup trigger.
            local failedIndex=0
            for index=retentionLimit+1,retentionLimit+1000 do
                local data=copy(claimTemplate)
                local id=string.format('%032x',index)
                data.run.runId=id;data.run.settlement.settlementId='claim:'..id
                local archive=_ExplorationSettlementApplicationLogic:SaveManualReplayArchive(owner,data.run)
                assert(archive.ok)
                data.run.manual.replayAvailable=true;data.run.manual.replayStorageKey=archive.storageKey
                local previous=history.PayloadJson
                _SettlementRewardSupportLogic:SupportUpdateHistory(data.run,data.run.settlement,history)
                if #encodeHistory(history.PayloadJson)>retentionDescriptors.RunHistory.maxBytes then
                    history:RestorePayload(previous);failedIndex=index;break
                end
            end
            assert(failedIndex>0 and #deleteAttempts==0)
            checkpointDomains()
            local pending=reservationCount(durable.RunHistory)
            assert(pending>retentionLimit)
            assertReply(claimNext(failedIndex),true,'OK')
            assert(#deleteAttempts==pending and reservationCount(durable.RunHistory)==1)
            assert(#durableStored.RunHistory<=retentionDescriptors.RunHistory.maxBytes)
            assertRetainedReplays()
        ''')

    def test_failed_claim_commit_restores_reservation_after_cleanup(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            freshFinished(22)
            local before=durable.RunHistory
            commitFails=true
            assertReply(sendClaim(),false,'SAVE_FAILED')
            assert(history.PayloadJson==before and durable.RunHistory==before)
            assert(#deleteAttempts==1 and not manager.LoadComplete)
            restoreDomains();manager.LoadComplete=true;manager.LoadSucceeded=true;manager.RequestReady=true
            coordinator:Initialize();commitFails=false
            assertReply(sendClaim(requestFrames[#requestFrames].requestId),true,'OK')
            assert(#deleteAttempts==2 and missingDeletes==1)
            assert(reservationCount(durable.RunHistory)==1)
            assertRetainedReplays()
        ''')

    def test_rejected_and_duplicate_claims_do_not_delete(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            assertReply(sendClaim(requestFrames[#requestFrames].requestId),true,'OK')
            assert(#deleteAttempts==0)
            freshFinished(22)
            local before=history.PayloadJson
            local rejected=_ExplorationSettlementApplicationLogic:ClaimManual(owner,'foreign',view.CurrentRunId,7,'bad-owner')
            assert(not rejected.ok and rejected.code=='NOT_OWNER')
            assert(#deleteAttempts==0 and history.PayloadJson==before)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
