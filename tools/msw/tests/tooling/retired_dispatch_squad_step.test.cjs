"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { removeRetiredSquadStep } = require("../../builders/patch_dispatch_entity_budget.cjs");
test("retired dispatch squad page removal preserves active surfaces UUIDs and binding completeness", () => {
  const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  const p = "ScreenRoot/Window/Content/SquadStep";
  if (!b.find(p)) {
    b.empty(p);
    b.button(`${p}/Squad1Button`, "retired");
    b.text(`${p}/Squad1Button/Label`, "retired");
  }
  const expected = structuredClone(b.build());
  const root = `/ui/ExpeditionDispatchUI/${p}`;
  const removedIds = expected.ContentProto.Entities.filter(e => e.path === root || e.path.startsWith(root + "/")).map(e => e.id);
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => e.path !== root && !e.path.startsWith(root + "/"));
  removeRetiredSquadStep(b);
  assert.deepEqual(b.build(), expected);
  removeRetiredSquadStep(b);
  assert.deepEqual(b.build(), expected);
  const files = [
    "Expedition/UI/ExpeditionDispatchUILogic.mlua",
    "Expedition/UI/ExpeditionDispatchLifecycleSupportLogic.mlua",
    "Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua",
    "Shared/UIShell/Bindings/ExpeditionDispatchUIViewBindingLogic.mlua",
  ];
  for (const file of files) {
    const source = fs.readFileSync(`RootDesk/MyDesk/${file}`, "utf8");
    assert.doesNotMatch(source, /SquadStep|SquadPreviewAvatarEntities|ApplySquadPreviewAvatars|RenderSquadRow|(?:Squad|Formation|ManualEmergencyExit)[123]Button/);
    for (const id of removedIds) assert.ok(!source.includes(id), `retired UUID referenced: ${file}`);
  }
  const binding = fs.readFileSync(`RootDesk/MyDesk/${files[3]}`, "utf8");
  const remainingIds = new Set(expected.ContentProto.Entities.map(e => e.id));
  for (const match of binding.matchAll(/GetEntity\("([^"]+)"\)/g)) assert.ok(remainingIds.has(match[1]), `missing binding ${match[1]}`);
  assert.doesNotMatch(fs.readFileSync("tools/msw/builders/build_expedition_dispatch_ui.cjs", "utf8"), /SquadStep/);
  for (const active of ["DungeonStep", "MembersStep", "Footer"]) assert.ok(b.find(`ScreenRoot/Window/Content/${active}`));
  assert.ok(b.find("ScreenRoot/ManualEmergencyConfirmRoot"));
});
