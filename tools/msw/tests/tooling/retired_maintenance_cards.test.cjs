"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { removeRetiredCards, removeRetiredInstructorCards, CARDS } = require("../../builders/patch_retired_maintenance_cards.cjs");
test("retired gallery cards are removed without touching virtual rows footer or current bindings", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  // Reconstitute only a structural fixture if the production cleanup already ran.
  if (!b.find(`${CARDS}/Card1`)) {
    for (let i = 1; i <= 8; i++) {
      b.empty(`${CARDS}/Card${i}`);
      for (let j = 1; j <= 9; j++) b.empty(`${CARDS}/Card${i}/LegacyPart${j}`);
    }
  }
  const original = structuredClone(b.build());
  const prefix = `/ui/ExpeditionMaintenanceUI/${CARDS}/`;
  const removed = original.ContentProto.Entities.filter(e => e.path.startsWith(prefix) && /^Card[1-8](?:\/|$)/.test(e.path.slice(prefix.length)));
  assert.equal(removed.length, 80);
  const scripts = fs.readdirSync("RootDesk/MyDesk", { recursive: true }).filter(p => p.endsWith(".mlua"));
  for (const file of scripts) {
    const source = fs.readFileSync(path.join("RootDesk/MyDesk", file), "utf8");
    for (const row of removed) assert.ok(!source.includes(row.id), `${file} references retired ${row.path}`);
    assert.ok(!source.includes("Gallery/Cards/Card"), `${file} still addresses retired cards`);
  }
  const expected = structuredClone(original);
  const removedIds = new Set(removed.map(e => e.id));
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => !removedIds.has(e.id));
  removeRetiredCards(b);
  assert.deepEqual(b.build(), expected);
  assert.ok(b.find(CARDS));
  assert.ok(b.find("ScreenRoot/Window/Gallery/RosterGrid/Template"));
  assert.ok(b.find("ScreenRoot/Window/Gallery/Footer/Next"));
  removeRetiredCards(b);
  assert.deepEqual(b.build(), expected);
});

test("retired instructor cards preserve virtual instructor grid and assignment controls", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const prefix = "ScreenRoot/Window/Gallery/Instructors";
  if (!b.find(`${prefix}/Card1`)) {
    for (let i = 1; i <= 6; i++) {
      b.empty(`${prefix}/Card${i}`, { enable: false });
      for (let j = 1; j <= 6; j++) b.empty(`${prefix}/Card${i}/LegacyPart${j}`);
    }
  }
  const expected = structuredClone(b.build());
  const removed = expected.ContentProto.Entities.filter(e => /\/Gallery\/Instructors\/Card[1-6](?:\/|$)/.test(e.path));
  assert.equal(removed.length, 42);
  for (const file of fs.readdirSync("RootDesk/MyDesk", { recursive: true }).filter(p => p.endsWith(".mlua"))) {
    const source = fs.readFileSync(path.join("RootDesk/MyDesk", file), "utf8");
    for (const row of removed) assert.ok(!source.includes(row.id), `${file} references ${row.path}`);
    assert.ok(!source.includes("Instructors/Card"));
  }
  const ids = new Set(removed.map(e => e.id));
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => !ids.has(e.id));
  removeRetiredInstructorCards(b);
  assert.deepEqual(b.build(), expected);
  for (const name of ["RosterGrid/Template", "Detail/Assign", "Detail/Unassign", "Detail/Member1", "MemberNext"]) assert.ok(b.find(`${prefix}/${name}`));
  removeRetiredInstructorCards(b);
  assert.deepEqual(b.build(), expected);
});
