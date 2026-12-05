"""Unknown level/meta markers must not be reinterpreted as legacy records.

Actual Character migration/validation and ConvertLegacyLevel execute. Unrelated
skill/roster normalization, catalogs and native JSON are explicit host ports.
Fixtures are supported legacy/current format copies, never live account data.
"""
from pathlib import Path
import csv
import json
import re
import sys
import unittest

from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue, property_initializers


class CharacterLevelVersionRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()
        for name, relative, selected in (
            ("CharacterDomainLogic", "RootDesk/MyDesk/Character/Domain/CharacterDomainLogic.mlua",
                {"ConvertLegacyLevel", "IsSupportedLevelVersion"}),
            ("CharacterDataComponent", "RootDesk/MyDesk/Character/State/CharacterDataComponent.mlua",
                {"MigrateToCurrent", "ValidateCharacter", "ValidatePayload", "IsNonNegativeInteger"}),
            ("CharacterMetaDomainLogic", "RootDesk/MyDesk/Character/Domain/CharacterMetaDomainLogic.mlua",
                {"EnsureCharacterMetaEnvelope", "NormalizeCareerArchive", "CountActiveCharacters", "ValidateRosterCapacityData"}),
            ("CharacterPersistencePolicyLogic", "RootDesk/MyDesk/Character/Policy/CharacterPersistencePolicyLogic.mlua",
                {"GetMetaCompatibilityCode", "GetPayloadCompatibilityCode", "NormalizeOperationLedger", "GetOperationLimit", "SameOrder",
                    "NormalizeResolvedOffers", "OfferReceiptKey", "GetResolvedOfferLimit"}),
        ):
            source = (ROOT / relative).read_text(encoding="utf-8-sig")
            obj = self.lua.table()
            g["_" + name] = obj
            for field, expression in property_initializers(source):
                obj[field] = self.lua.eval(expression)
            definitions = list(method_bodies(source))
            if selected is not None:
                selected = set(selected)
                bodies = {method: body for method, _, body in definitions}
                pending_methods = list(selected)
                while pending_methods:
                    for helper in re.findall(r'\bself\s*:\s*(\w+)\s*\(', bodies.get(pending_methods.pop(), '')):
                        if helper in bodies and helper not in selected:
                            selected.add(helper); pending_methods.append(helper)
            obj['_T'] = self.lua.table()
            for method, params, body in definitions:
                if method in selected:
                    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
                    lowered = lower_continue(lower_compound_assignments(body))
                    obj[method] = self.lua.eval("function(self" +
                        (", " + ", ".join(names) if names else "") + ")\n" + lowered + "\nend")

        def unpack(value):
            if lua_type(value) != "table":
                return value
            keys = list(value.keys())
            if keys and all(isinstance(k, (int, float)) for k in keys):
                return [unpack(value[i]) for i in range(1, len(keys) + 1)]
            return {str(key): unpack(item) for key, item in value.items()}

        g._HttpService = self.lua.table_from({
            "JSONEncode": lambda _, value: json.dumps(unpack(value), sort_keys=True),
            "JSONDecode": lambda _, raw: self.lua.table_from(json.loads(raw), recursive=True),
        })
        with (ROOT / "RootDesk/MyDesk/Data/Catalogs/PersistenceRuntimePolicyData.csv").open(
                encoding="utf-8-sig", newline="") as stream:
            limits = {row["policyKey"]: int(row["numberValue"]) for row in csv.DictReader(stream)
                if row["valueType"] == "INTEGER"}
        g._PersistenceRuntimePolicyCatalogLogic = self.lua.table_from({
            "GetInteger": lambda _, key: limits[key]})
        self.lua.execute("""
            log = function() end
            _CharacterLifecycleCatalogLogic = {
                GetLevelCap = function(self, promotion) return (promotion + 1) * 10 end,
                GetLifecycleRule = function() return {promotionPotentialCap = 100} end}
            _CharacterGenerationCatalogLogic = {GetRosterBaseCapacity = function() return 20 end,
                GetRosterMaxExtraSlots = function() return 10 end}
            _UniqueSkillEvolutionCatalogLogic = {ValidateOwnership = function() return 'OK' end}
            _CharacterPersistencePolicyLogic.Normalize = function() return false end
            -- This fixture owns only the level migration; other catalog/identity migrations are inert.
            _CharacterDomainLogic.PreflightCharacterSkills = function() return {ok = true} end
            _CharacterDomainLogic.BackfillCharacter = function(self, character)
                return self:ConvertLegacyLevel(character)
            end
            component = _CharacterDataComponent
            function component:CreateWorkingCopy() return _HttpService:JSONDecode(self.PayloadJson) end
            component.GetData = component.CreateWorkingCopy
            function component:RestorePayload(raw) self.PayloadJson = raw; restores = restores + 1 end
            restores = 0
        """)

    def fixture(self, marker, parent_version=2):
        character = {"characterId": "hero-old", "templateId": "template-old", "level": 3,
            "promotion": 2, "exp": 123, "overflowExp": 77, "potential": 10,
            "stats": {key: 1 for key in ("str", "agi", "int", "vit", "sense", "luck")},
            "ability": 6, "skillSlots": {"slot" + str(i): "" for i in range(1, 6)},
            "uniqueSkillId": "unique-old", "uniqueSkillLevel": 1,
            "growthPolicy": {"kind": "BALANCED"},
            "injury": {"severity": "NONE", "healCompleteAtUtcMs": 0},
            "runLockId": "", "instructorId": "", "equipmentVersion": 8,
            "skillFailStreak": 0, "skillFragments": 0, "retired": False,
            "pendingLevelUps": {"count": 1, "offersById": {"schemaVersion": 1,
                "pending-old": {"state": "PENDING", "level": 4, "rewardReceipt": "unclaimed-old"}}},
            "career": {"maxLevel": 3, "expeditionCount": 9}, "futureExtra": {"keep": 73}}
        if marker is not None:
            character["levelVersion"] = marker
        data = {"schemaVersion": parent_version, "dataVersion": 9, "characters": [character],
            "appliedOps": {"schemaVersion": 1, "old-receipt": True},
            "futureEnvelope": {"keep": "original"}}
        self.original = json.dumps(data, sort_keys=True)
        g = self.lua.globals()
        g.component.PayloadJson, g.restores = self.original, 0

    def assert_normalizers_refuse_original(self, raw):
        g = self.lua.globals()
        for method in ("NormalizeOperationLedger", "NormalizeResolvedOffers"):
            draft = g.component.GetData(g.component)
            normalize = self.lua.eval("function(data) return pcall(function() return _CharacterPersistencePolicyLogic:"
                + method + "(data) end) end")
            ok, _ = normalize(draft)
            self.assertFalse(ok)
            self.assertEqual(raw, g._HttpService.JSONEncode(g._HttpService, draft))

    def test_unknown_marker_blocks_migration_and_preserves_raw_original(self):
        for marker in (3, 99, -1, 1.5, "2", True):
            for parent in (1, 2):
                with self.subTest(marker=marker, parent=parent):
                    self.fixture(marker, parent)
                    g = self.lua.globals()
                    result = g.component.MigrateToCurrent(g.component)
                    self.assertFalse(result.ok)
                    self.assertEqual("CHAR_LEVEL_VERSION_UNSUPPORTED", result.code)
                    self.assertEqual(self.original, g.component.PayloadJson)
                    self.assertEqual(0, g.restores)

    def test_pure_conversion_does_not_touch_unknown_or_archived_marker(self):
        for marker in (3, 99, -1, 1.5, "2", True):
            with self.subTest(marker=marker):
                self.fixture(marker)
                g = self.lua.globals()
                character = g.component.GetData(g.component).characters[1]
                before = g._HttpService.JSONEncode(g._HttpService, character)
                self.assertFalse(g._CharacterDomainLogic.ConvertLegacyLevel(g._CharacterDomainLogic, character))
                self.assertEqual(before, g._HttpService.JSONEncode(g._HttpService, character))

    def test_validator_rejects_unknown_marker_before_save(self):
        for marker in (3, 99, -1, 1.5, "2", True):
            with self.subTest(marker=marker):
                self.fixture(marker)
                g = self.lua.globals()
                self.assertFalse(g.component.ValidatePayload(g.component))
                self.assertEqual(self.original, g.component.PayloadJson)

    def test_supported_legacy_markers_convert_once_and_preserve_rewards_receipts(self):
        for marker in (None, 0, 1):
            for parent in (1, 2):
                with self.subTest(marker=marker, parent=parent):
                    self.fixture(marker, parent)
                    g = self.lua.globals()
                    original = json.loads(self.original)
                    result = g.component.MigrateToCurrent(g.component)
                    self.assertTrue(result.ok)
                    migrated = json.loads(g.component.PayloadJson)
                    character = migrated["characters"][0]
                    self.assertEqual(23, character["level"])
                    self.assertEqual(2, character["levelVersion"])
                    self.assertEqual(24, character["pendingLevelUps"]["offersById"]["pending-old"]["level"])
                    self.assertEqual("unclaimed-old", character["pendingLevelUps"]["offersById"]["pending-old"]["rewardReceipt"])
                    self.assertEqual(original["appliedOps"], migrated["appliedOps"])
                    self.assertEqual(original["futureEnvelope"], migrated["futureEnvelope"])
                    self.assertEqual(original["characters"][0]["futureExtra"], character["futureExtra"])
                    saved = g.component.PayloadJson
                    self.assertTrue(g.component.ValidatePayload(g.component))
                    self.assertTrue(g.component.MigrateToCurrent(g.component).ok)
                    self.assertEqual(saved, g.component.PayloadJson)

    def test_current_marker_never_adds_promotion_offset(self):
        self.fixture(2)
        g = self.lua.globals()
        self.assertTrue(g.component.MigrateToCurrent(g.component).ok)
        self.assertEqual(self.original, g.component.PayloadJson)

    def test_meta_normalization_preserves_owned_slots_above_current_catalog_cap(self):
        self.fixture(2)
        g = self.lua.globals()
        data = g.component.GetData(g.component)
        data.characterMeta = self.lua.table_from({"schemaVersion": 1,
            "rosterBaseCapacity": 20, "rosterExtraSlots": 17, "unknownOwned": {"rights": 41}}, recursive=True)
        domain = g._CharacterMetaDomainLogic
        domain.EnsureCharacterMetaEnvelope(domain, data, 20, 10)
        self.assertEqual(17, data.characterMeta.rosterExtraSlots)
        self.assertEqual(41, data.characterMeta.unknownOwned.rights)
        self.assertEqual(30, domain.ValidateRosterCapacityData(domain, data, 0).capacity)
        raw = g._HttpService.JSONEncode(g._HttpService, data)
        reloaded = g._HttpService.JSONDecode(g._HttpService, raw)
        repeated = domain.EnsureCharacterMetaEnvelope(domain, reloaded, 20, 10)
        self.assertFalse(repeated.changed)
        self.assertEqual(raw, g._HttpService.JSONEncode(g._HttpService, reloaded))

    def test_unknown_meta_schema_blocks_migration_save_and_direct_normalization(self):
        for marker in (2, 99, -1, 1.5, "1", True):
            with self.subTest(marker=marker):
                self.fixture(2)
                data = json.loads(self.original)
                data["characterMeta"] = {"schemaVersion": marker, "rosterExtraSlots": 17,
                    "appliedOps": {"schemaVersion": 1, "already-paid": True}, "futureRights": {"keep": 41}}
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.component.PayloadJson, g.restores = raw, 0
                self.assertFalse(g.component.ValidatePayload(g.component))
                result = g.component.MigrateToCurrent(g.component)
                self.assertFalse(result.ok)
                self.assertEqual("CHAR_META_SCHEMA_UNSUPPORTED", result.code)
                self.assertEqual(raw, g.component.PayloadJson)
                self.assertEqual(0, g.restores)
                draft = g.component.GetData(g.component)
                normalize = self.lua.eval("function(data) return pcall(function() return _CharacterMetaDomainLogic:EnsureCharacterMetaEnvelope(data,20,10) end) end")
                ok, _ = normalize(draft)
                self.assertFalse(ok)
                self.assertEqual(raw, g._HttpService.JSONEncode(g._HttpService, draft))

    def test_meta_existing_capacity_values_are_not_repaired_or_erased(self):
        for field in ("rosterBaseCapacity", "rosterExtraSlots"):
            for value in (-1, 1.5, "17", True):
                with self.subTest(field=field, value=value):
                    self.fixture(2)
                    data = json.loads(self.original)
                    data["characterMeta"] = {"schemaVersion": 1, field: value}
                    raw = json.dumps(data, sort_keys=True)
                    g = self.lua.globals()
                    g.component.PayloadJson, g.restores = raw, 0
                    self.assertFalse(g.component.ValidatePayload(g.component))
                    result = g.component.MigrateToCurrent(g.component)
                    self.assertFalse(result.ok)
                    self.assertEqual("CHAR_META_STATE_INVALID", result.code)
                    self.assertEqual(raw, g.component.PayloadJson)
                    self.assertEqual(0, g.restores)
                    self.assert_normalizers_refuse_original(raw)

    def test_supported_receipt_markers_and_absent_legacy_ledgers_preserve_history_on_reload(self):
        for marker in ("ABSENT_BRANCH", None, 0, 1):
            with self.subTest(marker=marker):
                self.fixture(2, parent_version=1)
                data = json.loads(self.original)
                if marker == "ABSENT_BRANCH":
                    del data["appliedOps"]
                    data.pop("appliedOpOrder", None)
                else:
                    if marker is None:
                        data["appliedOps"].pop("schemaVersion")
                    else:
                        data["appliedOps"]["schemaVersion"] = marker
                    data["appliedOpOrder"] = ["__ORDER_SENTINEL__", "old-receipt"]
                g = self.lua.globals()
                g.component.PayloadJson = json.dumps(data, sort_keys=True)
                self.assertTrue(g.component.MigrateToCurrent(g.component).ok)
                draft = g.component.GetData(g.component)
                policy = g._CharacterPersistencePolicyLogic
                changed = policy.NormalizeOperationLedger(policy, draft)
                self.assertEqual(marker != 1, changed)
                self.assertEqual(1, draft.appliedOps.schemaVersion)
                if marker != "ABSENT_BRANCH":
                    self.assertTrue(draft.appliedOps["old-receipt"])
                    self.assertEqual("old-receipt", draft.appliedOpOrder[2])
                raw = g._HttpService.JSONEncode(g._HttpService, draft)
                g.component.PayloadJson = raw
                self.assertTrue(g.component.ValidatePayload(g.component))
                reloaded = g.component.GetData(g.component)
                self.assertFalse(policy.NormalizeOperationLedger(policy, reloaded))
                self.assertEqual(raw, g._HttpService.JSONEncode(g._HttpService, reloaded))

    def test_supported_meta_versions_and_missing_legacy_capacity_backfill_once(self):
        for marker in (None, 0, 1):
            with self.subTest(marker=marker):
                self.fixture(2, parent_version=1)
                original = json.loads(self.original)
                meta = {"appliedOps": {"schemaVersion": 1, "old-meta-receipt": True},
                    "unknownOwned": {"keep": 41}}
                if marker is not None:
                    meta["schemaVersion"] = marker
                original["characterMeta"] = meta
                g = self.lua.globals()
                g.component.PayloadJson = json.dumps(original, sort_keys=True)
                self.assertTrue(g.component.MigrateToCurrent(g.component).ok)
                draft = g.component.GetData(g.component)
                domain = g._CharacterMetaDomainLogic
                changed = domain.EnsureCharacterMetaEnvelope(domain, draft, 20, 10)
                self.assertTrue(changed.changed)
                self.assertEqual(1, draft.characterMeta.schemaVersion)
                self.assertEqual(20, draft.characterMeta.rosterBaseCapacity)
                self.assertEqual(0, draft.characterMeta.rosterExtraSlots)
                self.assertTrue(draft.characterMeta.appliedOps["old-meta-receipt"])
                self.assertEqual(41, draft.characterMeta.unknownOwned.keep)
                raw = g._HttpService.JSONEncode(g._HttpService, draft)
                g.component.PayloadJson = raw
                self.assertTrue(g.component.ValidatePayload(g.component))
                reloaded = g.component.GetData(g.component)
                self.assertFalse(domain.EnsureCharacterMetaEnvelope(domain, reloaded, 20, 10).changed)
                self.assertEqual(raw, g._HttpService.JSONEncode(g._HttpService, reloaded))

    def test_each_absent_meta_field_reports_a_real_backfill_once(self):
        g = self.lua.globals()
        domain = g._CharacterMetaDomainLogic
        for field in ("schemaVersion", "rosterBaseCapacity", "rosterExtraSlots", "processedRuns",
                "processedRunOrder", "lastClaimedManualRunId", "lastSettledAutoRunIds",
                "retirementSnapshots", "appliedOps", "appliedOpOrder"):
            with self.subTest(field=field):
                data = self.lua.table_from({"characters": {}}, recursive=True)
                domain.EnsureCharacterMetaEnvelope(domain, data, 20, 10)
                data.characterMeta[field] = None
                result = domain.EnsureCharacterMetaEnvelope(domain, data, 20, 10)
                self.assertTrue(result.changed, "backfill did not mark changed: " + field)
                self.assertIsNotNone(data.characterMeta[field])
                self.assertFalse(domain.EnsureCharacterMetaEnvelope(domain, data, 20, 10).changed)

    def test_unsupported_receipt_schema_preserves_raw_before_migration_save_and_normalization(self):
        for marker in (2, 99, -1, 1.5, "1", True):
            with self.subTest(marker=marker):
                self.fixture(2)
                data = json.loads(self.original)
                data["appliedOps"] = {"schemaVersion": marker, "paid-old": True,
                    "future-receipt": {"keep": 41}}
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.component.PayloadJson, g.restores = raw, 0
                self.assertFalse(g.component.ValidatePayload(g.component))
                result = g.component.MigrateToCurrent(g.component)
                self.assertFalse(result.ok)
                self.assertEqual("CHAR_RECEIPT_SCHEMA_UNSUPPORTED", result.code)
                self.assertEqual(raw, g.component.PayloadJson)
                self.assertEqual(0, g.restores)
                self.assert_normalizers_refuse_original(raw)

    def test_present_invalid_receipt_branches_are_not_replaced_with_empty_records(self):
        for field in ("appliedOps", "appliedOpOrder", "resolvedOfferOrder"):
            for value in ("saved-invalid", 17, True):
                with self.subTest(field=field, value=value):
                    self.fixture(2)
                    data = json.loads(self.original)
                    data[field] = value
                    raw = json.dumps(data, sort_keys=True)
                    g = self.lua.globals()
                    g.component.PayloadJson, g.restores = raw, 0
                    self.assertFalse(g.component.ValidatePayload(g.component))
                    result = g.component.MigrateToCurrent(g.component)
                    self.assertFalse(result.ok)
                    self.assertEqual("CHAR_RECEIPT_STATE_INVALID", result.code)
                    self.assertEqual(raw, g.component.PayloadJson)
                    self.assertEqual(0, g.restores)
                    self.assert_normalizers_refuse_original(raw)


if __name__ == "__main__":
    unittest.main(verbosity=2)
