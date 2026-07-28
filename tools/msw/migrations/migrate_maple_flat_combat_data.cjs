#!/usr/bin/env node
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const catalogDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");

function parseCsv(text) {
  const rows = [];
  let row = [];
  let cell = "";
  let quoted = false;
  const source = text.replace(/^\ufeff/, "");
  for (let index = 0; index < source.length; index += 1) {
    const char = source[index];
    if (quoted) {
      if (char === '"' && source[index + 1] === '"') {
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
      if (row.some((value) => value !== "")) rows.push(row);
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

function encodeCell(value) {
  const text = String(value ?? "");
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function stringifyCsv(rows) {
  return `\ufeff${rows.map((row) => row.map(encodeCell).join(",")).join("\r\n")}\r\n`;
}

function table(fileName) {
  const filePath = path.join(catalogDir, fileName);
  const rows = parseCsv(fs.readFileSync(filePath, "utf8"));
  const header = rows[0];
  return {
    filePath,
    header,
    rows: rows.slice(1).map((cells) => Object.fromEntries(header.map((name, index) => [name, cells[index] ?? ""]))),
  };
}

function save(data) {
  fs.writeFileSync(data.filePath, stringifyCsv([
    data.header,
    ...data.rows.map((row) => data.header.map((name) => row[name] ?? "")),
  ]));
}

function jsonCell(text, fallback) {
  return text ? JSON.parse(text) : fallback;
}

function nearestSelector(selector) {
  return ["FRONTMOST_ENEMY", "BACKMOST_ENEMY", "FARTHEST_ENEMY", "AIRBORNE_FIRST_THEN_NEAREST"]
    .includes(selector) ? "NEAREST_ENEMY" : selector;
}

const skills = table("SkillCatalogData.csv");
for (const row of skills.rows) {
  row.targetSelector = nearestSelector(row.targetSelector);
  if (row.kind === "ACTIVE") {
    const params = jsonCell(row.targetParamsJson, {});
    const tags = jsonCell(row.tagsJson, []);
    const requirements = jsonCell(row.requirementsJson, {});
    const isArea = row.targetSelector === "ALL_IN_BOX_ENEMIES";
    const isRanged = tags.includes("magic") || tags.includes("scout") || Number(requirements.weapon_range_min || 0) >= 3;
    params.hitType = isArea ? "AREA" : "SINGLE";
    params.boxWidth = params.boxWidth || (isRanged ? 6 : 1.5);
    params.boxHeight = params.boxHeight || 1.2;
    params.maxTargets = params.maxTargets || 6;
    if (row.skillId === "skill_shadow_attack") {
      params.reposition = { mode: "BEHIND_TARGET", offsetMilli: 700, yOffsetMilli: 300 };
    }
    row.targetParamsJson = JSON.stringify(params);
  }
  row.effectsJson = row.effectsJson
    .replaceAll("MODIFY_BACKLINE_ALLY_DAMAGE_REDUCTION_PP", "MODIFY_CLOSER_ALLY_DAMAGE_REDUCTION_PP")
    .replaceAll("BACKLINE_ALLIES", "CLOSER_ALLIES")
    .replaceAll("SELF_FRONTMOST", "SELF_NEAREST")
    .replaceAll("TARGET_FRONTMOST", "TARGET_NEAREST");
}
if (!skills.rows.some((row) => row.skillId === "skill_guardian_challenge")) {
  skills.rows.push({
    sortOrder: "39",
    skillId: "skill_guardian_challenge",
    legacyAlias: "SK_SLOT_39",
    skillClass: "SLOT",
    displayName: "수호자의 도전",
    grade: "MID",
    kind: "ACTIVE",
    targetSelector: "SELF",
    cooldownSec: "12",
    targetConditionJson: "",
    targetParamsJson: JSON.stringify({
      hitType: "SINGLE",
      boxWidth: 1.5,
      boxHeight: 1.2,
      maxTargets: 6,
      taunt: { radiusMilli: 6500, durationTicks: 80, maxTargets: 6 },
    }),
    triggerJson: "",
    tagsJson: JSON.stringify(["guard", "tank", "taunt"]),
    requirementsJson: JSON.stringify({ vit_min: 10 }),
    effectsJson: JSON.stringify([{ op: "TAUNT", radius_milli: 6500, duration_ticks: 80, max_targets: 6 }]),
    enabled: "true",
  });
}
save(skills);

const monsters = table("MonsterFullData.csv");
for (const row of monsters.rows) {
  const basic = jsonCell(row.basicAttackJson, {});
  basic.selector = nearestSelector(basic.selector);
  basic.hit_type = "SINGLE";
  basic.box_width = basic.box_width || (basic.projectile ? 6 : 1.5);
  basic.box_height = basic.box_height || 1.2;
  basic.max_targets = 1;
  row.basicAttackJson = JSON.stringify(basic);
  const patterns = jsonCell(row.patternsJson, []);
  for (const pattern of patterns) {
    pattern.selector = nearestSelector(pattern.selector);
    pattern.hit_type = pattern.selector === "ALL_IN_BOX_ENEMIES" ? "AREA" : "SINGLE";
    pattern.box_width = pattern.box_width || (pattern.hit_type === "AREA" ? 6 : 1.5);
    pattern.box_height = pattern.box_height || 1.2;
    pattern.max_targets = pattern.max_targets || (pattern.hit_type === "AREA" ? 6 : 1);
  }
  row.patternsJson = JSON.stringify(patterns);
}
save(monsters);

console.log(JSON.stringify({
  ok: true,
  skillRows: skills.rows.length,
  monsterRows: monsters.rows.length,
  formationSelectorsRemaining: skills.rows.filter((row) => /FRONTMOST|BACKMOST|AIRBORNE_FIRST/.test(JSON.stringify(row))).length
    + monsters.rows.filter((row) => /FRONTMOST|BACKMOST|AIRBORNE_FIRST/.test(JSON.stringify(row))).length,
}, null, 2));
