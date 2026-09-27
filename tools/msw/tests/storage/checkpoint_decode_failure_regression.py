"""Stored checkpoint decode failures must remain read failures for every consumer.

Runs authored checkpoint IO orchestration, current payload/text-key codecs and
the CSV-backed alias validator. Live requests and archive retrieval use their
existing authored fixtures. Native storage and JSON parsing are host ports; the
JSON port raises for malformed syntax, one possible parser failure. No native
JSON exception semantics, damaged user record, Maker or real storage is claimed.
"""
import csv
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))
import exploration_checkpoint_archive_regression as archive_fixture


def connect_actual_codec(h):
    """Use the real catalog loader and codec, replacing only native data delivery."""
    lua = h.lua
    h.classes.pop("MasterDataValueLogic", None)
    h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "IsInteger", "ContainsEveryKey"})
    for name in ("ValidationResultLogic", "PersistencePayloadCodecLogic",
                 "PersistencePayloadDescriptorCatalogLogic",
                 "PersistenceTextKeyCodecLogic", "PersistenceCodecAliasCatalogLogic",
                 "PersistenceRecordShapeCodecLogic", "PersistenceAccountLayoutLogic",
                 "ExplorationCheckpointCodecLogic"):
        lua.globals()["_" + name] = h.load_class(name)

    def rows(name):
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs" / name).open(
                encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    datasets = {}
    for name in ("DataSetManifestData", "PersistenceCodecAliasData"):
        values = rows(name + ".csv")
        datasets[name] = lua.table_from({
            "GetRowCount": lambda _, data=values: len(data),
            "GetCell": lambda _, index, key, data=values: data[index - 1].get(key, ""),
        })
    lua.globals()._DataService = lua.table_from({
        "GetTable": lambda _, name: datasets.get(name),
    })
    descriptor = next(r for r in rows("PersistenceDomainData.csv") if r["domainKey"] == "ActiveRun")
    descriptor["schemaVersion"] = int(descriptor["schemaVersion"])
    actual_descriptor = lua.table_from(descriptor)
    old_get = lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor
    lua.globals()._PersistenceDomainRegistryLogic.GetDescriptor = (
        lambda self, key: actual_descriptor if key == "ActiveRun" else old_get(self, key))
    lua.globals()._ExplorationCheckpointStorageLogic = h.classes["ExplorationCheckpointStorageLogic"]
    lua.execute("assert(_PersistenceCodecAliasCatalogLogic:EnsureLoaded())")


class CheckpointDecodeFailureRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        archive_fixture.CheckpointArchiveRegression.setUpClass()
        cls.h = archive_fixture.CheckpointArchiveRegression.h
        cls.lua = cls.h.lua
        cls.h.load_class("ExplorationResultCodecLogic")

    def setUp(self):
        archive_fixture.CheckpointArchiveRegression.setUp(self)
        connect_actual_codec(self.h)
        self.lua.execute("""
            decodedInput={schemaVersion=1,run={runId='decode-test',turn=7},memberIds={'C1'}}
            saved=_ExplorationCheckpointStorageLogic:Save(owner,decodedInput)
            assert(saved.ok and saved.reference.count==1)
            storageKey=saved.reference.prefix..':1'
            originalBody=records[storageKey]
        """)

    def test_current_codec_and_unwrapped_payload_round_trip(self):
        self.lua.execute("""
            assert(_HttpService:JSONDecode(originalBody).storageCodec=='ACTIVE_RUN_TEXT_KEYS_4')
            for _,raw in ipairs({originalBody,_HttpService:JSONEncode(decodedInput)}) do
                records[storageKey]=raw;saved.reference.bytes=#raw
                local loaded=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
                assert(loaded.ok and loaded.value.run.runId=='decode-test' and loaded.value.run.turn==7)
                assert(loaded.value.memberIds[1]=='C1')
            end
        """)

    def test_codec_refusals_and_json_exception_return_failure_without_deletion(self):
        cases = (
            ("SYNTAX", "CHECKPOINT_INVALID"), ("SCALAR", "PERSIST_CODEC_JSON"),
            ("UNSUPPORTED", "PERSIST_CODEC_UNSUPPORTED"), ("WRAPPER", "PERSIST_CODEC_WRAPPER"),
            ("FINGERPRINT", "PERSIST_CODEC_ALIAS_CATALOG"), ("ALIAS", "PERSIST_CODEC_ALIAS_TOKEN"),
            ("SCHEMA", "PERSIST_CODEC_SCHEMA"),
        )
        for mode, expected in cases:
            with self.subTest(mode=mode):
                self.setUp()
                self.lua.globals().decodeMode, self.lua.globals().expectedCode = mode, expected
                self.lua.execute("""
                    local wrapper=_HttpService:JSONDecode(originalBody)
                    if decodeMode=='UNSUPPORTED' then wrapper.storageCodec='UNKNOWN_CODEC'
                    elseif decodeMode=='WRAPPER' then wrapper.aliasPrefix=nil
                    elseif decodeMode=='FINGERPRINT' then wrapper.aliasFingerprint=wrapper.aliasFingerprint+1
                    elseif decodeMode=='ALIAS' then wrapper.payload[wrapper.aliasPrefix..'99999']=1
                    elseif decodeMode=='SCHEMA' then
                        local aliases=_PersistenceCodecAliasCatalogLogic:GetAliasKeyByProperty(wrapper.storageCodec)
                        local key=aliases.schemaVersion and wrapper.aliasPrefix..aliases.schemaVersion or 'schemaVersion'
                        wrapper.payload[key]=2
                    end
                    local raw=_HttpService:JSONEncode(wrapper)
                    if decodeMode=='SYNTAX' then raw='!'..string.sub(originalBody,2)
                    elseif decodeMode=='SCALAR' then raw='1' end
                    records[storageKey]=raw;saved.reference.bytes=#raw
                    local callOk,loaded=pcall(function()
                        return _ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
                    end)
                    assert(callOk,'checkpoint parser exception escaped: '..tostring(loaded))
                    assert(not loaded.ok and loaded.code==expectedCode,tostring(loaded.code))
                    assert(loaded.value==nil and records[storageKey]==raw)
                    records[storageKey]=originalBody;saved.reference.bytes=#originalBody
                    assert(_ExplorationCheckpointStorageLogic:Load(owner,saved.reference).ok)
                """)

    def test_archive_decode_failure_preserves_manifest_and_chunks_until_successful_reload(self):
        self.lua.execute("""
            local result=_AutoSnapshotRetentionLogic:SaveArchive(owner,archive)
            assert(result.ok)
            local manifest=manifests[archive.storageKey]
            local reference=manifest.detailCheckpoint
            local key=reference.prefix..':1'
            local raw=records[key]
            local manifestBefore=_HttpService:JSONEncode(manifest)
            records[key]='!'..string.sub(raw,2)
            local callOk,loaded=pcall(function()
                return _AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey)
            end)
            assert(callOk,'archive checkpoint parser exception escaped: '..tostring(loaded))
            assert(loaded==nil and records[key]~=nil)
            assert(_HttpService:JSONEncode(manifests[archive.storageKey])==manifestBefore)
            records[key]=raw
            assert(_AutoSnapshotRetentionLogic:LoadArchive(owner,archive.storageKey).explorationId==archive.explorationId)
        """)


if __name__ == "__main__":
    unittest.main(verbosity=2)
