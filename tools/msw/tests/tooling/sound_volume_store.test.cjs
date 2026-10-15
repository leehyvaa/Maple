"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { SoundVolumeStore } = require("../../art/sound-volume-store.cjs");
const { createService } = require("../../art/preset-service.cjs");
const root = path.resolve(__dirname, "../../../..");
const relative = "RootDesk/MyDesk/Data/Catalogs";
const click = "972843e759204d3e9ad84e7d3fa94f83";
const home = "8d329b0f7c38425ea3865dd805facea9";
function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "de-sound-volumes-"));
  fs.mkdirSync(path.join(dir, relative), { recursive: true });
  for (const n of ["AudioCueData", "BGMTrackData", "MonsterVisualData"]) fs.copyFileSync(path.join(root, relative, n + ".csv"), path.join(dir, relative, n + ".csv"));
  fs.writeFileSync(path.join(dir, relative, "SoundVolumeData.csv"), "soundRuid,volumePercent\n");
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return new SoundVolumeStore(dir);
}
const request = (s, changes) => ({ schema: 1, revision: s.read().revision, changes });
test("default 50 is a no-op; 51 and mute survive a fresh store without changing source mixes", t => {
  const s = fixture(t), initial = s.read(), source = fs.readFileSync(path.join(s.directory, "AudioCueData.csv"));
  assert.equal(s.save(request(s, { [click]: 50 })).revision, initial.revision);
  const saved = s.save(request(s, { [click]: 51, [home]: 0 }));
  assert.equal(new SoundVolumeStore(s.root).read().volumes[click], 51);
  assert.equal(saved.volumes[home], 0);
  assert.deepEqual(fs.readFileSync(path.join(s.directory, "AudioCueData.csv")), source);
  assert.equal(s.save(request(s, { [click]: 51 })).revision, saved.revision);
});
test("stale, unknown, non-finite and malformed requests preserve committed bytes", t => {
  const s = fixture(t), stale = request(s, { [click]: 0 });
  s.save(request(s, { [home]: 70 }));
  const bytes = fs.readFileSync(s.file);
  assert.throws(() => s.save(stale), /REVISION_CONFLICT/);
  for (const value of [-1, 101, 50.5, NaN, Infinity, "51", null]) {
    assert.throws(() => s.save(request(s, { [click]: value })), /INVALID_SOUND_OR_VOLUME/);
    assert.deepEqual(fs.readFileSync(s.file), bytes);
  }
  assert.throws(() => s.save(request(s, { ["f".repeat(32)]: 10 })), /INVALID_SOUND_OR_VOLUME/);
  assert.throws(() => s.save({ ...request(s, {}), schema: 999 }), /SCHEMA_MISMATCH/);
  fs.writeFileSync(s.file, "soundRuid,volumePercent\n" + click + ",broken\n");
  assert.throws(() => s.read(), /INVALID_VOLUME_DATA/);
  assert.throws(() => s.save(stale), /INVALID_VOLUME_DATA/);
});
test("removed catalogue rows survive other edits; failed atomic replacement keeps the previous file", t => {
  const s = fixture(t), old = "f".repeat(32);
  fs.writeFileSync(s.file, `soundRuid,volumePercent\n${old},35\n`);
  const result = s.save(request(s, { [click]: 60 }));
  assert.equal(result.volumes[old], 35);
  const bytes = fs.readFileSync(s.file), input = request(s, { [click]: 70 });
  const rename = fs.renameSync;
  fs.renameSync = () => { throw new Error("denied"); };
  try { assert.throws(() => s.save(input), /denied/); } finally { fs.renameSync = rename; }
  assert.deepEqual(fs.readFileSync(s.file), bytes);
  assert.equal(fs.readdirSync(s.directory).filter(n => n.includes(".tmp-")).length, 0);
});
test("Maker endpoint acknowledges durable saves and denies browser requests", async t => {
  const s = fixture(t), server = createService(s.root);
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const url = `http://127.0.0.1:${server.address().port}/v1/sound-volumes`;
  const headers = { "X-DE-Art-Editor": "1", "Content-Type": "application/json" };
  assert.equal((await fetch(url)).status, 403);
  assert.equal((await fetch(url, { headers: { ...headers, Origin: "https://example.com" } })).status, 403);
  const input = request(s, { [click]: 51 });
  const saved = await (await fetch(url, { method: "POST", headers, body: JSON.stringify(input) })).json();
  assert.equal(saved.volumes[click], 51);
  assert.equal(saved.revision, s.read().revision);
  assert.equal((await fetch(url, { method: "POST", headers, body: JSON.stringify(input) })).status, 409);
});
