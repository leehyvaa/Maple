"use strict";
// Headquarters sub-screen back button (championship, alliance, report pages): its only arrow was a
// PolygonGUIRenderer "BackArrow", which this world never draws (Maker probe 2026-10-02: drawable, white,
// 6 points, enabled, still invisible), so players saw an empty navy square. It now matches every other
// screen: the glossy square button with the icon-back sprite.
// Usage: node tools/msw/builders/patch_hub_back_button.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const B = "ScreenRoot/Window/CloseButton";
const S = "MOD.Core.SpriteGUIRendererComponent";
const white = { r: 1, g: 1, b: 1, a: 1 };

const b = UIBuilder.read(FILE);
b.patchComponent(B, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
b.patch(`${B}/BackArrow`, { enable: false });
if (!b.find(`${B}/ThemeIcon`)) {
  b.sprite(`${B}/ThemeIcon`, { image_ruid: r["icon-back"], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });
}
b.patch(`${B}/ThemeIcon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [52, 52], enable: true });
b.patchComponent(`${B}/ThemeIcon`, S, { ImageRUID: { DataId: r["icon-back"] }, Type: 0, Color: white, RaycastTarget: false });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/HeadquartersUI.ui" }));
