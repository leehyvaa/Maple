#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const ROOT = path.resolve(__dirname, "../../..");
const DATA = path.join(ROOT, "RootDesk", "MyDesk", "Data", "Catalogs");

function parseCsv(text) {
  const source = text.replace(/^\uFEFF/, "");
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === "\"" && source[index + 1] === "\"") {
        cell += "\"";
        index += 1;
      } else if (char === "\"") quoted = false;
      else cell += char;
    } else if (char === "\"") quoted = true;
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
  if (cell !== "" || row.length > 0) {
    row.push(cell.replace(/\r$/, ""));
    rows.push(row);
  }
  return rows;
}

function records(name) {
  const rows = parseCsv(fs.readFileSync(path.join(DATA, `${name}.csv`), "utf8"));
  const header = rows[0];
  return rows.slice(1).filter((row) => row.some(Boolean)).map((row) =>
    Object.fromEntries(header.map((column, index) => [column, row[index] ?? ""])));
}

const skills = records("SkillCatalogData");
const presentation = new Map(records("SkillPresentationData").map((row) => [row.skillId, row]));
const visuals = new Map(records("SkillVisualData").map((row) => [row.skillId, row]));
const aliases = records("SkillAliasData");
const aliasesBySkill = new Map();
for (const row of aliases) {
  if (!aliasesBySkill.has(row.skillId)) aliasesBySkill.set(row.skillId, []);
  aliasesBySkill.get(row.skillId).push(row.alias);
}
const combatSkills = records("CombatSkillData");
const combatEffects = records("CombatEffectData");
const combatBySkill = new Map();
for (const row of combatSkills) {
  if (!combatBySkill.has(row.skillId)) combatBySkill.set(row.skillId, []);
  combatBySkill.get(row.skillId).push({
    ownerKind: row.ownerKind,
    ownerIndex: Number(row.ownerIndex),
    targetRule: row.targetRule,
    windupTicks: Number(row.windupTicks),
    recoveryTicks: Number(row.recoveryTicks),
    cooldownTicks: Number(row.cooldownTicks),
  });
}
const effectCountBySkill = new Map();
for (const row of combatEffects) effectCountBySkill.set(row.skillId, (effectCountBySkill.get(row.skillId) || 0) + 1);

const requestedId = process.argv.find((value) => value.startsWith("--id="))?.slice("--id=".length);
const includeDisabled = process.argv.includes("--all");
const compact = process.argv.includes("--summary") && !requestedId;
const issues = [];
const rows = [];
for (const skill of skills) {
  if (!includeDisabled && skill.enabled !== "true") continue;
  if (requestedId && skill.skillId !== requestedId) continue;
  const present = presentation.get(skill.skillId);
  const visual = visuals.get(skill.skillId);
  if (!present) issues.push(`${skill.skillId}:MISSING_PRESENTATION`);
  if (!visual) issues.push(`${skill.skillId}:MISSING_VISUAL`);
  if (present && present.displayName !== skill.displayName) issues.push(`${skill.skillId}:DISPLAY_NAME_DRIFT`);
  rows.push({
    sortOrder: Number(skill.sortOrder),
    skillId: skill.skillId,
    skillClass: skill.skillClass,
    grade: skill.grade,
    kind: skill.kind,
    displayName: present?.displayName || skill.displayName,
    cooldownSec: Number(skill.cooldownSec),
    targetSelector: skill.targetSelector,
    aliases: (aliasesBySkill.get(skill.skillId) || []).sort(),
    visual: visual ? {
      stateKey: visual.stateKey,
      bodyActionStateName: visual.bodyActionStateName,
      coreActionCandidate: visual.coreActionCandidate,
      effectRuid: visual.effectRuid,
      projectileRuid: visual.projectileRuid,
      rendererContract: visual.rendererContract,
    } : null,
    realTimeCombatBindings: combatBySkill.get(skill.skillId) || [],
    combatEffectNodes: effectCountBySkill.get(skill.skillId) || 0,
  });
}
rows.sort((left, right) => left.sortOrder - right.sortOrder || left.skillId.localeCompare(right.skillId));

const gradeCounts = {};
const classCounts = {};
for (const row of rows) {
  gradeCounts[row.grade] = (gradeCounts[row.grade] || 0) + 1;
  classCounts[row.skillClass] = (classCounts[row.skillClass] || 0) + 1;
}

const report = {
  sourceOfTruth: {
    definition: "RootDesk/MyDesk/Data/Catalogs/SkillCatalogData.csv",
    presentation: "RootDesk/MyDesk/Data/Catalogs/SkillPresentationData.csv",
    visual: "RootDesk/MyDesk/Data/Catalogs/SkillVisualData.csv",
    compatibilityAliases: "RootDesk/MyDesk/Data/Catalogs/SkillAliasData.csv",
    realTimeCombatTiming: "RootDesk/MyDesk/Data/Catalogs/CombatSkillData.csv",
    realTimeCombatEffects: "RootDesk/MyDesk/Data/Catalogs/CombatEffectData.csv",
  },
  counts: { selected: rows.length, byGrade: gradeCounts, byClass: classCounts },
  issues,
  skills: compact ? undefined : rows,
};
console.log(JSON.stringify(report, null, 2));

if (issues.length > 0) process.exitCode = 1;
