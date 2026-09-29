"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { spawnSync } = require("node:child_process");
const review = require("./incremental_review.cjs");
const rules = require("./audit_release_rules.cjs");
const { UIBuilder } = require("../builders/lib/project_ui_builder.cjs");
const { inspectUiStructure, countObservations } = require("./ui_structure_review.cjs");
const {
  stripMluaForScan, extractDependencies, extractSelfInjectionSupportEdges,
  countSelfInjectionParam, countSelfInjectionWrites, countHotPathCatalogLookupsDetail,
  countSilentValidationBails, countUiEntities,
} = require("./audit_mlua_extract.cjs");
const {
  loadClassRoles, loadRoleDependencies, loadSupportContracts, roleOf, effectiveRoleOf,
} = require("./audit_roles.cjs");
const { runDatasetParamAudit } = require("./audit_dataset_params.cjs");
const { loadLocaleCatalog, readExpectedCoreVersion } = require("./locale_catalog.cjs");
const { evaluateLocaleRoutes } = require("./locale_partition_contract.cjs");

const EXCLUDED = new Set(["METHOD_LINE_BUDGET", "CLASS_LINE_BUDGET"]);
const STATIC_RULES = Object.freeze([
  "CODE_TEXT_LITERAL","PRESENTATION_COPY_ORPHAN","ROLE_DEPENDENCY","MUTUAL_DEPENDENCY",
  "LOCALE_ROUTE_UNOWNED","RUID_LITERAL","ROLE_FOLDER_MISMATCH","CLASS_METHOD_BUDGET",
  "UI_SESSION_RESET_MISSING","UI_ENTITY_MAX_BUDGET","UI_STRUCTURE_CONTRACT","UI_EXEC_SPACE","DEPENDENCY_SCC",
  "LAYER_DIRECTION","LOCALE_ROUTE_WRONG_FILE","APPLICATION_PEER","DIRECT_DATA_STORAGE",
  "SUPPORT_CONTRACT_STALE","TUNING_CANDIDATE_REGRESSION","FACADE_BACK_REFERENCE",
  "GENERATOR_DIRECT_WRITE","DIRECT_DATA_SERVICE","RPC_AUTH","LEGACY_CONTENT_LITERAL",
  "UI_STATIC_SLOT_BUDGET","HOT_PATH_CATALOG_LOOKUP_BUDGET","SILENT_VALIDATION_BAIL_BUDGET",
  "SELF_INJECTION_ANY_WRITE_BUDGET","SELF_INJECTION_PARAM_BUDGET","SELF_INJECTION_WRITE_BUDGET",
]);
const GATE_FAILURES = new Map(rules.regressionScripts.map(row => [row[1], row[0]]));
const SUPPORTED = new Set([...STATIC_RULES, ...GATE_FAILURES.keys(), ...EXCLUDED]);

function parseArgs(args) {
  if (!args.length) return null;
  const options = { check: null, subject: null, state: null, listChecks: false, resumeBlocked: false };
  const seen = new Set();
  for (let index = 0; index < args.length; index += 1) {
    const flag = args[index];
    if (seen.has(flag)) throw new Error("Duplicate argument: " + flag);
    seen.add(flag);
    if (flag === "--list-checks") options.listChecks = true;
    else if (flag === "--resume-blocked") options.resumeBlocked = true;
    else if (flag === "--check" || flag === "--subject" || flag === "--state") {
      const value = args[++index];
      if (!value || value.startsWith("--")) throw new Error("Missing value for " + flag);
      if (flag === "--check") options.check = value;
      else if (flag === "--subject") options.subject = value;
      else options.state = value;
    } else throw new Error("Unknown incremental audit argument: " + flag);
  }
  if (options.listChecks) {
    if (seen.size !== 1) throw new Error("--list-checks accepts no other arguments");
    return options;
  }
  if (!options.check || options.subject === null || !options.state) {
    throw new Error("--check requires --subject and --state");
  }
  if (!SUPPORTED.has(options.check)) throw new Error("Unknown selected audit check: " + options.check);
  return options;
}

function walk(dir, extensions) {
  let entries = [];
  try { entries = fs.readdirSync(dir, { withFileTypes: true }); }
  catch (error) {
    if (["EPERM","EACCES","ENOENT"].includes(error?.code)) return [];
    throw error;
  }
  return entries.flatMap(entry => {
    const absolute = path.join(dir, entry.name);
    if (entry.isDirectory()) return walk(absolute, extensions);
    return extensions.some(extension => absolute.endsWith(extension)) ? [absolute] : [];
  });
}

function shaFile(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");
}

function fingerprintFiles(root, files) {
  const hash = crypto.createHash("sha256");
  for (const file of [...new Set(files)].sort()) {
    const absolute = path.isAbsolute(file) ? file : path.join(root, file);
    hash.update(path.relative(root, absolute).replaceAll("\\", "/"));
    hash.update("\0");
    hash.update(fs.existsSync(absolute) ? shaFile(absolute) : "<missing>");
    hash.update("\0");
  }
  return hash.digest("hex");
}

function relative(root, file) {
  return path.relative(root, file).replaceAll("\\", "/");
}

function allMlua(root) {
  return walk(path.join(root, "RootDesk", "MyDesk"), [".mlua"]);
}

function classIndex(root, withDependencies = false) {
  const files = allMlua(root);
  const classes = new Map();
  for (const file of files) {
    const text = fs.readFileSync(file, "utf8");
    const match = text.match(/\bscript\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_]+))?/);
    if (!match) continue;
    classes.set(match[1], { file, text, parent: match[2] || "", deps: new Set() });
  }
  if (withDependencies) {
    const names = new Set(classes.keys());
    for (const [name, entry] of classes) {
      if (classes.has(entry.parent) && entry.parent !== name) entry.deps.add(entry.parent);
      for (const dep of extractDependencies(entry.text, name, names)) entry.deps.add(dep);
    }
  }
  return { files, classes };
}

function readBudgets(root) {
  const file = path.join(root, "tools", "msw", "audit_baseline.json");
  if (!fs.existsSync(file)) return {};
  const raw = JSON.parse(fs.readFileSync(file, "utf8"));
  return { ...raw, ...(raw.budgets || {}) };
}

function parseCsv(text) {
  const rows = []; let row = [], cell = "", quoted = false;
  const source = text.charCodeAt(0) === 0xfeff ? text.slice(1) : text;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') { cell += '"'; index += 1; }
      else if (char === '"') quoted = false;
      else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") { row.push(cell); cell = ""; }
    else if (char === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (char !== "\r") cell += char;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

function normalizePathSubject(subject) { return subject.replaceAll("\\", "/"); }

function normalizeHistoricalFailure(failure) {
  const parts = failure.split(":");
  const rule = parts.shift();
  const rest = parts.join(":");
  if (!SUPPORTED.has(rule)) return null;
  if (EXCLUDED.has(rule)) return { rule, subject: rest || "<global>" };
  if (rule === "CODE_TEXT_LITERAL" || rule === "UI_EXEC_SPACE") return { rule, subject: parts[0] };
  if (rule === "PRESENTATION_COPY_ORPHAN") return { rule, subject: rest };
  if (rule === "LOCALE_ROUTE_UNOWNED" || rule === "LOCALE_ROUTE_WRONG_FILE") return { rule, subject: parts[0] };
  if (["ROLE_FOLDER_MISMATCH","CLASS_METHOD_BUDGET","UI_SESSION_RESET_MISSING",
       "DIRECT_DATA_STORAGE","SUPPORT_CONTRACT_STALE","DIRECT_DATA_SERVICE"].includes(rule)) {
    return { rule, subject: parts[0] };
  }
  if (rule === "RUID_LITERAL" || rule === "LEGACY_CONTENT_LITERAL") {
    return { rule, subject: normalizePathSubject(rest) };
  }
  if (["UI_STRUCTURE_CONTRACT", "UI_ENTITY_MAX_BUDGET", "UI_STATIC_SLOT_BUDGET"].includes(rule)) return { rule, subject: parts[0] };
  if (rule === "ROLE_DEPENDENCY") return { rule, subject: parts.slice(1).join(":") };
  if (["MUTUAL_DEPENDENCY","DEPENDENCY_SCC","LAYER_DIRECTION","APPLICATION_PEER","FACADE_BACK_REFERENCE"].includes(rule)) {
    return { rule, subject: rest };
  }
  if (rule === "GENERATOR_DIRECT_WRITE") return { rule, subject: normalizePathSubject(rest) };
  if (rule === "RPC_AUTH") return { rule, subject: rest };
  return { rule, subject: "<global>" };
}

function checkId(rule, subject) {
  return "audit_release::" + rule + "::" + subject;
}

function classFileFor(root, className) {
  return allMlua(root).find(file => path.basename(file) === className + ".mlua") || null;
}

function parseEdge(subject, separator = "->") {
  const index = subject.indexOf(separator);
  if (index < 1) throw new Error("Invalid relation subject: " + subject);
  return [subject.slice(0, index), subject.slice(index + separator.length)];
}

function currentSccs(classes) {
  let index = 0;
  const indices = new Map(), low = new Map(), stack = [], onStack = new Set(), components = [];
  const visit = name => {
    indices.set(name, index); low.set(name, index); index += 1; stack.push(name); onStack.add(name);
    for (const dep of classes.get(name)?.deps || []) {
      if (!indices.has(dep)) { visit(dep); low.set(name, Math.min(low.get(name), low.get(dep))); }
      else if (onStack.has(dep)) low.set(name, Math.min(low.get(name), indices.get(dep)));
    }
    if (low.get(name) === indices.get(name)) {
      const component = []; let member;
      do { member = stack.pop(); onStack.delete(member); component.push(member); } while (member !== name);
      if (component.length > 1) components.push(component.sort());
    }
  };
  for (const name of classes.keys()) if (!indices.has(name)) visit(name);
  return components;
}

function phase0Metric(root, rule) {
  const graph = classIndex(root, false);
  const registry = loadClassRoles();
  const datasetParam = runDatasetParamAudit({ root, classes: graph.classes });
  let value = 0, diagnostics = 0;
  for (const [name, entry] of graph.classes) {
    const stripped = stripMluaForScan(entry.text);
    if (rule === "SELF_INJECTION_PARAM_BUDGET") {
      value += countSelfInjectionParam(stripped, { className: name, excludedKeys: datasetParam.excludedKeys });
    } else if (rule === "SELF_INJECTION_WRITE_BUDGET" || rule === "SELF_INJECTION_ANY_WRITE_BUDGET") {
      value += countSelfInjectionWrites(stripped, true, { className: name, excludedKeys: datasetParam.excludedKeys });
    } else if (rule === "HOT_PATH_CATALOG_LOOKUP_BUDGET") {
      value += countHotPathCatalogLookupsDetail(stripped).hoistable;
    } else if (rule === "SILENT_VALIDATION_BAIL_BUDGET") {
      const stats = countSilentValidationBails(entry.text, roleOf(name, registry));
      value += stats.bail; diagnostics += stats.diagnostics;
    }
  }
  if (rule === "SILENT_VALIDATION_BAIL_BUDGET") value -= diagnostics;
  const baseline = readBudgets(root);
  const limits = {
    SELF_INJECTION_PARAM_BUDGET: baseline.selfInjectionParamMax,
    SELF_INJECTION_WRITE_BUDGET: baseline.selfInjectionWriteMax,
    SELF_INJECTION_ANY_WRITE_BUDGET: baseline.selfInjectionAnyWriteMax,
    HOT_PATH_CATALOG_LOOKUP_BUDGET: baseline.hotPathCatalogLookupMax,
    SILENT_VALIDATION_BAIL_BUDGET: baseline.silentValidationBailGapMax,
  };
  const limit = limits[rule];
  return {
    violates: limit != null && value > limit, actual: value, limit,
    contextFiles: [...graph.files, path.join(root, "tools", "msw", "audit_baseline.json")],
  };
}

function roleFolderContext(root, className) {
  const registry = loadClassRoles(), file = classFileFor(root, className);
  const roleFoldersPath = path.join(root, "tools", "msw", "role_folders.csv");
  const exemptionsPath = path.join(root, "tools", "msw", "role_folder_exemptions.csv");
  const roleFolders = new Map(), exemptions = new Set();
  if (fs.existsSync(roleFoldersPath)) {
    const rows = parseCsv(fs.readFileSync(roleFoldersPath, "utf8")), header = rows[0] || [];
    const roleIndex = header.indexOf("role"), folderIndex = header.indexOf("allowedFolders");
    for (const row of rows.slice(1)) {
      const role = (row[roleIndex] || "").trim(); if (!role) continue;
      const folders = (row[folderIndex] || "").trim();
      roleFolders.set(role, folders === "*" ? null : new Set(folders.split("|").map(v => v.trim()).filter(Boolean)));
    }
  }
  if (fs.existsSync(exemptionsPath)) {
    for (const row of parseCsv(fs.readFileSync(exemptionsPath, "utf8")).slice(1)) {
      if ((row[0] || "").trim()) exemptions.add(row[0].trim());
    }
  }
  const files = [relative(root, registry.path), relative(root, roleFoldersPath), relative(root, exemptionsPath)];
  if (!file) return { mismatch: null, files };
  const sharedRoot = path.join(root, "RootDesk", "MyDesk", "Shared");
  const relativeToShared = path.relative(sharedRoot, file);
  const isShared = relativeToShared !== "" && !relativeToShared.startsWith(".." + path.sep)
    && relativeToShared !== ".." && !path.isAbsolute(relativeToShared);
  const role = roleOf(className, registry);
  const mismatch = rules.roleFolderMismatch({
    registryLoaded: registry.loaded, registered: registry.map.has(className), role,
    actualLeaf: path.basename(path.dirname(file)), allowedFolders: roleFolders.get(role),
    isSharedImplementation: isShared, exempt: exemptions.has(className),
  });
  return { mismatch, files: [relative(root, file), ...files] };
}

function localeRouteEvaluation(root, rule, key) {
  const expectedCoreVersion = readExpectedCoreVersion(root);
  const catalog = loadLocaleCatalog(path.join(root, "RootDesk", "MyDesk", "Data", "Catalogs"),
    { rootDir: root, expectedCoreVersion });
  const routes = evaluateLocaleRoutes(catalog.entries, undefined,
    { datasetNames: catalog.datasets.map(dataset => dataset.datasetName) });
  const diagnostic = routes.diagnostics.find(item => item.startsWith(rule + ":" + key + ":"));
  return {
    violates: Boolean(diagnostic),
    diagnostic,
    contextFiles: [
      path.join(root, "tools", "msw", "lib", "locale_partition_contract.cjs"),
      ...catalog.datasets.flatMap(dataset => [dataset.csvPath, dataset.wrapperPath]),
    ],
  };
}

function presentationOrphan(root, key) {
  const expectedCoreVersion = readExpectedCoreVersion(root);
  const catalog = loadLocaleCatalog(path.join(root, "RootDesk", "MyDesk", "Data", "Catalogs"),
    { rootDir: root, expectedCoreVersion });
  const localizedKeys = new Set(catalog.entries.map(entry => entry.key).filter(Boolean));
  const generated = catalog.entries.some(entry => entry.key === key && (entry.row.Source || "").startsWith("UI_"));
  const mluaFiles = allMlua(root);
  const csvFiles = walk(path.join(root, "RootDesk", "MyDesk", "Data"), [".csv"]);
  const uiFiles = walk(path.join(root, "ui"), [".ui"]);
  const contextFiles = [
    path.join(root, "tools", "msw", "lib", "audit_release_rules.cjs"),
    ...mluaFiles, ...csvFiles, ...uiFiles, ...catalog.datasets.map(dataset => dataset.wrapperPath),
  ];
  if (!generated) return { violates: false, generated: false, referenced: false, contextFiles };
  let referenced = false;
  for (const file of mluaFiles) {
    if (rules.presentationReferencesFromMlua(fs.readFileSync(file, "utf8"), localizedKeys).references.has(key)) {
      referenced = true; break;
    }
  }
  const localeCsvPaths = new Set(catalog.datasets.map(dataset => path.resolve(dataset.csvPath)));
  if (!referenced) {
    for (const file of csvFiles) {
      if (localeCsvPaths.has(path.resolve(file)) || path.basename(file) === "ContentLocaleKeys.csv") continue;
      const rows = parseCsv(fs.readFileSync(file, "utf8")), header = rows[0] || [];
      const columns = rules.presentationLocaleKeyColumns(header);
      if (rows.slice(1).some(row => columns.some(index => (row[index] || "") === key))) {
        referenced = true; break;
      }
    }
  }
  if (!referenced) {
    for (const file of uiFiles) {
      if (fs.readFileSync(file, "utf8").includes(key)) {
        referenced = true; break;
      }
    }
  }
  return { violates: !referenced, generated, referenced, contextFiles };
}

function rpcAuthEvaluation(root, subject) {
  const separator = subject.lastIndexOf(":");
  if (separator < 1) throw new Error("Invalid RPC_AUTH subject: " + subject);
  const fileName = subject.slice(0, separator), method = subject.slice(separator + 1);
  const bridgeFiles = allMlua(root).filter(file => /GameRequestBridge\w+Logic\.mlua$/.test(path.basename(file)));
  const bridgeTexts = new Map(bridgeFiles.map(file => [path.basename(file), fs.readFileSync(file, "utf8")]));
  const text = bridgeTexts.get(fileName) || "";
  const escapedMethod = method.replace(/[.*+?^$()|[\]{}\\]/g, "\\$&");
  const serverPattern = new RegExp('@ExecSpace\\("Server"\\)\\s+method void ' + escapedMethod + '\\(');
  if (!serverPattern.test(text)) return { violates: false, status: { found: false }, contextFiles: bridgeFiles };
  const support = bridgeTexts.get("GameRequestBridgeSupportLogic.mlua") || "";
  const status = rules.rpcAuthorizationStatus(text, method, support, bridgeTexts);
  return { violates: !status.authorized, status, contextFiles: bridgeFiles };
}

function evaluateStatic(root, rule, subject) {
  if (rule === "PRESENTATION_COPY_ORPHAN") return presentationOrphan(root, subject);
  if (rule === "LOCALE_ROUTE_UNOWNED" || rule === "LOCALE_ROUTE_WRONG_FILE") {
    return localeRouteEvaluation(root, rule, subject);
  }
  if (["SELF_INJECTION_PARAM_BUDGET","SELF_INJECTION_WRITE_BUDGET","SELF_INJECTION_ANY_WRITE_BUDGET",
       "HOT_PATH_CATALOG_LOOKUP_BUDGET","SILENT_VALIDATION_BAIL_BUDGET"].includes(rule)) {
    return phase0Metric(root, rule);
  }
  if (rule === "RPC_AUTH") return rpcAuthEvaluation(root, subject);
  if (rule === "TUNING_CANDIDATE_REGRESSION") throw new Error("TUNING_CHILD_RULE");

  if (rule === "RUID_LITERAL" || rule === "LEGACY_CONTENT_LITERAL") {
    const relativeFile = normalizePathSubject(subject), absolute = path.join(root, relativeFile);
    if (!fs.existsSync(absolute)) return { violates: false, files: [relativeFile] };
    const text = fs.readFileSync(absolute, "utf8");
    if (rule === "LEGACY_CONTENT_LITERAL") {
      return { violates: rules.hasLegacyContentLiteral(text), files: [relativeFile] };
    }
    const manifestPath = path.join(root, "tools", "msw", "package_adoption_manifest.json");
    const manifest = fs.existsSync(manifestPath) ? JSON.parse(fs.readFileSync(manifestPath, "utf8")) : {};
    const allow = new Set(manifest.auditExemptions?.ruidLiteralFiles || []);
    return { violates: rules.hasRuidLiteral(relativeFile, text, allow),
      files: [relativeFile, "tools/msw/package_adoption_manifest.json"] };
  }
  if (rule === "GENERATOR_DIRECT_WRITE") {
    const colon = subject.lastIndexOf(":");
    const file = normalizePathSubject(subject.slice(0, colon)), operation = subject.slice(colon + 1);
    const absolute = path.join(root, file);
    const operations = fs.existsSync(absolute) ? rules.generatorDirectWriteOperations(file, fs.readFileSync(absolute, "utf8")) : [];
    return { violates: operations.includes(operation), operations, files: [file] };
  }
  if (["UI_STRUCTURE_CONTRACT", "UI_ENTITY_MAX_BUDGET", "UI_STATIC_SLOT_BUDGET"].includes(rule)) {
    const uiFile = "ui/" + subject, absolute = path.join(root, uiFile), baseline = readBudgets(root);
    if (!fs.existsSync(absolute)) return { violates: true, failures: ["UI_FILE_MISSING:" + subject], files: [uiFile, "tools/msw/audit_baseline.json"] };
    const canonicalPath = path.join(root, "tools", "msw", "builders", "canonical_ui_registry.json");
    const canonical = fs.existsSync(canonicalPath) ? JSON.parse(fs.readFileSync(canonicalPath, "utf8")) : {};
    const referenceOnly = new Set(canonical.referenceOnlyUi || []);
    if (referenceOnly.has(subject)) {
      return { violates: false, count: countUiEntities(absolute), referenceOnly: true,
        files: [uiFile, "tools/msw/audit_baseline.json", "tools/msw/builders/canonical_ui_registry.json"] };
    }
    const structure = inspectUiStructure(UIBuilder.read(absolute), subject);
    return { violates: !structure.ok, count: structure.entities, structure,
      replacementRule: "UI_STRUCTURE_CONTRACT", countOnlyPolicyRetired: rule !== "UI_STRUCTURE_CONTRACT",
      countObservation: countObservations(subject, structure.entities, baseline.uiReviewPolicy?.countReviewReferences),
      files: [uiFile, "tools/msw/audit_baseline.json", "tools/msw/lib/ui_structure_review.cjs",
        "tools/msw/lib/audit_release_select.cjs", "tools/msw/builders/canonical_ui_registry.json"] };
  }
  if (rule === "ROLE_FOLDER_MISMATCH") {
    const context = roleFolderContext(root, subject);
    return { violates: Boolean(context.mismatch), current: context.mismatch, files: context.files };
  }
  if (rule === "DEPENDENCY_SCC") {
    const expected = new Set(subject.split("->")), graph = classIndex(root, true);
    const component = currentSccs(graph.classes).find(row => row.length === expected.size && row.every(name => expected.has(name)));
    return { violates: Boolean(component), component, contextFiles: graph.files };
  }
  if (rule === "MUTUAL_DEPENDENCY") {
    const edge = parseEdge(subject, "<->"), graph = classIndex(root, true);
    const violates = graph.classes.get(edge[0])?.deps.has(edge[1]) && graph.classes.get(edge[1])?.deps.has(edge[0]);
    return { violates: Boolean(violates), files: [graph.classes.get(edge[0])?.file, graph.classes.get(edge[1])?.file]
      .filter(Boolean).map(file => relative(root, file)) };
  }
  if (["LAYER_DIRECTION","APPLICATION_PEER","FACADE_BACK_REFERENCE"].includes(rule)) {
    const edge = parseEdge(subject), graph = classIndex(root, true), entry = graph.classes.get(edge[0]);
    if (!entry?.deps.has(edge[1])) return { violates: false, files: entry ? [relative(root, entry.file)] : [] };
    const relativeFile = relative(root, entry.file);
    const violates = rule === "LAYER_DIRECTION" ? rules.layerDirectionViolation(edge[0], edge[1])
      : rule === "APPLICATION_PEER" ? rules.applicationPeerViolation(edge[0], edge[1])
      : rules.facadeBackReferenceViolation(edge[0], relativeFile, edge[1]);
    return { violates, files: [relativeFile] };
  }
  if (rule === "ROLE_DEPENDENCY") {
    const edge = parseEdge(subject), graph = classIndex(root, true);
    const classRoles = loadClassRoles(), support = loadSupportContracts(), dependencyRoles = loadRoleDependencies();
    const direct = Boolean(graph.classes.get(edge[0])?.deps.has(edge[1]));
    const injected = graph.classes.has(edge[1])
      ? extractSelfInjectionSupportEdges(stripMluaForScan(graph.classes.get(edge[1]).text),
        edge[1], new Set(graph.classes.keys())).has(edge[0] + "->" + edge[1]) : false;
    const fromRole = effectiveRoleOf(edge[0], classRoles, support), toRole = effectiveRoleOf(edge[1], classRoles, support);
    const violates = (direct || injected) && !rules.roleAllows(dependencyRoles.map, fromRole, toRole);
    return { violates, edgePresent: direct || injected, fromRole, toRole,
      files: [graph.classes.get(edge[0])?.file, graph.classes.get(edge[1])?.file,
        classRoles.path, support.path, dependencyRoles.path].filter(Boolean).map(file => relative(root, file)) };
  }
  if (rule === "SUPPORT_CONTRACT_STALE") {
    const graph = classIndex(root, false), classRoles = loadClassRoles(), support = loadSupportContracts();
    return { violates: rules.supportContractStale(subject, graph.classes, name => roleOf(name, classRoles), support),
      files: [classRoles.path, support.path, graph.classes.get(subject)?.file]
        .filter(Boolean).map(file => relative(root, file)) };
  }

  const file = classFileFor(root, subject), text = file ? fs.readFileSync(file, "utf8") : "";
  const classRoles = loadClassRoles(), role = roleOf(subject, classRoles);
  if (rule === "CODE_TEXT_LITERAL") {
    const current = [];
    text.split(/\r?\n/).forEach((line, index) => { if (rules.codeTextLiteralViolation(line)) current.push(index + 1); });
    return { violates: current.length > 0, currentLines: current, files: file ? [relative(root, file)] : [] };
  }
  if (rule === "CLASS_METHOD_BUDGET") {
    const failure = file ? rules.classMethodBudgetFailure(subject, role, text) : null;
    return { violates: Boolean(failure), current: failure,
      files: [file, classRoles.path].filter(Boolean).map(value => relative(root, value)) };
  }
  if (rule === "UI_SESSION_RESET_MISSING") return { violates: file ? rules.uiSessionResetMissing(subject, text) : false,
    files: file ? [relative(root, file)] : [] };
  if (rule === "UI_EXEC_SPACE") {
    const current = file ? rules.uiExecSpaceViolationLines(text) : [];
    return { violates: current.length > 0, currentLines: current, files: file ? [relative(root, file)] : [] };
  }
  if (rule === "DIRECT_DATA_STORAGE") return { violates: file ? rules.directDataStorageViolation(subject, text) : false,
    files: file ? [relative(root, file)] : [] };
  if (rule === "DIRECT_DATA_SERVICE") return { violates: file ? rules.directDataServiceViolation(subject, text) : false,
    files: file ? [relative(root, file)] : [] };
  throw new Error("No selected evaluator for " + rule);
}

function runTuningRule(root, spawn) {
  const baseline = readBudgets(root), script = path.join(root, "tools", "msw", "inventory", "hardcode_inventory.cjs");
  const argv = [script, "--summary"];
  const child = spawn(process.execPath, argv, { cwd: root, encoding: "utf8", windowsHide: true, maxBuffer: 64*1024*1024 });
  if (child.status !== 0 || child.error) {
    return { status: "FAIL_OPEN", exitCode: child.status, stdout: child.stdout || "",
      stderr: (child.stderr || "") + String(child.error || ""), executedChecks: ["TUNING_CANDIDATE_REGRESSION"],
      spawnedChildren: [{ command: process.execPath, argv }], coverage: "selected tuning inventory summary only" };
  }
  const inventory = JSON.parse(child.stdout);
  const measured = inventory?.summary?.tuningNumberCandidates;
  const limit = baseline.tuningNumberCandidatesExFixture;
  const violates = !Number.isInteger(measured) || !Number.isInteger(limit) || measured > limit;
  return { status: violates ? "FAIL_OPEN" : "PASS_NEW", exitCode: violates ? 1 : 0,
    stdout: child.stdout || "", stderr: child.stderr || "", actual: measured, limit, warnings: inventory.fileWarnings || [],
    executedChecks: ["TUNING_CANDIDATE_REGRESSION"], spawnedChildren: [{ command: process.execPath, argv }],
    coverage: "selected tuning inventory summary only" };
}

function runGateRule(root, rule, stateEntry, spawn) {
  const script = GATE_FAILURES.get(rule), scriptPath = path.join(root, "tools", "msw", script);
  if (!fs.existsSync(scriptPath)) return { status: "FAIL_OPEN", exitCode: 1, stdout: "",
    stderr: "missing selected gate script", executedChecks: [rule], spawnedChildren: [],
    coverage: "selected gate script only" };
  const argv = [scriptPath, ...(/^audit_priority[12]_adoption\.cjs$/.test(script) ? ["--skip-integration"] : [])];
  const source = fs.readFileSync(scriptPath, "utf8");
  const hasNested = /\b(?:execFileSync|spawnSync|execSync)\s*\(/.test(source);
  if (hasNested && !stateEntry?.nestedExecutionReview?.reason) {
    return { status: "BLOCKED", blocker: "NESTED_EXECUTION_REVIEW_REQUIRED", exitCode: null,
      stdout: "", stderr: "", executedChecks: [], spawnedChildren: [],
      coverage: "selected gate script not dispatched; nested execution requires review" };
  }
  if (stateEntry?.nestedExecutionReview?.children?.length) {
    return { status: "BLOCKED", blocker: "NESTED_CHECKS_MUST_BE_RUN_SEPARATELY", exitCode: null,
      stdout: "", stderr: "", executedChecks: [], spawnedChildren: [],
      coverage: "selected gate script not dispatched; reviewed children must be handled separately" };
  }
  const child = spawn(process.execPath, argv, { cwd: root, encoding: "utf8", windowsHide: true, maxBuffer: 64*1024*1024 });
  const ok = child.status === 0 && !child.error;
  return { status: ok ? "PASS_NEW" : "FAIL_OPEN", exitCode: child.status,
    stdout: child.stdout || "", stderr: (child.stderr || "") + String(child.error || ""),
    executedChecks: [rule], spawnedChildren: [{ command: process.execPath, argv }],
    coverage: "one selected release gate script only" };
}

function selectionPlan(root, rule, subject) {
  if (rule === "PRIORITY1_ADOPTION_AUDIT_FAILED") {
    const files = ["tools/msw/audit_priority1_adoption.cjs", "tools/msw/audit_baseline.json",
      "tools/msw/lib/ui_structure_review.cjs", "tools/msw/lib/audit_release_select.cjs",
      "tools/msw/lib/audit_priority1_behavior.cjs", "tools/msw/package_adoption_manifest.json",
      "tools/msw/builders/canonical_ui_registry.json",
      ".agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs",
      ...allMlua(root), ...walk(path.join(root, "ui"), [".ui"]),
      ...walk(path.join(root, "tools/msw/builders"), [".cjs", ".json"])];
    const manifestPath = path.join(root, "tools/msw/package_adoption_manifest.json");
    if (fs.existsSync(manifestPath)) {
      const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
      for (const [name, item] of Object.entries(manifest.packages || {})) {
        if (["RecycleScrollView", "MapleStoryToast", "UIComponent", "SimpleFantasy", "Collections"].includes(name)) {
          files.push(path.resolve(manifest.sourceRoot, item.archiveRelativePath));
        }
      }
    }
    const catalogPath = path.join(root, "tools/msw/builders/lib/simplefantasy_catalog.cjs");
    if (fs.existsSync(catalogPath)) {
      const catalog = require(catalogPath);
      for (const sample of new Set(Object.values(catalog.SAMPLE_BY_SCREEN).flat())) files.push(catalog.sampleModelPath(sample));
    }
    return { files: [...new Set(files.map(file => path.isAbsolute(file) ? relative(root, file) : file))], contextFiles: [] };
  }
  if (rule === 'UI_QA_AUDIT_FAILED') return {
    files: ['tools/msw/audit_ui_qa.cjs', ...fs.readdirSync(path.join(root, 'ui'))
      .filter(file => file.endsWith('.ui')).map(file => 'ui/' + file)], contextFiles: [] };
  if (GATE_FAILURES.has(rule)) return { files: ["tools/msw/" + GATE_FAILURES.get(rule)], contextFiles: [] };
  if (rule === "TUNING_CANDIDATE_REGRESSION") {
    return { files: ["tools/msw/audit_baseline.json","tools/msw/inventory/hardcode_inventory.cjs",
      "tools/msw/lib/codec_algorithm_numbers.cjs","tools/msw/lib/retained_number_patterns.cjs",
      "tools/msw/lib/tuning_line_exceptions.cjs","tools/msw/fixtures/tuning_line_exceptions.json",
      "tools/msw/lib/tuning_file_ratchet.cjs","tools/msw/fixtures/tuning_file_baseline.json",
      "tools/msw/class_roles.csv"], contextFiles: allMlua(root) };
  }
  const preview = evaluateStatic(root, rule, subject);
  return { files: (preview.files || []).filter(Boolean), contextFiles: (preview.contextFiles || []).filter(Boolean), preview };
}

function main(args, dependencies = {}) {
  const options = parseArgs(args);
  if (!options) return null;
  if (options.listChecks) return {
    scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE",
    checks: [...SUPPORTED].sort().map(rule => ({ rule, excludedByPolicy: EXCLUDED.has(rule),
      kind: GATE_FAILURES.has(rule) ? "gate-script" : "static" })),
    executedChecks: [], spawnedChildren: [],
  };
  const root = dependencies.rootDir || process.cwd(), spawn = dependencies.spawn || spawnSync;
  const state = review.loadState(options.state), id = checkId(options.check, options.subject);
  let existing = state.value.checks.find(entry => entry.checkId === id);
  if (EXCLUDED.has(options.check)) {
    if (!existing) state.value.checks.push({ checkId: id, kind: "release-audit-incremental",
      status: "SKIP_POLICY", previousEvidence: { policy: "approved line-budget exclusion" },
      lastExitCode: null, elapsedMs: null });
    else existing.status = "SKIP_POLICY";
    review.saveState(state);
    return { checkId: id, selectedCheck: options.check, subject: options.subject, status: "SKIP_POLICY",
      executedChecks: [], spawnedChildren: [], coverage: "policy exclusion only",
      excludedByPolicy: [options.check], fullReleaseVerified: false };
  }
  if (!existing) {
    const historical = state.value.historicalAuditSource || {
      source: "%TEMP%/de-live-content-20260924/complete-audit-release.log",
      note: "historical complete release audit; selected subject normalized from that failure set",
    };
    state.value.checks.push({ checkId: id, kind: "release-audit-incremental", status: "PENDING",
      previousEvidence: { ...historical, rule: options.check, subject: options.subject },
      lastExitCode: null, elapsedMs: null });
    review.saveState(state);
    existing = state.value.checks.find(entry => entry.checkId === id);
  }
  if (existing?.status === "BLOCKED" && options.resumeBlocked) {
    existing.status = "NEEDS_RECHECK";
    existing.blocker = null;
    existing.impactReason = "Explicit retry after an independent selected-audit dispatch succeeded; re-run this exact blocked subject only.";
    review.saveState(state);
  }
  const reused = review.findReusable(state, id);
  if (reused) return { ...review.reusedResult(reused, id), selectedCheck: options.check,
    subject: options.subject, excludedByPolicy: [], fullReleaseVerified: false };
  const plan = selectionPlan(root, options.check, options.subject);
  const contextFingerprint = options.check === "PRIORITY1_ADOPTION_AUDIT_FAILED"
    ? () => fingerprintFiles(root, selectionPlan(root, options.check, options.subject).files)
    : options.check === "TUNING_CANDIDATE_REGRESSION"
    ? () => fingerprintFiles(root, allMlua(root))
    : plan.contextFiles.length ? () => fingerprintFiles(root, plan.contextFiles) : null;
  const contractArgs = ["tools/msw/audit_release.cjs","--check",options.check,"--subject",options.subject,"--state",options.state];
  if (options.resumeBlocked) contractArgs.push("--resume-blocked");
  const contract = { command: process.execPath,
    argv: contractArgs,
    environment: { platform: process.platform } };
  const result = review.recordCheck({ state, checkId: id, kind: "release-audit-incremental",
    root, files: plan.files, contract, contextFingerprint, execute: () => {
      if (GATE_FAILURES.has(options.check)) return runGateRule(root, options.check, existing, spawn);
      if (options.check === "TUNING_CANDIDATE_REGRESSION") return runTuningRule(root, spawn);
      const evaluated = plan.preview || evaluateStatic(root, options.check, options.subject);
      const selectedDetails = { ...evaluated };
      delete selectedDetails.contextFiles;
      const status = evaluated.violates ? "FAIL_OPEN" : "PASS_NEW";
      return { status, exitCode: evaluated.violates ? 1 : 0,
        stdout: JSON.stringify({ selectedCheck: options.check, subject: options.subject, ...selectedDetails }, null, 2) + "\n",
        stderr: "", executedCases: null, executedChecks: [id], spawnedChildren: [],
        coverage: "one selected audit rule and subject only", selectedDetails };
    } });
  return { ...result, selectedCheck: options.check, subject: options.subject,
    excludedByPolicy: [], fullReleaseVerified: false };
}

module.exports = {
  EXCLUDED, STATIC_RULES, GATE_FAILURES, SUPPORTED, parseArgs,
  normalizeHistoricalFailure, checkId, evaluateStatic, main,
};
