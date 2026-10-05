"use strict";
// Settings popup in the Blue Soft Volume look: a language info row (the MSW menu owns the
// language, so it reads as guidance rather than a button), the audio panel, a reduced-motion row
// with a compact 켬/끔 chip and the support account-code row.
// The old compact() 2.5x/0.4 trick lost its 0.4 scale, so every control here is authored at
// its real size with slice-safe button art. Bound UUIDs (HeadquartersUILogic) are kept.
// Usage: node tools/msw/builders/patch_settings_blue_soft.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/HeadquartersUI.ui");
const C = "SettingsRoot/Window/Content";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const H = { left: 1, center: 2, right: 4 };
const unit = { x: 1, y: 1, z: 1 };

const b = UIBuilder.read(FILE);

function place(p, pos, size) {
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}

function style(p, size, color, { bold = false, h = H.center, fit = false } = {}) {
  b.patchComponent(p, T, { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: h,
    VerticalAlignment: 512, BestFit: fit, MinSize: Math.min(16, size), MaxSize: size, OutlineWidth: 0,
    Padding: { left: 16, right: 16, top: 0, bottom: 0 } });
}

function sprite(p, id, pos, size, type = 0) {
  if (!b.find(p)) b.sprite(p, { image_ruid: r[id], sprite_type: type, color: "#FFFFFF", pos, rect_size: size, raycast: false });
  place(p, pos, size);
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, Color: white, RaycastTarget: false });
}

// Subtitle under the header.
place(`${C}/Body`, [0, 236], [1240, 44]);
style(`${C}/Body`, 22, slate);

// Language: an ice-blue info row with the MSW-menu guidance on the right.
sprite(`${C}/ThemeLanguageRow`, "panel-row", [0, 160], [1250, 88], 1);
sprite(`${C}/ThemeLanguageRow/Icon`, "icon-help", [-570, 0], [48, 48]);
place(`${C}/LanguageLabel`, [-330, 160], [400, 56]);
style(`${C}/LanguageLabel`, 26, navy, { bold: true, h: H.left });
place(`${C}/LanguageDropdown`, [255, 160], [700, 64]);
b.patchComponent(`${C}/LanguageDropdown/Btn`, S, { Color: { r: 1, g: 1, b: 1, a: 0 } });
style(`${C}/LanguageDropdown/Btn`, 21, slate, { h: H.right, fit: true });

// Audio panel: three slider rows.
sprite(`${C}/ThemeAudioPanel`, "panel-content", [0, -40], [1250, 264], 1);
for (const [name, y] of [["VolumeSlider", 46], ["BGMVolumeSlider", -40], ["SFXVolumeSlider", -126]]) place(`${C}/${name}`, [0, y], [1150, 70]);

// Reduced motion (playtest 2026-10-02: the 560-wide button was too big): an ice-blue row like the language row,
// icon + "화면 움직임 줄이기" on the left and a 240x64 켬/끔 chip on the right, aligned with the code-select button.
// HeadquartersSettingsSupportLogic swaps the chip between accent (켬) and secondary (끔) art.
sprite(`${C}/ThemeMotionRow`, "panel-row", [0, -222], [1250, 76], 1);
sprite(`${C}/ThemeMotionRow/Icon`, "icon-motion", [-570, 0], [48, 48]);
if (!b.find(`${C}/MotionLabel`)) b.text(`${C}/MotionLabel`, "화면 움직임 줄이기", { pos: [-330, -222], rect_size: [400, 56] });
place(`${C}/MotionLabel`, [-330, -222], [400, 56]);
style(`${C}/MotionLabel`, 26, navy, { bold: true, h: H.left });
place(`${C}/ReducedMotionButton`, [465, -222], [240, 64]);
b.patchComponent(`${C}/ReducedMotionButton`, S, { ImageRUID: { DataId: r["button-secondary-safe"] }, Type: 1, Color: white });
style(`${C}/ReducedMotionButton`, 23, white, { bold: true });
b.patch(`${C}/ReducedMotionButton/ThemeIcon`, { enable: false });

// Account code row and help line.
place(`${C}/AccountCodeLabel`, [-430, -304], [350, 58]);
style(`${C}/AccountCodeLabel`, 24, navy, { bold: true, h: H.left });
place(`${C}/AccountCodeSelectButton`, [465, -304], [240, 64]);
b.patchComponent(`${C}/AccountCodeSelectButton`, S, { ImageRUID: { DataId: r["button-accent-safe"] }, Type: 1, Color: white });
style(`${C}/AccountCodeSelectButton`, 23, navy, { bold: true });
place(`${C}/AccountCodeHelp`, [0, -358], [1250, 36]);
style(`${C}/AccountCodeHelp`, 19, slate, { fit: true });

// Backdrops first so controls stay clickable above them.
for (const n of ["ThemeLanguageRow", "ThemeAudioPanel", "ThemeMotionRow"]) b.patch(`${C}/${n}`, { display_order: 1 });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/HeadquartersUI.ui" }));
