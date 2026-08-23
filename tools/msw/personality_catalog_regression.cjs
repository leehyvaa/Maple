#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const scriptRoot = path.join(root, "RootDesk/MyDesk");

// Resolve by file name instead of a fixed folder path. The folder layout moved twice
// (Character/ -> Catalog/) and the hard-coded path made this script fail with ENOENT
// while audit_release.cjs never called it, so nobody noticed. See plan section 9.2 R-4.
function resolveScript(fileName) {
  const matches = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name === fileName) matches.push(full);
    }
  };
  walk(scriptRoot);
  if (matches.length === 0) throw new Error(`SCRIPT_NOT_FOUND:${fileName}`);
  if (matches.length > 1) {
    const relatives = matches.map((item) => path.relative(root, item).replace(/\\/g, "/"));
    throw new Error(`SCRIPT_AMBIGUOUS:${fileName}:${relatives.join("|")}`);
  }
  return matches[0];
}

const csvPath = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PersonalityData.csv");
const policyPath = resolveScript("PersonalityPolicyLogic.mlua");
const catalogPath = resolveScript("PersonalityCatalogLogic.mlua");

function parseRow(line) {
  const match = line.match(/^(\d+),([^,]+),(\d+),([^,]+),([^,]+),([^,]+),([^,]+),([^,]+),"(.*)",(true|false)$/);
  if (!match) throw new Error(`CSV_PARSE:${line}`);
  return {
    sortOrder: Number(match[1]),
    tag: match[2],
    weight: Number(match[3]),
    traitNameSource: match[4],
    namePrefixSource: match[5],
    traitNameLocaleKey: match[6],
    namePrefixLocaleKey: match[7],
    descriptionLocaleKey: match[8],
    modifiers: JSON.parse(match[9].replace(/""/g, '"')),
    enabled: match[10] === "true",
  };
}

function legacyRoll(seed, maximum) {
  return Math.abs(seed * 1103515245 + 12345) % maximum;
}

function selectTag(seed, definitions, totalWeight) {
  const roll = legacyRoll(seed, totalWeight);
  let cumulative = 0;
  for (const definition of definitions) {
    cumulative += definition.weight;
    if (roll < cumulative) return definition.tag;
  }
  return definitions[0].tag;
}

const rows = fs.readFileSync(csvPath, "utf8").trim().split(/\r?\n/).slice(1).map(parseRow);
const definitions = rows.filter((row) => row.enabled).sort((a, b) => a.sortOrder - b.sortOrder);
const expected = {
  BOLD: { attackScoreFlat: 10, retreatScoreFlat: -10, firstStrikeDamageBp: 300 },
  CAUTIOUS: { traceCheckBonusBp: 500, trapCheckBonusBp: 500, mobilityFlat: -1 },
  COMPASSIONATE: { healingDoneBp: 500 },
  CUNNING: { ambushDamageBp: 500 },
  LUCKY: { partyLuckCalcFlat: 2, luckySkillEffectBp: 500, damageDoneBp: -200 },
  CHARISMATIC: { charismaAuraFlat: 1 },
};

let mismatches = 0;
for (const definition of definitions) {
  if (JSON.stringify(definition.modifiers) !== JSON.stringify(expected[definition.tag])) mismatches += 1;
}
const totalWeight = definitions.reduce((sum, definition) => sum + definition.weight, 0);
for (let seed = -100000; seed <= 100000; seed += 1) {
  const before = selectTag(seed, definitions, totalWeight);
  const snapshot = structuredClone({ definitions, totalWeight });
  const after = selectTag(seed, snapshot.definitions, snapshot.totalWeight);
  if (before !== after) mismatches += 1;
}

const policy = fs.readFileSync(policyPath, "utf8");
const catalog = fs.readFileSync(catalogPath, "utf8");
const result = {
  rows: rows.length,
  traits: definitions.length,
  totalWeight,
  selectionSeeds: 200001,
  mismatches,
  policyDirectDataService: (policy.match(/_DataService/g) || []).length,
  catalogDefensiveDefinition: /GetDefinition[\s\S]*CopyValue\(self\.DefinitionsByTag/.test(catalog),
  catalogDefensiveWeighted: /GetWeightedDefinitionSnapshot[\s\S]*CopyValue\(self\.WeightedDefinitions/.test(catalog),
};

console.log(JSON.stringify(result, null, 2));
if (result.mismatches !== 0 || result.policyDirectDataService !== 0
  || !result.catalogDefensiveDefinition || !result.catalogDefensiveWeighted) process.exitCode = 1;
