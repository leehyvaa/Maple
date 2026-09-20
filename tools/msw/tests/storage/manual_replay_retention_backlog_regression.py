"""Keep durable replay eviction work independent of opening the history screen.

Actual claim requests, archive/eviction methods, UoW, byte limits and atomic save
coordinator and RunHistory codec execute. Finished runs, native JSON/IO,
identity/catalog delivery, other domain codecs, unrelated rewards and transport
are ports. durable holds decoded logical snapshots; durableStored holds wire bytes.
No prior fixture test bodies, Maker, real reconnect or combat are executed.
"""
import csv
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import manual_claim_archive_retry_regression as fixture

ROOT = fixture.ROOT


def connect_history_codec(h):
    """Exercise current history encode/decode while keeping old logical fixtures."""
    from checkpoint_decode_failure_regression import connect_actual_codec

    lua = h.lua
    contains_every_key = lua.globals()._MasterDataValueLogic.ContainsEveryKey
    get_descriptor = lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor
    h.load_class("ExplorationCheckpointStorageLogic", set())
    connect_actual_codec(h)
    # The checkpoint fixture exposes raw ActiveRun CSV cells; atomic byte checks
    # require this fixture's already typed domain descriptors.
    lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = get_descriptor
    lua.globals()._MasterDataValueLogic.ContainsEveryKey = contains_every_key
    with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
            encoding="utf-8-sig", newline="") as source:
        row = next(row for row in csv.DictReader(source) if row["domainKey"] == "RunHistory")
    descriptor = lua.globals().retentionDescriptors.RunHistory
    descriptor.codecId, descriptor.schemaVersion = row["codecId"], int(row["schemaVersion"])
    lua.execute(r'''
        function encodeHistory(raw)
            local result=_PersistencePayloadCodecLogic:EncodePayload(raw,retentionDescriptors.RunHistory)
            assert(result.ok,result.code)
            return result.storedJson
        end
        function decodeHistory(raw)
            local result=_PersistencePayloadCodecLogic:DecodePayload(raw,retentionDescriptors.RunHistory)
            assert(result.ok,result.code)
            return result.logicalJson
        end
        durableStored={}
        local checkpoint=checkpointDomains
        checkpointDomains=function()
            checkpoint()
            durableStored.RunHistory=encodeHistory(durable.RunHistory)
        end
        local collect=_PersistenceDomainRegistryLogic.CollectPayloadsResult
        _PersistenceDomainRegistryLogic.CollectPayloadsResult=function(self,entity,keys)
            local result=collect(self,entity,keys)
            if result.ok and result.values.RunHistory then
                result.values.RunHistory=encodeHistory(result.values.RunHistory)
            end
            return result
        end
        local factory=_DataStorageService.GetUserDataStorage
        _DataStorageService.GetUserDataStorage=function(self,profile)
            local storage=factory(self,profile)
            local transact=storage.TransactSetAndWait
            storage.TransactSetAndWait=function(store,values)
                local code,keys=transact(store,values)
                if code==0 and values.RunHistory then
                    durableStored.RunHistory=values.RunHistory
                    durable.RunHistory=decodeHistory(values.RunHistory)
                end
                return code,keys
            end
            return storage
        end
    ''')


class ManualReplayRetentionBacklogRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ClaimFixture.setUpClass()
        cls.h = fixture.ClaimFixture.harness
        cls.lua = cls.h.lua
        selections = {name: set(methods) for name, methods in fixture.SELECTIONS.items()}
        selections["MasterDataValueLogic"].add("ContainsEveryKey")
        selections["SharedEndgameStorageLogic"].add("DeleteUserJson")
        selections["SettlementRewardSupportLogic"].add("SupportProcessPendingReplayDeletes")
        selections["PlayerSaveCoordinatorComponent"].update({
            "Initialize", "GetStorageKeys", "MarkDomainDirty", "MarkDomainsDirty", "IsDirty",
            "SnapshotGenerations", "AcknowledgeSaved", "BuildByteReport", "SaveAtomicKeysAndWait",
            "RunSerializedSave", "CanUseSingleKeyBatch", "PrepareInlineCheckpoints",
            "GetAtomicOwnerWriteWitness", "WriteAtomicKeysAndWait"})
        selections["PlayerDBManagerComponent"] = {
            "MarkDomainsDirty", "SaveDomainsAtomicAndWait", "BlockUnsafeSaves"}
        cls.actual = {}
        for name, methods in selections.items():
            previous = cls.h.classes.pop(name, None)
            obj = cls.h.load_class(name, methods)
            if previous is not None:
                for key, value in previous.items():
                    if obj[key] is None:
                        obj[key] = value
            functions = {method: obj[method] for method in methods}
            assert all(function is not None for function in functions.values()), name
            cls.actual[name] = obj, functions

        def rows(name):
            with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
                    encoding="utf-8-sig", newline="") as source:
                return list(csv.DictReader(source))

        rate = next(row for row in rows("RequestRateLimitData.csv")
                    if row["functionName"] == "RequestClaimResult")
        policy = {row["policyKey"]: int(row["numberValue"])
                  for row in rows("PersistenceRuntimePolicyData.csv") if row["valueType"] == "INTEGER"}
        descriptors = {row["domainKey"]: {
            "componentType": row["componentType"], "maxBytes": int(row["maxBytes"]),
            "warnBytes": int(row["warnBytes"])} for row in rows("PersistenceDomainData.csv")
            if row["enabled"] == "true"}
        globals_ = cls.lua.globals()
        globals_.claimRate = cls.lua.table_from({"maxCalls": float(rate["maxCalls"]),
                                                "refillPerSecond": float(rate["refillPerSecond"])})
        globals_.policyNumber = lambda key: policy[key]
        globals_.retentionDescriptors = cls.lua.table_from(descriptors, recursive=True)
        globals_.retentionLimit = int(rows("CharacterLifecycleRuleData.csv")[0]["historyMaxEntries"])

    def setUp(self):
        fixture.ClaimFixture.setUp(self)
        self.lua.execute("claimOwner=owner")
        fixture.ArchiveFixture.setUp(self)
        for name, (obj, methods) in self.actual.items():
            self.lua.globals()["_" + name] = obj
            for method, function in methods.items():
                obj[method] = function
        self.lua.execute(fixture.SETUP)
        prefix, seed = PORTS.split("for index=1,retentionLimit do")
        self.lua.execute(prefix)
        connect_history_codec(self.h)
        self.lua.execute("for index=1,retentionLimit do" + seed)

    def test_claims_without_history_reads_do_not_accumulate_delete_reservations(self):
        self.lua.execute('''
            for index=retentionLimit+1,retentionLimit+400 do
                assertReply(claimNext(index),true,'OK')
                assert(reservationCount(durable.RunHistory)<=1,'eviction work accumulated without history reads')
                assert(#durableStored.RunHistory<=retentionDescriptors.RunHistory.maxBytes)
            end
            assert(#deleteAttempts==399 and blocked==0)
            assertRetainedReplays()
        ''')

    def test_failed_delete_retains_reservations_and_later_claim_retries(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            deleteFailure=true
            assertReply(claimNext(22),true,'OK')
            assert(reservationCount(durable.RunHistory)==2 and #deleteAttempts==1)
            assert(records['manual-owner'][deleteAttempts[1].key]~=nil)
            deleteFailure=false
            assertReply(claimNext(23),true,'OK')
            assert(reservationCount(durable.RunHistory)==1 and #deleteAttempts==3 and blocked==0)
            assertRetainedReplays()
        ''')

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

    def test_cleanup_exception_after_delete_is_retryable_without_blocking_settlement(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            throwAfterDelete=true
            assertReply(claimNext(22),true,'OK')
            assert(blocked==0 and manager.RequestReady and reservationCount(durable.RunHistory)==2)
            assert(#deleteAttempts==1 and records['manual-owner'][deleteAttempts[1].key]==nil)
            throwAfterDelete=false
            assertReply(claimNext(23),true,'OK')
            assert(reservationCount(durable.RunHistory)==1 and #deleteAttempts==3)
            assert(missingDeletes==1)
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


PORTS = r'''
manager.Entity=owner;manager._T={};manager.AutosaveTimerId=0
manager.MarkDomainsDirty=_PlayerDBManagerComponent.MarkDomainsDirty
manager.SaveDomainsAtomicAndWait=_PlayerDBManagerComponent.SaveDomainsAtomicAndWait
manager.HandleTerminalLoadFailure=function() end
manager.BlockUnsafeSaves=function(self,reason)
 blocked=blocked+1
 return _PlayerDBManagerComponent.BlockUnsafeSaves(self,reason)
end
_PersistenceDomainRegistryLogic.GetStorageKeys=function()
 return {'ActiveRun','Resources','Inventory','Characters','RunHistory','GameplayFactOutbox','PlayerCore'}
end
_PersistenceDomainRegistryLogic.GetDescriptor=function(_,key) return retentionDescriptors[key] end
-- Collection of unrelated domains remains a port; connect_history_codec adds
-- the real RunHistory encoding before the coordinator's stored-byte check.
_PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
 local values={}
 for _,key in ipairs(keys) do values[key]=entity:GetComponent(retentionDescriptors[key].componentType).PayloadJson end
 return {ok=true,values=values}
end
_CharacterLifecycleCatalogLogic.GetLifecycleRule=function() return {historyMaxEntries=retentionLimit} end
resources.PrepareForPersistence=function() end
coordinator:Initialize()
deleteAttempts={};deleteFailure=false;throwAfterDelete=false;commitFails=false;missingDeletes=0
local factory=_DataStorageService.GetUserDataStorage
_DataStorageService.GetUserDataStorage=function(self,profile)
 local store=factory(self,profile)
 store.TransactSetAndWait=function(_,values)
  aggregateAttempts=aggregateAttempts+1
  if commitFails then return 1000004,{} end
  local keys={}
  for key,raw in pairs(values) do durable[key]=raw;table.insert(keys,key) end
  return 0,keys
 end
 store.DeleteAndWait=function(_,key)
  local saved=_HttpService:JSONDecode(durable.RunHistory)
  local id=string.sub(key,15)
  assert(profile==owner.PlayerComponent.ProfileCode)
  assert((saved.pendingReplayDeletes or {})[id]==true,'deleted before reservation was durable')
  for field,row in pairs(saved.entries) do
   if field~='schemaVersion' then assert(row.runId~=id,'deleted a retained replay') end
  end
  table.insert(deleteAttempts,{key=key})
  if deleteFailure then return 1000004 end
  if (records[profile] or {})[key]==nil then missingDeletes=missingDeletes+1;return 1000002 end
  records[profile][key]=nil
  if throwAfterDelete then error('injected post-delete exception') end
  return 0
 end
 return store
end
claimTemplate=copy(runState:GetData())
function freshFinished(index)
 local data=copy(claimTemplate)
 local id=string.format('%032x',index)
 data.run.runId=id;data.run.manual.runId=id;data.run.settlement.settlementId='claim:'..id
 runState:RestorePayload(_HttpService:JSONEncode(data))
 view.CurrentRunId=id;view.CurrentRunVersion=7
 -- A finished run is input. No claim/reward/eviction decision is replaced.
 checkpointDomains()
end
function claimNext(index) freshFinished(index);return sendClaim() end
function reservationCount(raw)
 local count=0
 for id,pending in pairs(_HttpService:JSONDecode(raw).pendingReplayDeletes or {}) do
  if id~='schemaVersion' and pending==true then count=count+1 end
 end
 return count
end
function assertRetainedReplays()
 local projected=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
 _RunHistoryPresenterLogic:SetEntries(projected.runHistory)
 assert(#_RunHistoryPresenterLogic.Entries==retentionLimit)
 for _,row in ipairs(_RunHistoryPresenterLogic.Entries) do
  assert(row.replayAvailable and row.replayStorageKey=='manual-replay:'..row.runId)
  local loaded=_ExplorationSettlementApplicationLogic:LoadManualReplay(owner,row.runId)
  assert(loaded.ok and loaded.replay.runId==row.runId)
 end
end
for index=1,retentionLimit do assertReply(claimNext(index),true,'OK') end
assert(#deleteAttempts==0 and reservationCount(durable.RunHistory)==0)
'''


if __name__ == '__main__':
    unittest.main(verbosity=2)
