"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { PresetStore } = require("../../art/preset-store.cjs");
const { createService } = require("../../art/preset-service.cjs");
const { readCsv, serializeCsv } = require("../../builders/dataset_generation_support.cjs");
const root = path.resolve(__dirname, "../../../..");
const relative = "RootDesk/MyDesk/Data/Catalogs";
function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "de-art-presets-"));
  fs.mkdirSync(path.join(dir, relative), { recursive: true });
  for (const name of ["CombatVisualPresetData", "MonsterVisualData", "EquipmentVisualData", "MonsterSkillData", "UniqueSkillEvolutionData"]) {
    fs.copyFileSync(path.join(root, relative, name + ".csv"), path.join(dir, relative, name + ".csv"));
  }
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return new PresetStore(dir);
}
const correction = { x: -12, y: 23, scaleX: 1.5, scaleY: .8, rotation: 15 };
function request(store) { return { ...store.read(), schema: 1 }; }

test("a running store accepts content added after its first load without a restart", t => {
  const store = fixture(t);
  store.read();
  const file = path.join(store.root, relative, "MonsterVisualData.csv");
  const data = readCsv(file);
  data.rows.push({ ...data.rows[0], monsterId: "mon_new_art_fixture" });
  fs.writeFileSync(file, serializeCsv(Object.keys(data.rows[0]), data.rows));
  const input = request(store);
  input.scene.monsterId = "mon_new_art_fixture";
  input.scene.positions[0].monsterId = "mon_new_art_fixture";
  input.presets["ACTOR:mon_new_art_fixture"] = correction;
  const saved = store.save(input);
  assert.equal(saved.scene.positions[0].monsterId, "mon_new_art_fixture");
  assert.deepEqual(saved.presets["ACTOR:mon_new_art_fixture"], correction);
  assert.deepEqual(new PresetStore(store.root).read(), saved);
});

test("save survives a new process/store and preserves independently placed monster species", t => {
  const store = fixture(t), input = request(store);
  input.presets["ACTOR:mon_slime"] = correction;
  input.presets["SKILL:skill_monster_mon_slime:CAST"] = { ...correction, x: 42 };
  input.presets["HUD:CHARACTER:STATUS"] = { ...correction, scaleX: 2 };
  input.scene.weaponId = "wp_hunter_shortbow";
  input.scene.attackSpeed = 2.75;
  input.scene.monsterAttacks = true;
  input.scene.positions = [{ x: -240, y: 150, monsterId: "mon_slime" }, { x: 320, y: -120, monsterId: "mon_orange_mushroom" }];
  input.scene.selectedTarget = 2;
  const saved = store.save(input), reopened = new PresetStore(store.root).read();
  assert.notEqual(saved.revision, input.revision);
  assert.deepEqual(reopened, saved);
  assert.deepEqual(saved.presets["ACTOR:mon_slime"], correction);
  assert.equal(saved.scene.positions[1].monsterId, "mon_orange_mushroom");
  assert.equal(saved.scene.attackSpeed, 2.75);
});

test("stale revision and invalid payloads leave the committed bytes unchanged", t => {
  const store = fixture(t), old = request(store);
  const changed = request(store); changed.presets["HIT:CHARACTER"] = correction; store.save(changed);
  const bytes = fs.readFileSync(store.file);
  assert.throws(() => store.save(old), /REVISION_CONFLICT/);
  for (const mutate of [
    r => { r.presets["ACTOR:../escape"] = correction; },
    r => { r.presets["ACTOR:mon_slime"] = { ...correction, scaleX: 0 }; },
    r => { r.presets["ACTOR:mon_slime"] = { ...correction, y: Infinity }; },
    r => { r.presets["ACTOR:mon_slime"] = { ...correction, damage: 999 }; },
    r => { r.scene.positions = [{ x: 5000, y: 0 }]; },
    r => { r.scene.positions[0].monsterId = "not_a_monster"; },
    r => { r.scene.attackSpeed = NaN; },
  ]) {
    const input = request(store); mutate(input);
    assert.throws(() => store.save(input));
    assert.deepEqual(fs.readFileSync(store.file), bytes);
  }
});

test("failed atomic replace retains the previous catalog and removes only its temporary file", t => {
  const store = fixture(t), bytes = fs.readFileSync(store.file), input = request(store);
  input.presets["ACTOR:mon_slime"] = correction;
  const rename = fs.renameSync;
  fs.renameSync = () => { throw new Error("write denied"); };
  try { assert.throws(() => store.save(input), /write denied/); } finally { fs.renameSync = rename; }
  assert.deepEqual(fs.readFileSync(store.file), bytes);
  assert.equal(fs.readdirSync(path.dirname(store.file)).filter(n => n.includes(".tmp-")).length, 0);
});

test("HTTP service requires local editor headers and acknowledges only persisted data", async t => {
  const store = fixture(t), server = createService(store.root);
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const url = "http://127.0.0.1:" + server.address().port + "/v1/presets";
  assert.equal((await fetch(url)).status, 403);
  assert.equal((await fetch(url, { headers: { Origin: "https://example.com", "X-DE-Art-Editor": "1" } })).status, 403);
  const headers = { "X-DE-Art-Editor": "1", "Content-Type": "application/json" };
  const input = await (await fetch(url, { headers })).json();
  input.presets["ACTOR:mon_slime"] = correction;
  const response = await fetch(url, { method: "POST", headers, body: JSON.stringify(input) });
  assert.equal(response.status, 200);
  const saved = await response.json();
  assert.equal(saved.revision, store.read().revision);
  assert.deepEqual(saved.presets["ACTOR:mon_slime"], correction);
  assert.equal((await fetch(url, { method: "POST", headers, body: JSON.stringify(input) })).status, 409);
});
