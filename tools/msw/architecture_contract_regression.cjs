"use strict";

// Guards the repaired boundaries against future call sites, including literal component lookups.
const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { extractDependencies, stripMluaForScan, collectMethodBlocks } = require("./lib/audit_mlua_extract.cjs");
const { loadClassRoles, loadSupportContracts, loadRoleDependencies } = require("./lib/audit_roles.cjs");
const root = path.resolve(__dirname, "../..");
const files = [];
function walk(dir) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) walk(file);
    else if (file.endsWith(".mlua")) files.push(file);
  }
}
walk(path.join(root, "RootDesk/MyDesk"));
const scripts = new Map(files.map(file => {
  const source = fs.readFileSync(file, "utf8");
  return [path.basename(file, ".mlua"), { source, stripped: stripMluaForScan(source) }];
}));
const failures = [];
const check = (ok, reason) => { if (!ok) failures.push(reason); };
const names = new Set(scripts.keys());
const graph = new Map([...scripts].map(([name, entry]) => [name, extractDependencies(entry.source, name, names)]));
const roles = loadClassRoles();
const contracts = loadSupportContracts();
const permissions = loadRoleDependencies();
for (const name of names) {
  check(roles.map.has(name), `ROLE_UNREGISTERED:${name}`);
  if (roles.map.get(name) !== "SUPPORT") continue;
  const role = contracts.map.get(name);
  check(role && role !== "SUPPORT" && role !== "FIXTURE" && permissions.map.get(role) instanceof Set,
    `SUPPORT_CONTRACT_INVALID:${name}`);
}
check(permissions.map.get("SUPPORT")?.size === 0, "SUPPORT_WILDCARD");

// Server capability wiring includes policy completion -> targeted Client RPC.
// This responsibility belongs only to the startup root; it grants no reverse edge.
check([...roles.map].filter(([, role]) => role === "SERVER_COMPOSITION").map(([name]) => name).join(",")
  === "ServerApplicationCompositionLogic", "SERVER_COMPOSITION_OWNER");
const serverCapabilities = permissions.map.get("SERVER_COMPOSITION");
check(serverCapabilities instanceof Set && [...serverCapabilities].sort().join("|")
  === ["UTIL", "CATALOG", "APPLICATION", "BRIDGE", "POLICY", "PRESENTATION", "STORAGE", "COMPONENT"].sort().join("|"),
  "SERVER_COMPOSITION_CAPABILITIES");
// These added capabilities wire authenticated counters and market badge snapshots; they do not
// allow this startup root to reach arbitrary account/storage components.
for (const dependency of graph.get("ServerApplicationCompositionLogic") || []) {
  const role = roles.map.get(dependency) === "SUPPORT" ? contracts.map.get(dependency) : roles.map.get(dependency);
  if (role === "STORAGE") check(dependency === "ResilienceReportLogic", `SERVER_COMPOSITION_STORAGE_BOUNDARY:${dependency}`);
  if (role === "COMPONENT") check(["GameRequestBridgeComponent", "NotificationBadgeProjectionLogic"].includes(dependency), `SERVER_COMPOSITION_COMPONENT_BOUNDARY:${dependency}`);
}
for (const [name, dependencies] of graph) {
  check(!dependencies.has("ServerApplicationCompositionLogic"), `SERVER_COMPOSITION_BACK_REFERENCE:${name}`);
}

let payloadOwners = 0;
for (const [name, entry] of scripts) {
  if (roles.map.get(name) === "FIXTURE") continue;
  const hasPayload = /property\s+string\s+PayloadJson\b/.test(entry.stripped)
    && /property\s+string\s+CachedJson\b/.test(entry.stripped);
  if (hasPayload) {
    payloadOwners += 1;
    for (const method of ["RestorePayload", "ReplaceData", "CreateWorkingCopy"]) {
      check(collectMethodBlocks(entry.stripped).some(block => block.name === method), `PAYLOAD_API:${name}:${method}`);
    }
  }
  const lines = entry.stripped.split(/\r?\n/);
  const rawLines = entry.source.split(/\r?\n/);
  for (const block of collectMethodBlocks(entry.stripped)) {
    const body = lines.slice(block.bodyStart, block.end + 1).join("\n");
    const rawBody = rawLines.slice(block.bodyStart, block.end + 1).join("\n");
    const events = new Set([...body.matchAll(/local\s+(\w+)\s*=\s*UIPresentationEvent\s*\(/g)].map(x => x[1]));
    // Fixtures may model writes; production writers must go through the owning aggregate.
    for (const write of body.matchAll(/\b([A-Za-z_][\w.]*)\.PayloadJson\s*=(?!=)/g)) {
      // Loading an opaque rejected source cannot call the gameplay RestorePayload
      // guard (which must reject mutations while isolated). Permit only the owner's
      // typed ServerOnly load entry and its exact unmodified input assignment.
      const hydrate = hasPayload && write[1] === "self" && block.name === "Hydrate"
        && block.params.trim() === "string payloadJson"
        && /@ExecSpace\("ServerOnly"\)\s*$/.test(rawLines.slice(0, block.declarationLine - 1).join("\n"))
        && /^self\.PayloadJson\s*=\s*payloadJson\s+or\s+""\s*$/.test(rawBody.slice(write.index).split("\n")[0]);
      check(events.has(write[1]) || (hasPayload && write[1] === "self" && block.name === "RestorePayload") || hydrate,
        `PAYLOAD_WRITE_BYPASSES_OWNER:${name}:${block.name}`);
    }
  }
}
check(payloadOwners === 13, `PAYLOAD_OWNER_COUNT:${payloadOwners}`);
const uow = scripts.get("PersistenceUnitOfWorkLogic").source;
check(uow.includes(":SaveDomainsAtomicAndWait(keys, reason)"), "UOW_ATOMIC_PORT_MISSING");
check(!/commitOptions\.(?:atomic|saveAll)|:SaveAllAndWait\(|:SaveDomainsAndWait\(/.test(uow), "UOW_OPTIONAL_ATOMICITY");

const registrations = scripts.get("UIScreenCoordinatorLogic").source;
const registered = new Set([...registrations.matchAll(/_UIScreenRegistryLogic:Register\("([A-Z_]+)"/g)].map(x => x[1]));
check(registered.has("BASE") && registered.has("MAGIC_ENGRAVING"), "SCREEN_LIFECYCLE_MISSING");
for (const [name, { source }] of scripts) {
  for (const call of source.matchAll(/_UIScreenStateLogic:OpenExclusive\("([A-Z_]+)"/g)) {
    check(registered.has(call[1]), `SCREEN_WITHOUT_LIFECYCLE:${name}:${call[1]}`);
  }
}

for (const [caller, callee] of [
  ["EndgameApplicationLogic", "GameRequestBridgeSupportLogic"],
  ["EndgameApplicationSupportLogic", "GameRequestBridgeSupportLogic"],
  ["PlayerBootstrapLogic", "GameRequestBridgeSupportLogic"],
  ["ExpeditionMaintenanceGridPresenterLogic", "ExpeditionMaintenanceUILogic"],
  ["LeagueSettlementFlowLogic", "LeagueMatchSettlementUILogic"],
  ["LeagueSettlementFlowLogic", "LeagueStandingsTransitionUILogic"],
  ["PlacementCombatPresenterLogic", "ExpeditionCombatSessionOrchestratorLogic"],
  ["UIPresentationMotionLogic", "UIScreenStateLogic"],
  ["UIScreenStateLogic", "UIScreenCoordinatorLogic"],
  ["ExplorationRunQueryLogic", "PlayerRunStateSupportLogic"],
  ["DungeonExplorationRulesLogic", "ExplorationFrozenLayoutSupportLogic"],
  ["ManualExplorationPartyDomainLogic", "ManualExplorationBossDomainLogic"],
]) check(!graph.get(caller)?.has(callee), `BOUNDARY_BACK_REFERENCE:${caller}->${callee}`);

for (const name of ["AccountInitializationLogic", "AccountMigrationLogic", "AccountLoginHookRegistryLogic"]) {
  check(!/_DataStorageService|_StoragePortLogic|_PersistenceStoragePortLogic/.test(scripts.get(name).stripped), `ACCOUNT_RAW_STORAGE:${name}`);
}
check(![...graph.get("AccountLoginHookRegistryLogic")].some(name => roles.map.get(name) === "APPLICATION"), "LOGIN_REGISTRY_APPLICATION_BACK_REFERENCE");
check([...graph.get("PlayerDBManagerComponent")].filter(name => roles.map.get(name) === "APPLICATION")
  .every(name => ["AccountInitializationLogic", "AccountMigrationLogic"].includes(name)), "DB_LOGIN_BUSINESS_DEPENDENCY");
try {
  const inventory = JSON.parse(execFileSync(process.execPath,
    [path.join(__dirname, "inventory/architecture_inventory.cjs"), "--summary"], {encoding:"utf8"}));
  check(inventory.classCount === scripts.size, `INVENTORY_MISSING_SCRIPTS:${inventory.classCount}:${scripts.size}`);
  execFileSync(process.execPath, ["--test", path.join(__dirname, "tests/tooling/architecture_extract.test.cjs"),
    path.join(__dirname, "tests/tooling/audit_workspace.test.cjs")], { encoding: "utf8" });
} catch (error) {
  failures.push(`EXTRACTOR_TESTS:${error.stdout || error.message}`);
}
console.log(JSON.stringify({ ok: failures.length === 0, scripts: scripts.size, payloadOwners,
  registeredScreens: registered.size, supportContracts: contracts.map.size, failures }, null, 2));
process.exitCode = failures.length ? 1 : 0;
