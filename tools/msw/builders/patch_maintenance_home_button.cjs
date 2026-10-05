"use strict";
// Maintenance home button (2026-10-03). ExpeditionMaintenanceUI was the last hub screen whose DismissHomeButton
// kept the flat rounded solid tinted navy with polygon House/Roof children, which this world never draws, so the
// warehouse/detail chrome showed an empty dark square beside the back button. It now matches the HQ, shop and
// market screens: button-square with a 52px icon-home, aligned with the back button (104 to its right).
// Usage: node tools/msw/builders/patch_maintenance_home_button.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");

const FILE = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
const B = "ScreenRoot/Window/DismissHomeButton";
const S = "MOD.Core.SpriteGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 };

function applyMaintenanceHomeButton(b) {
  b.patchComponent(B, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
  patchAuthoredLayout(b, B, { anchor: "top-left", pivot: [0.5, 0.5], pos: [172, -68], rect_size: [88, 88] });
  for (const legacy of ["House", "Roof"]) if (b.find(`${B}/${legacy}`)) b.patch(`${B}/${legacy}`, { enable: false });
  if (!b.find(`${B}/ThemeIcon`)) b.sprite(`${B}/ThemeIcon`, { image_ruid: r["icon-home"], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });
  b.patch(`${B}/ThemeIcon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [52, 52], enable: true });
  b.patchComponent(`${B}/ThemeIcon`, S, { ImageRUID: { DataId: r["icon-home"] }, Type: 0, Color: white, RaycastTarget: false });
  return b;
}

module.exports = { applyMaintenanceHomeButton };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyMaintenanceHomeButton(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI", homeButton: true }));
}
