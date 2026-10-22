"""Retain complete authored histories across the storage codec boundary.

Uses actual cargo/stages/facts/history/claim/UoW/byte-gate methods, current CSV
rules and the real alias catalog and codec. Native JSON/IO, completed run input,
zero-XP progression, no-injury branch, unrelated reward writes, transport and
other domain codecs remain explicit ports. This is not Maker/native execution.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/probes"))
from run_history_capacity_probe import prepare


class RunHistoryCodecCapacityRegression(unittest.TestCase):
    def setUp(self):
        self.h = prepare(authored_names=True, current_codec=True)
        self.lua = self.h.lua
        # The reused claim fixture already loads the catalog's dungeon-only predicate while the
        # probe's observer stub owns the global; install one authored catalog object here.
        self.h.classes.pop("InventoryOperationCatalogLogic", None)
        self.h.load_class("InventoryOperationCatalogLogic", {
            "CanonicalEngravingScrollId", "IsRetiredUnusedMaterial", "ContainsStackable",
            "IsDungeonOnlyItem", "IsDungeonOnlyFlower"})
        self.h.load_class("PaidRandomConsumablePolicyLogic", {"IsFree"})
        self.h.load_class("ManualProgressionCargoSupportLogic", {"AddRecoveredItem"})
        # Explicit catalog delivery port; membership/normalization remain authored.
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/ResourceLedgerData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            stackables = {row["itemId"]: row for row in csv.DictReader(source)
                          if row["enabled"] == "true" and row["store"] == "STACKABLE"}
        catalog = self.lua.globals()._InventoryOperationCatalogLogic
        catalog.StackablesById = self.lua.table_from(stackables, recursive=True)
        catalog.StackableOrder = self.lua.table_from(list(stackables))
        catalog.CatalogReady = True
        self.lua.execute("""
            -- A materialized completed run carries its earned items; settlement
            -- does not generate a new drop after the carried-reward boundary.
            local party=claimTemplate.run.manual.parties.P1
            party.recoveredItems=nil
            local added=_ManualProgressionCargoSupportLogic:AddRecoveredItem(party,
                {kind='MATERIAL',templateId='MAT_FOREST_ESSENCE',quantity=1},'capacity-drop')
            assert(added.ok and added.quantity==1 and not added.duplicate)
        """)

    def value(self, expression):
        return json.loads(self.lua.eval("_HttpService:JSONEncode(" + expression + ")"))

    def connect_registry(self):
        """Bind authored hydration and collection to the existing owner fixture."""
        for name in ("RunHistoryComponent", "PersistenceDomainRegistryLogic"):
            self.h.classes.pop(name, None)
            self.h.load_class(name)
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv").open(
                encoding="utf-8-sig", newline="") as source:
            descriptor = next(row for row in csv.DictReader(source) if row["domainKey"] == "RunHistory")
        for field in ("sortOrder", "schemaVersion", "warnBytes", "maxBytes"):
            descriptor[field] = int(descriptor[field])
        for field in ("legacy", "validate", "enabled"):
            descriptor[field] = descriptor[field] == "true"
        descriptor["key"] = "RunHistory"
        self.lua.globals().historyDescriptor = self.lua.table_from(descriptor)
        self.lua.execute('''
            local registry=_PersistenceDomainRegistryLogic
            registry.IsReady=true
            registry.CachedDescriptors={historyDescriptor}
            registry.CachedDescriptorsByKey={RunHistory=historyDescriptor}
            registry.CachedStorageKeys={'RunHistory'}
            history=setmetatable({Entity=owner,CachedJson='',CachedData=nil},{__index=_RunHistoryComponent})
            components['script.RunHistoryComponent']=history
            historyAliasDescriptor={codecId='RUN_HISTORY_TEXT_KEYS_1',schemaVersion=1}
        ''')

    def test_rows_codec_respects_native_json_table_argument(self):
        self.lua.execute('''
            nativeContractEmptyInput=history.PayloadJson
            for index=1,3 do assertReply(claimNext(index),true,'OK') end
            nativeContractInput=history.PayloadJson
            nativeContractStored=durableStored.RunHistory
            -- HttpService.d.mlua: JSONEncode(table input). Keep serialization
            -- as the existing host port, but enforce the documented argument.
            local encode=_HttpService.JSONEncode
            _HttpService.JSONEncode=function(self,value)
                assert(type(value)=='table','JSONEncode(table) received '..type(value))
                return encode(self,value)
            end
            local result=_PersistencePayloadCodecLogic:EncodePayload(
                nativeContractInput,retentionDescriptors.RunHistory)
            assert(result.ok,result.code)
            nativeContractRoundtrip=decodeHistory(result.storedJson)
            nativeContractPriorRoundtrip=decodeHistory(nativeContractStored)
            local emptyStored=encodeHistory(nativeContractEmptyInput)
            assert(_HttpService:JSONDecode(emptyStored).rowFormat==0)
            nativeContractEmptyRoundtrip=decodeHistory(emptyStored)
            assert(history.PayloadJson==nativeContractInput,'codec mutated the component')
        ''')
        expected = self.value("_HttpService:JSONDecode(nativeContractInput)")
        self.assertEqual(expected, self.value("_HttpService:JSONDecode(nativeContractRoundtrip)"))
        self.assertEqual(expected, self.value("_HttpService:JSONDecode(nativeContractPriorRoundtrip)"))
        self.assertEqual(self.value("_HttpService:JSONDecode(nativeContractEmptyInput)"),
                         self.value("_HttpService:JSONDecode(nativeContractEmptyRoundtrip)"))

    def test_codec_roundtrip_with_native_nested_empty_table_rejection(self):
        self.lua.execute('''
            for index=1,3 do assertReply(claimNext(index),true,'OK') end
            emptyGuardInput=history.PayloadJson
            emptyGuardPriorStored=durableStored.RunHistory
            local encode=_HttpService.JSONEncode
            local function rejectEmpty(value)
                if type(value)~='table' then return end
                for _,child in pairs(value) do
                    if type(child)=='table' then
                        assert(next(child)~=nil,'LuaTableToJsonType.UnknownType')
                        rejectEmpty(child)
                    end
                end
            end
            _HttpService.JSONEncode=function(self,value)
                assert(type(value)=='table','JSONEncode requires table')
                rejectEmpty(value)
                if next(value)==nil then return '' end
                return encode(self,value)
            end
            assert(not pcall(function() return _HttpService:JSONEncode({entries={}}) end))
            emptyGuardResults={}
            for _,raw in ipairs({
                '{"schemaVersion":1,"entries":{}}',
                '{"schemaVersion":1,"entries":{"x":{"reportFacts":[{},false,"한글\\\\n",7],"summary":{"items":[{"amount":2},{"amount":3}]}}}}',
                emptyGuardInput
            }) do
                local result=_PersistencePayloadCodecLogic:EncodePayload(raw,retentionDescriptors.RunHistory)
                assert(result.ok,result.code)
                local decoded=_PersistencePayloadCodecLogic:DecodePayload(result.storedJson,retentionDescriptors.RunHistory)
                assert(decoded.ok,decoded.code)
                table.insert(emptyGuardResults,{before=raw,after=decoded.logicalJson})
            end
            assert(decodeHistory(emptyGuardPriorStored))
            assert(history.PayloadJson==emptyGuardInput)
        ''')
        for result in self.lua.globals().emptyGuardResults.values():
            self.assertEqual(json.loads(result['before']), json.loads(result['after']))

    def test_full_produced_history_fits_and_retains_every_field_after_reload(self):
        self.lua.execute('''
            for index=1,retentionLimit do
                assertReply(claimNext(index),true,'OK')
                assert(#durableStored.RunHistory<=retentionDescriptors.RunHistory.maxBytes)
            end
            capacityMetrics={logicalBytes=#history.PayloadJson,storedBytes=#durableStored.RunHistory,
                maxBytes=retentionDescriptors.RunHistory.maxBytes,retained=retentionLimit,
                fingerprint=_HttpService:JSONDecode(durableStored.RunHistory).aliasFingerprint}
            assert(#history.PayloadJson>retentionDescriptors.RunHistory.maxBytes,
                'input no longer reproduces the pre-codec capacity failure')
            beforeReload=history:GetData()
            wire=_HttpService:JSONDecode(durableStored.RunHistory)
            assert(wire.storageCodec=='RUN_HISTORY_ROWS_1' and wire.schemaVersion==1 and wire.rowFormat==1)
            assert(wire.aliasFingerprint==1320096143,'the frozen history alias dictionary changed')
            history:RestorePayload(decodeHistory(durableStored.RunHistory))
            assertRetainedReplays()
            for _,entry in ipairs(_RunHistoryPresenterLogic.Entries) do
                assert(#entry.reportFacts==5 and #entry.summary.members==3 and #entry.summary.items==1)
                assert(entry.summary.dungeonId=='DUN_LOW_FOREST' and entry.summary.gold==100)
            end
        ''')
        self.assertEqual(self.value("beforeReload"), self.value("history:GetData()"))
        print("HISTORY_CAPACITY " + json.dumps(self.value("capacityMetrics"), sort_keys=True))
        self.lua.execute('''
            for index=retentionLimit+1,retentionLimit+2 do
                assertReply(claimNext(index),true,'OK')
                assert(#durableStored.RunHistory<=retentionDescriptors.RunHistory.maxBytes)
            end
            assert(#deleteAttempts==1 and reservationCount(durable.RunHistory)==1)
            assertRetainedReplays()
            assert(_RunHistoryPresenterLogic.Entries[1].sequence==22)
            assert(_RunHistoryPresenterLogic.Entries[20].sequence==3)
        ''')

    def test_plain_history_registry_hydrate_rewrite_and_projection_are_lossless(self):
        self.lua.execute("assertReply(claimNext(1),true,'OK')")
        original = self.value("history:GetData()")
        original["entries"]["old-entry"] = {
            "runId": "legacy-run", "sequence": 0, "winner": "PARTY",
            "reportFacts": [{"messageKey": "report.gold", "values": {"amount": 7}}],
        }
        original["futureField"] = {'quoted"key': '$ ~ @ ! ` "schemaVersion": literal', "rows": []}
        original["entries"]["old-entry"]["unknownNested"] = {"unicode": "한글 이름", "empty": {}}
        self.lua.globals().plainHistory = json.dumps(original, ensure_ascii=False, separators=(",", ":"))
        self.connect_registry()
        self.lua.execute('''
            local registry=_PersistenceDomainRegistryLogic
            -- Only native catalog delivery is replaced. Decode, schema validation,
            -- component hydrate, collect/encode and public projection are authored.
            local previous=_PersistencePayloadCodecLogic:EncodePayload(plainHistory,historyAliasDescriptor)
            assert(previous.ok and _HttpService:JSONDecode(previous.storedJson).storageCodec=='RUN_HISTORY_TEXT_KEYS_1')
            local inputs={{raw=plainHistory,reason='UNWRAPPED'},
                {raw=previous.storedJson,reason='CODEC_UPGRADE'},
                {raw=encodeHistory(plainHistory),reason='NONE'}}
            compatibilityCases={}
            for _,input in ipairs(inputs) do
                local direct=_PersistencePayloadCodecLogic:DecodePayload(input.raw,historyDescriptor)
                assert(direct.ok and direct.rewriteReason==input.reason)
                local decoded=registry:DecodePayloads({RunHistory=input.raw},{'RunHistory'})
                assert(decoded.ok and #decoded.legacyKeys==0)
                if input.reason=='NONE' then
                    assert(#decoded.rewriteKeys==0 and decoded.cleanCount==1)
                else
                    assert(decoded.rewriteKeys[1]=='RunHistory' and #decoded.unwrappedKeys==1)
                end
                assert(registry:HydrateLogical(owner,decoded.values))
                local before=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))
                local logical=history:GetData()
                local rawBefore=history.PayloadJson
                local encoded=registry:CollectPayloadsResult(owner,{'RunHistory'})
                assert(encoded.ok,encoded.code)
                assert(history.PayloadJson==rawBefore,'collection changed logical state')
                local wrapper=_HttpService:JSONDecode(encoded.values.RunHistory)
                assert(wrapper.storageCodec=='RUN_HISTORY_ROWS_1' and wrapper.aliasPrefix=='$$')
                assert(wrapper.rowFormat==0 or wrapper.rowFormat==1)
                local current=registry:DecodePayloads(encoded.values,{'RunHistory'})
                assert(current.ok and #current.rewriteKeys==0 and current.cleanCount==1)
                assert(registry:HydrateLogical(owner,current.values))
                table.insert(compatibilityCases,{reason=input.reason,before=before,logical=logical,
                    after=_HttpService:JSONDecode(_PlayerClientSnapshotProjectorLogic:BuildRunHistoryJson(owner))})
            end
        ''')
        # The host's Lua table representation maps empty JSON arrays to {}, so
        # compare after that port boundary; every stored scalar/key is preserved.
        self.assertEqual(self.value("_HttpService:JSONDecode(plainHistory)"), self.value("history:GetData()"))
        for case in self.value("compatibilityCases"):
            with self.subTest(reason=case["reason"]):
                self.assertEqual(case["before"], case["after"])
                self.assertEqual(case["logical"], self.value("history:GetData()"))
        self.assertNotIn("summary", self.value("history:GetData()")["entries"]["old-entry"])

    def test_corrupt_rows_isolate_before_hydrate_without_writes(self):
        self.lua.execute('''
            for index=1,6 do assertReply(claimNext(index),true,'OK') end
            corruptTestLogical=history.PayloadJson
            corruptTestStored=durableStored.RunHistory
        ''')
        self.connect_registry()
        self.lua.execute('''
            assert(_PersistenceDomainRegistryLogic:HydrateLogical(owner,{RunHistory=corruptTestLogical}))
            local cache=history:GetData()
            local before=history.PayloadJson
            local attempts=aggregateAttempts
            local recordsBefore=_HttpService:JSONEncode(records)
            local wrapper=_HttpService:JSONDecode(corruptTestStored)
            assert(wrapper.rowFormat==1)
            wrapper.storageCodec=historyAliasDescriptor.codecId
            local decoded=_PersistenceTextKeyCodecLogic:DecodePayload(_HttpService:JSONEncode(wrapper),historyAliasDescriptor)
            assert(decoded.ok)
            local package=_HttpService:JSONDecode(decoded.logicalJson)
            for _,fault in ipairs({'format','fingerprint','future','reference','logicalBytes','duplicateKeys','missingEntry'}) do
                local body=copy(package)
                if fault=='reference' then
                    local id=next(body.packedLists)
                    body.data.entries[id].reportFacts[1][1]=#body.templates+1
                elseif fault=='logicalBytes' then body.logicalBytes=body.logicalBytes-1
                elseif fault=='duplicateKeys' then
                    for _,template in ipairs(body.templates) do
                        if #template.keys>0 then table.insert(template.keys,template.keys[1]);break end
                    end
                elseif fault=='missingEntry' then body.packedLists['absent-entry']={facts=true} end
                local encoded=_PersistenceTextKeyCodecLogic:EncodePayload(_HttpService:JSONEncode(body),historyAliasDescriptor)
                assert(encoded.ok)
                local bad=_HttpService:JSONDecode(encoded.storedJson)
                bad.storageCodec='RUN_HISTORY_ROWS_1';bad.rowFormat=1
                local expected='PERSIST_HISTORY_ROWS'
                if fault=='format' then bad.rowFormat=2
                elseif fault=='fingerprint' then bad.aliasFingerprint=bad.aliasFingerprint+1;expected='PERSIST_CODEC_ALIAS_CATALOG'
                elseif fault=='future' then bad.schemaVersion=2;expected='PERSIST_CODEC_WRAPPER' end
                local raw=_HttpService:JSONEncode(bad)
                -- Each independent malformed source reaches the current decoder before hydration.
                manager._T.loadIsolatedDomains={};coordinator._T.isolatedDomains={};history._T.loadIsolation=nil
                local leaf=_PersistenceDomainRegistryLogic:DecodePayloads({RunHistory=raw},{'RunHistory'})
                assert(not leaf.ok and leaf.code==expected,fault..':'..tostring(leaf.code))
                local result=_PersistenceDomainRegistryLogic:DecodePayloadsForLoad(owner,{RunHistory=raw},{'RunHistory'})
                assert(result.ok and result.values.RunHistory==raw,fault)
                assert(_PersistenceDomainRegistryLogic:IsLoadIsolated(owner,'RunHistory'))
                assert(not coordinator:CanWriteDomains({'RunHistory','ActiveRun','PendingJobs'}))
                assert(history:CreateWorkingCopy()==nil and history.PayloadJson==before and history.CachedData==cache,fault)
                assert(aggregateAttempts==attempts and #deleteAttempts==0)
                assert(_HttpService:JSONEncode(records)==recordsBefore)
            end
            manager._T.loadIsolatedDomains={};coordinator._T.isolatedDomains={};history._T.loadIsolation=nil
            local good=_PersistenceDomainRegistryLogic:DecodePayloads({RunHistory=corruptTestStored},{'RunHistory'})
            assert(good.ok and _PersistenceDomainRegistryLogic:HydrateLogical(owner,good.values))
        ''')
        self.assertEqual(self.value("_HttpService:JSONDecode(corruptTestLogical)"), self.value("history:GetData()"))

    def test_unknown_encoded_commit_preserves_raw_then_applies_late_original_once(self):
        self.lua.execute('''
            _ResiliencePolicyLogic.IsEnabled=function()return true end
            for index=1,retentionLimit do assertReply(claimNext(index),true,'OK') end
            freshFinished(21)
            local before=copy(durable);local wireBefore=durableStored.RunHistory
            commitFails=true
            assertReply(sendClaim(),false,'SAVE_FAILED')
            local requestId=requestFrames[#requestFrames].requestId
            assert(durableStored.RunHistory==wireBefore and #deleteAttempts==0)
            for key,raw in pairs(before) do
                assert(durable[key]==raw)
                assert(components[retentionDescriptors[key].componentType].PayloadJson==raw,key)
            end
            assert(manager.LoadComplete and manager.RequestReady)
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
            assert(reservationCount(durable.RunHistory)==1 and #deleteAttempts==0)
            local count=aggregateAttempts
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+10000
            _GameRequestBridgeExplorationLogic:RequestClaimResult(bridge,view.CurrentRunId,view.CurrentRunVersion,requestId)
            assert(responses[#responses].ok and responses[#responses].code=='OK')
            assert(aggregateAttempts==count,'completed request committed twice')
            assertReply(claimNext(22),true,'OK')
            assertRetainedReplays()
            assert(#deleteAttempts==1 and reservationCount(durable.RunHistory)==1)
        ''')

    def test_oversized_uncompressible_value_still_fails_without_truncation(self):
        self.lua.execute('''
            -- Deliberately invalid gameplay-sized name tests the storage gate,
            -- not a claim that ordinary authored character names reach this size.
            claimTemplate.run.manual.parties.P1.snapshots[1].displayName=string.rep('v',40000)
            freshFinished(1)
            local before=history.PayloadJson;local wireBefore=durableStored.RunHistory
            assertReply(sendClaim(),false,'SAVE_FAILED')
            assert(byteReports[#byteReports].overLimitKey=='RunHistory')
            assert(history.PayloadJson==before and durableStored.RunHistory==wireBefore)
            assert(aggregateAttempts==0 and #deleteAttempts==0)
            DateTime.UtcNow.Elapsed=DateTime.UtcNow.Elapsed+10000
            _GameRequestBridgeExplorationLogic:RequestClaimResult(bridge,view.CurrentRunId,view.CurrentRunVersion,
                requestFrames[#requestFrames].requestId)
            -- The byte gate rejects before any native submission, so the outcome is definite:
            -- the same request fails again instead of being isolated as an unknown write.
            -- (The former PERSISTENCE_DOMAIN_UNAVAILABLE came from a fixture view exception that
            -- 9fe7aa052 now contains on the client side.)
            assert(responses[#responses].ok==false and responses[#responses].code=='SAVE_FAILED')
            assert(manager.RequestReady and byteReports[#byteReports].overLimitKey=='RunHistory')
            assert(aggregateAttempts==0 and #deleteAttempts==0 and history.PayloadJson==before)
            assert(durableStored.RunHistory==wireBefore)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
