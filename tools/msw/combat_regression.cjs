#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");

const root = path.resolve(__dirname, "../..");
const combatDir = path.join(root, "RootDesk/MyDesk/Combat");
const formulaPath = path.join(combatDir, "CombatFormulaLogic.mlua");
const effectPath = path.join(combatDir, "HeadlessCombatEffectLogic.mlua");
const fixturePath = path.join(combatDir, "CombatDeterminismFixtureLogic.mlua");
const runtimeCsvPath = path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv");
const formulaCsvPath = path.join(root, "RootDesk/MyDesk/Data/Catalogs/CombatFormulaData.csv");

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

const formula = normalize(read(formulaPath));
const effect = normalize(read(effectPath));
const fixture = normalize(read(fixturePath));
const runtimeRows = csvRows(read(runtimeCsvPath));
const runtimeHeader = runtimeRows[0];
const runtimeRules = new Map(runtimeRows.slice(1).map((row) => [
  row[runtimeHeader.indexOf("ruleId")],
  row[runtimeHeader.indexOf("integerValue")] || row[runtimeHeader.indexOf("stringValue")],
]));
const formulaRows = csvRows(read(formulaCsvPath));
const formulaHeader = formulaRows[0];
for (const row of formulaRows.slice(1)) {
  const key = row[formulaHeader.indexOf("ruleId")];
  const value = row[formulaHeader.indexOf("integerValue")] || row[formulaHeader.indexOf("stringValue")];
  if (key) runtimeRules.set(key, value);
}

const failures = [];
const requiredRuntimeRules = ["BASIS_POINTS", "DAMAGE_VARIANCE_MIN_BP", "DAMAGE_VARIANCE_MAX_BP", "SIM_RULE_VERSION"];
for (const rule of requiredRuntimeRules) {
  if (!runtimeRules.has(rule) || runtimeRules.get(rule) === "") failures.push(`RUNTIME_RULE_MISSING:${rule}`);
}

const damageBody = methodBody(formula, "ResolveDamage");
const scratchBody = methodBody(effect, "PopulateDamageDefenderScratch");
const scratchClearBody = methodBody(effect, "ClearScratchTable");
const defenderFields = fieldSet(damageBody, /\bdefender\.([A-Za-z_][A-Za-z0-9_]*)/g);
const copiedFields = fieldSet(scratchBody, /\bdefender\.([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(?:\([^=]*?)?target\.\1/g);
const clearsAllScratchKeys = /for\s+key\s+in\s+pairs\(scratch\)[\s\S]*scratch\[key\]\s*=\s*nil/.test(scratchClearBody);
for (const field of defenderFields) {
  if (!copiedFields.includes(field)) failures.push(`DEFENDER_FIELD_NOT_COPIED:${field}`);
}
if (!clearsAllScratchKeys) failures.push("SCRATCH_CLEAR_IS_NOT_EXHAUSTIVE");
if (!fixture.includes("_HeadlessCombatLogic:RunBattle")) failures.push("FIXTURE_DOES_NOT_EXECUTE_REAL_COMBAT");
if (!fixture.includes("firstFingerprint == secondFingerprint")) failures.push("FIXTURE_DOES_NOT_COMPARE_REPEAT_RUNS");
for (const scenario of ["MIXED_ATTRIBUTES", "TEMP_REDUCTION", "BOSS", "MANY_UNITS"]) {
  if (!fixture.includes(`id = "${scenario}"`)) failures.push(`FIXTURE_SCENARIO_MISSING:${scenario}`);
}

const runtimeLogArg = process.argv.indexOf("--runtime-log");
const committedRuntimeLog = path.join(root, "tools/msw/fixtures/combat_determinism_runtime.log");
const runtimeLogPath = runtimeLogArg >= 0 ? process.argv[runtimeLogArg + 1]
  : (fs.existsSync(committedRuntimeLog) ? committedRuntimeLog : "");
const runtimeFingerprints = {};
if (runtimeLogPath !== "") {
  const logPath = runtimeLogPath;
  if (!logPath) failures.push("RUNTIME_LOG_PATH_MISSING");
  else {
    const logText = read(path.resolve(logPath));
    for (const match of logText.matchAll(/DE-COMBAT-FIXTURE scenario=(\S+) match=(\S+) fingerprint=(\S+)/g)) {
      runtimeFingerprints[match[1]] = match[3];
      if (match[2] !== "true") failures.push(`RUNTIME_NON_DETERMINISTIC:${match[1]}`);
    }
    for (const scenario of ["MIXED_ATTRIBUTES", "TEMP_REDUCTION", "BOSS", "MANY_UNITS"]) {
      if (!runtimeFingerprints[scenario]) failures.push(`RUNTIME_FINGERPRINT_MISSING:${scenario}`);
    }
    if (!/DE-COMBAT-FIXTURE SUMMARY ok=true scenarios=4/.test(logText)) {
      failures.push("RUNTIME_SUMMARY_MISSING_OR_FAILED");
    }
    if (!/DE-COMBAT-FIXTURE CONTRACT collider=true taunt=true expiry=true/.test(logText)) {
      failures.push("RUNTIME_COLLIDER_TAUNT_CONTRACT_FAILED");
    }
  }
}

const sourcePin = crypto.createHash("sha256")
  .update([damageBody, scratchBody, fixture, ...requiredRuntimeRules.map((key) => `${key}=${runtimeRules.get(key)}`)].join("\n---\n"))
  .digest("hex");

const result = {
  ok: failures.length === 0,
  gate: "mLua-source-contract-and-runtime-fixture",
  simRuleVersion: runtimeRules.get("SIM_RULE_VERSION"),
  defenderFields,
  copiedFields,
  fixtureScenarios: 4,
  runtimeComparison: runtimeLogPath !== "",
  runtimeFingerprints,
  sourcePin,
  failures,
};

console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
