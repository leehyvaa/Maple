"""Lock ActiveRun v5 credit savings without weakening v2/v3/v4 decode compatibility.

The codec/catalog and checkpoint implementation are authored mLua. Native CSV delivery,
JSON and DataStorage are the existing host ports from checkpoint/frozen-session regressions.
The frozen sample is produced by makeFrozenInput -> CreateFrozenSession -> LiveAuto Initialize;
Maker, native DataStorage billing and a full combat playthrough are not claimed here.
"""
import copy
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
V5 = "ACTIVE_RUN_TEXT_KEYS_5"
EXPECTED_V2_FINGERPRINT = 1052553641
EXPECTED_V3_FINGERPRINT = 1628085858
EXPECTED_V4_FINGERPRINT = 407196009
EXPECTED_V5_FINGERPRINT = 1708091660
EXPECTED_V2_ROWS_DIGEST = "869d6c82d423c43ceffbaa34370428c02a9d4840ed5e6e731db40bd402efa14c"
EXPECTED_V3_ROWS_DIGEST = "c0bc750c358d2f7afb8ace92916f5688c0157cd71f95562fa106a41149a10361"
EXPECTED_V4_ROWS_DIGEST = "0dae9459a287ffecb481339fc72870e54c08d62d47a593db2f011e5ba9b47794"
EXPECTED_HISTORICAL_V3_BYTES = 9286
EXPECTED_HISTORICAL_V4_BYTES = 7990
EXPECTED_CURRENT_V3_BYTES = 9758
EXPECTED_CURRENT_V4_BYTES = 8442
EXPECTED_CURRENT_V5_BYTES = 8209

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

V5_ADDITIONS = [
    "HIDDEN_BOSS_FAILURE", "MONSTER_DEFEAT", "RIVAL_DEFEAT", "BOSS_FAILURE",
    "severeChanceBp", "resolvedCombatInjuries", "movementSchemaVersion",
    "frozenEncounterLayout", "closureUnstableTicks", "selectedStartNodeId",
    "pendingInjuryCauses", "nodeSemanticVersion", "nodeResolutionCount",
    "rivalPlunderPolicy",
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


def logical_digest(raw):
    canonical = json.dumps(logical(raw), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

# Codec boundary helpers below intentionally operate on copied host fixtures only.


def compact(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def with_historical_v2_combat_defeat_policy(raw):
    value = copy.deepcopy(logical(raw))
    run = value["run"]
    # d9a2db7f9's historical producer predates the shared-boss rule envelope.
    # Normalize this exact later addition only; retain today's complete input in current checks.
    if "rules" in run:
        assert run["rules"] == {"bossCombatMode": "SHARED_INCREMENTAL_V1"}
        del run["rules"]
    run.pop("rivalPlunderPolicy", None)
    for key in ("simRuleVersion", "balanceVersion", "contentVersion", "contentBundleId", "patchPolicyId"):
        run.pop(key, None)
    policy = run["combatDefeatPolicy"]
    policy.pop("severeChanceBp", None)
    policy["schemaVersion"] = 2
    policy["algorithm"] = "player-combat-injury-v2"
    policy["baseRiskBp"] = {
        "RIVAL_DEFEAT": 2500,
        "MONSTER_DEFEAT": 2500,
        "BOSS_FAILURE": 5000,
        "HIDDEN_BOSS_FAILURE": 5000,
        "DIMENSIONAL_BOSS_FAILURE": 5000,
    }
    return compact(value)


def property_counts(value):
    counts = {}
    pending = [value]
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            for key in node:
                if isinstance(key, str):
                    counts[key] = counts.get(key, 0) + 1
                pending.append(node[key])
        elif isinstance(node, list):
            pending.extend(node)
    return counts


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
        # This suite pins alias dictionaries independently of the outer packed writer.
        cls.lua.globals()._PersistencePayloadCodecLogic.EnableActiveRunPacked8191Writes = False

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

    def test_activity_experience_ledger_roundtrip_and_duplicate_fence(self):
        payload = json.loads(self.frozen_logical)
        payload["activityXpProbe"] = {"cargoOrder": ["I:EQUIPMENT:eq11", "R:low_mana_stone"], "dungeonExperience": {"schemaVersion": 1, "total": 701,
            "mining": 101, "monster": 420, "boss": 180,
            "appliedKeys": {"mining:N03:1": True, "battle:run:P01:N15:4": True, "boss:MAIN": True}}}
        raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        codec = self.lua.globals()._PersistencePayloadCodecLogic
        previous = codec.EnableActiveRunPacked8191Writes
        try:
            for packed in (False, True):
                codec.EnableActiveRunPacked8191Writes = packed
                encoded = self.encode_current(raw)
                self.assertTrue(encoded.ok, encoded.code)
                decoded = self.decode_current(encoded.storedJson)
                self.assertTrue(decoded.ok, decoded.code)
                self.assertEqual(json.loads(decoded.logicalJson), payload)
        finally:
            codec.EnableActiveRunPacked8191Writes = previous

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

    def test_schema_drift_and_v5_alias_metrics(self):
        historical_raw = with_historical_v2_combat_defeat_policy(self.frozen_logical)
        historical_v3 = self.encode_text(historical_raw, V3)
        historical_v4 = self.encode_text(historical_raw, V4)
        self.assertEqual(historical_v3.storedBytes, EXPECTED_HISTORICAL_V3_BYTES)
        self.assertEqual(historical_v4.storedBytes, EXPECTED_HISTORICAL_V4_BYTES)

        current_v3 = self.encode_text(self.frozen_logical, V3)
        current_v4 = self.encode_text(self.frozen_logical, V4)
        current_v5 = self.encode_text(self.frozen_logical, V5)
        self.assertEqual(current_v3.storedBytes, EXPECTED_CURRENT_V3_BYTES)
        self.assertEqual(current_v4.storedBytes, EXPECTED_CURRENT_V4_BYTES)
        self.assertEqual(current_v5.storedBytes, EXPECTED_CURRENT_V5_BYTES)
        self.assertEqual(logical(current_v5.storedJson)["aliasFingerprint"], EXPECTED_V5_FINGERPRINT)
        counts = property_counts(logical(self.frozen_logical))
        v4_rows = codec_rows(read_rows("PersistenceCodecAliasData.csv"), V4)
        aliased = {row["propertyName"] for row in v4_rows}
        candidates = []
        for key, count in counts.items():
            if key in aliased or not key.isascii():
                continue
            valid = key.replace("_", "a").isalnum() and (key[0].isalpha() or key[0] == "_")
            if not valid:
                continue
            saving_each = len(key) - 4
            if saving_each > 0:
                candidates.append((saving_each * count, count, key))
        candidates.sort(reverse=True)
        v5_rows = [dict(row) for row in v4_rows]
        for offset, property_name in enumerate(V5_ADDITIONS, start=255):
            v5_rows.append({"aliasOrder": str(offset), "propertyName": property_name})
        v5_fingerprint = alias_fingerprint(v5_rows)
        self.assertEqual(v5_fingerprint, EXPECTED_V5_FINGERPRINT)
        print("ACTIVE_RUN_CODEC_DRIFT " + json.dumps({
            "historical": {"logicalSha256": logical_digest(historical_raw),
                           "v3Bytes": historical_v3.storedBytes, "v4Bytes": historical_v4.storedBytes},
            "current": {"v3Bytes": current_v3.storedBytes, "v4Bytes": current_v4.storedBytes,
                        "v5Bytes": current_v5.storedBytes,
                        "logicalSha256": logical_digest(self.frozen_logical)},
            "topUnaliased": candidates[:20],
            "v5": {
                "additions": V5_ADDITIONS,
                "fingerprint": v5_fingerprint,
                "actualBytes": current_v5.storedBytes,
            },
        }, sort_keys=True))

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

    def test_v5_credit_boundary_and_frozen_compatibility_contract(self):
        rows = read_rows("PersistenceCodecAliasData.csv")
        v2_rows, v3_rows, v4_rows, v5_rows = (
            codec_rows(rows, codec_id) for codec_id in (V2, V3, V4, V5))
        manifest = next(row for row in read_rows("DataSetManifestData.csv")
                        if row["dataSetName"] == "PersistenceCodecAliasData")
        active_domain = next(row for row in read_rows("PersistenceDomainData.csv")
                             if row["domainKey"] == "ActiveRun")

        fingerprints = {V2: alias_fingerprint(v2_rows), V3: alias_fingerprint(v3_rows),
                        V4: alias_fingerprint(v4_rows), V5: alias_fingerprint(v5_rows)}
        digests = {V2: frozen_rows_digest(v2_rows), V3: frozen_rows_digest(v3_rows),
                   V4: frozen_rows_digest(v4_rows)}

        self.assertEqual(len(rows), 1207)
        self.assertEqual((manifest["minRows"], manifest["cardinalityMode"]), ("1207", "EXACT"))
        self.assertEqual((len(v2_rows), len(v3_rows), len(v4_rows), len(v5_rows)),
                         (197, 213, 254, 268))
        self.assertEqual([int(row["aliasOrder"]) for row in v2_rows], list(range(1, 198)))
        self.assertEqual([int(row["aliasOrder"]) for row in v3_rows], list(range(1, 214)))
        self.assertEqual([int(row["aliasOrder"]) for row in v4_rows], list(range(1, 255)))
        self.assertEqual([int(row["aliasOrder"]) for row in v5_rows], list(range(1, 269)))
        self.assertEqual([row["propertyName"] for row in v4_rows[:213]],
                         [row["propertyName"] for row in v3_rows])
        self.assertEqual([row["propertyName"] for row in v4_rows[213:]], V4_ADDITIONS)
        self.assertEqual([row["propertyName"] for row in v5_rows[:254]],
                         [row["propertyName"] for row in v4_rows])
        self.assertEqual([row["propertyName"] for row in v5_rows[254:]], V5_ADDITIONS)
        self.assertEqual((active_domain["schemaVersion"], active_domain["codecId"],
                          active_domain["warnBytes"], active_domain["maxBytes"]),
                         ("1", V4, "163840", "196608"))

        # v2/v3 are frozen by full row digests. v4 is additionally locked as the exact v5
        # prefix, so adding v5 cannot silently mutate any deployed mapping.
        metrics = {
            "fingerprints": fingerprints,
            "v2Digest": digests[V2],
            "v3Digest": digests[V3],
            "v4Digest": digests[V4],
        }
        print("ACTIVE_RUN_CODEC_CATALOG " + json.dumps(metrics, sort_keys=True))
        self.assertEqual(fingerprints[V2], EXPECTED_V2_FINGERPRINT)
        self.assertEqual(fingerprints[V3], EXPECTED_V3_FINGERPRINT)
        self.assertEqual(fingerprints[V4], EXPECTED_V4_FINGERPRINT)
        self.assertEqual(fingerprints[V5], EXPECTED_V5_FINGERPRINT)
        self.assertEqual(digests[V2], EXPECTED_V2_ROWS_DIGEST)
        self.assertEqual(digests[V3], EXPECTED_V3_ROWS_DIGEST)
        self.assertEqual(digests[V4], EXPECTED_V4_ROWS_DIGEST)

        catalog = self.lua.globals()._PersistenceCodecAliasCatalogLogic
        payload_codec = self.lua.globals()._PersistencePayloadCodecLogic
        self.assertTrue(catalog.IsDecodable(catalog, V3))
        self.assertFalse(catalog.IsWritable(catalog, V3))
        self.assertTrue(payload_codec.IsDecodable(payload_codec, V3))
        self.assertFalse(payload_codec.IsWritable(payload_codec, V3))
        self.assertTrue(catalog.IsDecodable(catalog, V5))
        self.assertFalse(catalog.IsWritable(catalog, V5))
        self.assertFalse(catalog.IsCurrentCodec(catalog, V5))
        self.assertTrue(payload_codec.IsDecodable(payload_codec, V5))
        self.assertFalse(payload_codec.IsWritable(payload_codec, V5))
        self.assertFalse(payload_codec.EncodePayload(
            payload_codec, self.frozen_logical, self.descriptor(V5)).ok)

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

        # The archived 9286->7990 record belongs to the exact payload shape that existed when
        # v4 shipped. Keep that compatibility fixture distinct from today's producer, whose
        # run also persists newer authored version pins and v3 injury-policy fields.
        historical_raw = with_historical_v2_combat_defeat_policy(self.frozen_logical)
        historical_v3 = self.encode_text(historical_raw, V3)
        historical_v4 = self.encode_text(historical_raw, V4)
        historical_metrics = {
            "v3Bytes": historical_v3.storedBytes,
            "v4Bytes": historical_v4.storedBytes,
            "v3Credits4k": math.ceil(historical_v3.storedBytes / 4000),
            "v4Credits4k": math.ceil(historical_v4.storedBytes / 4000),
        }
        self.assertEqual(historical_v3.storedBytes, EXPECTED_HISTORICAL_V3_BYTES)
        self.assertEqual(historical_v4.storedBytes, EXPECTED_HISTORICAL_V4_BYTES)
        self.assertEqual((historical_metrics["v3Credits4k"], historical_metrics["v4Credits4k"]), (3, 2))

        # With the v5 writer guard off, the public ActiveRun descriptor still writes v4.
        current_v3 = self.encode_text(self.frozen_logical, V3)
        current_v4 = self.encode_current(self.frozen_logical)
        self.assertTrue(current_v4.ok, current_v4.code)
        self.assertEqual(current_v3.storedBytes, EXPECTED_CURRENT_V3_BYTES)
        self.assertEqual(current_v4.storedBytes, EXPECTED_CURRENT_V4_BYTES)
        self.assertEqual(logical(current_v4.storedJson)["storageCodec"], V4)
        self.assertFalse(self.decode_current(current_v4.storedJson).needsRewrite)

        payload_codec.EnableActiveRunV5Writes = True
        try:
            upgrade = self.decode_current(current_v4.storedJson)
            self.assertTrue(upgrade.ok and upgrade.needsRewrite)
            self.assertEqual(upgrade.rewriteReason, "CODEC_UPGRADE")
            current_v5 = self.encode_current(upgrade.logicalJson)
            self.assertTrue(current_v5.ok, current_v5.code)
            self.assertEqual(current_v5.storedBytes, EXPECTED_CURRENT_V5_BYTES)
            current_wrapper = logical(current_v5.storedJson)
            self.assertEqual(current_wrapper["storageCodec"], V5)
            self.assertEqual(current_wrapper["aliasFingerprint"], EXPECTED_V5_FINGERPRINT)
            self.assertEqual(logical(self.decode_current(current_v5.storedJson).logicalJson),
                             logical(self.frozen_logical))

            # Repeated v5 Decode/Encode retains the complete logical document and byte band.
            stable = current_v5.storedJson
            for _ in range(3):
                decoded = self.decode_current(stable)
                self.assertTrue(decoded.ok, decoded.code)
                self.assertFalse(decoded.needsRewrite)
                self.assertEqual(logical(decoded.logicalJson), logical(self.frozen_logical))
                encoded = self.encode_current(decoded.logicalJson)
                self.assertTrue(encoded.ok, encoded.code)
                self.assertEqual(encoded.storedBytes, EXPECTED_CURRENT_V5_BYTES)
                wrapper = json.loads(encoded.storedJson)
                self.assertEqual(wrapper["storageCodec"], V5)
                self.assertEqual(wrapper["aliasFingerprint"], EXPECTED_V5_FINGERPRINT)
                stable = encoded.storedJson
        finally:
            payload_codec.EnableActiveRunV5Writes = False

        # A rollback build with the v5 writer off must read v5 without requesting a downgrade.
        rollback_read = self.decode_current(current_v5.storedJson)
        self.assertTrue(rollback_read.ok, rollback_read.code)
        self.assertFalse(rollback_read.needsRewrite)
        self.assertEqual(logical(rollback_read.logicalJson), logical(self.frozen_logical))
        current_metrics = {
            "v3Bytes": current_v3.storedBytes,
            "v4Bytes": current_v4.storedBytes,
            "v5Bytes": current_v5.storedBytes,
            "v3Credits4k": math.ceil(current_v3.storedBytes / 4000),
            "v4Credits4k": math.ceil(current_v4.storedBytes / 4000),
            "v5Credits4k": math.ceil(current_v5.storedBytes / 4000),
        }
        print("ACTIVE_RUN_CODEC_CREDIT " + json.dumps({
            "historical": historical_metrics, "current": current_metrics}, sort_keys=True))
        self.assertEqual((current_metrics["v3Credits4k"], current_metrics["v4Credits4k"],
                          current_metrics["v5Credits4k"]), (3, 3, 3))

        # Values that look like keys, Korean text and every one-character prefix candidate
        # remain data. Presence of all five candidates forces the authored '$$' fallback.
        special = {
            "schemaVersion": 1,
            "displayName": "한글 이름",
            "futureField": {
                "quotedKeyText": '\"schemaVersion\": literal',
                "prefixText": "$ ~ @ ! `",
                "korean": "보상 데이터는 그대로 유지",
                "emoji": "🧭🔥",
                "emptyObject": {},
                "emptyString": "",
                "falseValue": False,
                "zeroValue": 0,
            },
        }
        special_raw = json.dumps(special, ensure_ascii=False, separators=(",", ":"))
        payload_codec.EnableActiveRunV5Writes = True
        try:
            special_encoded = self.encode_current(special_raw)
            self.assertTrue(special_encoded.ok, special_encoded.code)
            special_wrapper = json.loads(special_encoded.storedJson)
            self.assertEqual(special_wrapper["storageCodec"], V5)
            self.assertEqual(special_wrapper["aliasPrefix"], "$$")
            special_decoded = self.decode_current(special_encoded.storedJson)
            self.assertTrue(special_decoded.ok, special_decoded.code)
            self.assertEqual(logical(special_decoded.logicalJson), special)
        finally:
            payload_codec.EnableActiveRunV5Writes = False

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

        bad_prefix = json.loads(current_v5.storedJson)
        bad_prefix["aliasPrefix"] = "^"
        result = self.decode_current(json.dumps(bad_prefix, ensure_ascii=False, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_WRAPPER")

        corrupted_v5 = json.loads(current_v5.storedJson)
        corrupted_v5["aliasFingerprint"] += 1
        result = self.decode_current(json.dumps(corrupted_v5, ensure_ascii=False, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_ALIAS_CATALOG")

        v3_small = self.encode_text('{"schemaVersion":1,"displayName":"fixture"}', V3)
        v4_token_in_v3 = json.loads(v3_small.storedJson)
        v4_token_in_v3["payload"][v4_token_in_v3["aliasPrefix"] + "214"] = 7
        result = self.decode_current(json.dumps(v4_token_in_v3, separators=(",", ":")))
        self.assertFalse(result.ok)
        self.assertEqual(result.code, "PERSIST_CODEC_ALIAS_TOKEN")

        v5_unknown_token = json.loads(current_v5.storedJson)
        v5_unknown_token["payload"][v5_unknown_token["aliasPrefix"] + "269"] = 7
        result = self.decode_current(json.dumps(v5_unknown_token, ensure_ascii=False, separators=(",", ":")))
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
