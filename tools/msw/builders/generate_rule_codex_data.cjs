#!/usr/bin/env node
"use strict";
// Rule codex game data (2026-10-03). The rule codex holds every player-facing game catalog, but those
// catalogs are server-only datasets. This generator projects their display-safe columns into the client
// dataset RuleCodexEntryData: themes, dungeons (incl. mutation), monsters, equipment, skills, items,
// status effects and events. Hand-written rule topics stay in HelpTopicData.
//   factsJson   [{l: labelKey, k: valueKey} | {l, ks: [valueKeys]} | {l, v: "plain number"}]
//   effectsJson skills: {rule: {skillId, grade, kind, targetSelector, cooldownSec, effects}};
//               equipment: {effects: [...options]} — both described at runtime by SkillDescriptionPresenterLogic.
// Left out on purpose: drop tables, event weights and hidden-boss triggers (not player-facing).
// Usage: node tools/msw/builders/generate_rule_codex_data.cjs --check | --publish | --dry-run
const fs = require("node:fs");
const path = require("node:path");
const { randomUUID } = require("node:crypto");
const { invariant, readCsv, serializeCsv, existingTextFormat, parseGenerationArgs, finalizeOutputs } = require("./dataset_generation_support.cjs");
const { loadLocaleCatalog, readExpectedCoreVersion } = require("../lib/locale_catalog.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const NAME = "RuleCodexEntryData";
const HEADERS = ["entryKey", "category", "sortOrder", "titleKey", "bodyKey", "factsJson", "effectsJson", "enabled"];
const mode = parseGenerationArgs(process.argv.slice(2), { rootDir: ROOT, liveDir: DATA });
const catalog = loadLocaleCatalog(DATA, { rootDir: ROOT, strict: true });
const rowsOf = (name) => readCsv(path.join(DATA, `${name}.csv`)).rows;
const C = "ui.autobattler.codex.";

const THEME = { FOREST: "ui.dispatch.027", LAVA: "ui.dispatch.028", SNOW: "ui.dispatch.029", RUINS: "ui.dispatch.030", CANYON: "ui.dispatch.031" };
const THEME_ALIAS = { GLACIER: "SNOW", VOLCANO: "LAVA", UNDERWATER: "CANYON" };
const GRADE = { LOWER: "ui.dispatch.019", LOW: "ui.dispatch.019", INTERMEDIATE: "ui.dispatch.021", MID: "ui.dispatch.021",
  UPPER: "ui.dispatch.023", HIGH: "ui.dispatch.023", HIGHEST: "ui.dispatch.025", TOP: "ui.dispatch.025", MUTATION: "ui.dispatch.094" };
const ELEMENT = (e) => `ui.warehouse.stat.element_${String(e || "none").toLowerCase()}`;
const DAMAGE = { PHYSICAL: "ui.warehouse.stat.physical", MAGIC: "ui.warehouse.stat.magic_type" };
const MONSTER_KIND = { NORMAL: `${C}value.kind_normal`, ELITE: `${C}value.kind_elite`, BOSS: `${C}value.kind_boss` };
const SLOT = { WEAPON: `${C}value.slot_weapon`, ARMOR: `${C}value.slot_armor`, ACCESSORY: `${C}value.slot_accessory` };
const STATUS_POLARITY = { BUFF: `${C}value.buff`, DEBUFF: `${C}value.debuff` };

function key(value) {
  invariant(catalog.byKey.has(value), `RULE_CODEX_LOCALE_MISSING:${value}`);
  return value;
}
const fact = (label, valueKey) => ({ l: key(label), k: key(valueKey) });
const plain = (label, value) => ({ l: key(label), v: String(value) });
const num = (value) => String(Number(Number(value).toFixed(2)));
const pct = (bp) => `${num(Number(bp) / 100)}%`;
const themeOf = (id) => THEME[THEME_ALIAS[id] || id];

function nameKey(prefixes, korean, label) {
  // Catalog rows keep a Korean display name; the shown name is the locale row with that text.
  const hit = catalog.rows.find((row) => row.ko === korean && prefixes.some((prefix) => row.Key.startsWith(prefix)));
  invariant(hit, `RULE_CODEX_NAME_MISSING:${label}:${korean}`);
  return hit.Key;
}

const entries = [];
function add(category, base, index, entry) {
  entries.push({ category, sortOrder: base + index, bodyKey: "", effectsJson: "", enabled: "true", ...entry,
    factsJson: JSON.stringify(entry.facts || []) });
}

// Themes: monster element, weakness, dodge bonus, dungeons and mutation weekdays.
// Only dispatchable rows: the classic rows retired by the 2026-10-24 merge stay in the catalog for saved runs.
const dungeons = rowsOf("DungeonCatalogData").filter((row) => row.enabled === "true" && row.dispatchable !== "false");
const mutation = rowsOf("MutationDungeonData").filter((row) => row.enabled === "true");
const rotation = rowsOf("MutationRotationData");
rowsOf("ContentThemeData").filter((row) => row.enabled === "true").forEach((row, index) => {
  const facts = [fact(`${C}fact.monster_element`, row.combatElement ? ELEMENT(row.combatElement) : `${C}value.none`),
    fact(`${C}fact.weak_element`, row.weakElement ? ELEMENT(row.weakElement) : `${C}value.none`)];
  if (Number(row.monsterDodgeBonusBp) > 0) facts.push(plain(`${C}fact.dodge_bonus`, pct(row.monsterDodgeBonusBp)));
  facts.push(plain(`${C}fact.dungeons`, dungeons.filter((d) => d.themeId === row.themeId).length + mutation.filter((d) => d.themeId === row.themeId).length));
  const mutationIds = new Set(mutation.filter((d) => d.themeId === row.themeId).map((d) => d.dungeonId));
  const days = [...new Set(rotation.filter((r) => mutationIds.has(r.dungeonId)).map((r) => Number(r.weekday)))].sort((a, b) => a - b);
  if (days.length) facts.push({ l: key(`${C}fact.mutation_days`), ks: days.map((d) => key(`${C}value.weekday_${d}`)) });
  add("THEME", 1000, index, { entryKey: `THEME:${row.themeId}`, titleKey: key(themeOf(row.themeId)), facts });
});

// Dungeons: grade, theme, recommended power and area count; mutation dungeons add their weekdays.
[...dungeons.sort((a, b) => Number(a.gradeOrder) - Number(b.gradeOrder) || a.dungeonId.localeCompare(b.dungeonId)), ...mutation].forEach((row, index) => {
  const isMutation = row.grade === "MUTATION";
  const title = isMutation ? nameKey(["ui.manual.mutation.dungeon."], row.displayName, row.dungeonId) : key(`dungeon.${row.dungeonId.toLowerCase()}`);
  const facts = [fact(`${C}fact.grade`, GRADE[row.grade]), fact(`${C}fact.theme`, themeOf(row.themeId)),
    plain(`${C}fact.recommended_power`, row.recommendedPower), plain(`${C}fact.node_count`, row.nodeCount)];
  if (isMutation) {
    const days = rotation.filter((r) => r.dungeonId === row.dungeonId).map((r) => Number(r.weekday)).sort((a, b) => a - b);
    facts.push({ l: key(`${C}fact.mutation_days`), ks: days.map((d) => key(`${C}value.weekday_${d}`)) });
  }
  add("DUNGEON", 2000, index, { entryKey: `DUNGEON:${row.dungeonId}`, titleKey: title, facts });
});

// Monsters: theme, grade, kind and combat stats.
const gradeRank = { LOW: 1, MID: 2, HIGH: 3, TOP: 4 };
rowsOf("MonsterFullData").sort((a, b) => (gradeRank[a.sourceGrade] || 9) - (gradeRank[b.sourceGrade] || 9)
  || a.themeId.localeCompare(b.themeId) || a.monsterId.localeCompare(b.monsterId)).forEach((row, index) => {
  const facts = [fact(`${C}fact.theme`, themeOf(row.themeId)), fact(`${C}fact.grade`, GRADE[row.sourceGrade]),
    fact(`${C}fact.kind`, MONSTER_KIND[row.monsterKind]), plain(`${C}fact.hp`, row.hp), plain(`${C}fact.attack`, row.attack),
    fact(`${C}fact.damage_type`, DAMAGE[row.damageType]), plain(`${C}fact.attack_interval`, num(Number(row.attackIntervalMs) / 1000))];
  if (Number(row.physicalReductionBp) > 0) facts.push(plain("ui.warehouse.stat.physical_reduction", pct(row.physicalReductionBp)));
  if (Number(row.magicReductionBp) > 0) facts.push(plain("ui.warehouse.stat.magic_reduction", pct(row.magicReductionBp)));
  if (Number(row.dodgeBp) > 0) facts.push(plain("ui.warehouse.stat.dodge", pct(row.dodgeBp)));
  add("MONSTER", 3000, index, { entryKey: `MONSTER:${row.monsterId}`, titleKey: key(row.localeKey), facts });
});

// Equipment: slot, level and weapon stats; armor/accessory options are described at runtime.
const slotRank = { WEAPON: 1, ARMOR: 2, ACCESSORY: 3 };
rowsOf("EquipmentCatalogData").filter((row) => row.enabled === "true").sort((a, b) => (slotRank[a.slot] || 9) - (slotRank[b.slot] || 9)
  || Number(a.level) - Number(b.level) || Number(a.sortOrder) - Number(b.sortOrder)).forEach((row, index) => {
  const facts = [fact(`${C}fact.slot`, SLOT[row.slot]), plain(`${C}fact.level`, row.level)];
  if (Number(row.attack) > 0) {
    facts.push(plain(row.damageType === "magic" ? "ui.warehouse.stat.magic" : "ui.warehouse.stat.attack", row.attack));
    facts.push(plain(`${C}fact.attack_interval`, num(row.attackIntervalSec)));
    facts.push(plain("ui.warehouse.stat.range", num(row.range)));
    if (Number(row.criticalRate) > 0) facts.push(plain("ui.warehouse.stat.critical_chance", `${num(Number(row.criticalRate) * 100)}%`));
    facts.push(fact("ui.warehouse.stat.attack_element", ELEMENT(row.element || "none")));
    if (Number(row.elementRatio) > 0) facts.push(plain("ui.warehouse.stat.element_share", `${num(Number(row.elementRatio) * 100)}%`));
  }
  if (Number(row.physicalReduction) > 0) facts.push(plain("ui.warehouse.stat.physical_reduction", `${num(Number(row.physicalReduction) * 100)}%`));
  if (Number(row.magicReduction) > 0) facts.push(plain("ui.warehouse.stat.magic_reduction", `${num(Number(row.magicReduction) * 100)}%`));
  const options = JSON.parse(row.optionsJson || "[]");
  add("EQUIPMENT", 4000, index, { entryKey: `EQUIPMENT:${row.templateId}`,
    titleKey: nameKey([`equipment.${row.slot.toLowerCase()}.`], row.displayName, row.templateId), facts,
    effectsJson: options.length ? JSON.stringify({ effects: options }) : "" });
});

// Skills: the shared skill presenter writes grade, kind and effects, so no separate facts.
const skillGradeRank = { COMMON: 1, RARE: 2, EPIC: 3, LEGENDARY: 4, ULTIMATE: 5 };
rowsOf("SkillCatalogData").filter((row) => row.enabled === "true").sort((a, b) => a.skillClass.localeCompare(b.skillClass)
  || (skillGradeRank[a.grade] || 9) - (skillGradeRank[b.grade] || 9) || Number(a.sortOrder) - Number(b.sortOrder)).forEach((row, index) => {
  const rule = { skillId: row.skillId, grade: row.grade, kind: row.kind, targetSelector: row.targetSelector,
    cooldownSec: Number(row.cooldownSec) || 0, effects: JSON.parse(row.effectsJson || "[]") };
  add("SKILL", 5000, index, { entryKey: `SKILL:${row.skillId}`,
    titleKey: nameKey(["skill.slot.", "skill.unique."], row.displayName, row.skillId),
    effectsJson: JSON.stringify({ rule }) });
});

// Items: enabled growth items with their own name and description.
rowsOf("GrowthItemCatalogData").filter((row) => row.enabled === "true" && row.titleKey && row.descriptionKey).forEach((row, index) => {
  add("ITEM", 6000, index, { entryKey: `ITEM:${row.itemId}`, titleKey: key(row.titleKey), bodyKey: key(row.descriptionKey) });
});

// Status effects: buff/debuff with their description.
rowsOf("CombatStatusPresentationData").filter((row) => row.enabled === "true")
  .sort((a, b) => Number(a.sortOrder) - Number(b.sortOrder)).forEach((row, index) => {
  add("STATUS", 7000, index, { entryKey: `STATUS:${row.statusId}`, titleKey: key(row.titleLocaleKey),
    bodyKey: key(row.descriptionLocaleKey), facts: [fact(`${C}fact.polarity`, STATUS_POLARITY[row.polarity])] });
});

// Events: where each one appears and its choices (no weights, odds or hidden-boss triggers).
const choices = rowsOf("EventChoiceData").sort((a, b) => Number(a.sortOrder) - Number(b.sortOrder));
rowsOf("EventData").sort((a, b) => a.poolKind.localeCompare(b.poolKind) || a.themeId.localeCompare(b.themeId)
  || a.eventId.localeCompare(b.eventId)).forEach((row, index) => {
  const where = row.poolKind === "COMMON" || !themeOf(row.themeId) ? `${C}value.all_themes` : themeOf(row.themeId);
  add("EVENT", 8000, index, { entryKey: `EVENT:${row.eventId}`, titleKey: key(row.localeKey),
    bodyKey: row.promptLocaleKey ? key(row.promptLocaleKey) : "", facts: [fact(`${C}fact.appears`, where),
      { l: key(`${C}fact.choices`), ks: choices.filter((c) => c.eventId === row.eventId).map((c) => key(c.localeKey)) }] });
});

invariant(new Set(entries.map((e) => e.entryKey)).size === entries.length, "RULE_CODEX_DUPLICATE_KEY");
const outputs = new Map();
const csvPath = path.join(DATA, `${NAME}.csv`);
outputs.set(`${NAME}.csv`, serializeCsv(HEADERS, entries, existingTextFormat(csvPath, { bom: true })));
const wrapperPath = path.join(DATA, `${NAME}.userdataset`);
if (!fs.existsSync(wrapperPath)) {
  const id = randomUUID();
  outputs.set(`${NAME}.userdataset`, `${JSON.stringify({ Id: "", GameId: "", EntryKey: `userdataset://${id}`,
    ContentType: "x-mod/userdataset", Content: "", Usage: 0, UsePublish: 1, UseService: 0,
    CoreVersion: readExpectedCoreVersion(ROOT), StudioVersion: "0.1.0.0", DynamicLoading: 0,
    ContentProto: { Use: "Json", Json: { name: NAME, id, serveronly: false, syncDataSetWebUrl: "", dynamicloading: 0 } } }, null, 2)}\n`);
}
const manifestPath = path.join(DATA, "DataSetManifestData.csv");
const manifest = fs.readFileSync(manifestPath, "utf8");
const eol = manifest.includes("\r\n") ? "\r\n" : "\n";
const manifestRow = `${NAME},CONTENT,entryKey,${entries.length},MINIMUM,Generated by generate_rule_codex_data.cjs from server catalogs for the rule codex`;
const manifestLines = manifest.split(eol);
const at = manifestLines.findIndex((line) => line.startsWith(`${NAME},`));
if (at >= 0) manifestLines[at] = manifestRow;
else manifestLines.splice(manifestLines[manifestLines.length - 1] === "" ? manifestLines.length - 1 : manifestLines.length, 0, manifestRow);
// The manifest lists itself with an EXACT row count (DATASET_MANIFEST_SELF_CARDINALITY_INVALID otherwise).
const selfAt = manifestLines.findIndex((line) => line.startsWith("DataSetManifestData,"));
invariant(selfAt > 0, "dataset manifest: missing self row");
manifestLines[selfAt] = manifestLines[selfAt].replace(/^(DataSetManifestData,[^,]*,[^,]*,)\d+(,EXACT,)/,
  `$1${manifestLines.join("\n").split(/\r?\n/).slice(1).filter((line) => line !== "").length}$2`);
outputs.set("DataSetManifestData.csv", manifestLines.join(eol));
const result = finalizeOutputs({ liveDir: DATA, mode, label: "rule-codex", outputs });
const counts = entries.reduce((acc, e) => ({ ...acc, [e.category]: (acc[e.category] || 0) + 1 }), {});
console.log(JSON.stringify({ ok: true, entries: entries.length, counts, ...result }));
