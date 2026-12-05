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


def install_native_json_string_port(lua):
    """Memoize immutable string tokens in this test's native JSON port only.

    The authored codec passes scalar leaves inside a one-field holder. Inspect
    that holder on every call; never cache its identity or a compound payload.
    Numbers, booleans, nil and compound tables retain the original native stub.
    """
    lua.execute(r'''
        local http=_HttpService
        local native=http.JSONEncode
        local tokens={}
        local count,bytes=0,0
        local header='{"value":'
        http.JSONEncode=function(self,input)
            if type(input)~='table' then return native(self,input) end
            local key=next(input)
            if key~='value' or next(input,key)~=nil or type(input.value)~='string' then
                return native(self,input)
            end
            local value=input.value
            local token=tokens[value]
            if token~=nil then return header..token..'}' end
            local encoded=native(self,input)
            if string.sub(encoded,1,#header)==header and string.sub(encoded,-1)=='}' then
                token=string.sub(encoded,#header+1,-2)
                local size=#value+#token
                if count<256 and bytes+size<=65536 then
                    tokens[value]=token;count=count+1;bytes=bytes+size
                end
            end
            return encoded
        end
    ''')


def connect_history_codec(h, bind_storage=True):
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
    ''')
    if bind_storage:
        connect_history_storage(h)


def connect_history_storage(h):
    """Bind the already-loaded history codec to the fixture's native storage port."""
    lua = h.lua
    lua.execute(r'''
        durableStored={}
        local checkpoint=checkpointDomains
        checkpointDomains=function()
            checkpoint()
            durableStored.RunHistory=encodeHistory(durable.RunHistory)
            -- Native loaded preimages are the inputs to the real write-recovery witness.
            local stored=copy(durable);stored.RunHistory=durableStored.RunHistory
            coordinator._T.accountLayout={bundles={},confirmed=copy(stored),physicalConfirmed=copy(stored)}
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


class _ManualReplayRetentionBacklogBase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.ClaimFixture.setUpClass()
        cls.h = fixture.ClaimFixture.harness
        cls.lua = cls.h.lua
        cls.native_json_encode = staticmethod(cls.lua.globals()._HttpService.JSONEncode)
        selections = {name: set(methods) for name, methods in fixture.SELECTIONS.items()}
        selections["MasterDataValueLogic"].add("ContainsEveryKey")
        selections["SharedEndgameStorageLogic"].add("DeleteUserJson")
        selections["ExplorationSettlementServiceLogic"].add("ProcessPendingReplayDeletes")
        selections["PlayerSaveCoordinatorComponent"].update({
            "Initialize", "GetStorageKeys", "MarkDomainDirty", "MarkDomainsDirty", "IsDirty",
            "SnapshotGenerations", "AcknowledgeSaved", "BuildByteReport", "SaveAtomicKeysAndWait",
            "RunSerializedSave",
            "IncludeBufferedExploration", "GetDirtyKeys", "ConfirmExplorationPreparation",
            "GetAtomicOwnerWriteWitness", "PrepareResourcesForPersistence", "WriteAtomicKeysAndWait"})
        selections["PlayerSaveCoordinatorComponent"].add("IsolateUnrecoverableWrite")
        selections["PlayerSaveCoordinatorComponent"].update({"ResumeWriteRecovery", "ScheduleWriteRecovery"})
        selections["PersistenceWritePipelineLogic"] = {"WriteAtomicKeysAndWait", "CollectWritePayloads"}
        selections["PersistenceRecoverySupportLogic"] = {"ResumeWriteRecovery"}
        selections["PersistenceRecoveryStepLogic"] = {"Resolve"}
        selections["PersistenceWriteRecoveryLogic"] = {"Resolve"}
        selections["ManualSettlementRequestRecoveryLogic"] = {"Blocked", "Begin", "Consume", "OnEndPlay"}
        selections["UIRequestWaitLogic"] = {"Track", "Advance", "Resolve", "Close", "DeferRead", "CancelRead"}
        selections["AutoRequestRecoveryLogic"] = {"Uncertain"}
        selections["PlayerDBManagerComponent"] = {
            "MarkDomainsDirty", "SaveDomainsAtomicAndWait", "BlockUnsafeSaves", "CapturePersistenceFailure",
            "HoldUnconfirmedWrite", "ResumeConfirmedWriteRecovery"}
        selections["LiveOpsJournalStorageLogic"] = {"Balances", "Prepare", "Write", "ReadRecoveryValues"}
        selections["OperatorOperationReceiptLogic"] = {"Normalize"}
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
        self.lua.globals()._HttpService.JSONEncode = self.native_json_encode
        install_native_json_string_port(self.lua)
        fixture.ClaimFixture.setUp(self)
        self.lua.execute("claimOwner=owner")
        fixture.ArchiveFixture.setUp(self)
        for name, (obj, methods) in self.actual.items():
            self.lua.globals()["_" + name] = obj
            for method, function in methods.items():
                obj[method] = function
        connect_history_codec(self.h, bind_storage=False)
        self.lua.execute(fixture.SETUP)
        prefix, seed = PORTS.split("for index=1,retentionLimit do")
        self.lua.execute(prefix)
        connect_history_storage(self.h)
        self.lua.execute("for index=1,retentionLimit do" + seed)

class ManualReplayRetentionBacklogRegression(_ManualReplayRetentionBacklogBase):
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

    def test_cleanup_exception_after_delete_is_retryable_without_blocking_settlement(self):
        self.lua.execute('''
            assertReply(claimNext(21),true,'OK')
            throwAfterDelete=true
            assertReply(claimNext(22),true,'OK')
            assert(blocked==0 and manager.RequestReady and reservationCount(durable.RunHistory)==2)
            assert(#deleteAttempts==1 and records['manual-owner'][deleteAttempts[1].key]==nil)
            throwAfterDelete=false
            assertReply(claimNext(23),true,'OK')
            assert(reservationCount(durable.RunHistory)==1 and #deleteAttempts==2)
            assert(missingDeletes==0) -- the retry confirms absence by reading before deletion
            assertRetainedReplays()
        ''')


class NativeJsonStringPortEquivalenceRegression(unittest.TestCase):
    def test_string_tokens_preserve_native_bytes_mutation_and_errors(self):
        fixture.ClaimFixture.setUpClass()
        lua = fixture.ClaimFixture.lua
        http = lua.globals()._HttpService
        original = http.JSONEncode
        calls = []

        def delegate(self, value):
            calls.append(True)
            return original(self, value)

        http.JSONEncode = delegate
        install_native_json_string_port(lua)
        adapter = http.JSONEncode

        def compare(value):
            try:
                expected = original(http, value)
            except Exception as error:
                with self.assertRaises(type(error)) as observed:
                    adapter(http, value)
                self.assertEqual(str(observed.exception), str(error))
            else:
                self.assertEqual(adapter(http, value), expected)

        strings = ['', 'value', '한글😀é', '"\\/\b\f\n\r\t\x00\x1f',
                   '\u2028\u2029', '{"value":"nested-looking text"}']
        for value in strings:
            holder = lua.table_from({'value': value})
            compare(holder)
            before = len(calls)
            compare(holder)
            self.assertEqual(len(calls), before, 'immutable string token missed cache')
        for value in [None, False, True, 0, -0.0, 1, -1, 1.25, 1e-20, 1e20,
                      float('nan'), float('inf'), -float('inf')]:
            before = len(calls)
            compare(value)
            compare(lua.table_from({'value': value}))
            self.assertEqual(len(calls), before + 2, 'non-string input bypassed delegate')
        holder = lua.table_from({'value': 'value'})
        holder.value = False
        compare(holder)
        holder.value = lua.table_from({'nested': 'value'})
        compare(holder)
        holder.value.nested = 'changed'
        compare(holder)
        holder.extra = True
        compare(holder)
        compare(lua.table())
        compare(lua.table_from(['value', False, 2]))
        for index in range(300):
            compare(lua.table_from({'value': 'capacity:' + str(index)}))
        before = len(calls)
        compare(lua.table_from({'value': 'capacity:299'}))
        self.assertEqual(len(calls), before + 1, 'token-count limit exceeded')
        http.JSONEncode = delegate
        install_native_json_string_port(lua)
        adapter = http.JSONEncode
        oversized = lua.table_from({'value': 'x' * 65537})
        compare(oversized)
        before = len(calls)
        compare(oversized)
        self.assertEqual(len(calls), before + 1, 'oversized token cached')
        compare(lua.eval("{value=string.char(255)}"))

PORTS = r'''
-- The current claim owner uses the production default view context. Native
-- frames below retire completed waits; no recovery query is replaced or issued.
_ManualSettlementRequestRecoveryLogic:OnEndPlay()
_UIRequestWaitLogic.Entries={};_UIRequestWaitLogic.Retired={};_UIRequestWaitLogic.RetiredOrder={}
_UIRequestWaitLogic.Counters={};_UIRequestWaitLogic.PendingReads={}
_TimerService={SetTimerOnce=function()return 1 end,SetTimerRepeat=function()return 2 end,ClearTimer=function()end}
_ExpeditionPresentationViewRegistryLogic:Install('default',view:BuildPresentationContext())
local send=sendClaim
sendClaim=function(reuseId)
 local result=send(reuseId)
 _UIRequestWaitLogic:Advance(10)
 return result
end
local assertPriorReply=assertReply
assertReply=function(envelope,ok,code)
 if not ok and code=='SAVE_FAILED' then
  assert(envelope and envelope.ok==false and envelope.code==code,'reply='..tostring(envelope and envelope.code))
  local result=_HttpService:JSONDecode(envelope.payloadJson)
  assert(result.ok==false and result.code==code and result.snapshot==nil and result.cargo==nil)
  assert(view.uiState=='CONTENT' and not view.ClaimRequestPending and not view.SettlementShown)
  assert(_ManualSettlementRequestRecoveryLogic:Blocked(view.CurrentRunId),'uncertain intent was forgotten')
  return
 end
 return assertPriorReply(envelope,ok,code)
end
manager.Entity=owner;manager._T={};manager.AutosaveTimerId=0
for name,fn in pairs(_PlayerDBManagerComponent)do if type(fn)=='function' then manager[name]=fn end end
manager.MarkDomainsDirty=_PlayerDBManagerComponent.MarkDomainsDirty
manager.SaveDomainsAtomicAndWait=_PlayerDBManagerComponent.SaveDomainsAtomicAndWait
manager.HandleTerminalLoadFailure=function() end
manager.BlockUnsafeSaves=function(self,reason)
 blocked=blocked+1
 return _PlayerDBManagerComponent.BlockUnsafeSaves(self,reason)
end
_PersistenceDomainRegistryLogic.GetStorageKeys=function()
	 return {'ActiveRun','Resources','Inventory','Characters','RunHistory','GameplayFactOutbox',
	  'QuestProgress','AchievementProgress','PlayerCore'}
end
_PersistenceDomainRegistryLogic.GetDescriptor=function(_,key) return retentionDescriptors[key] end
-- Collection of unrelated domains remains a port; connect_history_codec adds
-- the real RunHistory encoding before the coordinator's stored-byte check.
_PersistenceDomainRegistryLogic.CollectPayloadsResult=function(_,entity,keys)
 local values={}
 for _,key in ipairs(keys) do values[key]=entity:GetComponent(retentionDescriptors[key].componentType).PayloadJson end
 return {ok=true,values=values}
end
_PersistenceDomainRegistryLogic.DecodePayloads=function(_,payloads,keys)
 local values={}
 for _,key in ipairs(keys)do
  if key=='RunHistory' then values[key]=decodeHistory(payloads[key])
  else values[key]=payloads[key] end
 end
 return {ok=true,values=values}
end
_CharacterLifecycleCatalogLogic.GetLifecycleRule=function() return {historyMaxEntries=retentionLimit} end
resources.PrepareForPersistence=function() end
coordinator:Initialize()
deleteAttempts={};deleteFailure=false;throwAfterDelete=false;commitFails=false;missingDeletes=0
DataStorageKeyInfo=function(key,version,tag)
 return {Key=key,Version=version,Tag=tag}
end
local factory=_DataStorageService.GetUserDataStorage
_DataStorageService.GetUserDataStorage=function(self,profile)
 local store=factory(self,profile)
 store.BatchGetAndWait=function(_,keys)
  local values={}
  for _,key in ipairs(keys)do
   local raw=key=='RunHistory' and durableStored.RunHistory or durable[key] or (records[profile] or {})[key]
   if raw~=nil then table.insert(values,{KeyInfo={Key=key},Value=raw})end
  end
  return 0,{IsLastPage=true,GetCurrentPageDatas=function()return values end}
 end
 store.TransactSetAndWait=function(_,values)
  aggregateAttempts=aggregateAttempts+1
  if commitFails then return 1000004,{} end
  local keys={}
  for key,raw in pairs(values) do durable[key]=raw;table.insert(keys,key) end
  return 0,keys
 end
 store.TransactSetByInfoAndWait=function(self,tagged)
  local values,extras,infoByKey={},{},{}
  for info,raw in pairs(tagged) do
   assert(type(info)=='table' and type(info.Key)=='string' and info.Key~='','invalid DataStorageKeyInfo')
   assert(infoByKey[info.Key]==nil,'duplicate DataStorageKeyInfo key')
   infoByKey[info.Key]=info
   if retentionDescriptors[info.Key]~=nil then values[info.Key]=raw else extras[info.Key]=raw end
  end
  local code,keys=self:TransactSetAndWait(values)
  local saved={}
  for _,key in ipairs(keys or {}) do
   local info=infoByKey[key]
   assert(info~=nil,'unexpected transaction ACK key')
   table.insert(saved,info)
  end
  if code==0 then
   records[profile]=records[profile] or {}
   for key,raw in pairs(extras) do
    records[profile][key]=raw
    table.insert(saved,infoByKey[key])
   end
  end
  return code,saved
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
  local loaded=_ExplorationSettlementServiceLogic:LoadManualReplay(owner,row.runId)
  assert(loaded.ok and loaded.replay.runId==row.runId)
 end
end
for index=1,retentionLimit do assertReply(claimNext(index),true,'OK') end
assert(#deleteAttempts==0 and reservationCount(durable.RunHistory)==0)
'''


if __name__ == '__main__':
    unittest.main(verbosity=2)
