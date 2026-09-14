"""Run authored lifecycle starts and instructor mutations to inspect receipt divergence.
This probe observes results; it does not manufacture, delete or reorder receipts.
Native JSON/entity/CSV/readiness/clock/snapshot/storage are explicit local ports.
Prints a fresh observation to stdout unless --output names a new evidence file.
Existing evidence files are never overwritten.
"""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools/msw"))
from mlua_test_harness import create_harness

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, help="Write a new evidence file; the destination must not exist.")
args = parser.parse_args()
if args.output is not None and args.output.exists():
    parser.error(f"Refusing to overwrite existing evidence: {args.output}")

h = create_harness()
crud = {"Hydrate", "GetData", "RestorePayload", "ReplaceData", "CreateWorkingCopy"}
selections = {
    "MasterDataValueLogic": {"CopyValue", "Count"},
    "FacilityJobApplicationLogic": {"StartLifecycleJob", "AssignInstructor", "UnassignInstructor",
        "FinalizeUnitOfWork", "SnapshotResult", "Result"},
    "PendingJobComponent": crud | {"EnsureLifecycle", "StartLifecycleJob",
        "AssignLifecycleInstructor", "UnassignLifecycleInstructor"},
    "PendingJobSupportLogic": {"SupportStartLifecycleJob", "SupportBuildCharacterMap",
        "SupportCommitCharacterMap", "SupportAssignLifecycleInstructor", "SupportUnassignLifecycleInstructor"},
    "CharacterDataComponent": crud,
    "PlayerInventoryComponent": crud,
    "FacilityLogic": {"CreateState", "NormalizeState", "StartJob", "GetJobRuleForState",
        "AssignInstructor", "UnassignInstructor"},
    "FacilityStateDomainLogic": {"CreateState", "NormalizeState"},
    "FacilityStatePolicyLogic": None,
    "FacilityJobDomainLogic": {"GetJobRule", "GetJobRuleForState", "CountActiveScoutJobs",
        "StartJob", "StartJob_ValidateCharacter", "StartJob_ResolveScoutSlot", "StartJob_ValidateKindRequirements"},
    "FacilityTrainingDomainLogic": {"AssignInstructor", "UnassignInstructor"},
    "FacilityTrainingPolicyLogic": {"NormalizeCharacter", "AssignInstructor", "UnassignInstructor"},
    "FacilityScoutPolicyLogic": {"GetScoutConfig"},
    "CharacterDomainLogic": {"NormalizeCharacter", "BackfillCharacter", "BackfillCharacterCoreFields",
        "BackfillCharacterSkills", "BackfillSlotSkillMastery", "ReconcileSkillSlotUnlocks",
        "BackfillCharacterLifecycleFields", "BackfillCharacterPendingLevelUps", "GetUnlockedSkillSlotCount"},
    "CharacterProgressionRepositoryLogic": {"EnsureLoaded", "LoadLifecycleFacilityCatalog",
        "GetLifecycleFacility", "GetLifecycleFacilityCount", "GetLifecycleJob", "GetGrowthPolicyCatalog"},
    "SkillGrowthRuleCatalogLogic": {"EnsureLoaded", "GetMasteryMaxLevel", "GetMaximumSlotCount", "GetUnlockedSlotCount"},
    "DeterministicRandomLogic": {"LegacyFacilityJobSeedV1"},
    "ResourceLedgerCatalogLogic": None,
    "ResourceLedgerDomainLogic": {"WithGold", "MergeInto", "Classify", "ResolveStore"},
    "ResourceLedgerSupportLogic": {"Spend", "CanAfford", "BuildOperationId", "FailWithMutated"},
}
for name, methods in selections.items():
    h.load_class(name, methods)
lua, g = h.lua, h.lua.globals()
csv_inputs = []

def rows(name):
    path = ROOT / "RootDesk/MyDesk/Data/Catalogs" / name
    csv_inputs.append(path)
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

def dataset(name):
    entries = rows(name)
    return lua.table_from({"GetRowCount": lambda _: len(entries),
        "GetCell": lambda _, index, column: entries[index-1].get(column, "")})

repo = g._CharacterProgressionRepositoryLogic
assert repo.LoadLifecycleFacilityCatalog(repo, dataset("LifecycleFacilityData.csv"), dataset("LifecycleJobData.csv"))
repo.IsReady, repo.GrowthPolicies, repo.GrowthPolicyOrder = True, lua.table(), lua.table()
ledger = g._ResourceLedgerCatalogLogic
items = {r["itemId"]: {"store": r["store"]} for r in rows("ResourceLedgerData.csv") if r["enabled"] == "true"}
ledger.EntriesById = lua.table_from(items, recursive=True)
ledger.OrderedIds, ledger.IdsByStore, ledger.IsReady = lua.table_from(list(items)), lua.table(), True
policies = {r["policyKey"]: int(r["numberValue"]) for r in rows("PersistenceRuntimePolicyData.csv") if r["valueType"] == "INTEGER"}
g._PersistenceRuntimePolicyCatalogLogic.GetInteger = lambda _, key: policies[key]
skill = g._SkillGrowthRuleCatalogLogic
skill.SystemRules = lua.table_from({r["ruleId"]: float(r["numberValue"]) for r in rows("SkillSystemRuleData.csv")
    if r["enabled"] == "true" and r["numberValue"]})
skill.SlotUnlocks = lua.table_from([{"minPromotion": int(r["minPromotion"]), "slotCount": int(r["slotCount"])}
    for r in rows("SkillSlotUnlockData.csv") if r["enabled"] == "true"], recursive=True)
skill.IsReady = True
starter = rows("StarterRosterData.csv")[0]
g.starter = lua.table_from(starter)

lua.execute("""
app, pending, resources, inventory, characters = _FacilityJobApplicationLogic, _PendingJobComponent,
    _PlayerResourceComponent, _PlayerInventoryComponent, _CharacterDataComponent
coordinator = {WriteInProgress = false, MarkDomainDirty = function() end}
manager = {LoadComplete = true, LoadSucceeded = true, MarkDomainsDirty = function() end,
    BuildClientSnapshotJson = function() return "{}" end}
components = {["script.PendingJobComponent"] = pending, ["script.PlayerResourceComponent"] = resources,
    ["script.PlayerInventoryComponent"] = inventory, ["script.CharacterDataComponent"] = characters,
    ["script.PlayerDBManagerComponent"] = manager, ["script.PlayerSaveCoordinatorComponent"] = coordinator}
owner = {GetComponent = function(self, name) return components[name] end}
for _, component in pairs(components) do component.Entity = owner end
function payloads()
    return {PendingJobs = pending.PayloadJson, Resources = resources.PayloadJson,
        Inventory = inventory.PayloadJson, Characters = characters.PayloadJson}
end
function manager:SaveDomainsAtomicAndWait(keys, reason)
    local selected = {}
    for _, key in ipairs(keys) do selected[key] = true end
    for key, value in pairs(payloads()) do
        if value ~= saved[key] then assert(selected[key], key .. " omitted from commit") end
    end
    for _, key in ipairs(keys) do saved[key] = payloads()[key] end
    commits = commits + 1
    return true
end
function observe(label)
    local state = pending:GetData().lifecycle
    local data = resources:GetData()
    local jobs = {}
    for id, job in pairs(state.jobs) do if id ~= "schemaVersion" then
        jobs[id] = {state = job.state, slot = job.scoutSlotIndex, cost = job.costSnapshot}
    end end
    return {label = label, sequence = state.nextSequence, jobs = jobs, tickets = data.wallet.scout_ticket,
        startReceipt = state.appliedOps["start-original"] == true,
        costReceipt = data.appliedOps["lifecycle-cost:start-original:wallet"] == true,
        commits = commits}
end
function runCase(mutationCount, actionId, tickets)
    DateTime.UtcNow.Elapsed = 100000
    local state = _FacilityStatePolicyLogic:CreateState()
    state.facilities.scout = 4
    assert(_CharacterProgressionRepositoryLogic:GetLifecycleFacility(4).slots == 2)
    state.instructors.INSTRUCTOR_1 = {instructorId = "INSTRUCTOR_1", assignedCharacterId = "",
        tendency = "BALANCED", tendencyResolved = true}
    pending:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1,
        jobs = {schemaVersion = 1}, lifecycle = state}))
    resources:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, gold = 0,
        wallet = {schemaVersion = 1, scout_ticket = tickets}, appliedOps = {schemaVersion = 1}}))
    inventory:Hydrate(_HttpService:JSONEncode({schemaVersion = 1, dataVersion = 1, items = {}}))
    characters:Hydrate(_HttpService:JSONEncode({schemaVersion = 2, dataVersion = 1, characters = {
        {characterId = starter.characterId, templateId = starter.templateId, uniqueSkillId = starter.uniqueSkillId,
            potential = 0, promotion = 0, instructorId = "", retired = false}
    }}))
    saved, commits = payloads(), 0
    local first = app:StartLifecycleJob(owner, "SCOUT", "1", "start-original")
    assert(first.ok, first.code)
    assert(resources:GetData().wallet.scout_ticket == tickets - 1)
    local initial = observe("after-first")
    local resourceBytes = resources.PayloadJson
    local evictedAt = 0
    for index = 1, mutationCount do
        local id = string.format("instructor-%03d", index)
        local result
        if index % 2 == 1 then
            result = app:AssignInstructor(owner, "INSTRUCTOR_1", starter.characterId, id)
        else
            result = app:UnassignInstructor(owner, starter.characterId, id)
        end
        assert(result.ok, tostring(index) .. ":" .. tostring(result.code))
        assert(resources.PayloadJson == resourceBytes, "instructor mutation changed Resources")
        if evictedAt == 0 and pending:GetData().lifecycle.appliedOps["start-original"] == nil then evictedAt = index end
    end
    local before = observe("before-retry")
    local replay = app:StartLifecycleJob(owner, "SCOUT", "2", actionId)
    local after = observe("after-retry")
    for key, value in pairs(payloads()) do assert(saved[key] == value, key .. " differs from saved port") end
    return {mutationCount = mutationCount, actionId = actionId, initialTickets = tickets,
        firstEvictedAt = evictedAt, beforeMutations = initial, beforeRetry = before, afterRetry = after,
        result = {ok = replay.ok, code = replay.code, mutated = replay.mutated, saveOk = replay.saveOk}}
end
""")
cases = [(0, "start-original", 3), (64, "start-original", 3), (65, "start-original", 3),
         (65, "start-new-action", 3), (65, "start-original", 1)]
outputs = [json.loads(g._HttpService.JSONEncode(g._HttpService, g.runCase(*case))) for case in cases]
assert not list(g.security_error_logs.values())
source_paths = set(csv_inputs)
source_paths.add(Path(__file__).resolve())
source_paths.add(ROOT / "tools/msw/mlua_test_harness.py")
for name in h.classes:
    source_paths.update((ROOT / "RootDesk/MyDesk").rglob(name + ".mlua"))
report = {"issue_id": "LIFECYCLE-START-RETAINED-RETRY-20260913", "followup": "EVICTED_START_RECEIPT",
    "captured_utc": datetime.now(timezone.utc).isoformat(), "inputs": cases, "outputs": outputs,
    "authored": "Application Start/Assign/Unassign, Pending/Support, Facility jobs/instructor policies, actual Character normalization, ResourceLedger/Resources and UoW",
    "ports": ["Python JSON/entity/readiness", "catalog fields hydrated from CSV for the invoked getters",
        "fixed server clock; snapshot returns {}", "atomic storage success plus participant-checked durable map"],
    "limits": ["Not Maker/native/RPC", "starts from a valid existing instructor and active starter character",
        "does not create the instructor through retirement", "no actual scout claim/reward generation",
        "no game changes in this probe; inputs do not inject or delete receipts"],
    "lua_errors": [], "sources": {str(p.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(source_paths)}}
encoded = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
if args.output is None:
    print(encoded, end="")
else:
    # Exclusive creation also protects against a file appearing after argument validation.
    with args.output.open("x", encoding="utf-8", newline="\n") as output_file:
        output_file.write(encoded)
    print(json.dumps({"path": str(args.output), "sha256": hashlib.sha256(args.output.read_bytes()).hexdigest(),
        "cases": outputs, "source_count": len(report["sources"]), "lua_errors": []}, ensure_ascii=True))
