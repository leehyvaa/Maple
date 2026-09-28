"use strict";

// Check the headers declared by the active content generators, not the retired
// hidden-boss writer. This does not execute or publish generated content.
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../..");
const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const contentSource = fs.readFileSync(path.join(__dirname, "builders/generate_content_datasets.cjs"), "utf8");
const skillSource = fs.readFileSync(path.join(__dirname, "builders/generate_monster_skills.cjs"), "utf8");
const declared = new Map();
const contentPattern = /queueCsv\("([A-Za-z]+\.csv)",\s*(\[[^\]]*\])/g;
let match;
while ((match = contentPattern.exec(contentSource)) !== null) {
  declared.set(match[1], JSON.parse(match[2]));
}
const skillMatch = skillSource.match(/const headers = (\[[^\]]*\]);/);
if (skillMatch) declared.set("MonsterSkillData.csv", JSON.parse(skillMatch[1]));

const failures = [];
// Every queueCsv(...) call site (the function definition excluded) must declare a literal header the
// parser can read, plus the monster-skill generator's header. A fixed count went stale whenever a
// content dataset was added (mutation tables, 2026-09-25); deriving it keeps the "no unchecked
// generator output" guarantee without a number to maintain.
const callSites = [...contentSource.matchAll(/(^|[^A-Za-z0-9_.])queueCsv\(\s*"/gm)].length;
const expectedDeclarations = callSites + (skillSource.includes("const headers = [") ? 1 : 0);
if (callSites === 0 || declared.size !== expectedDeclarations) {
  failures.push(`GENERATOR_HEADER_DECLARATIONS count=${declared.size} expected=${expectedDeclarations}`);
}
for (const [fileName, headers] of declared) {
  const target = path.join(dataDir, fileName);
  if (!fs.existsSync(target)) {
    failures.push(`${fileName}:SHIPPED_CSV_MISSING`);
    continue;
  }
  const shipped = fs.readFileSync(target, "utf8").replace(/^\uFEFF/, "").split(/\r?\n/, 1)[0].split(",");
  if (JSON.stringify(shipped) !== JSON.stringify(headers)) {
    failures.push(`${fileName}:HEADER_DRIFT expected=${headers.join(",")} shipped=${shipped.join(",")}`);
  }
}
console.log(JSON.stringify({ checked: declared.size, failures }, null, 2));
if (failures.length > 0) process.exitCode = 1;
