"use strict";
// Tutorial and help-film targets exist in the authored UI (2026-10-09). Both onboarding systems find their
// features by name: HelpOverlayData rows by "/ui/..." path (several joined by "|"), the forced tutorial by
// GetEntityByPath literals and entity UUID properties. A UI rebuild that renames or moves one of them leaves
// the film silently skipping that feature (or a cover row never holding its film), so every name is checked
// against the .ui files read through the builder. Runtime pool clones count when their template is authored
// beside them (PlacementCombatPresenterLogic clones GridSurface/CellTemplate into Cell1..Cell56).
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");

const ROOT = path.resolve(__dirname, "../../../..");
const CATALOGS = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const builders = new Map();
// Entities a screen re-parents while it is shown: the runtime path -> the authored home it is moved from.
// PartyStatusHudUILogic attaches the dungeon header's mobility chip to the party strip during exploration.
const REPARENTED = {
  "/ui/PartyStatusHudUI/ScreenRoot/PlayerPartyRoot/MobilityChip": "/ui/ManualExplorationUI/ScreenRoot/Window/HeaderStatus/MobilityChip",
};

function uiFor(entityPath) {
  // "/ui/<File>/..." lives in ui/<File>.ui; one builder per file.
  const match = /^\/ui\/([^/]+)/.exec(entityPath);
  assert.ok(match, `not a UI path: ${entityPath}`);
  const name = match[1];
  if (!builders.has(name)) {
    const file = path.join(ROOT, "ui", name + ".ui");
    assert.ok(fs.existsSync(file), `missing UI file for ${entityPath}`);
    const b = UIBuilder.read(file);
    const rows = b.listEntities();
    builders.set(name, { paths: new Set(rows.map((row) => row.path)), ids: new Set(rows.map((row) => b.getId(row.path))) });
  }
  return builders.get(name);
}

function authored(entityPath) {
  const home = REPARENTED[entityPath];
  if (home !== undefined) {
    // The new parent and the moved entity's authored home must both exist.
    return uiFor(entityPath).paths.has(entityPath.slice(0, entityPath.lastIndexOf("/"))) && authored(home);
  }
  const ui = uiFor(entityPath);
  if (ui.paths.has(entityPath)) return true;
  const clone = /^(.*)\/([A-Za-z]+?)(\d+)$/.exec(entityPath);
  return clone != null && ui.paths.has(`${clone[1]}/${clone[2]}Template`);
}

function allUiIds() {
  const ids = new Set();
  for (const file of fs.readdirSync(path.join(ROOT, "ui"))) {
    if (!file.endsWith(".ui")) continue;
    for (const id of uiFor(`/ui/${file.slice(0, -3)}`).ids) ids.add(id);
  }
  return ids;
}

test("every help film target and cover names an authored UI entity", () => {
  const table = readCsv(path.join(CATALOGS, "HelpOverlayData.csv"));
  const missing = [];
  for (const row of table.rows) {
    if (row.enabled !== "true") continue;
    for (const part of row.targetPath.split("|")) {
      if (!authored(part)) missing.push(`${row.screenKey}#${row.order} ${part}`);
    }
  }
  assert.deepEqual(missing, []);
});

test("an action row names one pressable button", () => {
  const table = readCsv(path.join(CATALOGS, "HelpOverlayData.csv"));
  for (const row of table.rows.filter((r) => r.rowKind === "ACTION")) {
    assert.ok(!row.targetPath.includes("|"), `${row.screenKey}: one entity per action`);
    const name = /^\/ui\/([^/]+)/.exec(row.targetPath)[1];
    const b = UIBuilder.read(path.join(ROOT, "ui", name + ".ui"));
    assert.ok(b.hasComponent(row.targetPath, "MOD.Core.ButtonComponent"), `${row.screenKey}: ${row.targetPath} is not a button`);
  }
});

test("forced tutorial path targets and bound entities are authored", () => {
  const source = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Tutorial/TutorialFlowLogic.mlua"), "utf8");
  const paths = [...source.matchAll(/GetEntityByPath\("(\/ui\/[^"]+)"\)/g)].map((m) => m[1]);
  assert.ok(paths.length >= 8, "path targets were found");
  assert.deepEqual(paths.filter((p) => !authored(p)), []);
  const ids = allUiIds();
  const bound = [...source.matchAll(/^\s*property (?:Entity|\w+Component) (\w+) = "([0-9a-f-]{36})"/gm)];
  assert.ok(bound.length >= 10, "entity bindings were found");
  assert.deepEqual(bound.filter((m) => !ids.has(m[2])).map((m) => m[1]), []);
});
