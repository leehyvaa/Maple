"""RUN07: current ActiveRun codec keeps new run version fields.

Uses PersistencePayloadCodecLogic EncodePayload/DecodePayload and the CSV-backed
alias catalog. Native JSON and DataService delivery are the existing host ports.
This does not call DataStorage, claim, or the history capacity probe.
"""
import csv
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

CATALOG = ROOT / "RootDesk/MyDesk/Data/Catalogs"
VERSION_FIELDS = (
    "contentVersion",
    "balanceVersion",
    "simRuleVersion",
    "runRulesVersion",
    "contentBundleId",
    "patchPolicyId",
)
CODEC_IDS = (
    "CHARACTERS_TEXT_KEYS_3",
    "CHARACTERS_TEXT_KEYS_2",
    "ACTIVE_RUN_TEXT_KEYS_4",
    "ACTIVE_RUN_TEXT_KEYS_5",
    "ACTIVE_RUN_TEXT_KEYS_3",
    "ACTIVE_RUN_TEXT_KEYS_2",
    "RUN_HISTORY_TEXT_KEYS_1",
)


def read_rows(name):
    with (CATALOG / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def alias_snapshot(rows):
    return [
        {
            "codecId": row["codecId"],
            "aliasOrder": int(row["aliasOrder"]),
            "propertyName": row["propertyName"],
            "enabled": row["enabled"],
        }
        for row in rows
    ]


class RunVersionFieldCodecRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h = create_harness()
        lua = cls.h.lua
        cls.h.classes.pop("MasterDataValueLogic", None)
        cls.h.load_class("MasterDataValueLogic", {"CopyValue", "CopyJsonSafe", "IsInteger", "ContainsEveryKey"})
        for name in (
            "ValidationResultLogic",
            "PersistencePayloadCodecLogic",
            "PersistenceTextKeyCodecLogic",
            "PersistenceCodecAliasCatalogLogic",
        ):
            lua.globals()["_" + name] = cls.h.load_class(name)
        datasets = {}
        for name in ("DataSetManifestData", "PersistenceCodecAliasData"):
            values = read_rows(name + ".csv")
            datasets[name] = lua.table_from({
                "GetRowCount": lambda _, data=values: len(data),
                "GetCell": lambda _, index, key, data=values: data[index - 1].get(key, ""),
            })
        lua.globals()._DataService = lua.table_from({"GetTable": lambda _, name: datasets.get(name)})
        descriptor = next(row for row in read_rows("PersistenceDomainData.csv") if row["domainKey"] == "ActiveRun")
        descriptor["schemaVersion"] = int(descriptor["schemaVersion"])
        for field in ("sortOrder", "warnBytes", "maxBytes"):
            descriptor[field] = int(descriptor[field])
        for field in ("legacy", "validate", "enabled"):
            descriptor[field] = descriptor[field] == "true"
        cls.descriptor = descriptor
        lua.globals().activeRunDescriptor = lua.table_from(descriptor)
        lua.execute("assert(_PersistenceCodecAliasCatalogLogic:EnsureLoaded())")
        cls.lua = lua

    def aliases_from_catalog(self):
        listed = {}
        catalog = self.lua.globals()._PersistenceCodecAliasCatalogLogic
        for codec_id in CODEC_IDS:
            rows = catalog.GetAliases(catalog, codec_id)
            self.assertIsNotNone(rows, codec_id)
            names = []
            index = 1
            while rows[index] is not None:
                row = rows[index]
                self.assertEqual(row.codecId, codec_id)
                self.assertEqual(row.aliasOrder, index)
                self.assertEqual(row.aliasKey, "$" + str(index))
                names.append(row.propertyName)
                index += 1
            listed[codec_id] = {
                "fingerprint": catalog.GetFingerprint(catalog, codec_id),
                "count": len(names),
                "properties": names,
            }
        return listed

    def test_new_run_version_fields_survive_current_codec_and_json_cold_reload(self):
        before_rows = alias_snapshot(read_rows("PersistenceCodecAliasData.csv"))
        before = self.aliases_from_catalog()
        logical = {
            "schemaVersion": 1,
            "dataVersion": 1,
            "state": "ACTIVE",
            "version": 3,
            "run": {
                "schemaVersion": 1,
                "runId": "run-version-fields",
                "state": "ACTIVE",
                "version": 3,
                "dungeonId": "DUN_LOW_FOREST",
                "contentVersion": "V1-START",
                "balanceVersion": "B1-START",
                "simRuleVersion": "S1-START",
                "runRulesVersion": "R1-START",
                "contentBundleId": "bundle-v1",
                "patchPolicyId": "LAYOUT_FROZEN_UNRESOLVED_LIVE_V1",
            },
        }
        self.lua.globals().logicalRaw = json.dumps(logical, ensure_ascii=False, separators=(",", ":"))
        self.lua.execute("""
            local codec=_PersistencePayloadCodecLogic
            local encoded=codec:EncodePayload(logicalRaw, activeRunDescriptor)
            assert(encoded.ok, encoded.code)
            local direct=codec:DecodePayload(encoded.storedJson, activeRunDescriptor)
            assert(direct.ok, direct.code)
            local coldWire=_HttpService:JSONEncode(_HttpService:JSONDecode(encoded.storedJson))
            local cold=codec:DecodePayload(coldWire, activeRunDescriptor)
            assert(cold.ok, cold.code)
            runVersionCodec={
                storageCodec=_HttpService:JSONDecode(encoded.storedJson).storageCodec,
                aliasFingerprint=_HttpService:JSONDecode(encoded.storedJson).aliasFingerprint,
                logicalBytes=encoded.logicalBytes,
                storedBytes=encoded.storedBytes,
                coldStoredBytes=#coldWire,
                directLogical=direct.logicalJson,
                coldLogical=cold.logicalJson,
                wire=encoded.storedJson
            }
        """)
        metrics = json.loads(self.lua.eval('_HttpService:JSONEncode(runVersionCodec)'))
        direct = json.loads(metrics["directLogical"])
        cold = json.loads(metrics["coldLogical"])
        self.assertEqual(direct, logical)
        self.assertEqual(cold, logical)
        for field in VERSION_FIELDS:
            self.assertEqual(direct["run"][field], logical["run"][field])
            self.assertEqual(cold["run"][field], logical["run"][field])
        self.assertEqual(metrics["storageCodec"], self.descriptor["codecId"])
        self.assertEqual(metrics["storageCodec"], "ACTIVE_RUN_TEXT_KEYS_4")
        self.assertEqual(metrics["aliasFingerprint"], before["ACTIVE_RUN_TEXT_KEYS_4"]["fingerprint"])
        self.assertGreater(metrics["storedBytes"], 0)
        self.assertEqual(metrics["logicalBytes"], len(self.lua.globals().logicalRaw))
        after = self.aliases_from_catalog()
        self.assertEqual(after, before)
        self.assertEqual(alias_snapshot(read_rows("PersistenceCodecAliasData.csv")), before_rows)
        version_alias = {}
        v4 = before["ACTIVE_RUN_TEXT_KEYS_4"]["properties"]
        for field in VERSION_FIELDS:
            version_alias[field] = v4.index(field) + 1 if field in v4 else None
        report = {
            "storageCodec": metrics["storageCodec"],
            "logicalBytes": metrics["logicalBytes"],
            "storedBytes": metrics["storedBytes"],
            "coldStoredBytes": metrics["coldStoredBytes"],
            "aliasFingerprint": metrics["aliasFingerprint"],
            "versionFieldAliasOrder": version_alias,
            "aliases": {codec_id: {"fingerprint": item["fingerprint"], "count": item["count"],
                                   "properties": item["properties"]} for codec_id, item in before.items()},
        }
        summary = {
            "storageCodec": report["storageCodec"],
            "logicalBytes": report["logicalBytes"],
            "storedBytes": report["storedBytes"],
            "coldStoredBytes": report["coldStoredBytes"],
            "aliasFingerprint": report["aliasFingerprint"],
            "versionFieldAliasOrder": report["versionFieldAliasOrder"],
            "aliasCounts": {codec_id: item["count"] for codec_id, item in report["aliases"].items()},
            "aliasFingerprints": {codec_id: item["fingerprint"] for codec_id, item in report["aliases"].items()},
        }
        print("RUN07_CODEC " + json.dumps(summary, ensure_ascii=False, sort_keys=True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
