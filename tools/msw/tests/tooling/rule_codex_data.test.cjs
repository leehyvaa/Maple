"use strict";

// Rule codex game data: generated RuleCodexEntryData must match its server catalogs, every
// referenced locale key must exist, and the codex must not expose hidden tuning (event weights,
// hidden-boss triggers, drop tables).
const assert = require("node:assert/strict");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../../..");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");
const { loadLocaleCatalog } = require("../../lib/locale_catalog.cjs");

const dataDir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");
const check = spawnSync(process.execPath, ["tools/msw/builders/generate_rule_codex_data.cjs", "--check"], { cwd: root, encoding: "utf8" });
assert.equal(check.status, 0, `rule codex data drift:\n${check.stdout}\n${check.stderr}`);

const { headers, rows } = readCsv(path.join(dataDir, "RuleCodexEntryData.csv"));
assert.deepEqual(headers, ["entryKey", "category", "sortOrder", "titleKey", "bodyKey", "factsJson", "effectsJson", "enabled"]);
const categories = new Set(rows.map((row) => row.category));
for (const category of ["THEME", "DUNGEON", "MONSTER", "EQUIPMENT", "SKILL", "ITEM", "STATUS", "EVENT"]) {
  assert.ok(categories.has(category), `missing codex category ${category}`);
}
assert.equal(rows.filter((row) => row.category === "MONSTER").length, readCsv(path.join(dataDir, "MonsterFullData.csv")).rows.length);
assert.equal(rows.filter((row) => row.category === "EVENT").length, readCsv(path.join(dataDir, "EventData.csv")).rows.length);

const locale = loadLocaleCatalog(dataDir, { rootDir: root, strict: true });
for (const row of rows) {
  assert.ok(locale.byKey.has(row.titleKey), `${row.entryKey} title ${row.titleKey}`);
  if (row.bodyKey) assert.ok(locale.byKey.has(row.bodyKey), `${row.entryKey} body ${row.bodyKey}`);
  for (const fact of JSON.parse(row.factsJson)) {
    for (const key of [fact.l, fact.k, ...(fact.ks || [])].filter(Boolean)) assert.ok(locale.byKey.has(key), `${row.entryKey} fact ${key}`);
  }
  // Equipment option ops (e.g. RARE_REWARD_WEIGHT_RATE) are player-facing effects; only facts are checked.
  assert.doesNotMatch(row.factsJson, /weight|hidden_?boss|drop/i, `${row.entryKey} exposes hidden tuning`);
}
const manifest = readCsv(path.join(dataDir, "DataSetManifestData.csv")).rows.find((row) => row.dataSetName === "RuleCodexEntryData");
assert.ok(manifest && Number(manifest.minRows) === rows.length, "manifest row tracks the generated count");
console.log(`rule codex data ok: ${rows.length} entries`);
