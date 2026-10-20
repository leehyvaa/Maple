"""Clinic slot rejection must restore the pre-request live-compatible payloads.

Executes authored application, PendingJob.EnsureLifecycle and UoW methods.
Native JSON/entity/storage and catalog normalization are explicit host ports;
this does not verify Maker, native storage, or reconnect execution.
"""
from pathlib import Path
import json
import sys
import unittest

from lupa.lua54 import LuaRuntime, lua_type

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import method_bodies, lower_compound_assignments, lower_continue, property_initializers


class ClinicStartTransactionRegression(unittest.TestCase):
    def setUp(self):
        self.lua = LuaRuntime(unpack_returned_tuples=True)
        g = self.lua.globals()

        def load(name, relative, selected):
            obj = self.lua.table()
            g["_" + name] = obj
            source = (ROOT / relative).read_text(encoding="utf-8-sig")
            for field, expression in property_initializers(source):
                obj[field] = self.lua.eval(expression)
            for method, params, body in method_bodies(source):
                if method in selected:
                    names = [p.strip().split()[-1] for p in params.split(",") if p.strip()]
                    lowered = lower_continue(lower_compound_assignments(body))
                    obj[method] = self.lua.eval("function(self" +
                        (", " + ", ".join(names) if names else "") + ")\n" + lowered + "\nend")

        self.load = load

        load("CoreSchemaLogic", "RootDesk/MyDesk/Shared/Common/CoreSchemaLogic.mlua", {"IsRequestInteger", "IsFiniteInteger"})

        load("FacilityJobApplicationLogic", "RootDesk/MyDesk/Facility/Application/FacilityJobApplicationLogic.mlua",
             {"StartLifecycleJob", "FinalizeUnitOfWork", "SnapshotResult", "Result"})
        load("PendingJobComponent", "RootDesk/MyDesk/Exploration/State/PendingJobComponent.mlua", {"EnsureLifecycle"})
        load("FacilityStatePolicyLogic", "RootDesk/MyDesk/Facility/Policy/FacilityStatePolicyLogic.mlua",
             {"IsSupportedSchema", "GetValidationCode"})
        load("PersistenceUnitOfWorkLogic", "RootDesk/MyDesk/Shared/Persistence/PersistenceUnitOfWorkLogic.mlua",
             {"Begin", "Rollback", "ChangedEntries", "Commit", "CanBufferExploration"})
        load("PersistenceResiliencePortLogic", "RootDesk/MyDesk/Shared/Persistence/PersistenceResiliencePortLogic.mlua",
             {"TrackRequestUnit", "ValidateOwnedWrite"})

        def unpack(value):
            if lua_type(value) != "table":
                return value
            return {str(key): unpack(item) for key, item in value.items()}

        g._HttpService = self.lua.table_from({
            "JSONEncode": lambda _, value: json.dumps(unpack(value), sort_keys=True),
            "JSONDecode": lambda _, raw: self.lua.table_from(json.loads(raw), recursive=True),
        })
        self.lua.execute("""
            log = function() end
            log_error = function(message) error(message) end
            _UtilLogic = {NewGuid = function() return 'host-uow' end}
            _PersistenceHooksLogic = {SaveCoordinatorState = function()
                return {present = true, writeInProgress = false} end}
            _PersistenceDomainRegistryLogic = {PendingJobsKey = 'PendingJobs',
                ResourcesKey = 'Resources', InventoryKey = 'Inventory',
                GetDescriptor = function(self, key)
                    return {componentType = 'script.' .. key}
                end}
            _FacilityLogic = {
                NormalizeState = function(self, state)
                    state.schemaVersion = 5
                    state.migrationMarker = 'catalog-port'
                    return state
                end,
                CreateState = function() return {schemaVersion = 5, jobs = {}, appliedOps = {}} end
            }
            _ClinicSlotPolicyLogic = {
                GetOpenSlotCount = function() return 5 end,
                BuildSlots = function(self, lifecycle)
                    return {[1] = lifecycle.jobs.oldJob}
                end
            }
            pending = _PendingJobComponent
            function pending:CreateWorkingCopy()
                if loadUnavailable then return nil end
                return _HttpService:JSONDecode(self.PayloadJson)
            end
            function pending:RestorePayload(raw) self.PayloadJson = raw end
            pending.ReplaceData = function(self, data)
                self:RestorePayload(_HttpService:JSONEncode(data))
            end
            function pending:StartLifecycleJob(kind, characterId, operationId)
                starts = starts + 1
                local data = self:CreateWorkingCopy()
                if data.lifecycle.appliedOps[operationId] == true then
                    return {ok = true, code = 'OK', mutated = false}
                end
                assert(kind == 'HEAL_HEAVY')
                local job = {jobId = 'newJob', kind = kind, characterId = characterId,
                    state = 'RUNNING', clinicSlotIndex = 2}
                data.lifecycle.jobs.newJob = job
                data.lifecycle.appliedOps[operationId] = true
                self:ReplaceData(data)
                return {ok = true, code = 'OK', mutated = true, job = job}
            end
            resources, inventory = {PayloadJson = 'wallet/receipts-before'},
                {PayloadJson = 'equipment/ownership-before'}
            function resources:RestorePayload(raw) self.PayloadJson = raw end
            function inventory:RestorePayload(raw) self.PayloadJson = raw end
            manager = {LoadComplete = true, LoadSucceeded = true,
                BuildClientSnapshotJson = function() return '{}' end,
                MarkDomainsDirty = function() dirtyMarks = dirtyMarks + 1 end,
                SaveDomainsAtomicAndWait = function() saves = saves + 1 return true end}
            components = {['script.PendingJobs'] = pending,
                ['script.PendingJobComponent'] = pending,
                ['script.Resources'] = resources, ['script.PlayerResourceComponent'] = resources,
                ['script.Inventory'] = inventory, ['script.PlayerInventoryComponent'] = inventory,
                ['script.PlayerDBManagerComponent'] = manager}
            owner = {GetComponent = function(self, key) return components[key] end}
            pending.Entity = owner
            starts, saves, dirtyMarks, loadUnavailable = 0, 0, 0, false
        """)
        # Representative V4 job metadata plus an unclaimed job, cost, and old receipt.
        self.original = json.dumps({"schemaVersion": 1, "dataVersion": 17,
            "lifecycle": {"schemaVersion": 4, "facilities": {"clinic": 2},
                "jobs": {"oldJob": {"jobId": "oldJob", "kind": "HEAL_HEAVY",
                    "characterId": "hero-old", "state": "READY", "clinicSlotIndex": 1,
                    "costSnapshot": {"MAT_OLD": 3}, "claimOperationId": ""}},
                "appliedOps": {"schemaVersion": 1, "legacy-receipt": True}},
            "jobs": {"unclaimed": {"state": "SETTLEMENT", "jobId": "auto-old"}}}, sort_keys=True)
        g.pending.PayloadJson = self.original

    def start(self, slot, action="new-action"):
        g = self.lua.globals()
        return g._FacilityJobApplicationLogic.StartLifecycleJob(
            g._FacilityJobApplicationLogic, g.owner, "HEAL_HEAVY:" + str(slot), "hero-new", action)

    def assert_original(self):
        g = self.lua.globals()
        self.assertEqual(self.original, g.pending.PayloadJson)
        self.assertEqual("wallet/receipts-before", g.resources.PayloadJson)
        self.assertEqual("equipment/ownership-before", g.inventory.PayloadJson)
        self.assertEqual(0, g.starts)
        self.assertEqual(0, g.saves)
        self.assertEqual(0, g.dirtyMarks)

    def test_occupied_slot_restores_legacy_payload_and_receipts(self):
        result = self.start(1)
        self.assertFalse(result.ok)
        self.assertEqual("CLINIC_SLOT_OCCUPIED", result.code)
        self.assert_original()

    def test_unopened_slot_restores_legacy_payload(self):
        result = self.start(6)
        self.assertFalse(result.ok)
        self.assertEqual("CLINIC_SLOT_OCCUPIED", result.code)
        self.assert_original()

    def test_load_unavailable_rejects_without_start_or_save(self):
        self.lua.globals().loadUnavailable = True
        result = self.start(2)
        self.assertFalse(result.ok)
        self.assertEqual("LOAD_NOT_READY", result.code)
        self.assert_original()

    def test_free_slot_commits_selection_and_retains_old_job(self):
        result = self.start(4)
        self.assertTrue(result.ok)
        g = self.lua.globals()
        saved = json.loads(g.pending.PayloadJson)
        self.assertEqual(4, saved["lifecycle"]["jobs"]["newJob"]["clinicSlotIndex"])
        original = json.loads(self.original)
        self.assertEqual(original["lifecycle"]["jobs"]["oldJob"], saved["lifecycle"]["jobs"]["oldJob"])
        self.assertEqual(original["jobs"], saved["jobs"])
        self.assertTrue(saved["lifecycle"]["appliedOps"]["legacy-receipt"])
        self.assertEqual(1, g.saves)

    def test_existing_start_receipt_still_passes_occupied_slot_guard(self):
        result = self.start(1, "legacy-receipt")
        self.assertTrue(result.ok)
        self.assertEqual(1, self.lua.globals().starts)
        saved = json.loads(self.lua.globals().pending.PayloadJson)
        self.assertNotIn("newJob", saved["lifecycle"]["jobs"])
        self.assertTrue(saved["lifecycle"]["appliedOps"]["legacy-receipt"])

    def test_duplicate_legacy_bed_projection_is_independent_of_job_map_iteration(self):
        self.load('ClinicSlotPolicyLogic', 'RootDesk/MyDesk/Facility/Policy/ClinicSlotPolicyLogic.mlua', {'BuildSlots'})
        self.lua.execute('''
            local jobs={schemaVersion=1,
                JOB_A={jobId='JOB_A',kind='HEAL_HEAVY',state='RUNNING',clinicSlotIndex=1},
                JOB_B={jobId='JOB_B',kind='HEAL_HEAVY',state='READY',clinicSlotIndex=1},
                JOB_C={jobId='JOB_C',kind='HEAL_HEAVY',state='RUNNING',clinicSlotIndex=2},
                JOB_D={jobId='JOB_D',kind='HEAL_HEAVY',state='READY'},
                JOB_E={jobId='JOB_E',kind='HEAL_HEAVY',state='CLAIMED',clinicSlotIndex=4}}
            local lifecycle={schemaVersion=4,jobs=jobs,appliedOps={['retained-receipt']=true}}
            local before=_HttpService:JSONEncode(lifecycle)
            for _,order in ipairs({{'JOB_B','JOB_A','JOB_C','JOB_D','JOB_E'},
                    {'JOB_A','JOB_C','JOB_D','JOB_E','JOB_B'}}) do
                -- A logical JSON map can enumerate differently after decode; control that boundary only.
                setmetatable(jobs,{__pairs=function(map)
                    local index=0
                    return function()
                        index=index+1
                        local key=order[index]
                        if key~=nil then return key,map[key] end
                    end,map,nil
                end})
                local slots=_ClinicSlotPolicyLogic:BuildSlots(lifecycle)
                assert(slots[1]==jobs.JOB_A, 'duplicate bed winner depends on map iteration')
                assert(slots[2]==jobs.JOB_C, 'unique persisted bed moved')
                assert(slots[3]==jobs.JOB_B and slots[4]==jobs.JOB_D)
                assert(slots[5]==nil)
                assert(jobs.JOB_A.clinicSlotIndex==1 and jobs.JOB_B.clinicSlotIndex==1)
                assert(jobs.JOB_D.clinicSlotIndex==nil and lifecycle.appliedOps['retained-receipt']==true)
            end
            setmetatable(jobs,nil)
            assert(_HttpService:JSONEncode(lifecycle)==before, 'projection changed persisted jobs')
            local restored=_HttpService:JSONDecode(before)
            local restoredBefore=_HttpService:JSONEncode(restored)
            local slots=_ClinicSlotPolicyLogic:BuildSlots(restored)
            assert(slots[1].jobId=='JOB_A' and slots[2].jobId=='JOB_C'
                and slots[3].jobId=='JOB_B' and slots[4].jobId=='JOB_D')
            assert(_HttpService:JSONEncode(restored)==restoredBefore)
        ''')


if __name__ == "__main__":
    unittest.main(verbosity=2)
