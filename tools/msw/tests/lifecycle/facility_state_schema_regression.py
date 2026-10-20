"""Lifecycle normalization may not reinterpret an unsupported persisted schema.

Actual state policy and PendingJob load/migration/validation methods execute.
Unrelated auto/outbox migration, resource catalogs and native JSON are host ports.
All records are synthetic format copies; no live DB or Maker is accessed.
"""
from pathlib import Path
import json
import re
import sys
import unittest

from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue, property_initializers


class FacilityStateSchemaRegression(unittest.TestCase):
    def test_row_59_legacy_and_current_squad_job_collision_preserves_both_receipts(self):
        self.fixture(5)
        self.lua.execute("""
            local baseline=pending.PayloadJson
            for _,oldKey in ipairs({pending:AutoJobKey('prototype'),'AUTO'})do
                local data=_HttpService:JSONDecode(baseline)
                local newKey=pending:AutoJobKey('squad-01')
                assert(oldKey~=newKey)
                data.jobs[oldKey]={jobId='old-job',state='SETTLEMENT',receipt='old-receipt',snapshot={squadId='squad-01'}}
                data.jobs[newKey]={jobId='new-job',state='SETTLEMENT',receipt='new-receipt'}
                pending.PayloadJson=_HttpService:JSONEncode(data);pending.CachedJson='';pending.CachedData=nil
                local before=pending.PayloadJson
                local result=pending:MigrateToCurrent()
                assert(not result.ok and result.code=='SQUAD_ID_MIGRATION_CONFLICT')
                assert(pending.PayloadJson==before and restores==0)
            end
            for _,oldKey in ipairs({pending:AutoJobKey('prototype'),'AUTO'})do
                local data=_HttpService:JSONDecode(baseline)
                local newKey=pending:AutoJobKey('squad-01')
                data.jobs[oldKey]={jobId='old-job',state='SETTLEMENT',receipt='old-receipt',snapshot={squadId='squad-01'}}
                pending.PayloadJson=_HttpService:JSONEncode(data);pending.CachedJson='';pending.CachedData=nil
                local result=pending:MigrateToCurrent()
                assert(result.ok and result.changed)
                local saved=pending:CreateWorkingCopy()
                assert(saved.jobs[oldKey]==nil and saved.jobs[newKey].receipt=='old-receipt')
                assert(saved.appliedOps.entries['auto-paid'] and saved.marketReleaseOutbox.pending.listing=='waiting')
            end
        """)

    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()
        for name, relative, selected in (
            ("MasterDataValueLogic", "RootDesk/MyDesk/Shared/Common/MasterDataValueLogic.mlua", None),
            ("PersistencePayloadCacheLogic", "RootDesk/MyDesk/Shared/Persistence/PersistencePayloadCacheLogic.mlua", None),
            ("CoreSchemaLogic", "RootDesk/MyDesk/Shared/Common/CoreSchemaLogic.mlua", {"IsRequestInteger", "IsFiniteInteger"}),
            ("FacilityRandomPolicyLogic", "RootDesk/MyDesk/Facility/Policy/FacilityRandomPolicyLogic.mlua", {"LegacySequenceSeedV1"}),
            ("FacilityStatePolicyLogic", "RootDesk/MyDesk/Facility/Policy/FacilityStatePolicyLogic.mlua", None),
            ("PendingJobComponent", "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua",
                {"MigrateToCurrent", "EnsureLifecycle", "ValidatePayload", "AutoJobKey", "RestorePayload", "CreateWorkingCopy", "Hydrate"}),
            ("PersistenceDomainRegistryLogic", "RootDesk/MyDesk/Shared/Persistence/PersistenceDomainRegistryLogic.mlua",
                {"HydrateLogical", "CollectPayloadsResult", "MatchesSchemaVersion"}),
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
                if selected is None or method in selected:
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
        self.lua.execute("""
            log, log_error = function() end, function() end
            _FacilityLogic = _FacilityStatePolicyLogic
            _CharacterProgressionRepositoryLogic = {
                EnsureLoaded = function() return true end,
                GetLifecycleFacilityCount = function() return 10 end,
                GetLifecycleFacility = function() return {slots = 2} end,
                GetGrowthPolicyCatalog = function() return {{policyId='BALANCED', scoutSelectable=true}} end}
            _MonsterSkillCatalogLogic = {Get = function() return nil end}
            _PersistenceRuntimePolicyCatalogLogic = {GetInteger = function() return 16 end}
            _SquadRuleCatalogLogic = {GetPrototypeDefaultSquadId = function() return 'prototype' end,
                BuildRegularSquadId = function() return 'squad-01' end}
            _PendingJobSupportLogic = {SupportNormalizeAppliedOperations = function() return false end,
                SupportNormalizePersistedSquadIds = function() return false end,
                SupportValidateEphemeralAutoHeader = function() return true end}
            _PendingJobMarketOutboxLogic = {BranchKey='marketReleaseOutbox'}
            pending = _PendingJobComponent
            function pending:RestorePayload(raw)
                self.PayloadJson = raw
                self.CachedJson, self.CachedData = '', nil
                restores = restores + 1
            end
            restores = 0
            descriptor = {key='PendingJobs', componentType='script.PendingJobComponent',
                schemaVersion=1, validate=true}
            registry = _PersistenceDomainRegistryLogic
            registry.EnsureLoaded = function() return true end
            registry.CachedDescriptors = {descriptor}
            registry.CachedDescriptorsByKey = {PendingJobs=descriptor}
            pending.Entity = {GetComponent=function()return nil end}
            owner = {GetComponent = function(self, name)
                assert(name=='script.PendingJobComponent'); return pending end}
            encodeCalls = 0
            _PersistencePayloadCodecLogic = {EncodePayload = function(self, raw, desc)
                assert(desc==descriptor)
                encodeCalls = encodeCalls + 1
                return {ok=true,storedJson=raw}
            end}
        """)

    def fixture(self, marker):
        lifecycle = {"facilities": {"scout": 1, "clinic": 2, "academy": 1},
            "jobs": {"schemaVersion": 1, "old-heal": {"jobId": "old-heal", "kind": "HEAL_HEAVY",
                "characterId": "hero-old", "state": "READY", "startedAtUtcMs": 10,
                "completeAtUtcMs": 30, "seed": 7, "costSnapshot": {"schemaVersion": 1, "MAT_OLD": 9},
                "claimOperationId": "", "cancelOperationId": ""}},
            "appliedOps": {"schemaVersion": 1, "start-old": True},
            "appliedOpOrder": ["__ORDER_SENTINEL__", "start-old"],
            "retirementContributions": {"schemaVersion": 1, "totalPoints": 40},
            "scoutPreference": "BALANCED", "nextSequence": 7, "unknownKeep": {"owned": 41}}
        if marker is not None:
            lifecycle["schemaVersion"] = marker
        data = {"schemaVersion": 1, "dataVersion": 12, "lifecycle": lifecycle,
            "jobs": {"schemaVersion": 1, "unclaimed-auto": {"state": "SETTLEMENT", "receipt": "auto-paid"}},
            "autoSnapshotArchive": {"schemaVersion": 1}, "autoResultHistory": {"schemaVersion": 1},
            "appliedOps": {"schemaVersion": 1, "entries": {"auto-paid": True}},
            "marketReleaseOutbox": {"schemaVersion": 1, "pending": {"listing": "waiting"}}}
        self.original = json.dumps(data, sort_keys=True)
        self.lua.globals().pending.PayloadJson = self.original
        self.lua.globals().restores = 0

    def test_unsupported_schema_is_rejected_by_read_migration_and_save_boundaries(self):
        for marker in (6, 99, -1, 1.5, "5", True):
            with self.subTest(marker=marker):
                self.fixture(marker)
                g = self.lua.globals()
                self.assertFalse(g.pending.ValidatePayload(g.pending))
                self.assertIsNone(g.pending.EnsureLifecycle(g.pending))
                result = g.pending.MigrateToCurrent(g.pending)
                self.assertFalse(result.ok)
                self.assertEqual("LIFECYCLE_SCHEMA_UNSUPPORTED", result.code)
                self.assertEqual(self.original, g.pending.PayloadJson)
                self.assertEqual(0, g.restores)

    def test_normalization_requires_supported_state_before_any_mutation(self):
        for marker in (6, 99, -1, 1.5, "5", True):
            with self.subTest(marker=marker):
                self.fixture(marker)
                g = self.lua.globals()
                state = g._HttpService.JSONDecode(g._HttpService, self.original).lifecycle
                before = g._HttpService.JSONEncode(g._HttpService, state)
                normalize = self.lua.eval("function(state) return pcall(function() return _FacilityLogic:NormalizeState(state) end) end")
                ok, _ = normalize(state)
                self.assertFalse(ok)
                self.assertEqual(before, g._HttpService.JSONEncode(g._HttpService, state))

    def test_supported_states_migrate_once_preserving_jobs_receipts_and_unclaimed_rewards(self):
        for marker in (None, 0, 1, 2, 3, 4, 5):
            with self.subTest(marker=marker):
                self.fixture(marker)
                original = json.loads(self.original)
                g = self.lua.globals()
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
                saved = g.pending.PayloadJson
                migrated = json.loads(saved)
                self.assertEqual(5, migrated["lifecycle"]["schemaVersion"])
                for field in ("jobs", "appliedOps", "marketReleaseOutbox", "autoSnapshotArchive", "autoResultHistory"):
                    self.assertEqual(original[field], migrated[field])
                for field in ("appliedOps", "retirementContributions", "unknownKeep", "nextSequence"):
                    self.assertEqual(original["lifecycle"][field], migrated["lifecycle"][field])
                old_job = original["lifecycle"]["jobs"]["old-heal"]
                new_job = migrated["lifecycle"]["jobs"]["old-heal"]
                self.assertEqual(old_job["costSnapshot"], new_job["costSnapshot"])
                self.assertEqual("READY", new_job["state"])
                self.assertEqual("", new_job["claimOperationId"])
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertFalse(g.pending.MigrateToCurrent(g.pending).changed)
                self.assertEqual(saved, g.pending.PayloadJson)

    def test_absent_legacy_lifecycle_backfills_without_erasing_other_pending_records(self):
        self.fixture(None)
        data = json.loads(self.original)
        del data["lifecycle"]
        self.lua.globals().pending.PayloadJson = json.dumps(data, sort_keys=True)
        g = self.lua.globals()
        self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
        migrated = json.loads(g.pending.PayloadJson)
        self.assertEqual(5, migrated["lifecycle"]["schemaVersion"])
        self.assertEqual(data["jobs"], migrated["jobs"])
        self.assertEqual(data["appliedOps"], migrated["appliedOps"])
        self.assertEqual(data["marketReleaseOutbox"], migrated["marketReleaseOutbox"])

    def test_real_registry_refuses_unknown_state_before_load_success_or_save_encoding(self):
        for marker in (6, 99, "5", True):
            with self.subTest(marker=marker):
                self.fixture(marker)
                g = self.lua.globals()
                g.encodeCalls = 0
                payloads = self.lua.table_from({"PendingJobs": self.original})
                self.assertFalse(g.registry.HydrateLogical(g.registry, g.owner, payloads))
                collected = g.registry.CollectPayloadsResult(g.registry, g.owner, self.lua.table_from(["PendingJobs"]))
                self.assertFalse(collected.ok)
                self.assertEqual("PERSIST_PAYLOAD_INVALID", collected.code)
                self.assertEqual(0, g.encodeCalls)
                self.assertEqual(self.original, g.pending.PayloadJson)
        self.fixture(5)
        g = self.lua.globals()
        self.assertTrue(g.registry.HydrateLogical(g.registry, g.owner, self.lua.table_from({"PendingJobs": self.original})))
        collected = g.registry.CollectPayloadsResult(g.registry, g.owner, self.lua.table_from(["PendingJobs"]))
        self.assertTrue(collected.ok)
        self.assertEqual(self.original, collected["values"]["PendingJobs"])
        self.assertEqual(1, g.encodeCalls)

    def test_invalid_existing_counters_are_not_rounded_or_replaced_with_zero(self):
        for field in ("totalPoints", "instructorClaims", "nextSequence"):
            invalid_values = (-1, "40", True) + ((1.5, 9007199254740992) if field == "nextSequence" else ())
            for value in invalid_values:
                with self.subTest(field=field, value=value):
                    self.fixture(5)
                    data = json.loads(self.original)
                    state = data["lifecycle"]
                    if field == "totalPoints":
                        state["retirementContributions"][field] = value
                    elif field == "instructorClaims":
                        state["retirementRewardTotals"] = {"schemaVersion": 1, field: value}
                    else:
                        state[field] = value
                    raw = json.dumps(data, sort_keys=True)
                    g = self.lua.globals()
                    g.pending.PayloadJson, g.restores = raw, 0
                    self.assertFalse(g.pending.ValidatePayload(g.pending))
                    self.assertIsNone(g.pending.EnsureLifecycle(g.pending))
                    result = g.pending.MigrateToCurrent(g.pending)
                    self.assertFalse(result.ok)
                    self.assertEqual("LIFECYCLE_STATE_INVALID", result.code)
                    self.assertEqual(raw, g.pending.PayloadJson)
                    self.assertEqual(0, g.restores)

    def test_recovered_job_counter_preserves_released_seed_backfill_and_history(self):
        for counter in (None, 0, 1, 20):
            with self.subTest(counter=counter):
                self.fixture(4)
                data = json.loads(self.original)
                state = data["lifecycle"]
                held = state["jobs"]["old-heal"]
                held["jobId"] = "JOB_1"
                del held["seed"]
                claimed = dict(held, jobId="JOB_9", state="CLAIMED", seed=44)
                state["jobs"] = {"schemaVersion": 1, "JOB_1": held, "JOB_9": claimed}
                if counter is None:
                    del state["nextSequence"]
                else:
                    state["nextSequence"] = counter
                g = self.lua.globals()
                g.pending.PayloadJson = json.dumps(data, sort_keys=True)
                result = g.pending.MigrateToCurrent(g.pending)
                self.assertTrue(result.ok)
                saved = json.loads(g.pending.PayloadJson)
                lifecycle = saved["lifecycle"]
                self.assertEqual(max(counter or 0, 9), lifecycle["nextSequence"])
                self.assertEqual(10 + (counter or 0) * 7919, lifecycle["jobs"]["JOB_1"]["seed"])
                self.assertEqual(44, lifecycle["jobs"]["JOB_9"]["seed"])
                self.assertEqual(held["costSnapshot"], lifecycle["jobs"]["JOB_1"]["costSnapshot"])
                self.assertEqual("READY", lifecycle["jobs"]["JOB_1"]["state"])
                self.assertEqual("CLAIMED", lifecycle["jobs"]["JOB_9"]["state"])
                self.assertTrue(lifecycle["appliedOps"]["start-old"])
                self.assertEqual(data["jobs"], saved["jobs"])
                raw = g.pending.PayloadJson
                second = g.pending.MigrateToCurrent(g.pending)
                self.assertTrue(second.ok)
                self.assertFalse(second.changed)
                self.assertEqual(raw, g.pending.PayloadJson)

    def test_missing_optional_counters_backfill_and_existing_counts_remain_exact(self):
        self.fixture(4)
        data = json.loads(self.original)
        data["lifecycle"]["retirementRewardTotals"] = {"schemaVersion": 1, "instructorClaims": 17}
        del data["lifecycle"]["retirementContributions"]["totalPoints"]
        del data["lifecycle"]["nextSequence"]
        g = self.lua.globals()
        g.pending.PayloadJson = json.dumps(data, sort_keys=True)
        self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
        saved = json.loads(g.pending.PayloadJson)
        self.assertEqual(0, saved["lifecycle"]["retirementContributions"]["totalPoints"])
        self.assertEqual(0, saved["lifecycle"]["nextSequence"])
        self.assertEqual(17, saved["lifecycle"]["retirementRewardTotals"]["instructorClaims"])
        self.assertEqual(data["jobs"], saved["jobs"])

    def test_supported_released_fractional_retirement_counters_keep_the_rounding_contract(self):
        for marker in (None, 0, 1, 2, 3, 4, 5):
            with self.subTest(marker=marker):
                self.fixture(marker)
                data = json.loads(self.original)
                data["lifecycle"]["retirementContributions"]["totalPoints"] = 17.9
                data["lifecycle"]["retirementRewardTotals"] = {"schemaVersion": 1,
                    "instructorClaims": 3.8, "facilityClaims": 2, "currencyClaims": 3, "recordClaims": 4}
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.pending.PayloadJson = raw
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
                migrated = json.loads(g.pending.PayloadJson)
                self.assertEqual(5, migrated["lifecycle"]["schemaVersion"])
                self.assertEqual(17, migrated["lifecycle"]["retirementContributions"]["totalPoints"])
                self.assertEqual(3, migrated["lifecycle"]["retirementRewardTotals"]["instructorClaims"])
                for field in ("facilityClaims", "currencyClaims", "recordClaims"):
                    self.assertEqual(data["lifecycle"]["retirementRewardTotals"][field],
                        migrated["lifecycle"]["retirementRewardTotals"][field])
                for field in ("jobs", "appliedOps", "marketReleaseOutbox"):
                    self.assertEqual(data[field], migrated[field])
                expected_jobs = json.loads(json.dumps(data["lifecycle"]["jobs"]))
                expected_jobs["old-heal"]["refundRate"] = 0
                self.assertEqual(expected_jobs, migrated["lifecycle"]["jobs"])
                self.assertEqual(data["lifecycle"]["nextSequence"], migrated["lifecycle"]["nextSequence"])
                saved = g.pending.PayloadJson
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertFalse(g.pending.MigrateToCurrent(g.pending).changed)
                self.assertEqual(saved, g.pending.PayloadJson)

    def test_unknown_nested_lifecycle_branch_versions_refuse_load_and_save_before_mutation(self):
        for field in ("jobs", "appliedOps", "instructors", "assignments", "retired", "retirementRecords"):
            with self.subTest(field=field):
                self.fixture(5)
                data = json.loads(self.original)
                record = data["lifecycle"].setdefault(field, {})
                record["schemaVersion"] = 2
                record["future-only"] = {"owned": 41}
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.pending.PayloadJson, g.restores, g.encodeCalls = raw, 0, 0
                self.assertFalse(g.pending.ValidatePayload(g.pending))
                result = g.pending.MigrateToCurrent(g.pending)
                self.assertFalse(result.ok)
                self.assertEqual("LIFECYCLE_SCHEMA_UNSUPPORTED", result.code)
                self.assertEqual(raw, g.pending.PayloadJson)
                self.assertEqual(0, g.restores)
                collected = g.registry.CollectPayloadsResult(g.registry, g.owner, self.lua.table_from(["PendingJobs"]))
                self.assertFalse(collected.ok)
                self.assertEqual(0, g.encodeCalls)

    def test_present_malformed_lifecycle_branches_refuse_normalization_instead_of_backfill(self):
        for field in ("jobs", "appliedOps", "instructors", "assignments", "retired", "retirementRecords", "appliedOpOrder"):
            with self.subTest(field=field):
                self.fixture(5)
                data = json.loads(self.original)
                data["lifecycle"][field] = "stored-invalid"
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.pending.PayloadJson, g.restores = raw, 0
                self.assertFalse(g.pending.ValidatePayload(g.pending))
                result = g.pending.MigrateToCurrent(g.pending)
                self.assertFalse(result.ok)
                self.assertEqual("LIFECYCLE_STATE_INVALID", result.code)
                self.assertEqual(raw, g.pending.PayloadJson)
                self.assertEqual(0, g.restores)
                state = g._HttpService.JSONDecode(g._HttpService, raw).lifecycle
                normalize = self.lua.eval("function(state) return pcall(function() return _FacilityLogic:NormalizeState(state) end) end")
                ok, _ = normalize(state)
                self.assertFalse(ok)
                self.assertEqual(data["lifecycle"], json.loads(g._HttpService.JSONEncode(g._HttpService, state)))

    def test_job_cost_snapshot_headers_are_checked_before_defaulting_or_reinterpretation(self):
        for field in ("costSnapshot", "refundSnapshot", "instantCostSnapshot"):
            for record, code in (("stored-invalid", "LIFECYCLE_STATE_INVALID"),
                    ({"schemaVersion": 2, "future-owned": 41}, "LIFECYCLE_SCHEMA_UNSUPPORTED")):
                with self.subTest(field=field, record=record):
                    self.fixture(5)
                    data = json.loads(self.original)
                    data["lifecycle"]["jobs"]["old-heal"][field] = record
                    raw = json.dumps(data, sort_keys=True)
                    g = self.lua.globals()
                    g.pending.PayloadJson, g.restores = raw, 0
                    self.assertFalse(g.pending.ValidatePayload(g.pending))
                    result = g.pending.MigrateToCurrent(g.pending)
                    self.assertFalse(result.ok)
                    self.assertEqual(code, result.code)
                    self.assertEqual(raw, g.pending.PayloadJson)
                    self.assertEqual(0, g.restores)

    def test_unknown_job_and_instructor_record_versions_refuse_read_and_save(self):
        for branch in ("jobs", "instructors", "tendencyCandidates"):
            for marker in (2, "1", True):
                with self.subTest(branch=branch, marker=marker):
                    self.fixture(4)
                    data = json.loads(self.original)
                    record = {"schemaVersion": marker, "ownedRight": {"count": 41}}
                    if branch == "tendencyCandidates":
                        data["lifecycle"]["instructors"] = {
                            "INST_old": {"tendencyCandidates": record}}
                    else:
                        data["lifecycle"].setdefault(branch, {})["future-record"] = record
                    raw = json.dumps(data, sort_keys=True)
                    g = self.lua.globals()
                    g.pending.PayloadJson, g.restores, g.encodeCalls = raw, 0, 0
                    self.assertFalse(g.pending.ValidatePayload(g.pending))
                    self.assertIsNone(g.pending.EnsureLifecycle(g.pending))
                    result = g.pending.MigrateToCurrent(g.pending)
                    self.assertFalse(result.ok)
                    self.assertEqual("LIFECYCLE_SCHEMA_UNSUPPORTED", result.code)
                    collected = g.registry.CollectPayloadsResult(
                        g.registry, g.owner, self.lua.table_from(["PendingJobs"]))
                    self.assertFalse(collected.ok)
                    self.assertEqual(0, g.encodeCalls)
                    self.assertEqual(0, g.restores)
                    self.assertEqual(raw, g.pending.PayloadJson)

    def test_malformed_instructor_record_or_candidates_preserve_original(self):
        for record in ("stored-invalid", {"tendencyCandidates": "stored-invalid"}):
            with self.subTest(record=record):
                self.fixture(4)
                data = json.loads(self.original)
                data["lifecycle"]["instructors"] = {"schemaVersion": 1, "INST_old": record}
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.pending.PayloadJson, g.restores = raw, 0
                self.assertFalse(g.pending.ValidatePayload(g.pending))
                self.assertIsNone(g.pending.EnsureLifecycle(g.pending))
                result = g.pending.MigrateToCurrent(g.pending)
                self.assertFalse(result.ok)
                self.assertEqual("LIFECYCLE_STATE_INVALID", result.code)
                self.assertEqual(raw, g.pending.PayloadJson)
                self.assertEqual(0, g.restores)

    def test_legacy_instructor_and_job_record_headers_round_trip_owned_fields(self):
        for marker in (None, 0, 1):
            with self.subTest(marker=marker):
                self.fixture(4)
                data = json.loads(self.original)
                teacher = {"instructorId": "INST_old", "sourceCharacterId": "hero-retired",
                    "grade": "NORMAL", "tendency": "str", "tendencyCandidates": ["str", "vit"],
                    "inheritedSkillId": "unique_v2_vitality_s3", "inheritedSkillLevel": 3,
                    "assignedCharacterId": "hero-old", "unknownKeep": {"owned": 41}}
                job = data["lifecycle"]["jobs"]["old-heal"]
                if marker is not None:
                    teacher["schemaVersion"] = marker
                    job["schemaVersion"] = marker
                data["lifecycle"]["instructors"] = {"schemaVersion": 1, "INST_old": teacher}
                data["lifecycle"]["assignments"] = {"schemaVersion": 1, "hero-old": "INST_old"}
                g = self.lua.globals()
                g.pending.PayloadJson = json.dumps(data, sort_keys=True)
                self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
                saved = g.pending.PayloadJson
                migrated = json.loads(saved)
                self.assertEqual(teacher, migrated["lifecycle"]["instructors"]["INST_old"])
                self.assertEqual(data["lifecycle"]["assignments"], migrated["lifecycle"]["assignments"])
                self.assertEqual(data["lifecycle"]["appliedOps"], migrated["lifecycle"]["appliedOps"])
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertFalse(g.pending.MigrateToCurrent(g.pending).changed)
                self.assertEqual(saved, g.pending.PayloadJson)

    def test_supported_branch_and_cost_headers_preserve_known_records_and_old_receipts(self):
        for marker in (None, 0, 1):
            with self.subTest(marker=marker):
                self.fixture(4)
                data = json.loads(self.original)
                state = data["lifecycle"]
                for key in ("jobs", "appliedOps", "instructors", "assignments", "retired", "retirementRecords"):
                    record = state.setdefault(key, {})
                    if marker is None:
                        record.pop("schemaVersion", None)
                    else:
                        record["schemaVersion"] = marker
                job = state["jobs"]["old-heal"]
                for key in ("costSnapshot", "refundSnapshot", "instantCostSnapshot"):
                    record = job.setdefault(key, {"MAT_OLD": 9})
                    if marker is None:
                        record.pop("schemaVersion", None)
                    else:
                        record["schemaVersion"] = marker
                raw = json.dumps(data, sort_keys=True)
                g = self.lua.globals()
                g.pending.PayloadJson = raw
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertTrue(g.pending.MigrateToCurrent(g.pending).ok)
                saved = g.pending.PayloadJson
                migrated = json.loads(saved)
                self.assertEqual(state["appliedOps"], migrated["lifecycle"]["appliedOps"])
                self.assertEqual(data["appliedOps"], migrated["appliedOps"])
                saved_job = migrated["lifecycle"]["jobs"]["old-heal"]
                self.assertEqual("READY", saved_job["state"])
                for key in ("costSnapshot", "refundSnapshot", "instantCostSnapshot"):
                    self.assertEqual(9, saved_job[key]["MAT_OLD"])
                    if key != "costSnapshot" or marker is not None:
                        self.assertEqual(job[key], saved_job[key])
                    else:
                        self.assertEqual(1, saved_job[key]["schemaVersion"])
                self.assertTrue(g.pending.ValidatePayload(g.pending))
                self.assertFalse(g.pending.MigrateToCurrent(g.pending).changed)
                self.assertEqual(saved, g.pending.PayloadJson)


if __name__ == "__main__":
    unittest.main(verbosity=2)
