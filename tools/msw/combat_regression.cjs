#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { execFileSync } = require("node:child_process");
const { extractDependencies } = require("./lib/audit_mlua_extract.cjs");

const root = path.resolve(__dirname, "../..");
const combatDir = path.join(root, "RootDesk/MyDesk/Combat");
const fixturePath = path.join(combatDir, "Fixture/CombatDeterminismFixtureLogic.mlua");
const expectedPath = path.join(root, "tools/msw/fixtures/combat_expected_fingerprints.json");
const hostExpectedPath = path.join(root, "tools/msw/fixtures/combat_expected_host_fingerprints.json");
const committedRuntimeLog = path.join(root, "tools/msw/fixtures/combat_determinism_runtime.log");
const scenarioIds = ["MIXED_ATTRIBUTES", "TEMP_REDUCTION", "BOSS", "MANY_UNITS", "RIVAL", "ZERO_HP_ENTRY"];

function walkMlua(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const target = path.join(directory, entry.name);
    if (entry.isDirectory()) return walkMlua(target);
    return entry.name.endsWith(".mlua") ? [target] : [];
  });
}

function read(filePath) {
  if (!fs.existsSync(filePath)) throw new Error(`missing required source: ${path.relative(root, filePath)}`);
  return fs.readFileSync(filePath, "utf8").replace(/^\ufeff/, "");
}

function normalize(text) {
  return text.replace(/\r\n/g, "\n").replace(/[ \t]+$/gm, "");
}

function csvRows(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < text.length; index += 1) {
    const char = text[index];
    if (quoted) {
      if (char === '"' && text[index + 1] === '"') {
        cell += '"';
        index += 1;
      } else if (char === '"') quoted = false;
      else cell += char;
    } else if (char === '"') quoted = true;
    else if (char === ",") {
      row.push(cell);
      cell = "";
    } else if (char === "\n") {
      row.push(cell.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      cell = "";
    } else cell += char;
  }
  if (cell || row.length) {
    row.push(cell);
    rows.push(row);
  }
  return rows;
}

function methodBody(source, methodName) {
  const marker = new RegExp(`\\bmethod\\s+[^\\n]+\\s+${methodName}\\([^\\n]*\\)`);
  const match = marker.exec(source);
  if (!match) throw new Error(`missing mLua method: ${methodName}`);
  const tail = source.slice(match.index);
  const next = tail.slice(match[0].length).search(/\n\t(?:@ExecSpace|method |end\s*$)/m);
  return next < 0 ? tail : tail.slice(0, match[0].length + next);
}

function fieldSet(text, expression) {
  return [...text.matchAll(expression)].map((match) => match[1]).sort();
}

function argumentValue(name, fallback) {
  const index = process.argv.indexOf(name);
  return index >= 0 ? process.argv[index + 1] : fallback;
}

function validateFingerprint(id, fingerprint, origin, failures) {
  const fields = String(fingerprint || "").split(":");
  if (fields.length < 12) {
    failures.push(`FINGERPRINT_FIELD_COUNT:${origin}:${id}`);
    return;
  }
  const dealt = Number(fields[7]);
  const taken = Number(fields[8]);
  if (!Number.isFinite(dealt) || !Number.isFinite(taken) || dealt + taken <= 0) {
    failures.push(`FINGERPRINT_DAMAGE_ALL_ZERO:${origin}:${id}`);
  }
}

function computeSourcePin() {
  // Include the transitive script graph, not only Combat/ filenames. Changes to shared
  // copying, personality, appearance, and catalog decoding also change fixture execution.
  const allScripts = new Map(walkMlua(path.join(root, "RootDesk/MyDesk"))
    .map(file => [path.basename(file, ".mlua"), file]));
  const names = new Set(allScripts.keys());
  const selected = new Set(walkMlua(combatDir));
  const queue = [...selected];
  for (let index = 0; index < queue.length; index += 1) {
    const file = queue[index];
    for (const dependency of extractDependencies(read(file), path.basename(file, ".mlua"), names)) {
      const target = allScripts.get(dependency);
      if (!selected.has(target)) { selected.add(target); queue.push(target); }
    }
  }
  // Preserve the transitive code boundary. Data are narrower: pin tables named by
  // those scripts (including configurable dataset-name properties), plus an explicit
  // escape hatch for names assembled dynamically. Display-only language preferences
  // do not participate in the combat fingerprints.
  const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
  const referencedText = [...selected].map(file => read(file)).join("\n");
  const dynamicCatalogs = new Set(); // Add runtime-composed dataset names here with their caller.
  const displayOnlyCatalogs = new Set(["LanguageOptionData"]);
  const sourceFiles = [...selected, ...fs.readdirSync(dataDir)
    .filter(name => name.endsWith(".csv"))
    .filter(name => {
      const table = name.slice(0, -4);
      return !displayOnlyCatalogs.has(table) && (dynamicCatalogs.has(table)
        || referencedText.includes('"' + table + '"'));
    }).map(name => path.join(dataDir, name))];
  sourceFiles.sort();
  const payload = sourceFiles.map((filePath) => {
    let body = normalize(read(filePath));
    if (filePath === fixturePath) {
      body = body.replace(/property string SourcePin = "[^"]+"/, 'property string SourcePin = "<SOURCE_PIN>"');
    }
    return `${path.relative(root, filePath).replaceAll("\\", "/")}\n${body}`;
  }).join("\n---\n");
  return crypto.createHash("sha256").update(payload).digest("hex");
}

const failures = [];
const executionBackend = argumentValue("--backend", "maker");
if (!["maker", "host"].includes(executionBackend)) throw new Error("Unknown combat backend: " + executionBackend);
const formula = normalize(read(path.join(combatDir, "Policy/CombatFormulaLogic.mlua")));
// The damage scratch helpers moved out of HeadlessCombatEffectLogic when that class was split
// (effect-application dispatch stayed; value resolution became its own class). This gate reads
// their bodies, so the path has to follow the code or the scratch-field check goes dark.
const damageResolution = normalize(read(path.join(combatDir, "Domain/CombatDamageCalculationLogic.mlua")));
const compatibilityResolution = normalize(read(path.join(combatDir, "Domain/HeadlessCombatDamageResolutionLogic.mlua")));
const fixture = normalize(read(fixturePath));
const runtimeRows = csvRows(read(path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv")));
const runtimeHeader = runtimeRows[0];
const runtimeRules = new Map(runtimeRows.slice(1).map((row) => [
  row[runtimeHeader.indexOf("ruleId")],
  row[runtimeHeader.indexOf("integerValue")] || row[runtimeHeader.indexOf("stringValue")],
]));
const formulaRows = csvRows(read(path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatFormulaData.csv")));
const formulaHeader = formulaRows[0];
for (const row of formulaRows.slice(1)) {
  const key = row[formulaHeader.indexOf("ruleId")];
  const value = row[formulaHeader.indexOf("numberValue")];
  if (key) runtimeRules.set(key, value);
}

for (const rule of ["BASIS_POINTS", "DAMAGE_VARIANCE_MIN_BP", "DAMAGE_VARIANCE_MAX_BP", "SIM_RULE_VERSION"]) {
  if (!runtimeRules.has(rule) || runtimeRules.get(rule) === "") failures.push(`RUNTIME_RULE_MISSING:${rule}`);
}

const damageBody = methodBody(formula, "ResolveDamage");
const scratchBody = methodBody(damageResolution, "PopulateDamageDefenderScratch");
const scratchClearBody = methodBody(damageResolution, "ClearScratchTable");
const defenderFields = fieldSet(damageBody, /\bdefender\.([A-Za-z_][A-Za-z0-9_]*)/g);
const copiedFields = fieldSet(scratchBody,
  /\bdefender\.([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:\([^=]*?)?target\.\1/g);
// These fields are derived instead of copied. Pin each derivation separately; a literal zero
// on physical reduction or vulnerability must still fail the gate.
if (/defender\.basePhysicalReductionBp\s*=\s*target\.physicalReductionBp/.test(scratchBody)) copiedFields.push("basePhysicalReductionBp");
if (/defender\.vulnerableBp\s*=\s*_CombatFormulaLogic:MulBp\([\s\S]*target\.vulnerableBp[\s\S]*target\.evolutionPressureBp[\s\S]*self:GetTemporaryStatusValueBp\(target,\s*"TEMP_DAMAGE_TAKEN"/.test(scratchBody)) {
  copiedFields.push("vulnerableBp");
  if (/defender\.evolutionPressureBp\s*=\s*0/.test(scratchBody)) copiedFields.push("evolutionPressureBp");
}
for (const method of ["ClearScratchTable", "PopulateDamageDefenderScratch", "BuildDamageDefender"]) {
  if (!methodBody(compatibilityResolution, method).includes(`_CombatDamageCalculationLogic:${method}(`)) {
    failures.push(`DAMAGE_COMPATIBILITY_OWNER_MISSING:${method}`);
  }
}
for (const field of defenderFields) {
  if (!copiedFields.includes(field)) failures.push(`DEFENDER_FIELD_NOT_COPIED:${field}`);
}
if (!/for\s+key\s+in\s+pairs\(scratch\)[\s\S]*scratch\[key\]\s*=\s*nil/.test(scratchClearBody)) {
  failures.push("SCRATCH_CLEAR_IS_NOT_EXHAUSTIVE");
}
if (!fixture.includes("_HeadlessCombatLogic:RunBattle")) failures.push("FIXTURE_DOES_NOT_EXECUTE_REAL_COMBAT");
if (!fixture.includes("firstFingerprint == secondFingerprint")) failures.push("FIXTURE_DOES_NOT_COMPARE_REPEAT_RUNS");
for (const scenario of scenarioIds) {
  if (!fixture.includes(`id = "${scenario}"`)) failures.push(`FIXTURE_SCENARIO_MISSING:${scenario}`);
}

const sourcePin = computeSourcePin();
const authoredPin = fixture.match(/property string SourcePin = "([^"]+)"/)?.[1] || "";
if (authoredPin !== sourcePin) failures.push("SOURCE_PIN_PROPERTY_STALE");
// The executing simulator owns its version; the legacy catalog label can lag a mode migration.
const headlessSource = read(path.join(combatDir, "HeadlessCombatLogic.mlua"));
const simRuleVersion = headlessSource.match(/self\.SimRuleVersion\s*=\s*"([^"]+)"/)?.[1]
  || runtimeRules.get("SIM_RULE_VERSION");

let expected = null;
try {
  expected = JSON.parse(read(path.resolve(argumentValue("--expected", executionBackend === "host" ? hostExpectedPath : expectedPath))));
} catch {
  failures.push("EXPECTED_FINGERPRINT_FIXTURE_MISSING_OR_INVALID");
}
const expectedById = new Map();
if (expected) {
  if (executionBackend === "host" && expected.executionBackend !== "host-lua54") failures.push("EXPECTED_EXECUTION_BACKEND_MISMATCH");
  if (executionBackend === "maker" && expected.executionBackend && expected.executionBackend !== "maker") failures.push("EXPECTED_EXECUTION_BACKEND_MISMATCH");
  if (!expected.reason || !expected.updatedAt) failures.push("EXPECTED_FINGERPRINT_AUDIT_FIELDS_MISSING");
  if (expected.simRuleVersion !== simRuleVersion || expected.sourcePin !== sourcePin) {
    failures.push("RUNTIME_LOG_STALE:EXPECTED_METADATA");
  }
  for (const entry of expected.scenarios || []) {
    if (!entry.id || !entry.fingerprint || expectedById.has(entry.id)) {
      failures.push("EXPECTED_FINGERPRINT_SCHEMA_INVALID");
    } else {
      expectedById.set(entry.id, entry.fingerprint);
      validateFingerprint(entry.id, entry.fingerprint, "EXPECTED", failures);
    }
  }
  for (const scenario of scenarioIds) {
    if (!expectedById.has(scenario)) failures.push(`EXPECTED_FINGERPRINT_MISSING:${scenario}`);
  }
  if (expectedById.size !== scenarioIds.length) failures.push("EXPECTED_FINGERPRINT_SCENARIO_SET_MISMATCH");
}

const runtimeLogPath = path.resolve(argumentValue("--runtime-log", committedRuntimeLog));
const runtimeFingerprints = new Map();
let logText = null;
if (executionBackend === "host" && !process.argv.includes("--runtime-log")) {
  try {
    logText = execFileSync(process.env.MSW_PYTHON || "python",
      ["-X", "utf8", path.join(root, "tools/msw/tests/exploration/combat_fixture_host_runner.py")],
      { cwd: root, encoding: "utf8", timeout: 180000, maxBuffer: 8 * 1024 * 1024 });
  } catch (error) {
    failures.push("HOST_COMBAT_EXECUTION_FAILED");
    // Keep emitted contracts available even when the child assertion rejects the fixture.
    if (error.stdout) logText = String(error.stdout);
  }
} else if (!fs.existsSync(runtimeLogPath)) failures.push("RUNTIME_LOG_MISSING");
else logText = read(runtimeLogPath);
if (logText !== null) {
  const observedBackend = logText.match(/DE-COMBAT-FIXTURE EXECUTION backend=(\S+)/)?.[1];
  if (executionBackend === "host" && observedBackend !== "host-lua54") failures.push("RUNTIME_EXECUTION_BACKEND_MISMATCH");
  // Preserve legacy Maker logs without a marker, but never accept an explicitly tagged host run as Maker.
  if (executionBackend === "maker" && observedBackend && observedBackend !== "maker") failures.push("RUNTIME_EXECUTION_BACKEND_MISMATCH");
  if (/DE-COMBAT CUE_BUDGET_EXHAUSTED/.test(logText)
    || /budgetOk=false/.test(logText)
    || [...logText.matchAll(/\bdropped=(\d+)/g)].some((match) => Number(match[1]) > 0)) {
    failures.push("CUE_BUDGET_EXHAUSTED");
  }
  const metaMatches = [...logText.matchAll(
    /DE-COMBAT-FIXTURE META simRuleVersion=(\S+) sourcePin=(\S+)/g,
  )];
  const meta = metaMatches.at(-1);
  if (!meta || meta[1] !== simRuleVersion || meta[2] !== sourcePin) {
    failures.push("RUNTIME_LOG_STALE:CURRENT_METADATA");
  }
  for (const match of logText.matchAll(
    /DE-COMBAT-FIXTURE scenario=(\S+) match=(\S+) fingerprint=(\S+)/g,
  )) {
    if (runtimeFingerprints.has(match[1])) failures.push(`RUNTIME_FINGERPRINT_DUPLICATE:${match[1]}`);
    runtimeFingerprints.set(match[1], match[3]);
    validateFingerprint(match[1], match[3], "RUNTIME", failures);
    if (match[2] !== "true") failures.push(`RUNTIME_NON_DETERMINISTIC:${match[1]}`);
  }
  for (const scenario of scenarioIds) {
    if (!runtimeFingerprints.has(scenario)) failures.push(`RUNTIME_FINGERPRINT_MISSING:${scenario}`);
    else if (expectedById.has(scenario)
      && runtimeFingerprints.get(scenario) !== expectedById.get(scenario)) {
      failures.push(`FINGERPRINT_MISMATCH:${scenario}`);
    }
  }
  if (runtimeFingerprints.size !== scenarioIds.length) failures.push("RUNTIME_FINGERPRINT_SCENARIO_SET_MISMATCH");
  if (!new RegExp(`DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=${scenarioIds.length}`).test(logText)) {
    failures.push("RUNTIME_SUMMARY_MISSING_OR_FAILED");
  }
  const contractKeys = [
    "collider", "taunt", "expiry", "selectorInside", "outsideIgnored", "tauntInside",
    "chainCap", "projectileHit", "projectileReplacement", "projectileMiss",
    "attackWhenReady", "partyFixedOnCooldown", "partyApproaches", "monsterApproaches",
    "zeroHpDeath", "cueReserve", "validTeams", "adjacentMoves", "uniqueOccupancy",
    "attackRange", "noLegacyMovement", "noActionsAfterDeath", "endCue", "movement",
    "budgetOk", "damageCueCoverage", "zeroHpEntry", "noStalemate",
  ];
  const contractLine = [...logText.matchAll(/DE-COMBAT-FIXTURE CONTRACT ([^\r\n]+)/g)]
    .map((match) => match[1])
    .join(" ");
  for (const key of contractKeys) {
    const values = [...contractLine.matchAll(new RegExp(`(?:^|\\s)${key}=(true|false)(?=\\s|$)`, "g"))];
    if (values.length === 0 || values.some(match => match[1] !== "true")) {
      failures.push(`RUNTIME_CONTRACT_FAILED:${key}`);
    }
  }
}

const result = {
  ok: failures.length === 0,
  gate: "mLua-runtime-fingerprint-drift-gate",
  executionBackend: executionBackend === "host" ? "host-lua54" : "maker",
  makerEvidenceRequired: executionBackend === "maker",
  simRuleVersion,
  sourcePin,
  authoredPin,
  defenderFields,
  copiedFields,
  fixtureScenarios: scenarioIds.length,
  runtimeFingerprints: Object.fromEntries(runtimeFingerprints),
  failures,
};

console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
