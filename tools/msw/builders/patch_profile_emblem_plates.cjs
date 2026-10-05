"use strict";
// Expedition profile emblem plates (2026-10-03 UI pass). The 22 emblems floated on the white window and the
// current mark differed only by opacity, which read as "everything is disabled". Each slot now sits on a
// 96px blue-soft plate (Plate1..22, drawn under the slots); ExpeditionProfileUILogic.RenderSelection swaps the
// selected plate to the yellow card part and hides plates of unused slots.
// Usage: node tools/msw/builders/patch_profile_emblem_plates.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionProfileUI" + ".ui");
const G = "ScreenRoot/Window/EmblemGrid";
const AVAILABLE = "6b142026b5db472c9b6b73395cf6d120"; // UI.BLUE_SOFT_CARD.AVAILABLE (slot-empty)
const COUNT = 22;
const b = UIBuilder.read(FILE);
const has = p => { try { return !!b.find(p); } catch (_) { return false; } };
for (let i = 1; i <= COUNT; i++) {
  const slot = b.getComponent(`/ui/ExpeditionProfileUI/${G}/Slot${i}`, "MOD.Core.UITransformComponent");
  const center = [slot.anchoredPosition.x + slot.RectSize.x / 2, slot.anchoredPosition.y - slot.RectSize.y / 2];
  const plate = `${G}/Plate${i}`;
  if (!has(plate)) b.sprite(plate, { anchor: "top-left", pos: center, rect_size: [96, 96], image_ruid: AVAILABLE, raycast: false });
  b.patch(plate, { anchor: "top-left", pivot: [0.5, 0.5], pos: center, rect_size: [96, 96] });
  b.patchComponent(plate, "MOD.Core.SpriteGUIRendererComponent",
    { ImageRUID: { DataId: AVAILABLE }, Type: 0, RaycastTarget: false, Color: { r: 1, g: 1, b: 1, a: 1 } });
}
for (let i = 1; i <= COUNT; i++) b.patch(`${G}/Plate${i}`, { display_order: i - 1 });
for (let i = 1; i <= COUNT; i++) {
  const t = b.getComponent(`/ui/ExpeditionProfileUI/${G}/Slot${i}`, "MOD.Core.UITransformComponent");
  const scale = { ...t.UIScale };
  b.patch(`${G}/Slot${i}`, { display_order: COUNT + i - 1 });
  b.patchComponent(`${G}/Slot${i}`, "MOD.Core.UITransformComponent", { UIScale: scale });
}
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionProfileUI", plates: COUNT }));
