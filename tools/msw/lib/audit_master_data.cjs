"use strict";

// F10-b: master/ + schemas/ were outside the gate entirely.
//
// The state this closes (measured 2026-07-27): master/manifest.json already declared a
// path -> schema -> sha256 record for all 10 master files and all 13 contracts, and every hash was
// still accurate - yet nothing verified it. At the same time master/monsters.json had drifted a full
// migration behind MonsterFullData.csv (32/32 rows differed in basic_attack/patterns), so the
// declared "master is the upper input of CSV generation" story was false and no check said so.
//
// Architecture_Guide.md states typed UserDataSet (CSV) owns operational data. A second authored
// source above it is only legitimate if the gate proves the two agree, which is what this module
// does. Option (a) of the plan's F10-b - formalize the pipeline - not option (b) - archive master/.
//
// Rules implemented here:
//   MASTER_MANIFEST_*        the manifest itself must load and declare every file/contract on disk
//   MASTER_FILE_HASH         declared sha256 must match the file (integrity of the authored input)
//   MASTER_ROLE_*            each master file declares whether it is a generator input or reference
//   MASTER_CSV_DRIFT         regenerating from master/ must reproduce the committed CSV byte for byte
//   MASTER_POSITIONAL_SELECTOR (warning) flat-combat sunset tokens surviving in combat master data
//
// No JSON Schema validator is used: this repository has no package.json and runs on stdlib Node
// only. Pulling in ajv to validate 11 schemas would add a dependency to a gate that must run
// offline. The hash record plus the regeneration check already fail on every drift a schema pass
// would have caught in this data set, and schemas/ is now integrity-pinned rather than unreferenced.

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { execFileSync } = require("node:child_process");

const MASTER_DIR = "master";
const SCHEMA_DIR = "schemas";
const MANIFEST = "master/manifest.json";
const GENERATOR = "tools/msw/builders/generate_content_datasets.cjs";

// A master file is either an input the generator reads, or an authored reference cited by design
// documents. The distinction has to be declared, because "no consumer" is otherwise
// indistinguishable from "consumer was silently dropped" - which is exactly how monsters.json went
// stale. Reference files are not regenerated, so they carry no drift guarantee; that is the point
// of naming the role rather than leaving it implicit.
const ROLES = new Set(["generator-input", "reference"]);

// events.json feeds TrapData, whose FRONTMOST_ALLY describes exploration marching order rather than
// a combat position selector. audit_release.cjs excludes TrapData.csv from COMBAT_POSITIONAL_SELECTOR
// for that same reason; the exclusion is mirrored here so the two stay consistent.
const POSITIONAL_SELECTOR_EXEMPT = new Set(["master/events.json"]);
const POSITIONAL_SELECTOR = /\b(?:FRONTMOST|BACKMOST|AIRBORNE)(?:_[A-Z]+)?\b/g;

const walk = (dir) => fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
  const absolute = path.join(dir, entry.name);
  return entry.isDirectory() ? walk(absolute) : [absolute];
});

const sha256 = (file) => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex");

function generatorSourceClosure(entryPath, seen = new Set()) {
  if (seen.has(entryPath)) return "";
  seen.add(entryPath);
  const source = fs.readFileSync(entryPath, "utf8");
  let combined = source;
  for (const match of source.matchAll(/\brequire\(\s*["'](\.\.?\/[^"']+)["']\s*\)/g)) {
    const candidate = path.resolve(path.dirname(entryPath), match[1]);
    const file = [candidate, candidate + ".cjs", candidate + ".js"].find(p => fs.existsSync(p) && fs.statSync(p).isFile());
    if (file && /\.(?:cjs|js)$/.test(file)) combined += "\n" + generatorSourceClosure(file, seen);
  }
  return combined;
}

function runMasterDataAudit({ root }) {
  const failures = [];
  const warnings = [];
  const relative = (absolute) => path.relative(root, absolute).replaceAll("\\", "/");

  const masterDir = path.join(root, MASTER_DIR);
  const schemaDir = path.join(root, SCHEMA_DIR);
  const manifestFile = path.join(root, MANIFEST);
  if (!fs.existsSync(masterDir) || !fs.existsSync(schemaDir)) {
    // Option (b) of F10-b (archive master/) would remove both directories together. Treat a
    // half-removed state as a failure rather than silently skipping the whole check.
    if (fs.existsSync(masterDir) || fs.existsSync(schemaDir)) {
      failures.push(`MASTER_TREE_PARTIAL:${fs.existsSync(masterDir) ? SCHEMA_DIR : MASTER_DIR}`);
    }
    return { failures, warnings, metrics: { declaredFiles: 0, declaredContracts: 0, driftedCsv: 0 } };
  }
  if (!fs.existsSync(manifestFile)) {
    failures.push(`MASTER_MANIFEST_MISSING:${MANIFEST}`);
    return { failures, warnings, metrics: { declaredFiles: 0, declaredContracts: 0, driftedCsv: 0 } };
  }

  let manifest;
  try {
    manifest = JSON.parse(fs.readFileSync(manifestFile, "utf8"));
  } catch (error) {
    failures.push(`MASTER_MANIFEST_JSON:${MANIFEST}`);
    return { failures, warnings, metrics: { declaredFiles: 0, declaredContracts: 0, driftedCsv: 0 } };
  }
  if (!Array.isArray(manifest.files) || !Array.isArray(manifest.contracts)) {
    failures.push("MASTER_MANIFEST_SHAPE:files+contracts");
    return { failures, warnings, metrics: { declaredFiles: 0, declaredContracts: 0, driftedCsv: 0 } };
  }

  const generatorText = fs.existsSync(path.join(root, GENERATOR))
    ? generatorSourceClosure(path.join(root, GENERATOR))
    : "";
  const monsterGeneratorPath = "tools/msw/builders/generate_monster_skills.cjs";
  const monsterGeneratorText = fs.existsSync(path.join(root, monsterGeneratorPath))
    ? generatorSourceClosure(path.join(root, monsterGeneratorPath))
    : "";
  if (generatorText === "") failures.push(`MASTER_GENERATOR_MISSING:${GENERATOR}`);

  const declaredFiles = new Map();
  for (const entry of manifest.files) {
    const declared = String(entry?.path || "");
    if (declared === "" || declaredFiles.has(declared)) {
      failures.push(`MASTER_MANIFEST_ENTRY:${declared || "<empty>"}`);
      continue;
    }
    declaredFiles.set(declared, entry);

    const absolute = path.join(root, declared);
    if (!fs.existsSync(absolute)) { failures.push(`MASTER_FILE_MISSING:${declared}`); continue; }
    if (sha256(absolute) !== String(entry.sha256 || "")) failures.push(`MASTER_FILE_HASH:${declared}`);
    try { JSON.parse(fs.readFileSync(absolute, "utf8")); }
    catch { failures.push(`MASTER_JSON_PARSE:${declared}`); }

    const schema = String(entry.schema || "");
    if (schema === "") failures.push(`MASTER_SCHEMA_UNDECLARED:${declared}`);
    else if (!fs.existsSync(path.join(root, schema))) failures.push(`MASTER_SCHEMA_MISSING:${declared}:${schema}`);

    const role = String(entry.role || "");
    if (!ROLES.has(role)) { failures.push(`MASTER_ROLE_UNDECLARED:${declared}:${role || "<none>"}`); continue; }
    const readByGenerator = generatorText.includes(declared) || monsterGeneratorText.includes(declared);
    if (role === "generator-input" && !readByGenerator) failures.push(`MASTER_ROLE_INPUT_UNREAD:${declared}`);
    if (role === "reference" && readByGenerator) failures.push(`MASTER_ROLE_REFERENCE_CONSUMED:${declared}`);
  }

  const declaredContracts = new Map();
  for (const entry of manifest.contracts) {
    const declared = String(entry?.path || "");
    if (declared === "" || declaredContracts.has(declared)) {
      failures.push(`MASTER_MANIFEST_CONTRACT_ENTRY:${declared || "<empty>"}`);
      continue;
    }
    declaredContracts.set(declared, entry);
    const absolute = path.join(root, declared);
    if (!fs.existsSync(absolute)) { failures.push(`MASTER_SCHEMA_FILE_MISSING:${declared}`); continue; }
    if (sha256(absolute) !== String(entry.sha256 || "")) failures.push(`MASTER_SCHEMA_HASH:${declared}`);
  }

  // Undeclared files are the real hole: a new master JSON nobody registers gets no hash, no schema
  // and no role, so it becomes a second silent source exactly like the one this rule exists to stop.
  for (const absolute of walk(masterDir)) {
    const name = relative(absolute);
    if (name === MANIFEST) continue;
    if (!declaredFiles.has(name)) failures.push(`MASTER_FILE_UNDECLARED:${name}`);
  }
  for (const absolute of walk(schemaDir)) {
    const name = relative(absolute);
    if (!declaredContracts.has(name)) failures.push(`MASTER_SCHEMA_FILE_UNDECLARED:${name}`);
  }

  // Flat-combat positional selectors are a sunset contract on the shipping CSVs. Master data that
  // feeds combat is the upstream of those CSVs, so leaving the tokens there keeps the sunset
  // reversible. Reported as a warning: the affected file is reference-role and fixing it is a
  // content-authoring decision, not something this gate should guess.
  for (const declared of declaredFiles.keys()) {
    if (POSITIONAL_SELECTOR_EXEMPT.has(declared)) continue;
    const absolute = path.join(root, declared);
    if (!fs.existsSync(absolute)) continue;
    const tokens = [...new Set(fs.readFileSync(absolute, "utf8").match(POSITIONAL_SELECTOR) || [])];
    for (const token of tokens.sort()) warnings.push(`MASTER_POSITIONAL_SELECTOR:${declared}:${token}`);
  }

  // The drift check itself. --dry-run plans every output in memory and reports which committed
  // files it would have replaced, so the gate never mutates the working tree to measure.
  let driftedCsv = 0;
  if (generatorText !== "") {
    let report;
    try {
      const stdout = execFileSync(process.execPath, [path.join(root, GENERATOR), "--dry-run"], { cwd: root, stdio: "pipe" });
      report = JSON.parse(stdout.toString("utf8"));
    } catch (error) {
      failures.push("MASTER_GENERATOR_FAILED:generate_content_datasets");
      report = null;
    }
    if (report !== null) {
      const changed = report?.generation?.changed;
      if (!Array.isArray(changed)) failures.push("MASTER_GENERATOR_REPORT:generation.changed");
      else {
        driftedCsv = changed.length;
        for (const name of changed) failures.push(`MASTER_CSV_DRIFT:${name}`);
      }
    }
  }
  if (monsterGeneratorText !== "") {
    try {
      execFileSync(process.execPath,
        [path.join(root, monsterGeneratorPath), "--check"], { cwd: root, stdio: "pipe" });
    } catch {
      failures.push("MASTER_GENERATOR_FAILED:generate_monster_skills");
    }
  }

  // The generator drift check above only sees generator-input files. master/skills.json is
  // reference-role, so nothing compared it against the CSV the runtime actually loads, and a
  // redesign landed in the reference JSON while SkillCatalogData.csv kept the previous shape.
  // Compare the two directly on the axes that silently diverge: which skills exist, what grade
  // they carry, and the per-level effect arrays of the unique skills.
  const skillDrift = compareSkillsReference({ root, relative });
  for (const failure of skillDrift) failures.push(failure);

  return {
    failures,
    warnings,
    metrics: {
      declaredFiles: declaredFiles.size,
      declaredContracts: declaredContracts.size,
      driftedCsv,
      skillReferenceDrift: skillDrift.length,
    },
  };
}

const SKILL_CSV = "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv";
const SKILL_MASTER = "master/skills.json";

// Minimal RFC4180 reader. SkillCatalogData quotes its JSON cells, so splitting on commas is wrong.
const readCsvRows = (text) => {
  const rows = [];
  let row = [];
  let field = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const character = text[index];
    if (quoted) {
      if (character === '"') {
        if (text[index + 1] === '"') { field += '"'; index += 1; } else quoted = false;
      } else field += character;
      continue;
    }
    if (character === '"') { quoted = true; continue; }
    if (character === ",") { row.push(field); field = ""; continue; }
    if (character === "\r") continue;
    if (character === "\n") { row.push(field); rows.push(row); row = []; field = ""; continue; }
    field += character;
  }
  if (field !== "" || row.length > 0) { row.push(field); rows.push(row); }
  return rows.filter((entry) => entry.some((cell) => cell.trim() !== ""));
};

function compareSkillsReference({ root, relative }) {
  const failures = [];
  const csvFile = path.join(root, SKILL_CSV);
  const masterFile = path.join(root, SKILL_MASTER);
  if (!fs.existsSync(csvFile) || !fs.existsSync(masterFile)) return failures;

  let master;
  try { master = JSON.parse(fs.readFileSync(masterFile, "utf8")); }
  catch { failures.push(`SKILL_REFERENCE_JSON:${relative(masterFile)}`); return failures; }

  const rows = readCsvRows(fs.readFileSync(csvFile, "utf8"));
  if (rows.length < 2) { failures.push(`SKILL_REFERENCE_CSV_EMPTY:${SKILL_CSV}`); return failures; }
  const header = rows[0];
  const column = (name) => header.indexOf(name);
  const iSkill = column("skillId");
  const iGrade = column("grade");
  const iClass = column("skillClass");
  const iEffects = column("effectsJson");
  if (iSkill < 0 || iGrade < 0 || iClass < 0 || iEffects < 0) {
    failures.push(`SKILL_REFERENCE_CSV_COLUMNS:${SKILL_CSV}`);
    return failures;
  }

  const csvSlot = new Map();
  const csvUnique = new Map();
  for (const row of rows.slice(1)) {
    if (row.length !== header.length) continue;
    const target = String(row[iClass]).toUpperCase() === "UNIQUE" ? csvUnique : csvSlot;
    target.set(row[iSkill], { grade: row[iGrade], effects: row[iEffects] });
  }

  const compareIds = (label, csvMap, masterList) => {
    const masterIds = new Set(masterList.map((entry) => String(entry.id)));
    for (const id of csvMap.keys()) {
      if (!masterIds.has(id)) failures.push(`SKILL_REFERENCE_CSV_ONLY:${label}:${id}`);
    }
    for (const id of masterIds) {
      if (!csvMap.has(id)) failures.push(`SKILL_REFERENCE_MASTER_ONLY:${label}:${id}`);
    }
  };

  const masterSlot = Array.isArray(master.skills) ? master.skills : [];
  const masterUnique = Array.isArray(master.unique_skills) ? master.unique_skills : [];
  compareIds("slot", csvSlot, masterSlot);
  compareIds("unique", csvUnique, masterUnique);

  for (const entry of masterSlot) {
    const row = csvSlot.get(String(entry.id));
    if (row === undefined) continue;
    if (row.grade !== String(entry.grade)) {
      failures.push(`SKILL_REFERENCE_GRADE:slot:${entry.id}:csv=${row.grade}:master=${entry.grade}`);
    }
  }

  for (const entry of masterUnique) {
    const row = csvUnique.get(String(entry.id));
    if (row === undefined) continue;
    if (row.grade !== String(entry.generation_grade)) {
      failures.push(`SKILL_REFERENCE_GRADE:unique:${entry.id}:csv=${row.grade}:master=${entry.generation_grade}`);
    }
    let csvEffects;
    try { csvEffects = JSON.parse(row.effects); }
    catch { failures.push(`SKILL_REFERENCE_EFFECTS_JSON:${entry.id}`); continue; }
    if (JSON.stringify(csvEffects) !== JSON.stringify(entry.effects)) {
      failures.push(`SKILL_REFERENCE_EFFECTS:${entry.id}`);
    }
  }

  return failures;
}

module.exports = { runMasterDataAudit };
