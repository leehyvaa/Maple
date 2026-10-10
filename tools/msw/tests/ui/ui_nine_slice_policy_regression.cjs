"use strict";
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyPolicy, inspect, TRANSFORM, TEXT, SPRITE } = require("../../builders/lib/ui_nine_slice_policy.cjs");
const blue = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const ruid = blue.assets.find(a => a.id === "button-secondary").ruid;
const b = new UIBuilder("ExpeditionMaintenanceUI");
for (const path of ["ScreenRoot", "ScreenRoot/Window", "ScreenRoot/Window/WarehouseTabs"]) b.empty(path);
const p = "ScreenRoot/Window/WarehouseTabs/WEAPON";
b.button(p, "무기", { image_ruid: ruid, sprite_type: 0, rect_size: [226, 68], font_size: 26 });
b.patchComponent(p, TEXT, { Padding: { left: 8, right: 8, top: 2, bottom: 2 } });
b.sprite(p + "/ThemeLeaf", { pos: [60, 0], rect_size: [32, 32], sprite_type: 0 });
b.sprite("ScreenRoot/Icon", { image_ruid: ruid, sprite_type: 0 });
b.sprite("ScreenRoot/Band", { image_ruid: ruid, sprite_type: 3 });
applyPolicy(b);
let t = b.getComponent(p, TRANSFORM);
assert.equal(t.RectSize.x * t.UIScale.x, 226);
assert.equal(t.RectSize.y * t.UIScale.y, 68);
assert.equal(b.getComponent(p, TEXT).FontSize * t.UIScale.x, 26);
assert.equal(b.getComponent(p, TEXT).Padding.left * t.UIScale.x, 8);
const child = b.getComponent(p + "/ThemeLeaf", TRANSFORM);
assert.equal(child.anchoredPosition.x * t.UIScale.x, 60);
assert.equal(child.RectSize.x * child.UIScale.x * t.UIScale.x, 32);
assert.equal(b.getComponent("ScreenRoot/Icon", SPRITE).Type, 0);
assert.equal(b.getComponent("ScreenRoot/Band", SPRITE).Type, 3);
assert.equal(b.getComponent(p, SPRITE).Type, 1);
const before = JSON.stringify(b.build());
assert.equal(applyPolicy(b).length, 0);
assert.equal(JSON.stringify(b.build()), before);
b.patchComponent(p, TRANSFORM, { Scale: { x: 1, y: 1, z: 1 } });
applyPolicy(b);
assert.equal(b.getComponent(p, TRANSFORM).Scale.x, 0.4);
assert.equal(b.getComponent(p, TRANSFORM).RectSize.x, 565);
assert.equal(inspect(b).filter(x => x.needsType || x.needsCompact).length, 0);
console.log("PASS: compact geometry, child compensation, exclusions, idempotence, Scale repair");

const home = new UIBuilder("HeadquartersUI");
home.empty("Window");
home.button("Window/SkillShowcaseButton", "시연", { image_ruid: ruid, sprite_type: 1, rect_size: [243, 98] });
applyPolicy(home);
assert.equal(home.getComponent("Window/SkillShowcaseButton", SPRITE).Type, 1);
assert.equal(home.getComponent("Window/SkillShowcaseButton", TRANSFORM).RectSize.y, 98);
for (const id of ["slot-empty", "slot-selected", "chip-navy", "panel-row-ivory"]) {
  home.sprite("Window/" + id, { image_ruid: blue.assets.find(a => a.id === id).ruid, sprite_type: 1 });
  applyPolicy(home);
  assert.equal(home.getComponent("Window/" + id, SPRITE).Type, 0);
}
b.empty("ScreenRoot/Window/Gallery").empty("ScreenRoot/Window/Gallery/RosterGrid");
b.sprite("ScreenRoot/Window/Gallery/RosterGrid/Template", {
  image_ruid: blue.assets.find(a => a.id === "panel-window").ruid, sprite_type: 1,
});
applyPolicy(b);
assert.equal(b.getComponent("ScreenRoot/Window/Gallery/RosterGrid/Template", SPRITE).Type, 0);
assert.equal(applyPolicy(b).length, 0);
console.log("PASS: fixed-art exceptions survive repeated policy application without geometry changes");

// Execute the real warehouse authoring twice in memory. No .ui is written.
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");
const { createRequire } = require("node:module");
const root = path.resolve(__dirname, "../../../..");
const scriptFile = path.join(root, "tools/msw/builders/patch_warehouse_blue_soft_volume.cjs");
const localRequire = createRequire(scriptFile);
const warehouse = UIBuilder.read(path.join(root, "ui/ExpeditionMaintenanceUI.ui"));
const detailPath = "ScreenRoot/Window/EquipmentTab/CurrentPanel";
const detailGeometry = structuredClone(warehouse.getComponent(detailPath, TRANSFORM));
const detailId = warehouse.getId(detailPath);
warehouse.write = function () { applyPolicy(this); return this; };
const source = fs.readFileSync(scriptFile, "utf8");
const run = () => vm.runInNewContext(source, {
  require: name => name.endsWith("project_ui_builder.cjs")
    ? { UIBuilder: { read: () => warehouse } } : localRequire(name),
  __dirname: path.dirname(scriptFile), console: { log() {} },
});
const previousLog = console.log;
try {
  console.log = () => {};
  run();
  assert.deepEqual(warehouse.getComponent(detailPath, TRANSFORM), detailGeometry, "current detail geometry must survive reauthoring");
  assert.equal(warehouse.getId(detailPath), detailId);
  const first = JSON.stringify(warehouse.build());
  run();
  assert.deepEqual(warehouse.getComponent(detailPath, TRANSFORM), detailGeometry);
  assert.ok(JSON.stringify(warehouse.build()) === first, "warehouse reauthoring drift");
} finally { console.log = previousLog; }
console.log("PASS: real warehouse authoring twice, no size/font/decoration drift");
