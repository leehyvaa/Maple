#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../..");
const catalogDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  for (const char of text.replace(/^\ufeff/, "")) {
    if (quoted) {
      if (char === '"') quoted = false;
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

function objects(fileName) {
  const rows = parseCsv(fs.readFileSync(path.join(catalogDir, fileName), "utf8"));
  const header = rows[0];
  return rows.slice(1).filter((row) => row.some(Boolean))
    .map((row) => Object.fromEntries(header.map((name, index) => [name, row[index] ?? ""])));
}

const spatial = objects("CombatSpatialRuleData.csv");
const reachRules = objects("WeaponReachRuleData.csv");
const equipment = objects("EquipmentCatalogData.csv");
const pxPerWorld = Number(spatial.find((row) => row.ruleId === "WEAPON_PX_PER_WORLD_UNIT")?.value);
const failures = [];
const warnings = [];
const thresholdPx = 1;

for (const rule of reachRules) {
  const expected = Number(rule.reachMilli) / 1000 * pxPerWorld;
  const delta = Math.abs(Number(rule.spriteSwingWidthPx) - expected);
  if (!Number.isFinite(expected) || !Number.isFinite(delta)) failures.push(`INVALID_RULE:${rule.weaponType}`);
  else if (delta > thresholdPx) warnings.push(`SWING_WIDTH_MISMATCH:${rule.weaponType}:deltaPx=${delta}`);
}
for (const item of equipment.filter((row) => row.slot === "WEAPON" && row.reachMilliOverride !== "")) {
  const value = Number(item.reachMilliOverride);
  if (!Number.isInteger(value) || value <= 0) failures.push(`INVALID_OVERRIDE:${item.templateId}`);
}

const result = {
  ok: failures.length === 0 && warnings.length === 0,
  weaponTypes: reachRules.length,
  equipmentOverrides: equipment.filter((row) => row.reachMilliOverride !== "").length,
  pxPerWorld,
  thresholdPx,
  warnings,
  failures,
};
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
