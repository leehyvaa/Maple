"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const { readCsv, parseCsvText, expectHeaders, indexBy, serializeCsv } = require("../builders/dataset_generation_support.cjs");
const DATASET = "CombatVisualPresetData";
const fields = ["x", "y", "scaleX", "scaleY", "rotation"];

function catalog(root, name) {
  return readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs", name + ".csv")).rows;
}

function catalogIds(root) {
  return {
    monsters: new Set(catalog(root, "MonsterVisualData").map(r => r.monsterId)),
    weapons: new Set(catalog(root, "EquipmentVisualData").filter(r => /WEAPON/.test(r.avatarSlot)).map(r => r.templateId)),
    skills: new Set([...catalog(root, "MonsterSkillData").map(r => r.skillId),
      ...catalog(root, "UniqueSkillEvolutionData").map(r => r.stageSkillId)]),
  };
}

function validKey(key, ids) {
  const p = key.split(":");
  const actor = id => id === "CHARACTER" || ids.monsters.has(id);
  if (p[0] === "ACTOR") return p.length === 2 && actor(p[1]);
  if (p[0] === "HUD") return p.length === 3 && actor(p[1]) && ["HP", "STATUS", "DAMAGE", "CUE"].includes(p[2]);
  if (p[0] === "HIT") return p.length === 2 && actor(p[1]);
  if (p[0] === "SKILL") return p.length === 3 && ids.skills.has(p[1]) && ["CAST", "HIT", "PROJECTILE", "AREA"].includes(p[2]);
  if (p[0] === "BASIC") return p.length === 3 && (ids.weapons.has(p[1]) || ids.monsters.has(p[1]) || p[1] === "UNARMED") && ["CAST", "HIT", "PROJECTILE"].includes(p[2]);
  return p[0] === "EFFECT" && p.length === 2 && /^[a-f0-9]{32}$/i.test(p[1]);
}

function validatePresets(presets, ids) {
  if (!presets || typeof presets !== "object" || Array.isArray(presets) && presets.length !== 0 || Object.keys(presets).length > 8192) throw new Error("INVALID_PRESETS");
  const clean = Object.create(null);
  for (const [key, value] of Object.entries(presets)) {
    const monsterActor = key.startsWith("ACTOR:") && ids.monsters.has(key.slice(6));
    if (!validKey(key, ids) || !value || typeof value !== "object" ||
        Object.keys(value).some(f => !fields.includes(f) && !(f === "playRate" && monsterActor))) throw new Error("INVALID_PRESET_KEY_OR_FIELDS");
    clean[key] = {};
    for (const f of fields) {
      const n = value[f];
      if (typeof n !== "number" || !Number.isFinite(n) ||
          (f.startsWith("scale") ? n < .05 || n > 10 : Math.abs(n) > (f === "rotation" ? 360 : 2000))) throw new Error("INVALID_TRANSFORM");
      clean[key][f] = n;
    }
    if (Object.hasOwn(value, "playRate")) {
      if (typeof value.playRate !== "number" || !Number.isFinite(value.playRate) || value.playRate < .1 || value.playRate > 5) throw new Error("INVALID_PLAY_RATE");
      clean[key].playRate = value.playRate;
    }
  }
  return clean;
}

function validateScene(scene, ids) {
  if (!scene || typeof scene !== "object" || Array.isArray(scene)) throw new Error("INVALID_SCENE");
  const { weaponId = "wp_rust_sword", attackSpeed = 1, monsterId = "mon_slime", monsterAttacks = false,
    positions = [{ x: 200, y: 0 }], selectedTarget = 1, skillId = "", basicAttack = false, showSamples = true } = scene;
  if (!(ids.weapons.has(weaponId) || weaponId === "UNARMED") || !ids.monsters.has(monsterId) ||
      (skillId !== "" && !ids.skills.has(skillId)) || !Number.isFinite(attackSpeed) || attackSpeed < .1 || attackSpeed > 5 ||
      typeof monsterAttacks !== "boolean" || typeof basicAttack !== "boolean" || typeof showSamples !== "boolean" ||
      !Array.isArray(positions) || positions.length < 1 || positions.length > 6 ||
      !Number.isInteger(selectedTarget) || selectedTarget < 1 || selectedTarget > positions.length) throw new Error("INVALID_SCENE");
  for (const p of positions) {
    if (!p || !Number.isFinite(p.x) || !Number.isFinite(p.y) || Math.abs(p.x) > 380 || Math.abs(p.y) > 170 ||
        !ids.monsters.has(p.monsterId || monsterId)) throw new Error("INVALID_POSITION");
  }
  return { weaponId, attackSpeed, monsterId, monsterAttacks, positions: positions.map(p => ({ x: p.x, y: p.y, monsterId: p.monsterId || monsterId })),
    selectedTarget, skillId, basicAttack, showSamples };
}

class PresetStore {
  constructor(root) {
    this.root = fs.realpathSync(root);
    this.file = path.join(this.root, "RootDesk/MyDesk/Data/Catalogs", DATASET + ".csv");
  }
  read() {
    // Maker can refresh newly authored content while this helper remains running.
    this.ids = catalogIds(this.root);
    const bytes = fs.readFileSync(this.file);
    // Values and revision must describe one snapshot, even if Maker replaces the file now.
    const data = parseCsvText(bytes.toString("utf8"), this.file);
    expectHeaders(data, ["presetKey", "payloadJson"]);
    const rows = indexBy(data.rows, "presetKey", this.file);
    if (rows.size === 0) throw new Error("EMPTY_PRESET_DATASET");
    const presets = Object.create(null);
    let scene = {};
    for (const row of rows.values()) {
      if (row.presetKey === "EDITOR:SCENE") scene = JSON.parse(row.payloadJson);
      else presets[row.presetKey] = JSON.parse(row.payloadJson);
    }
    return { ok: true, schema: 1, revision: crypto.createHash("sha256").update(bytes).digest("hex"),
      workspace: this.root, presets: validatePresets(presets, this.ids), scene: validateScene(scene, this.ids) };
  }
  save(request) {
    if (request.schema !== 1) throw new Error("SCHEMA_MISMATCH");
    const before = this.read();
    if (request.revision !== before.revision) throw new Error("REVISION_CONFLICT");
    const presets = validatePresets(request.presets, this.ids);
    // Older editors submit the original five fields. Preserve a saved speed on retained rows;
    // a new editor resets speed explicitly to 1, or removes the entire actor correction.
    for (const [key, value] of Object.entries(presets)) {
      if (value.playRate === undefined && before.presets[key]?.playRate !== undefined) {
        value.playRate = before.presets[key].playRate;
      }
    }
    const scene = validateScene(request.scene, this.ids);
    const rows = [{ presetKey: "EDITOR:SCENE", payloadJson: JSON.stringify(scene) },
      ...Object.keys(presets).sort().map(presetKey => ({ presetKey, payloadJson: JSON.stringify(presets[presetKey]) }))];
    const content = serializeCsv(["presetKey", "payloadJson"], rows);
    const temporary = this.file + ".tmp-" + crypto.randomUUID();
    try {
      // Sync before replacing the single source file; a failed write leaves its predecessor intact.
      const fd = fs.openSync(temporary, "wx");
      try { fs.writeFileSync(fd, content, "utf8"); fs.fsyncSync(fd); } finally { fs.closeSync(fd); }
      if (this.read().revision !== before.revision) throw new Error("REVISION_CONFLICT");
      fs.renameSync(temporary, this.file);
    } finally { if (fs.existsSync(temporary)) fs.unlinkSync(temporary); }
    const result = this.read();
    if (result.revision !== crypto.createHash("sha256").update(content, "utf8").digest("hex")) throw new Error("VERIFY_FAILED");
    return result;
  }
}

module.exports = { PresetStore, validatePresets, validateScene, validKey };
