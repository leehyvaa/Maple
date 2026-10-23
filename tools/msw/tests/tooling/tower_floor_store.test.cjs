"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { TowerFloorStore } = require("../../art/tower-floor-store.cjs");
const root = path.resolve(__dirname, "../../../..");
const relative = "RootDesk/MyDesk/Data/Catalogs";

function fixture(t) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "de-tower-floors-"));
  fs.mkdirSync(path.join(dir, relative), { recursive: true });
  fs.copyFileSync(path.join(root, relative, "InfiniteTowerFloorData.csv"), path.join(dir, relative, "InfiniteTowerFloorData.csv"));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  return new TowerFloorStore(dir);
}
const row = (store, number) => ({ ...store.read().rows[number - 1] });
const request = (store, floor) => ({ schema: 1, revision: store.read().revision, floor });
const editable = source => {
  const floor = { ...source };
  delete floor.maintainerNote;
  return floor;
};

test("the shipped floor table reads as contiguous floors with every column", t => {
  const store = fixture(t), result = store.read();
  assert.equal(result.ok, true);
  assert.ok(result.rows.length >= 10);
  result.rows.forEach((entry, index) => assert.equal(entry.floor, String(index + 1)));
});

test("saving a floor replaces only its row and keeps the maintainer note and the BOM", t => {
  const store = fixture(t), before = fs.readFileSync(store.file);
  const floor = editable(row(store, 3));
  floor.placements = "14:mon_lupin|22:mon_lupin";
  floor.reinforcementCount = "9";
  const saved = store.save(request(store, floor));
  assert.equal(saved.rows[2].placements, "14:mon_lupin|22:mon_lupin");
  assert.equal(saved.rows[2].maintainerNote, row(store, 3).maintainerNote);
  assert.deepEqual(saved.rows[1], new TowerFloorStore(store.root).read().rows[1]);
  const after = fs.readFileSync(store.file);
  assert.equal(after.subarray(0, 3).equals(Buffer.from([0xef, 0xbb, 0xbf])), before.subarray(0, 3).equals(Buffer.from([0xef, 0xbb, 0xbf])));
});

test("the next floor appends; a gap, a stale revision or a malformed field leaves the file untouched", t => {
  const store = fixture(t);
  const count = store.read().rows.length;
  const next = editable(row(store, count));
  next.floor = String(count + 1);
  const appended = store.save(request(store, next));
  assert.equal(appended.rows.length, count + 1);
  assert.equal(appended.rows[count].maintainerNote, "Added with the Maker tower editor");
  const bytes = fs.readFileSync(store.file);
  const gap = { ...next, floor: String(count + 3) };
  assert.throws(() => store.save(request(store, gap)), /FLOOR_GAP/);
  const stale = { schema: 1, revision: "0".repeat(64), floor: next };
  assert.throws(() => store.save(stale), /REVISION_CONFLICT/);
  for (const [key, value] of [["placements", "14:mon_slime|x"], ["rewards", ""], ["enabled", "yes"], ["statBp", "12"]]) {
    assert.throws(() => store.save(request(store, { ...next, [key]: value })), /INVALID_FLOOR_FIELD/);
  }
  assert.deepEqual(fs.readFileSync(store.file), bytes);
});

test("the Maker endpoint serves and saves tower floors only to the local editor", async t => {
  const { createService } = require("../../art/preset-service.cjs");
  const store = fixture(t), server = createService(store.root);
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  t.after(() => new Promise(resolve => server.close(resolve)));
  const url = `http://127.0.0.1:${server.address().port}/v1/tower-floors`;
  const headers = { "X-DE-Art-Editor": "1", "Content-Type": "application/json" };
  assert.equal((await fetch(url)).status, 403);
  assert.equal((await fetch(url, { headers: { ...headers, Origin: "https://example.com" } })).status, 403);
  const loaded = await (await fetch(url, { headers })).json();
  assert.equal(loaded.revision, store.read().revision);
  const floor = editable(row(store, 2));
  floor.reinforcementCount = "7";
  const input = { schema: 1, revision: loaded.revision, floor };
  const saved = await (await fetch(url, { method: "POST", headers, body: JSON.stringify(input) })).json();
  assert.equal(saved.rows[1].reinforcementCount, "7");
  assert.equal((await fetch(url, { method: "POST", headers, body: JSON.stringify(input) })).status, 409);
});
