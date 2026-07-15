"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { buildCanonicalPhase10Plan } = require("./generate_phase10_locale_visual_data.cjs");
const { readManifest } = require("./dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../..");
const DATA_DIR = path.join(ROOT, "RootDesk/MyDesk/Data/M2");
const failures = [];
let counts = {};

try {
  const manifest = readManifest(DATA_DIR);
  for (const legacyName of ["M2SkillData", "M2EquipmentData"]) {
    const entry = manifest.get(legacyName);
    if (!entry || entry.category !== "COMPATIBILITY") {
      failures.push(`${legacyName}: legacy snapshot must be declared COMPATIBILITY`);
    }
  }

  const plan = buildCanonicalPhase10Plan();
  counts = plan.counts;
  for (const [relativePath, generatedText] of plan.outputs) {
    if (relativePath === "M2SkillData.csv" || relativePath === "M2EquipmentData.csv") {
      failures.push(`${relativePath}: canonical generator must not own legacy compatibility snapshots`);
      continue;
    }
    const livePath = path.join(DATA_DIR, relativePath);
    const live = fs.existsSync(livePath) ? fs.readFileSync(livePath) : null;
    const generated = Buffer.from(generatedText, "utf8");
    if (live === null || !live.equals(generated)) failures.push(`${relativePath}: canonical generated output drift`);
  }
} catch (error) {
  failures.push(error.message);
}

const result = { ok: failures.length === 0, counts, failures };
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
