"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..", "..", "..");
const rolesPath = path.join(root, "tools", "msw", "class_roles.csv");

function inferRoleFromName(name) {
  if (/UILogic$/.test(name)) return "UI";
  if (/SupportLogic$/.test(name)) return "SUPPORT";

  if (/CatalogLogic$/.test(name)) return "CATALOG";
  if (/RepositoryLogic$/.test(name)) return "REPOSITORY";
  if (/RegistryLogic$/.test(name)) return "REGISTRY";
  if (/StorageLogic$/.test(name)) return "STORAGE";

  if (/^UIPresentation/.test(name) && !/UILogic$/.test(name)) return "UISHELL";
  if (/^UIScreen/.test(name)) return "UISHELL";

  if (/BridgeComponent$/.test(name)) return "BRIDGE";
  if (/Bridge/.test(name) && /Logic$/.test(name)) return "BRIDGE";
  if (/Codec/.test(name) && /Logic$/.test(name)) return "CODEC";
  if (/CodeLogic$/.test(name)) return "CODEC";

  if (/ParseLogic$/.test(name)) return "LOADER";

  if (/Outbox/.test(name) && /Logic$/.test(name)) return "STORAGE";
  if (/RetentionLogic$/.test(name)) return "STORAGE";
  if (/UnitOfWorkLogic$/.test(name)) return "STORAGE";

  if (/ApplicationLogic$/.test(name)) return "APPLICATION";
  if (/CommandLogic$/.test(name)) return "APPLICATION";
  if (/BootstrapLogic$/.test(name)) return "APPLICATION";

  if (/DomainLogic$/.test(name)) return "DOMAIN";

  if (/(?:PolicyLogic|RulesLogic|DecisionLogic|FormulaLogic)$/.test(name)) return "POLICY";

  if (/(?:Orchestrator|Director|Controller|FSM)Logic$/.test(name)) return "PRESENTATION";
  if (/ProjectorLogic$|PresenterLogic$/.test(name)) return "PRESENTATION";
  if (/PresentationLogic$/.test(name)) return "PRESENTATION";
  if (/(?:Portrait|UnitView|Metrics|DisplaySettings|EffectPlayer|UnitConversion|GrowthQueue|View)Logic$/.test(name)) {
    return "PRESENTATION";
  }

  if (/LoaderLogic$/.test(name)) return "LOADER";
  if (/Fixture/.test(name) && /Logic$/.test(name)) return "FIXTURE";
  if (/ValidatorLogic$/.test(name)) return "VALIDATOR";
  if (/ReadinessLogic$/.test(name)) return "VALIDATOR";

  if (/^(?:DiagnosticLog|CoreSchema|DeterministicRandom|FixedPointMath|ValidationResult|MasterDataValue|AutoExplorationPartyIdentity|ExplorationRunVersion|StorageRetryBackoff)Logic$/.test(name)) {
    return "UTIL";
  }

  if (/DataComponent$/.test(name)) return "AGGREGATE";
  if (/Component$/.test(name)) return "COMPONENT";

  if (/^HeadlessCombat/.test(name) && /Logic$/.test(name)) return "DOMAIN";
  if (/^AutoExploration(?:Combat|Encounter|Pathfinding|Simulation|Trace)Logic$/.test(name)) return "DOMAIN";
  if (/^(?:AsyncSnapshot|DungeonEvent|DungeonResultReport|ExplorationRunQuery|CombatCollider|AvatarEquipmentAppearance|GrowthChoice)Logic$/.test(name)) {
    return "DOMAIN";
  }

  if (/^(?:Alliance|AutoExploration|ChampionsLeague|Facility|Growth|ManualExploration|CommerceEntitlement|Settlement|TransferMarket)Logic$/.test(name)) {
    return "FACADE";
  }

  if (name === "CharacterMetaLogic") return "SUPPORT";

  return "FACADE_OR_SERVICE";
}

function parseRolesCsv(text) {
  const roles = new Map();
  const owners = new Map();
  const lines = text.replace(/^\ufeff/, "").split(/\r?\n/).filter((line) => line.trim() !== "");
  if (lines.length < 2) return { roles, owners };
  const header = lines[0].split(",");
  const nameIndex = header.indexOf("className");
  const roleIndex = header.indexOf("role");
  const ownerIndex = header.indexOf("owner");
  for (let index = 1; index < lines.length; index += 1) {
    const cells = lines[index].split(",");
    const className = cells[nameIndex] || "";
    if (!className) continue;
    roles.set(className, cells[roleIndex] || "");
    // The owner column is the declared folder. Nothing used to read it, so folder moves
    // rotted it silently; ROLE_OWNER_STALE in audit_phase0 now compares it to reality.
    if (ownerIndex >= 0) owners.set(className, cells[ownerIndex] || "");
  }
  return { roles, owners };
}

// The role dependency table is the executable copy of Architecture_Guide.md section 4.
// It lives in CSV rather than in code so the guide and the gate cannot drift apart:
// the guide points at this file instead of restating the allowances.
const roleDependenciesPath = path.join(root, "tools", "msw", "role_dependencies.csv");

function loadRoleDependencies() {
  if (!fs.existsSync(roleDependenciesPath)) {
    return { map: new Map(), path: roleDependenciesPath, loaded: false };
  }
  const map = new Map();
  const lines = fs.readFileSync(roleDependenciesPath, "utf8").replace(/^\ufeff/, "")
    .split(/\r?\n/).filter((line) => line.trim() !== "");
  const header = lines[0].split(",");
  const roleIndex = header.indexOf("role");
  const allowedIndex = header.indexOf("allowedRoles");
  for (let index = 1; index < lines.length; index += 1) {
    const cells = lines[index].split(",");
    const role = (cells[roleIndex] || "").trim();
    if (!role) continue;
    const allowed = (cells[allowedIndex] || "").trim();
    // "*" means every role, used for FIXTURE and for the dissolved fallback bucket.
    map.set(role, allowed === "*" ? null : new Set(allowed.split("|").map((v) => v.trim()).filter(Boolean)));
  }
  return { map, path: roleDependenciesPath, loaded: true };
}

function loadClassRoles() {
  if (!fs.existsSync(rolesPath)) {
    return { map: new Map(), owners: new Map(), path: rolesPath, loaded: false };
  }
  const { roles, owners } = parseRolesCsv(fs.readFileSync(rolesPath, "utf8"));
  return { map: roles, owners, path: rolesPath, loaded: true };
}

function roleOf(name, registry) {
  if (registry?.loaded && registry.map.has(name)) return registry.map.get(name);
  return inferRoleFromName(name);
}

function loadSupportContracts() {
  const file = path.join(root, "tools", "msw", "support_contracts.csv");
  const map = new Map();
  if (fs.existsSync(file)) {
    for (const line of fs.readFileSync(file, "utf8").replace(/^\ufeff/, "").split(/\r?\n/).slice(1)) {
      const [name, role] = line.split(",");
      if (name) map.set(name.trim(), (role || "").trim());
    }
  }
  return { map, path: file, loaded: fs.existsSync(file) };
}

function effectiveRoleOf(name, registry, contracts) {
  const declared = roleOf(name, registry);
  if (declared !== "SUPPORT") return declared;
  // Unknown support must use the empty SUPPORT allowance; it can never inherit wildcard access.
  return contracts?.map.get(name) || "SUPPORT";
}

module.exports = {
  inferRoleFromName,
  loadClassRoles,
  loadRoleDependencies,
  roleOf,
  effectiveRoleOf,
  loadSupportContracts,
  rolesPath,
  roleDependenciesPath,
};
