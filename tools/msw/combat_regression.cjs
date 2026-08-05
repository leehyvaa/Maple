#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const root = path.resolve(__dirname, "../..");
const combatDir = path.join(root, "RootDesk/MyDesk/Combat");
const fixturePath = path.join(combatDir, "Fixture/CombatDeterminismFixtureLogic.mlua");
const expectedPath = path.join(root, "tools/msw/fixtures/combat_expected_fingerprints.json");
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
  const sourceFiles = walkMlua(combatDir);
  sourceFiles.push(
    path.join(root, "RootDesk/MyDesk/Skill/Catalog/CombatSkillCatalogLogic.mlua"),
    path.join(root, "RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua"),
    path.join(root, "RootDesk/MyDesk/Exploration/Policy/ManualExplorationRivalPlunderPolicyLogic.mlua"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatFormulaData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatSpatialRuleData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/WeaponReachRuleData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/MonsterFullData.csv"),
    path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatEffectData.csv"),
  );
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
const formula = normalize(read(path.join(combatDir, "Policy/CombatFormulaLogic.mlua")));
// The damage scratch helpers moved out of HeadlessCombatEffectLogic when that class was split
// (effect-application dispatch stayed; value resolution became its own class). This gate reads
// their bodies, so the path has to follow the code or the scratch-field check goes dark.
const damageResolution = normalize(read(path.join(combatDir, "Domain/HeadlessCombatDamageResolutionLogic.mlua")));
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
const simRuleVersion = runtimeRules.get("SIM_RULE_VERSION");

let expected = null;
try {
  expected = JSON.parse(read(path.resolve(argumentValue("--expected", expectedPath))));
} catch {
  failures.push("EXPECTED_FINGERPRINT_FIXTURE_MISSING_OR_INVALID");
}
const expectedById = new Map();
if (expected) {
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
if (!fs.existsSync(runtimeLogPath)) failures.push("RUNTIME_LOG_MISSING");
else {
  const logText = read(runtimeLogPath);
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
    "engageImmediately",
    // noPatrolCues: owned solely by RunDiagnostics scenario cue scan (not RunContractFixtures).
    "noPatrolCues",
    "retreatOnlyOnCooldown", "attackWhenReady", "retreatKeepsBox", "zeroHpDeath", "cueReserve",
    "budgetOk", "damageCueCoverage", "windupWindow",
    "moveGoalSane", "noKiteOscillation", "zeroHpEntry",
    "noStalemate", "firstMoveGoalTick", "standoffStart", "moveGoalTimed", "slowMoveGoalTimed",
  ];
  const contractLine = [...logText.matchAll(/DE-COMBAT-FIXTURE CONTRACT ([^\r\n]+)/g)]
    .map((match) => match[1])
    .join(" ");
  for (const key of contractKeys) {
    if (!contractLine.includes(`${key}=true`)) failures.push(`RUNTIME_CONTRACT_FAILED:${key}`);
  }
}

const result = {
  ok: failures.length === 0,
  gate: "mLua-runtime-fingerprint-drift-gate",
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
