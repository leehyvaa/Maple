"use strict";

const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const root = path.resolve(__dirname, "../..");
const dir = path.join(root, "RootDesk/MyDesk/Data/Catalogs");

function read(name) {
  const text = fs.readFileSync(path.join(dir, name + ".csv"), "utf8").replace(/^\ufeff/, "");
  const rows = []; let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (c === '"' && quoted && text[i + 1] === '"') { cell += '"'; i++; }
    else if (c === '"') quoted = !quoted;
    else if (c === ',' && !quoted) { row.push(cell); cell = ""; }
    else if (c === '\n' && !quoted) { rows.push([...row, cell.replace(/\r$/, "")]); row = []; cell = ""; }
    else cell += c;
  }
  if (cell || row.length) rows.push([...row, cell.replace(/\r$/, "")]);
  assert.equal(quoted, false, name + " CSV quotes");
  const headers = rows.shift();
  return rows.map(values => {
    assert.equal(values.length, headers.length, name + " CSV columns");
    return Object.fromEntries(headers.map((key, i) => [key, values[i]]));
  });
}

// Neutral stationary target, primary stat 20 => base offense 60. One windup tick,
// then weapon cooldown ticks before the next windup. Random damage has mean 1.
function baseline30s(weapon) {
  const interval = Math.round(Number(weapon.attackIntervalSec) * 1000);
  let hits = 0;
  for (let tick = 2; tick <= 600; tick += Math.ceil(interval / 50) + 1) hits++;
  const perHit = Math.floor((60 + Number(weapon.attack)) * interval / 1000 + 1e-9);
  const bareHit = Math.floor(60 * interval / 1000 + 1e-9);
  return { hits, damage: hits * perHit,
    powerScore: Math.round((perHit - bareHit) * hits * 1.015 / 15) };
}

const catalog = read("EquipmentCatalogData");
const active = catalog.filter(x => x.enabled === "true" && x.slot === "WEAPON" && x.dropEnabled === "true");
const sources = new Map(read("WeaponSourceData").map(x => [x.sourceItemId, x]));
const visuals = new Map(read("EquipmentVisualData").map(x => [x.templateId, x]));
const sourceVisuals = new Map(read("WeaponSourceVisualData").map(x => [x.sourceItemId, x]));
const aliases = new Map(read("EquipmentData").map(x => [x.equipmentId, x]));
const master = JSON.parse(fs.readFileSync(path.join(root, "master/equipment.json"), "utf8"));
const locale = new Map(read("LocaleCharacterData").map(x => [x.Key, x]));
const swords = [1302000,1302007,1302002,1302008,1302009,1302010,1302011,1302012,1302018,1302023];
const staffs = [1382000,1382004,1382002,1382017,1382019,1382001,1382006,1382007,1382010,1382008];
const bows = [1452002,1452003,1452001,1452000,1452005,1452007,1452008,1452004,1452011,1452017];
// The master manifest labels equipment.json as a historical reference, not a
// generator input. Keep its launch benchmark intact without overwriting or
// rejecting independently balanced runtime attack or range values in the canonical CSV.
const launchById = new Map();
const runtimeAttackChanges = [];
assert.equal(active.length, 30);
assert.equal(catalog.length, 82);
const manifest = read("DataSetManifestData").find(r => r.dataSetName === "EquipmentData");
assert.equal(manifest.cardinalityMode, "EXACT");
assert.equal(aliases.size, Number(manifest.minRows), "startup equipment row-count contract");
assert.equal(catalog.filter(x => x.slot === "WEAPON" && x.dropEnabled === "false").length, 20);
assert.deepEqual(active.map(x => Number(x.sourceItemId)), [...swords, ...staffs, ...bows]);
for (const w of active) {
  const source = sources.get(w.sourceItemId), visual = visuals.get(w.templateId);
  const staff = w.templateId.startsWith("wp_staff_");
  const bow = w.templateId.startsWith("wp_bow_");
  const ids = bow ? bows : staff ? staffs : swords;
  const level = ids.indexOf(Number(w.sourceItemId)) + 1;
  assert.equal(Number(w.level), level);
  assert.equal(w.damageType, staff ? "magic" : "physical");
  assert.equal(source.weaponCategory, bow ? "BOW" : staff ? "STAFF" : "ONE_HANDED_SWORD");
  assert.ok(Number(source.requiredLevel || JSON.parse(source.requirementsJson)["REQ LEV"] || 0) <= 90);
  assert.equal(w.displayName, source.displayName);
  assert.equal(Number(w.rangeBonusCells), bow ? 2 : staff ? 3 : 0);
  assert.equal(Number(w.range), 1 + Number(w.rangeBonusCells));
  assert.equal(Number(w.reachMilliOverride), Number(w.range) * 1000);
  assert.equal(visual.avatarItemRuid, sourceVisuals.get(w.sourceItemId).avatarItemRuid);
  assert.match(visual.avatarItemRuid, /^[a-f0-9]{32}$/);
  assert.equal(visual.iconImageRuid, "thumbnail://" + visual.avatarItemRuid);
  const mapping = aliases.get(w.legacyAlias), model = master.weapons.find(x => x.id === w.templateId);
  if (!bow) assert.ok(model, w.templateId + " historical identity");
  assert.equal(locale.get(mapping.localeKey).ko, w.displayName);
  // Runtime display power depends only on equipment level. Individual math
  // values stay in research reports; launch scores remain historical evidence.
  if (!bow) {
  for (const [csv, json] of [["level","level"],
    ["attackIntervalSec","base_attack_interval_sec"]]) {
    assert.equal(Number(w[csv]), model[json], w.templateId + " master " + json);
  }
  assert.ok(Number.isSafeInteger(Number(w.attack)) && Number(w.attack) > 0,
    w.templateId + " current attack must be a positive integer");
  const launch = { ...w, attack: String(model.attack) };
  launchById.set(w.templateId, launch);
  if (Number(w.attack) !== model.attack) {
    runtimeAttackChanges.push({ id: w.templateId, launchAttack: model.attack, currentAttack: Number(w.attack) });
  }
  assert.equal(model.drop_enabled, true);
  assert.equal(model.power_score, baseline30s(launch).powerScore, w.templateId + " historical launch power");
  } else {
    assert.equal(visual.avatarSlot, "TWO_HANDED_WEAPON");
    // 2026-10-06: bows are the rapid-fire family (0.7s), with no separate critical bonus.
    assert.equal(Number(w.attackIntervalSec), 0.7);
    assert.ok(Number.isSafeInteger(Number(w.attack)) && Number(w.attack) > 0);
  }
  assert.equal(Number(mapping.power), Number(w.powerScore));
  assert.ok(Number.isSafeInteger(Number(w.powerScore)) && Number(w.powerScore) >= 0,
    w.templateId + " current level display score must be a nonnegative integer");
  const publicLevelRule = read("SkillPowerScoreData").find(r => r.enabled === "true"
    && r.sourceKind === "EQUIPMENT_WEAPON_LEVEL" && Number(r.sourceKey) === Number(w.level));
  assert.ok(publicLevelRule, w.templateId + " missing public equipment level rule");
  assert.equal(Number(w.powerScore), Number(publicLevelRule.powerScore));
}
const balance = [];
for (let level = 1; level <= 10; level++) {
  const pair = active.filter(w => Number(w.level) === level && !w.templateId.startsWith("wp_bow_"));
  assert.equal(pair.length, 2);
  const sword = pair.find(w => w.damageType === "physical"), staff = pair.find(w => w.damageType === "magic");
  assert.ok(Number(sword.attackIntervalSec) < Number(staff.attackIntervalSec));
  assert.ok(Number(sword.attack) > Number(staff.attack));
  const a = baseline30s(launchById.get(sword.templateId)), b = baseline30s(launchById.get(staff.templateId));
  const deviation = Math.abs(a.damage - b.damage) / Math.max(a.damage, b.damage);
  assert.ok(deviation <= 0.15, "same-level baseline damage deviation " + level);
  balance.push({ level, swordDamage: a.damage, staffDamage: b.damage, deviationPct: +(100 * deviation).toFixed(2) });
}
// Base (FOREST) weights: each grade owns a disjoint level range (LOW 1-3, MID 4-6, HIGH 7-8, TOP 9-10).
const expectedLevels = {
  LOW: [[1,5000],[2,3500],[3,1500]],
  MID: [[4,5000],[5,3500],[6,1500]],
  HIGH: [[7,8000],[8,2000]],
  TOP: [[9,9800],[10,200]]
};
// 2026-10-06 tier pacing curve (09a17626, economy appendix): retain exact odds,
// including TOP's 98/2 level split, without changing the authored drop tables.
const expectedNormalEquipmentChanceBp = { LOW: 1000, MID: 500, HIGH: 300, TOP: 200 };
const reachable = new Set();
for (const grade of read("SettlementProgressionGradeData")) {
  assert.equal(Number(grade.normalEquipmentChanceBp), expectedNormalEquipmentChanceBp[grade.grade],
    grade.grade + " normal equipment chance");
  assert.equal(Number(grade.bossEquipmentChanceBp), 10000);
  assert.deepEqual(JSON.parse(grade.equipmentLevelWeightsJson).map(x => [x.level, x.weight]), expectedLevels[grade.grade]);
  const themed = JSON.parse(grade.themeEquipmentLevelWeightsJson);
  assert.deepEqual(Object.keys(themed).sort(), ["CANYON", "FOREST", "LAVA", "RUINS", "SNOW"]);
  for (const rows of Object.values(themed)) {
    assert.deepEqual(rows.map(x => x.level), expectedLevels[grade.grade].map(x => x[0]), grade.grade + " theme range");
  }
  assert.deepEqual(JSON.parse(grade.equipmentSlotWeightsJson).map(x => [x.slot, x.weight]),
    [["WEAPON",3500],["ARMOR",3500],["ACCESSORY",3000]]);
  for (const [level] of expectedLevels[grade.grade]) {
    const pool = active.filter(w => Number(w.level) === level);
    assert.equal(pool.length, 3, grade.grade + " weapon level " + level);
    pool.forEach(w => reachable.add(w.templateId));
  }
}
assert.equal(reachable.size, 30, "all thirty obtainable across the four grade ranges");
console.log(JSON.stringify({ ok: true, activeWeapons: active.length, reachable: reachable.size,
  balanceScope: "HISTORICAL_STATIONARY_LAUNCH_REFERENCE", balance, runtimeAttackChanges,
  currentBattleGrowthVerified: false,
  currentBalanceEvidence: "SimulationReports/item-skill-balance-20260927/APPLIED_CHANGES_KO.md" }, null, 2));
