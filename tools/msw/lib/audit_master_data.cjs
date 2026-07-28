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
    ? fs.readFileSync(path.join(root, GENERATOR), "utf8")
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
    const readByGenerator = generatorText.includes(declared);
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

  return {
    failures,
    warnings,
    metrics: {
      declaredFiles: declaredFiles.size,
      declaredContracts: declaredContracts.size,
      driftedCsv,
    },
  };
}

module.exports = { runMasterDataAudit };
