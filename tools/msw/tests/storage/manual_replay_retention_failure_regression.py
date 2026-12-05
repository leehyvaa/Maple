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
                local archive=_ExplorationSettlementServiceLogic:SaveManualReplayArchive(owner,data.run)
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
            local beforeData=_HttpService:JSONDecode(durable.RunHistory)
            local retainedBefore=0
            for id,_ in pairs(beforeData.entries or {}) do
                if id~='schemaVersion' then retainedBefore=retainedBefore+1 end
            end
            assert(pending>retentionLimit)
            assert(retainedBefore<retentionLimit,
                'byte-bounded backlog fixture did not prune old history entries')
            assertReply(claimNext(failedIndex),true,'OK')
            local remaining=reservationCount(durable.RunHistory)
            assert(#deleteAttempts==pending and remaining==0,
                'pending='..tostring(pending)..' deleteAttempts='..tostring(#deleteAttempts)
                ..' remaining='..tostring(remaining)..' missingDeletes='..tostring(missingDeletes))
            assert(#durableStored.RunHistory<=retentionDescriptors.RunHistory.maxBytes)
            local projected=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
            _RunHistoryPresenterLogic:SetEntries(projected.runHistory)
            assert(#_RunHistoryPresenterLogic.Entries==retainedBefore+1)
            for _,row in ipairs(_RunHistoryPresenterLogic.Entries) do
                assert(row.replayAvailable and row.replayStorageKey=='manual-replay:'..row.runId)
                local loaded=_ExplorationSettlementServiceLogic:LoadManualReplay(owner,row.runId)
                assert(loaded.ok and loaded.replay.runId==row.runId)
            end
        ''')

    def test_failed_claim_commit_restores_reservation_after_cleanup(self):
        # 922076a5d/5976426d5: an uncertain commit no longer fails the whole load. The
        # domains stay protected until the original submission is confirmed late.
        self.lua.execute('''
            local resilienceEnabled=_ResiliencePolicyLogic.IsEnabled
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            _UtilLogic.ElapsedSeconds=_UtilLogic.ElapsedSeconds or 0
            assertReply(claimNext(21),true,'OK')
            freshFinished(22)
            local before=durable.RunHistory
            commitFails=true
            assertReply(sendClaim(),false,'SAVE_FAILED')
            local requestId=requestFrames[#requestFrames].requestId
            assert(history.PayloadJson==before and durable.RunHistory==before)
            assert(#deleteAttempts==1 and manager.LoadComplete and manager.RequestReady)
            local pending=coordinator._T.pendingWriteRecovery;assert(pending~=nil)
            assert(not coordinator:CanWriteDomains({'RunHistory'}))
            -- The original native submission finishes late. Do not run Claim again to make it succeed.
            for key,raw in pairs(pending.values)do
                if retentionDescriptors[key]~=nil then
                    durable[key]=key=='RunHistory' and decodeHistory(raw) or raw
                    if key=='RunHistory' then durableStored.RunHistory=raw end
                else records['manual-owner'][key]=raw end
            end
            commitFails=false;_UtilLogic.ElapsedSeconds=pending.nextCheckAt
            coordinator:ResumeWriteRecovery(pending.incidentId)
            assert(coordinator._T.pendingWriteRecovery==nil and manager.RequestReady)
            assert(coordinator:CanWriteDomains({'RunHistory'}))
            local count=aggregateAttempts
            assertReply(sendClaim(requestId),true,'OK')
            assert(aggregateAttempts==count,'completed request committed twice')
            assert(#deleteAttempts==1 and missingDeletes==0) -- the retry completes without another Delete
            assert(reservationCount(durable.RunHistory)==1)
            assertRetainedReplays()
            _ResiliencePolicyLogic.IsEnabled=resilienceEnabled
        ''')

    def test_rejected_and_duplicate_claims_do_not_delete(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            assertReply(sendClaim(requestFrames[#requestFrames].requestId),true,'OK')
            assert(#deleteAttempts==0)
            freshFinished(22)
            local before=history.PayloadJson
            local rejected=_ExplorationSettlementServiceLogic:ClaimManual(owner,'foreign',view.CurrentRunId,7,'bad-owner')
            assert(not rejected.ok and rejected.code=='NOT_OWNER')
            assert(#deleteAttempts==0 and history.PayloadJson==before)
        ''')


if __name__ == '__main__':
    unittest.main(verbosity=2)
