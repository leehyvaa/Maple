"use strict";

const fs = require("node:fs");
const path = require("node:path");
const {
  stripMluaForScan,
  countSelfInjectionParam,
  countSelfInjectionWrites,
  scanMethodLineBudgets,
  countHotPathCatalogLookupsDetail,
  countSilentValidationBails,
  extractPublishedTopics,
  extractSubscribedTopics,
  countUiEntities,
} = require("./audit_mlua_extract.cjs");
const { loadClassRoles, roleOf } = require("./audit_roles.cjs");
const { runDatasetParamAudit } = require("./audit_dataset_params.cjs");

function readAuditBudgets(baselinePath) {
  if (!fs.existsSync(baselinePath)) return {};
  let raw = {};
  try { raw = JSON.parse(fs.readFileSync(baselinePath, "utf8")); } catch { return {}; }
  return { ...raw, ...(raw.budgets || {}) };
}

function parseTopicRegistry(root) {
  const file = path.join(root, "tools", "msw", "presentation_topics.csv");
  if (!fs.existsSync(file)) return new Set();
  const topics = new Set();
  for (const line of fs.readFileSync(file, "utf8").split(/\r?\n/).slice(1)) {
    const topic = line.split(",")[0] || "";
    if (topic) topics.add(topic);
  }
  return topics;
}

function runPhase0Audit({ root, mlua, ui, classes }) {
  const failures = [];
  const warnings = [];
  const registry = loadClassRoles();
  // role_folders.csv is the executable copy of the role-to-folder rule in Architecture_Guide.md,
  // same pattern as role_dependencies.csv: the guide points at the CSV so they cannot drift.
  // "*" means the role has no canonical folder (SUPPORT sits next to its owner, FACADE at the
  // domain root, COMPONENT is a script type, and single-member roles stay where they are).
  // role_folder_exemptions.csv holds the per-class exceptions that the role->folder table cannot
  // express: a domain made of a single client feature (Tutorial / Help), a domain with <=3 files
  // that stays flat (Effects), and classes whose folder matches their NAME while only the declared
  // role disagrees - those are naming or role problems, and moving the file to chase the metric
  // would undo a deliberate earlier decision. Same shape as package_adoption_manifest exemptions.
  // Shared/ is structurally outside this rule: its second-level folders are cross-domain areas
  // (Persistence / Storage / Audio / Presentation), not role layers. Exclude the path class once
  // here instead of growing one per-class exemption row for every new Shared implementation.
  const sharedRoot = path.join(root, "RootDesk", "MyDesk", "Shared");
  const roleFolderExemptions = new Set();
  const exemptionsPath = path.join(root, "tools", "msw", "role_folder_exemptions.csv");
  if (fs.existsSync(exemptionsPath)) {
    const lines = fs.readFileSync(exemptionsPath, "utf8").replace(/^\ufeff/, "")
      .split(/\r?\n/).filter((line) => line.trim() !== "");
    for (let index = 1; index < lines.length; index += 1) {
      const className = (lines[index].split(",")[0] || "").trim();
      if (className) roleFolderExemptions.add(className);
    }
  }
  const roleFolders = new Map();
  const roleFoldersPath = path.join(root, "tools", "msw", "role_folders.csv");
  if (fs.existsSync(roleFoldersPath)) {
    const lines = fs.readFileSync(roleFoldersPath, "utf8").replace(/^\ufeff/, "")
      .split(/\r?\n/).filter((line) => line.trim() !== "");
    const header = lines[0].split(",");
    const roleIndex = header.indexOf("role");
    const foldersIndex = header.indexOf("allowedFolders");
    for (let index = 1; index < lines.length; index += 1) {
      const cells = lines[index].split(",");
      const role = (cells[roleIndex] || "").trim();
      if (!role) continue;
      const folders = (cells[foldersIndex] || "").trim();
      roleFolders.set(role, folders === "*" ? null
        : new Set(folders.split("|").map((value) => value.trim()).filter(Boolean)));
    }
  }
  const baselinePath = path.join(root, "tools", "msw", "audit_baseline.json");
  // audit_baseline.json separates `budgets` (targets - never raised to pass the gate) from
  // `observed` (a factual snapshot that IS re-recorded). Only budgets are enforced, so only budgets
  // are flattened into the lookup. The flat spread keeps pre-split files readable.
  const baseline = readAuditBudgets(baselinePath);
  const packageManifestPath = path.join(root, "tools", "msw", "package_adoption_manifest.json");
  const packageManifest = fs.existsSync(packageManifestPath)
    ? JSON.parse(fs.readFileSync(packageManifestPath, "utf8")) : {};
  const packageMethodBudgetExemptions = new Set(
    packageManifest.auditExemptions?.methodLineBudget || [],
  );
  const datasetParamAudit = runDatasetParamAudit({ root, classes });
  failures.push(...datasetParamAudit.failures);

  let selfInjectionParamRaw = 0;
  let selfInjectionParam = 0;
  let selfInjectionWriteRaw = 0;
  let selfInjectionWrite = 0;
  let selfInjectionAnyWrite = 0;
  let hotPathCatalogLookup = 0;
  let hotPathCatalogLookupInLoopTotal = 0;
  let methodLineMax = 0;
  let methodLineOver80 = 0;
  let silentBail = 0;
  let silentDiagnostics = 0;
  let strippedEdges = 0;
  const selfInjectionEdges = new Set();
  const publishedTopics = new Set();
  const subscribedTopics = new Set();
  // topic -> publisher/subscriber class names, used to sum publish->subscribe edges into the graph.
  const topicPublishers = new Map();
  const topicSubscribers = new Map();
  const classSet = new Set(classes.keys());

  for (const [name, entry] of classes) {
    const stripped = stripMluaForScan(entry.text);
    const role = roleOf(name, registry);
    selfInjectionParamRaw += countSelfInjectionParam(stripped, { className: name });
    selfInjectionParam += countSelfInjectionParam(stripped, {
      className: name,
      excludedKeys: datasetParamAudit.excludedKeys,
    });
    selfInjectionWriteRaw += countSelfInjectionWrites(stripped);
    // The gated write metric intentionally covers only untyped object parameters. Typed facades
    // and table aggregates are canonical R-2 shapes; keep the all-parameter count as a raw metric.
    selfInjectionWrite += countSelfInjectionWrites(stripped, true, {
      className: name,
      excludedKeys: datasetParamAudit.excludedKeys,
    });
    selfInjectionAnyWrite += countSelfInjectionWrites(stripped, true, {
      className: name,
      excludedKeys: datasetParamAudit.excludedKeys,
    });
    // Gated number = hoistable only; the raw in-loop total stays visible so the step 19 metric
    // correction cannot be mistaken for the debt disappearing.
    const catalogLookups = countHotPathCatalogLookupsDetail(stripped);
    hotPathCatalogLookup += catalogLookups.hoistable;
    hotPathCatalogLookupInLoopTotal += catalogLookups.total;
    for (const topic of extractPublishedTopics(entry.text)) {
      publishedTopics.add(topic);
      if (!topicPublishers.has(topic)) topicPublishers.set(topic, new Set());
      topicPublishers.get(topic).add(name);
    }
    for (const topic of extractSubscribedTopics(entry.text)) {
      subscribedTopics.add(topic);
      if (!topicSubscribers.has(topic)) topicSubscribers.set(topic, new Set());
      topicSubscribers.get(topic).add(name);
    }
    for (const edge of require("./audit_mlua_extract.cjs").extractSelfInjectionSupportEdges(stripped, name, classSet)) {
      selfInjectionEdges.add(edge);
    }
    const bailStats = countSilentValidationBails(entry.text, role);
    silentBail += bailStats.bail;
    silentDiagnostics += bailStats.diagnostics;
    for (const method of scanMethodLineBudgets(entry.text)) {
      if (method.lines > methodLineMax) methodLineMax = method.lines;
      const methodHardLimit = baseline.methodLineBudgetFailThreshold;
      const packageMethodKey = `${name}:${method.name}`;
      if (methodHardLimit != null && method.lines > methodHardLimit
        && !packageMethodBudgetExemptions.has(packageMethodKey)) {
        failures.push(`METHOD_LINE_BUDGET:${name}:${method.name}:lines=${method.lines}`);
      } else if (method.lines > 80) {
        methodLineOver80 += 1;
        warnings.push(`METHOD_LINE_BUDGET:${name}:${method.name}:lines=${method.lines}`);
      }
    }
    if (registry.loaded && !registry.map.has(name)) failures.push(`ROLE_UNREGISTERED:${name}`);
    const relativeToShared = path.relative(sharedRoot, entry.file);
    const isSharedImplementation = relativeToShared !== ""
      && !relativeToShared.startsWith(`..${path.sep}`)
      && relativeToShared !== ".."
      && !path.isAbsolute(relativeToShared);
    if (registry.loaded && roleFolders.size > 0 && registry.map.has(name)
      && !isSharedImplementation && !roleFolderExemptions.has(name)) {
      // Promoted to failure on 2026-08-28 only after the list reached 0 (28 P2-3 steps a-d).
      // Same discipline as ROLE_DEPENDENCY: never promote while the list is non-empty, because the
      // leftovers are the ones that cannot be fixed by moving a file, and they become dead debt.
      const declaredRole = registry.map.get(name);
      const allowedFolders = roleFolders.get(declaredRole);
      if (allowedFolders != null) {
        const actualLeaf = path.basename(path.dirname(entry.file));
        if (!allowedFolders.has(actualLeaf)) {
          failures.push(`ROLE_FOLDER_MISMATCH:${name}:role=${declaredRole}:folder=${actualLeaf}`);
        }
      }
    }
    if (registry.loaded && registry.owners.has(name)) {
      const declaredOwner = registry.owners.get(name);
      const actualOwner = path.relative(root, path.dirname(entry.file)).replaceAll("\\", "/");
      if (declaredOwner !== actualOwner) {
        failures.push(`ROLE_OWNER_STALE:${name}:declared=${declaredOwner}:actual=${actualOwner}`);
      }
    }
    if (/UILogic$/.test(name) && !/\bmethod\s+void\s+ResetSession\s*\(/.test(entry.text)) {
      failures.push(`UI_SESSION_RESET_MISSING:${name}`);
    }
    if (/\bSetTimerRepeat\(/.test(entry.text)) {
      const timerProps = [...entry.text.matchAll(/property\s+\w*TimerId\b/g)];
      for (const match of timerProps) {
        if (!entry.text.includes("ClearTimer")) warnings.push(`TIMER_PROPERTY_LEAK:${name}:${match[0]}`);
      }
    }
  }

  for (const [name, entry] of classes) {
    const stripped = stripMluaForScan(entry.text);
    const deps = require("./audit_mlua_extract.cjs").extractDependencies(entry.text, name, classSet);
    strippedEdges += deps.size;
    if (classes.has(entry.parent) && entry.parent !== name) strippedEdges += 1;
  }

  const topicRegistry = parseTopicRegistry(root);
  for (const topic of publishedTopics) {
    if (!topicRegistry.has(topic)) failures.push(`TOPIC_UNREGISTERED:${topic}`);
  }
  for (const topic of subscribedTopics) {
    if (!topicRegistry.has(topic)) failures.push(`TOPIC_UNREGISTERED:${topic}`);
  }
  // Both directions are checked now. While publisher and subscriber topics shared one set, a
  // registered topic always looked published and TOPIC_ORPHAN was structurally unable to fire.
  for (const topic of topicRegistry) {
    if (!publishedTopics.has(topic)) warnings.push(`TOPIC_NO_PUBLISHER:${topic}`);
    if (!subscribedTopics.has(topic)) warnings.push(`TOPIC_ORPHAN:${topic}`);
  }

  if (silentBail > silentDiagnostics) {
    warnings.push(`SILENT_VALIDATION_BAIL:gap=${silentBail - silentDiagnostics}:bail=${silentBail}:logs=${silentDiagnostics}`);
  }

  let uiEntityMax = 0;
  let manualExplorationUiEntities = 0;
  const uiEntityMaxLimit = baseline.uiEntityMax;
  const manualExplorationUiEntitiesLimit = baseline.manualExplorationUiEntities;
  const canonicalUiRegistry = JSON.parse(fs.readFileSync(
    path.join(root, "tools", "msw", "builders", "canonical_ui_registry.json"), "utf8"));
  const referenceOnlyUi = new Set(canonicalUiRegistry.referenceOnlyUi || []);
  for (const file of ui) {
    const fileName = path.basename(file);
    if (referenceOnlyUi.has(fileName)) continue;
    const count = countUiEntities(file);
    if (count > uiEntityMax) uiEntityMax = count;
    if (fileName === "ManualExplorationUI.ui") {
      manualExplorationUiEntities = count;
      if (manualExplorationUiEntitiesLimit != null && count > manualExplorationUiEntitiesLimit) {
        failures.push(
          `UI_STATIC_SLOT_BUDGET:${fileName}:entities=${count}:limit=${manualExplorationUiEntitiesLimit}`,
        );
      }
    }
    if (uiEntityMaxLimit != null && count > uiEntityMaxLimit) {
      failures.push(`UI_ENTITY_MAX_BUDGET:${fileName}:entities=${count}:limit=${uiEntityMaxLimit}`);
    }
  }

  const orphanCodeblocks = [];
  const rootDesk = path.join(root, "RootDesk");
  const walkCodeblocks = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const target = path.join(dir, entry.name);
      if (entry.isDirectory()) walkCodeblocks(target);
      else if (entry.name.endsWith(".codeblock") && !target.startsWith(rootDesk)) orphanCodeblocks.push(target);
    }
  };
  walkCodeblocks(root);
  for (const file of orphanCodeblocks) {
    failures.push(`ORPHAN_CODEBLOCK_OUTSIDE_ROOTDESK:${path.relative(root, file)}`);
  }

  const roleCounts = {};
  for (const name of classes.keys()) {
    const role = roleOf(name, registry);
    roleCounts[role] = (roleCounts[role] || 0) + 1;
  }

  // F5-2 third bullet: a publish -> subscribe pair is a real runtime dependency that carries no
  // class token, so the token graph cannot see it. Emit those edges for the caller to sum in.
  const topicEdges = new Set();
  for (const [topic, publishers] of topicPublishers) {
    for (const publisher of publishers) {
      for (const subscriber of topicSubscribers.get(topic) || []) {
        if (publisher !== subscriber) topicEdges.add(`${publisher}->${subscriber}`);
      }
    }
  }

  const metrics = {
    edgeCountStripped: strippedEdges,
    selfInjectionParamRaw,
    selfInjectionParam,
    selfInjectionWriteRaw,
    selfInjectionWrite,
    selfInjectionAnyWrite,
    datasetParamAllowlist: datasetParamAudit.allowlistCount,
    selfInjectionSupportEdges: selfInjectionEdges.size,
    methodLineBudgetMax: methodLineMax,
    methodLineBudgetOver80: methodLineOver80,
    silentValidationBail: silentBail,
    silentValidationDiagnostics: silentDiagnostics,
    hotPathCatalogLookup,
    hotPathCatalogLookupInLoopTotal,
    roleCounts,
    facadeOrServiceRoleCount: roleCounts.FACADE_OR_SERVICE || 0,
    publishedTopicCount: publishedTopics.size,
    subscribedTopicCount: subscribedTopics.size,
    topicEdgeCount: topicEdges.size,
    uiEntityMax,
    manualExplorationUiEntities,
  };

  const selfInjectionParamMax = baseline.selfInjectionParamMax;
  if (selfInjectionParamMax != null && selfInjectionParam > selfInjectionParamMax) {
    failures.push(`SELF_INJECTION_PARAM_BUDGET:${selfInjectionParam}:limit=${selfInjectionParamMax}`);
  }
  const selfInjectionWriteMax = baseline.selfInjectionWriteMax;
  if (selfInjectionWriteMax != null && selfInjectionWrite > selfInjectionWriteMax) {
    failures.push(`SELF_INJECTION_WRITE_BUDGET:${selfInjectionWrite}:limit=${selfInjectionWriteMax}`);
  }
  const selfInjectionAnyWriteMax = baseline.selfInjectionAnyWriteMax;
  if (selfInjectionAnyWriteMax != null && selfInjectionAnyWrite > selfInjectionAnyWriteMax) {
    failures.push(`SELF_INJECTION_ANY_WRITE_BUDGET:${selfInjectionAnyWrite}:limit=${selfInjectionAnyWriteMax}`);
  }
  const hotPathCatalogLookupMax = baseline.hotPathCatalogLookupMax;
  if (hotPathCatalogLookupMax != null && hotPathCatalogLookup > hotPathCatalogLookupMax) {
    failures.push(`HOT_PATH_CATALOG_LOOKUP_BUDGET:${hotPathCatalogLookup}:limit=${hotPathCatalogLookupMax}`);
  }
  const silentValidationBailGap = silentBail - silentDiagnostics;
  const silentValidationBailGapMax = baseline.silentValidationBailGapMax;
  if (silentValidationBailGapMax != null && silentValidationBailGap > silentValidationBailGapMax) {
    failures.push(`SILENT_VALIDATION_BAIL_BUDGET:${silentValidationBailGap}:limit=${silentValidationBailGapMax}`);
  }

  if (baseline.tuningNumberCandidatesExFixture !== undefined) {
    // filled by audit_release after hardcode_inventory hook
  }

  return {
    failures,
    warnings,
    metrics,
    registryLoaded: registry.loaded,
    // Edge sets the token graph misses. audit_release sums them into an augmented graph.
    topicEdges,
    selfInjectionEdges,
  };
}

module.exports = { runPhase0Audit };
