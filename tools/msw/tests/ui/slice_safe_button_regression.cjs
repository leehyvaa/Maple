"use strict";
// Short Sliced blue buttons must use the 64x72 slice-safe copies; squeezing the 156px
// originals picks a coarse mip and smears a cross-shaped seam over the button.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../../..");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { migrate } = require("../../builders/migrate_slice_safe_buttons.cjs");
const { SPRITE, TRANSFORM, safeButtonFor, safePanelFor, slicedButtons } = require("../../builders/lib/ui_nine_slice_policy.cjs");
const blue = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");

// 1. Registry: four copies, each replacing an original and published under UI.BLUE_BUTTON_SAFE.*.
const csv = fs.readFileSync(path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv"), "utf8");
for (const key of ["secondary", "primary", "accent", "danger"]) {
  const original = blue.assets.find(a => a.id === `button-${key}`);
  const safe = blue.assets.find(a => a.id === `button-${key}-safe`);
  assert(safe && original, `button-${key}-safe registered`);
  assert.equal(safe.replaces, original.ruid, `${safe.id} replaces its original`);
  assert.equal(safeButtonFor[original.ruid], safe.ruid);
  assert(slicedButtons.has(safe.ruid), `${safe.id} stays Sliced`);
  assert(new RegExp(`^UI\\.BLUE_BUTTON_SAFE\\.${key.toUpperCase()},.*${safe.ruid}`, "m").test(csv), `${safe.id} catalog row`);
}

// 2. Migration scope: only visible, unscaled buttons up to 100px tall.
const original = blue.assets.find(a => a.id === "button-primary").ruid;
const b = new UIBuilder("SliceSafeProbe");
b.empty("Root");
b.button("Root/Short", "확인", { image_ruid: original, sprite_type: 1, rect_size: [240, 72] });
b.button("Root/Tall", "시작", { image_ruid: original, sprite_type: 1, rect_size: [300, 140] });
b.button("Root/Compact", "탭", { image_ruid: original, sprite_type: 1, rect_size: [565, 170] });
b.patchComponent("Root/Compact", TRANSFORM, { UIScale: { x: 0.4, y: 0.4, z: 1 } });
b.button("Root/Hit", "", { image_ruid: original, sprite_type: 1, rect_size: [240, 72], alpha: 0 });
assert.deepEqual(migrate(b).map(p => p.split("/").pop()), ["Short"]);
assert.equal(b.getComponent("Root/Short", SPRITE).ImageRUID.DataId, safeButtonFor[original]);
assert.equal(b.getComponent("Root/Tall", SPRITE).ImageRUID.DataId, original);
assert.equal(migrate(b).length, 0, "idempotent");

// 2b. Panels: only already-Sliced chips/rows whose middle is squeezed over 2x move to the safe copy.
const panel = blue.assets.find(a => a.id === "panel-content").ruid;
for (const key of ["content", "row"]) {
  const safe = blue.assets.find(a => a.id === `panel-${key}-safe`);
  assert(safe && safe.replaces === blue.assets.find(a => a.id === `panel-${key}`).ruid, `panel-${key}-safe registered`);
  assert.equal(safePanelFor[safe.replaces], safe.ruid);
}
const p = new UIBuilder("SliceSafePanelProbe");
p.empty("Root");
p.sprite("Root/Chip", { image_ruid: panel, sprite_type: 1, rect_size: [150, 72] });
p.sprite("Root/Card", { image_ruid: panel, sprite_type: 1, rect_size: [400, 200] });
p.sprite("Root/Whole", { image_ruid: panel, sprite_type: 0, rect_size: [150, 72] });
p.sprite("Root/Field", { image_ruid: panel, sprite_type: 1, rect_size: [470, 88] });
assert.deepEqual(migrate(p).map(x => x.split("/").pop()), ["Chip", "Field"]);
assert.equal(p.getComponent("Root/Chip", SPRITE).ImageRUID.DataId, safePanelFor[panel]);

// 3. Every authored screen is already migrated (ExpeditionPresentationUI is owned by the placement
// combat session; its 20 inspection stat rows are migrated there).
const log = console.log;
const remaining = [];
try {
  console.log = () => {};
  for (const file of fs.readdirSync(path.join(root, "ui")).filter(f => f.endsWith(".ui"))) {
    if (file.startsWith("ExpeditionPresentation")) continue;
    remaining.push(...migrate(UIBuilder.read(path.join(root, "ui", file))));
  }
} finally { console.log = log; }
assert.deepEqual(remaining, [], "short buttons still on the 156px originals");
console.log("PASS: slice-safe registry, migration scope, all screens migrated");
