"""Lock ActiveRun v4 credit savings without weakening v2/v3 decode compatibility.

The codec/catalog and checkpoint implementation are authored mLua. Native CSV delivery,
JSON and DataStorage are the existing host ports from checkpoint/frozen-session regressions.
The frozen sample is produced by makeFrozenInput -> CreateFrozenSession -> LiveAuto Initialize;
Maker, native DataStorage billing and a full combat playthrough are not claimed here.
"""
import csv
import hashlib
import json
import math
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
CATALOG_DIR = ROOT / "RootDesk/MyDesk/Data/Catalogs"
sys.path.insert(0, str(ROOT / "tools/msw/tests/exploration"))

import frozen_session_schema_regression as frozen_fixture
import checkpoint_decode_failure_regression as checkpoint_fixture


V2 = "ACTIVE_RUN_TEXT_KEYS_2"
V3 = "ACTIVE_RUN_TEXT_KEYS_3"
V4 = "ACTIVE_RUN_TEXT_KEYS_4"
EXPECTED_V2_FINGERPRINT = 1052553641
EXPECTED_V3_FINGERPRINT = 1628085858
EXPECTED_V4_FINGERPRINT = 407196009
EXPECTED_V2_ROWS_DIGEST = "869d6c82d423c43ceffbaa34370428c02a9d4840ed5e6e731db40bd402efa14c"
EXPECTED_V3_ROWS_DIGEST = "c0bc750c358d2f7afb8ace92916f5688c0157cd71f95562fa106a41149a10361"
EXPECTED_V3_FROZEN_BYTES = 9286
EXPECTED_V4_FROZEN_BYTES = 7990

V4_ADDITIONS = [
    "deterministicSalt", "createdAtUtcMs", "expiresAtUtcMs", "bossContributionForfeitReason",
    "avoidToken", "snapshotId", "directive", "dimension_crystal_fragment", "combatants",
    "bossContributionForfeited", "huntToken", "strategyId", "averageMemberHpPercent",
    "revealAdjacentLinkRisk", "deferredNodeFunction", "gaugeFrozenUntilTick",
    "treasureChestClears", "carriedRewardsMaterializedVersion", "bossRewardEligible",
    "deferredNodeReason", "eventNodeCooldowns", "recoveredResources",
    "nodeFunctionCooldownRuleVersion", "dimension_crystal", "gaugeFrozenReason",
    "restNodeCooldowns", "appliedDropKeys", "high_mana_stone", "nodeLayoutAlgorithmVersion",
    "liveCarriedRewardsVersion", "processedCombatDefeatKeys", "deferredNodeId",
    "grantedEventId", "low_mana_stone", "mid_mana_stone", "recoveredItems",
    "DIMENSIONAL_BOSS_FAILURE", "frozenDungeonDefinition", "rivalPlunderAppliedKeys",
    "runtimeGraphSchemaReady", "carriedItemRuleVersion",
]


def read_rows(name):
    with (CATALOG_DIR / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def codec_rows(all_rows, codec_id):
    return [row for row in all_rows if row["codecId"] == codec_id]


def alias_fingerprint(rows):
    value = 17
    for row in rows:
        source = f"{int(row['aliasOrder'])}:{row['propertyName']};".encode("ascii")
        for byte in source:
            value = (value * 131 + byte) % 2147483647
    return value


def frozen_rows_digest(rows):
    source = "".join(
        "|".join(row[key] for key in (
            "codecId", "aliasOrder", "propertyName", "enabled", "maintainerNote"
        )) + "\n"
        for row in rows
    )
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def logical(raw):
    return json.loads(raw)


class ActiveRunCodecCreditRegression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # One authored checkpoint harness supplies the actual codec/catalog and actual
        # checkpoint Save/Load implementation over its existing in-memory native IO port.
        checkpoint_fixture.CheckpointDecodeFailureRegression.setUpClass()
        cls.checkpoint_case = checkpoint_fixture.CheckpointDecodeFailureRegression()
        cls.checkpoint_case.setUp()
        cls.h = cls.checkpoint_case.h
        cls.lua = cls.checkpoint_case.lua

        # Build the production-shaped high-water sample once. The fixture's storage is a
        # port, but CreateFrozenSession, Initialize and the saved session shape are authored.
        frozen_fixture.FrozenSessionSchemaRegression.setUpClass()
        frozen_case = frozen_fixture.FrozenSessionSchemaRegression()
        frozen_case.setUp()
        frozen_case.lua.execute("""
            local result=_LiveAutoExplorationApplicationLogic:Initialize(owner,job,frozen)
            assert(result.ok and #savedCheckpoints==1)
            creditRegressionFrozenLogical=encode(savedCheckpoints[1])
        """)
        cls.frozen_logical = frozen_case.lua.globals().creditRegressionFrozenLogical

    def descriptor(self, codec_id):
        return self.lua.table_from({"domainKey": "ActiveRun", "codecId": codec_id, "schemaVersion": 1})

    def encode_text(self, raw, codec_id):
        codec = self.lua.globals()._PersistenceTextKeyCodecLogic
        result = codec.EncodePayload(codec, raw, self.descriptor(codec_id))
        self.assertTrue(result.ok, result.code)
        return result

    def decode_current(self, raw):
        registry = self.lua.globals()._PersistenceDomainRegistryLogic
        descriptor = registry.GetDescriptor(registry, "ActiveRun")
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        return codec.DecodePayload(codec, raw, descriptor)

    def encode_current(self, raw):
        registry = self.lua.globals()._PersistenceDomainRegistryLogic
        descriptor = registry.GetDescriptor(registry, "ActiveRun")
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        return codec.EncodePayload(codec, raw, descriptor)

    def test_reader_first_stage_keeps_v3_writer_without_rewrite_loop(self):
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        old = self.encode_text(self.frozen_logical, V3).storedJson
        current = self.encode_current(self.frozen_logical).storedJson
        codec.EnableActiveRunV4Writes = False
        try:
            for source in (old, current):
                decoded = self.decode_current(source)
                self.assertTrue(decoded.ok, decoded.code)
                self.assertFalse(decoded.needsRewrite)
                self.assertEqual(logical(decoded.logicalJson), logical(self.frozen_logical))
                encoded = self.encode_current(source)
                self.assertTrue(encoded.ok, encoded.code)
                self.assertEqual(logical(encoded.storedJson)['storageCodec'], V3)
                self.assertEqual(logical(self.decode_current(encoded.storedJson).logicalJson), logical(self.frozen_logical))
                self.assertFalse(self.decode_current(encoded.storedJson).needsRewrite)
            # Callers still cannot opt into a legacy writer by changing their descriptor.
            self.assertFalse(codec.IsWritable(codec, V3))
            self.assertFalse(codec.EncodePayload(codec, self.frozen_logical, self.descriptor(V3)).ok)
        finally:
            codec.EnableActiveRunV4Writes = True
        self.assertTrue(self.decode_current(old).needsRewrite)
        self.assertFalse(self.decode_current(current).needsRewrite)

    def test_reader_first_stage_upgrades_v2_once_and_preserves_other_writers(self):
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        old = self.encode_text(self.frozen_logical, V2).storedJson
        codec.EnableActiveRunV4Writes = False
        try:
            decoded = self.decode_current(old)
            self.assertTrue(decoded.ok and decoded.needsRewrite)
            self.assertEqual(decoded.rewriteReason, 'LEGACY_CODEC')
            encoded = self.encode_current(decoded.logicalJson)
            self.assertTrue(encoded.ok, encoded.code)
            self.assertEqual(logical(encoded.storedJson)['storageCodec'], V3)
            self.assertFalse(self.decode_current(encoded.storedJson).needsRewrite)
            untouched = '{"schemaVersion":1,"gold":42}'
            result = codec.EncodePayload(codec, untouched, self.descriptor('PASS_THROUGH'))
            self.assertTrue(result.ok)
            self.assertEqual(result.storedJson, untouched)
            result = codec.EncodePayload(codec, '{"schemaVersion":1,"entries":{}}', self.descriptor('RUN_HISTORY_ROWS_1'))
            self.assertTrue(result.ok, result.code)
            self.assertEqual(logical(result.storedJson)['storageCodec'], 'RUN_HISTORY_ROWS_1')
        finally:
            codec.EnableActiveRunV4Writes = True

    def test_v4_credit_boundary_and_frozen_compatibility_contract(self):
        rows = read_rows("PersistenceCodecAliasData.csv")
        v2_rows, v3_rows, v4_rows = (codec_rows(rows, codec_id) for codec_id in (V2, V3, V4))
        manifest = next(row for row in read_rows("DataSetManifestData.csv")
                        if row["dataSetName"] == "PersistenceCodecAliasData")
        active_domain = next(row for row in read_rows("PersistenceDomainData.csv")
                             if row["domainKey"] == "ActiveRun")

        fingerprints = {V2: alias_fingerprint(v2_rows), V3: alias_fingerprint(v3_rows),
                        V4: alias_fingerprint(v4_rows)}
        digests = {V2: frozen_rows_digest(v2_rows), V3: frozen_rows_digest(v3_rows)}

        self.assertEqual(len(rows), 939)
        self.assertEqual((manifest["minRows"], manifest["cardinalityMode"]), ("939", "EXACT"))
        self.assertEqual((len(v2_rows), len(v3_rows), len(v4_rows)), (197, 213, 254))
        self.assertEqual([int(row["aliasOrder"]) for row in v2_rows], list(range(1, 198)))
        self.assertEqual([int(row["aliasOrder"]) for row in v3_rows], list(range(1, 214)))
        self.assertEqual([int(row["aliasOrder"]) for row in v4_rows], list(range(1, 255)))
        self.assertEqual([row["propertyName"] for row in v4_rows[:213]],
                         [row["propertyName"] for row in v3_rows])
        self.assertEqual([row["propertyName"] for row in v4_rows[213:]], V4_ADDITIONS)
        self.assertEqual((active_domain["schemaVersion"], active_domain["codecId"],
                          active_domain["warnBytes"], active_domain["maxBytes"]),
                         ("1", V4, "163840", "196608"))

        # These constants freeze the exact v2/v3 mappings rather than merely their counts.
        # The v4 mapping is locked by its copied prefix, exact additions and fingerprint.
        metrics = {
            "fingerprints": fingerprints,
            "v2Digest": digests[V2],
            "v3Digest": digests[V3],
        }
        print("ACTIVE_RUN_CODEC_CATALOG " + json.dumps(metrics, sort_keys=True))
        self.assertEqual(fingerprints[V2], EXPECTED_V2_FINGERPRINT)
        self.assertEqual(fingerprints[V3], EXPECTED_V3_FINGERPRINT)
        self.assertEqual(fingerprints[V4], EXPECTED_V4_FINGERPRINT)
        self.assertEqual(digests[V2], EXPECTED_V2_ROWS_DIGEST)
        self.assertEqual(digests[V3], EXPECTED_V3_ROWS_DIGEST)

        catalog = self.lua.globals()._PersistenceCodecAliasCatalogLogic
        payload_codec = self.lua.globals()._PersistencePayloadCodecLogic
        self.assertTrue(catalog.IsDecodable(catalog, V3))
        self.assertFalse(catalog.IsWritable(catalog, V3))
        self.assertTrue(payload_codec.IsDecodable(payload_codec, V3))
        self.assertFalse(payload_codec.IsWritable(payload_codec, V3))

        # Real TextKeyCodec creates the old wire formats. Current PayloadCodec must decode
        # them with distinct rewrite reasons and preserve the complete logical payload.
        old_v2 = self.encode_text(self.frozen_logical, V2)
        old_v3 = self.encode_text(self.frozen_logical, V3)
        old_v2_source, old_v3_source = old_v2.storedJson, old_v3.storedJson
        decoded_v2 = self.decode_current(old_v2_source)
        decoded_v3 = self.decode_current(old_v3_source)
        self.assertTrue(decoded_v2.ok, decoded_v2.code)
        self.assertTrue(decoded_v3.ok, decoded_v3.code)
        self.assertTrue(decoded_v2.needsRewrite)
        self.assertTrue(decoded_v3.needsRewrite)
        self.assertEqual(decoded_v2.rewriteReason, "LEGACY_CODEC")
        self.assertEqual(decoded_v3.rewriteReason, "CODEC_UPGRADE")
        self.assertEqual(logical(decoded_v2.logicalJson), logical(self.frozen_logical))
        self.assertEqual(logical(decoded_v3.logicalJson), logical(self.frozen_logical))
        self.assertEqual(old_v2.storedJson, old_v2_source)
        self.assertEqual(old_v3.storedJson, old_v3_source)

        current = self.encode_current(self.frozen_logical)
        self.assertTrue(current.ok, current.code)
        self.assertEqual(logical(self.decode_current(current.storedJson).logicalJson), logical(self.frozen_logical))
        frozen_metrics = {
            "v3Bytes": old_v3.storedBytes,
            "v4Bytes": current.storedBytes,
            "v3Credits4k": math.ceil(old_v3.storedBytes / 4000),
            "v4Credits4k": math.ceil(current.storedBytes / 4000),
        }
        print("ACTIVE_RUN_CODEC_CREDIT " + json.dumps(frozen_metrics, sort_keys=True))
        self.assertEqual(old_v3.storedBytes, EXPECTED_V3_FROZEN_BYTES)
        self.assertEqual(current.storedBytes, EXPECTED_V4_FROZEN_BYTES)
        self.assertEqual((frozen_metrics["v3Credits4k"], frozen_metrics["v4Credits4k"]), (3, 2))

        # Repeated current-codec Decode/Encode must retain the same logical document and
        # the measured byte band. Host JSON object iteration may reorder sibling keys, so
        # wire text ordering itself is not a persistence contract.
        stable = current.storedJson
        for _ in range(3):
            decoded = self.decode_current(stable)
            self.assertTrue(decoded.ok, decoded.code)
            self.assertFalse(decoded.needsRewrite)
            self.assertEqual(logical(decoded.logicalJson), logical(self.frozen_logical))
            encoded = self.encode_current(decoded.logicalJson)
            self.assertTrue(encoded.ok, encoded.code)
            self.assertEqual(encoded.storedBytes, EXPECTED_V4_FROZEN_BYTES)
            wrapper = json.loads(encoded.storedJson)
            self.assertEqual(wrapper["storageCodec"], V4)
            self.assertEqual(wrapper["aliasFingerprint"], EXPECTED_V4_FINGERPRINT)
            stable = encoded.storedJson

        # Values that look like keys, Korean text and every one-character prefix candidate
        # remain data. Presence of all five candidates forces the authored '$$' fallback.
        special = {
            "schemaVersion": 1,
            "displayName": "한글 이름",
            "futureField": {
                "quotedKeyText": '\"schemaVersion\": literal',
                "prefixText": "$ ~ @ ! `",
                "korean": "보상 데이터는 그대로 유지",
            },
        }
        special_raw = json.dumps(special, ensure_ascii=False, separators=(",", ":"))
        special_encoded = self.encode_current(special_raw)
        self.assertTrue(special_encoded.ok, special_encoded.code)
        special_wrapper = json.loads(special_encoded.storedJson)
        self.assertEqual(special_wrapper["aliasPrefix"], "$$")
        special_decoded = self.decode_current(special_encoded.storedJson)
        self.assertTrue(special_decoded.ok, special_decoded.code)
        self.assertEqual(logical(special_decoded.logicalJson), special)

        # Current decode must fail closed on a damaged old fingerprint, unknown codec,
        # illegal prefix, and a v4-only alias token injected into a v3 wrapper.
        corrupted = json.loads(old_v3_source)
        corrupted["aliasFingerprint"] += 1
        result = self.decode_current(json.dumps(corrupted, ensure_ascii=False, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_ALIAS_CATALOG")

        unknown = json.loads(old_v3_source)
        unknown["storageCodec"] = "ACTIVE_RUN_TEXT_KEYS_UNKNOWN"
        result = self.decode_current(json.dumps(unknown, ensure_ascii=False, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_UNSUPPORTED")

        bad_prefix = json.loads(current.storedJson)
        bad_prefix["aliasPrefix"] = "^"
        result = self.decode_current(json.dumps(bad_prefix, ensure_ascii=False, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_WRAPPER")

        v3_small = self.encode_text('{"schemaVersion":1,"displayName":"fixture"}', V3)
        v4_token_in_v3 = json.loads(v3_small.storedJson)
        v4_token_in_v3["payload"][v4_token_in_v3["aliasPrefix"] + "214"] = 7
        result = self.decode_current(json.dumps(v4_token_in_v3, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_ALIAS_TOKEN")

        # Exercise actual checkpoint Load on an old v3 chunk, then actual Save with the
        # current descriptor. Saving the replacement must not mutate/delete the source row.
        self.lua.execute("""
            checkpointLogical=_HttpService:JSONEncode(decodedInput)
            oldCheckpointV3=_PersistenceTextKeyCodecLogic:EncodePayload(checkpointLogical,
                {codecId='ACTIVE_RUN_TEXT_KEYS_3',schemaVersion=1})
            assert(oldCheckpointV3.ok)
            oldCheckpointRaw=oldCheckpointV3.storedJson
            records[storageKey]=oldCheckpointRaw
            saved.reference.bytes=#oldCheckpointRaw
            checkpointLoadedV3=_ExplorationCheckpointStorageLogic:Load(owner,saved.reference)
            assert(checkpointLoadedV3.ok)
            checkpointLoadedV3Json=_HttpService:JSONEncode(checkpointLoadedV3.value)
            rewrittenCheckpoint=_ExplorationCheckpointStorageLogic:Save(owner,checkpointLoadedV3.value)
            assert(rewrittenCheckpoint.ok and rewrittenCheckpoint.reference.count==1)
            assert(records[storageKey]==oldCheckpointRaw)
            rewrittenCheckpointRaw=records[rewrittenCheckpoint.reference.prefix..':1']
            rewrittenCheckpointWrapper=_HttpService:JSONDecode(rewrittenCheckpointRaw)
            assert(rewrittenCheckpointWrapper.storageCodec=='ACTIVE_RUN_TEXT_KEYS_4')
            checkpointLoadedV4=_ExplorationCheckpointStorageLogic:Load(owner,rewrittenCheckpoint.reference)
            assert(checkpointLoadedV4.ok)
            checkpointLoadedV4Json=_HttpService:JSONEncode(checkpointLoadedV4.value)
        """)
        self.assertEqual(logical(self.lua.globals().checkpointLogical),
                         logical(self.lua.globals().checkpointLoadedV3Json))
        self.assertEqual(logical(self.lua.globals().checkpointLogical),
                         logical(self.lua.globals().checkpointLoadedV4Json))


if __name__ == "__main__":
    unittest.main(verbosity=2)
