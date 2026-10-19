"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const crypto = require("node:crypto");
const { PresetStore } = require("../../art/preset-store.cjs");
const { createService } = require("../../art/preset-service.cjs");
const { readCsv, serializeCsv } = require("../../builders/dataset_generation_support.cjs");
const root = path.resolve(__dirname, "../../../..");
const relative = "RootDesk/MyDesk/Data/Catalogs";
function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "de-art-presets-"));
  fs.mkdirSync(path.join(dir, relative), { recursive: true });
  for (const name of ["MonsterVisualData", "EquipmentVisualData", "MonsterSkillData", "UniqueSkillEvolutionData"]) {
    fs.copyFileSync(path.join(root, relative, name + ".csv"), path.join(dir, relative, name + ".csv"));
  }
  // Regression inputs stay fixed when designers tune the real world's presets.
  fs.writeFileSync(path.join(dir, relative, 'CombatVisualPresetData.csv'), serializeCsv(['presetKey', 'payloadJson'], [
    { presetKey: 'EDITOR:SCENE', payloadJson: JSON.stringify({ weaponId: 'UNARMED', monsterId: 'mon_slime' }) },
    { presetKey: 'ACTOR:mon_red_drake', payloadJson: JSON.stringify({ x: 4, y: -12, scaleX: 1, scaleY: 2, rotation: 0 }) },
    { presetKey: 'ACTOR:boss_crimson_balrog', payloadJson: JSON.stringify({ x: 0, y: 0, scaleX: 1.5, scaleY: 1.5, rotation: 0, playRate: .6 }) },
  ]));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return new PresetStore(dir);
}
const correction = { x: -12, y: 23, scaleX: 1.5, scaleY: .8, rotation: 15 };
function request(store) { return { ...store.read(), schema: 1 }; }

test("the authored catalog preserves calibrated values without freezing design choices", () => {
  const store = new PresetStore(root), saved = store.read();
  for (const row of readCsv(store.file).rows) {
    if (row.presetKey !== 'EDITOR:SCENE') assert.deepEqual(saved.presets[row.presetKey], JSON.parse(row.payloadJson));
  }
});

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

test("monster animation rates survive restart and legacy transform-only saves", t => {
  const store = fixture(t), input = request(store);
  const original = JSON.parse(JSON.stringify(input.presets));
  input.presets['ACTOR:mon_slime'] = { ...correction, playRate: .65 };
  input.presets['ACTOR:mon_orange_mushroom'] = { ...correction, playRate: 1.75 };
  const saved = store.save(input);
  assert.deepEqual(new PresetStore(store.root).read(), saved);
  assert.equal(saved.scene.attackSpeed, input.scene.attackSpeed);
  for (const [key, value] of Object.entries(original)) {
    if (!['ACTOR:mon_slime', 'ACTOR:mon_orange_mushroom'].includes(key)) assert.deepEqual(saved.presets[key], value);
  }
  // An older, already-open editor can update geometry without dropping the new optional field.
  const legacy = request(store);
  delete legacy.presets['ACTOR:mon_slime'].playRate;
  legacy.presets['ACTOR:mon_slime'].x = 72;
  const kept = store.save(legacy);
  assert.equal(kept.presets['ACTOR:mon_slime'].playRate, .65);
  assert.equal(kept.presets['ACTOR:mon_slime'].x, 72);
  assert.equal(kept.presets['ACTOR:mon_orange_mushroom'].playRate, 1.75);
  const reset = request(store);
  reset.presets['ACTOR:mon_slime'].playRate = 1;
  assert.equal(store.save(reset).presets['ACTOR:mon_slime'].playRate, 1);
});

test("a concurrent file replacement cannot mix preset values and revision from different snapshots", t => {
  const store = fixture(t), before = store.read();
  const originalBytes = fs.readFileSync(store.file);
  const data = readCsv(store.file);
  const key = 'ACTOR:mon_slime';
  const rows = data.rows.filter(row => row.presetKey !== key);
  rows.push({ presetKey: key, payloadJson: JSON.stringify({ ...correction, playRate: .37 }) });
  const changedBytes = serializeCsv(data.headers, rows);
  const read = fs.readFileSync;
  let replaced = false, loaded;
  fs.readFileSync = function(file, ...args) {
    const bytes = read.call(this, file, ...args);
    if (file === store.file && !replaced) {
      replaced = true;
      fs.writeFileSync(store.file, changedBytes);
    }
    return bytes;
  };
  try { loaded = store.read(); } finally { fs.readFileSync = read; }
  assert.equal(loaded.revision, crypto.createHash('sha256').update(originalBytes).digest('hex'));
  assert.deepEqual(loaded.presets, before.presets, 'revision must describe the returned preset values');
  assert.deepEqual(loaded.scene, before.scene);
  assert.equal(store.read().presets[key].playRate, .37);
  assert.throws(() => store.save(loaded), /REVISION_CONFLICT/);
});

test("ambiguous or extended preset files are rejected without discarding any original rows", t => {
  const store = fixture(t), input = request(store), data = readCsv(store.file);
  for (const duplicate of [data.rows.find(row => row.presetKey === 'EDITOR:SCENE'),
    { presetKey: 'ACTOR:mon_slime', payloadJson: JSON.stringify({ ...correction, playRate: .6 }) }]) {
    const rows = data.rows.filter(row => row.presetKey !== duplicate.presetKey);
    rows.push(duplicate, { ...duplicate });
    const bytes = serializeCsv(data.headers, rows);
    fs.writeFileSync(store.file, bytes);
    assert.throws(() => store.read(), /duplicate presetKey/);
    assert.throws(() => store.save(input), /duplicate presetKey/);
    assert.equal(fs.readFileSync(store.file, 'utf8'), bytes);
  }
  const extended = serializeCsv([...data.headers, 'futureField'], data.rows.map(row => ({ ...row, futureField: 'preserve' })));
  fs.writeFileSync(store.file, extended);
  assert.throws(() => store.save(input), /expected headers/);
  assert.equal(fs.readFileSync(store.file, 'utf8'), extended);
  const empty = serializeCsv(data.headers, []);
  fs.writeFileSync(store.file, empty);
  assert.throws(() => store.save(input), /EMPTY_PRESET_DATASET/);
  assert.equal(fs.readFileSync(store.file, 'utf8'), empty);
});

test("invalid animation rates and non-monster scopes never change project bytes", t => {
  const store = fixture(t), bytes = fs.readFileSync(store.file);
  for (const rate of [0, -.1, .09, 5.01, NaN, Infinity, '1', null]) {
    const input = request(store);
    input.presets['ACTOR:mon_slime'] = { ...correction, playRate: rate };
    assert.throws(() => store.save(input), /INVALID_PLAY_RATE/);
    assert.deepEqual(fs.readFileSync(store.file), bytes);
  }
  for (const key of ['ACTOR:CHARACTER', 'ACTOR:unknown_monster', 'HUD:mon_slime:HP', 'HIT:mon_slime']) {
    const input = request(store);
    input.presets[key] = { ...correction, playRate: .8 };
    assert.throws(() => store.save(input), /INVALID_PRESET_KEY_OR_FIELDS/);
    assert.deepEqual(fs.readFileSync(store.file), bytes);
  }
});

test("monster animation controls keep existing identities and fit the preset panel", () => {
  const { UIBuilder } = require('../../builders/lib/project_ui_builder.cjs');
  const { configureMonsterAnimationControl } = require('../../builders/build_art_simulator.cjs');
  const ui = UIBuilder.read(path.join(root, 'ui/SkillShowcaseUI.ui'));
  const ids = new Map(ui.listEntities().map(e => [e.path, ui.getId(e.path)]));
  const button = readCsv(path.join(root, relative, 'PresentationAssetData.csv')).rows.find(r => r.assetKey === 'UI.BLUE_BUTTON_SAFE.SECONDARY').ruid;
  // Inspect the authored UI before the builder can repair a missing/misplaced row.
  const fields = ['x', 'y', 'scaleX', 'scaleY', 'rotation', 'playRate'];
  const rows = fields.map(field => ui.listEntities().find(e => e.path.endsWith('/Art/Preset/' + field)));
  for (let i = 1; i < rows.length; i++) {
    assert.ok(rows[i - 1].pos[1] - rows[i - 1].size[1] / 2 >= rows[i].pos[1] + rows[i].size[1] / 2);
  }
  const reset = ui.listEntities().find(e => e.path.endsWith('/Art/Preset/Reset'));
  assert.ok(rows.at(-1).pos[1] - rows.at(-1).size[1] / 2 > reset.pos[1] + reset.size[1] / 2);
  assert.ok(ui.hasComponent('ScreenRoot/Art/Preset/playRate/Value', 'MOD.Core.TextGUIRendererInputComponent'));
  for (const direction of ['Down', 'Up']) assert.ok(ui.hasComponent('ScreenRoot/Art/Preset/playRate/' + direction, 'MOD.Core.ButtonComponent'));
  configureMonsterAnimationControl(ui, button);
  for (const [entity, id] of ids) assert.equal(ui.getId(entity), id);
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
  input.presets["ACTOR:mon_slime"] = { ...correction, playRate: .45 };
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
