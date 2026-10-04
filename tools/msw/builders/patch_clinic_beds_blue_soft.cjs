"use strict";
// Clinic beds without per-bed chrome: no "치료 슬롯 N" chip, divider or "+" button. Empty beds
// show only a centred "빈 슬롯" label (the clinic cross read as another "+"), locked beds a lock; occupied beds keep claim/instant and cancel stacked
// inside the card. One "치료할 대원 선택" button under the beds opens the multi-select roster
// (FacilityClinicUILogic.OpenPicker) whose confirmation fills free beds in order.
// FacilityManagementUI Window units (1600x840).
// Usage: node tools/msw/builders/patch_clinic_beds_blue_soft.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui", "FacilityManagementUI" + ".ui");
const C = "ScreenRoot/Window/Clinic";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, white = { r: 1, g: 1, b: 1, a: 1 };
const unit = { x: 1, y: 1, z: 1 };
const b = UIBuilder.read(FILE);

function place(p, pos, size) {
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}
function icon(p, id, pos, size, alpha) {
  if (!b.find(p)) b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", pos, rect_size: size, raycast: false });
  place(p, pos, size);
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Color: { r: 1, g: 1, b: 1, a: alpha }, PreserveAspect: true, RaycastTarget: false });
}

for (let i = 1; i <= 5; i++) {
  const s = `${C}/Slot${i}`;
  place(s, [(i - 3) * 280, -20], [260, 380]);
  b.patch(`${s}/Title`, { enable: false });
  b.patch(`${s}/ThemeDivider`, { enable: false });
  place(`${s}/ThemeAvatar`, [0, 88], [160, 150]);
  icon(`${s}/ThemeBed`, "icon-clinic", [0, 70], [110, 110], 0.35);
  b.patch(`${s}/ThemeBed`, { enable: false });
  icon(`${s}/ThemeLock`, "icon-lock", [0, 70], [84, 84], 0.8);
  b.patch(`${s}/ThemeLock`, { enable: false });
  place(`${s}/Info`, [0, -32], [236, 84]);
  b.patchComponent(`${s}/Info`, T, { FontSize: 23, MaxSize: 23, MinSize: 16, BestFit: true, FontColor: navy, HorizontalAlignment: 2, VerticalAlignment: 512 });
  place(`${s}/Action`, [0, -104], [220, 60]);
  b.patchComponent(`${s}/Action`, T, { FontSize: 23, MaxSize: 23, MinSize: 16, BestFit: true, FontColor: white });
  place(`${s}/Cancel`, [0, -158], [220, 48]);
  b.patchComponent(`${s}/Cancel`, T, { FontSize: 20, MaxSize: 20, MinSize: 14, BestFit: true, FontColor: white });
}

// One picker button centred under the beds; upgrade keeps its corner.
const pick = `${C}/SelectPatients`;
// Blue primary art keeps the yellow accent for the upgrade button only.
if (!b.find(pick)) b.button(pick, "", { image_ruid: r["button-primary-safe"], sprite_type: 1, pos: [0, -280], rect_size: [420, 88] });
place(pick, [0, -280], [420, 88]);
b.patchComponent(pick, S, { ImageRUID: { DataId: r["button-primary-safe"] }, Type: 1, Color: white });
b.patchComponent(pick, T, { Font: "Maple", Text: "", FontSize: 27, MaxSize: 27, MinSize: 18, BestFit: true, FontStyle: 1,
  FontColor: white, HorizontalAlignment: 2, VerticalAlignment: 512, OutlineWidth: 0 });
icon(`${pick}/ThemeIcon`, "icon-clinic", [-160, 0], [52, 52], 1);

// The facility dialog and the scout reveal overlay draw above the header chips and help button
// (display orders 14-17); otherwise the point chip covered the dialog's close button.
b.patch("ScreenRoot/Window/ScoutRevealOverlay", { display_order: 18 });
b.patch("ScreenRoot/Window/FacilityDialog", { display_order: 19 });

// Dialog close matches the other M popups: square art with an X icon and no label.
const close = "ScreenRoot/Window/FacilityDialog/Panel/Close";
b.patchComponent(close, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
b.setComponentEnabled(close, T, false);
icon(`${close}/ThemeIcon`, "icon-close", [0, 0], [52, 52], 1);
place(close, [486, 346], [88, 88]);

// Instructor tag reads as a small ivory pill over the avatar's feet instead of bare green text.
const tag = "ScreenRoot/Window/FacilityDialog/Panel/RosterGrid/Template/Instructor";
place(tag, [0, -40], [112, 26]);
b.patchComponent(tag, S, { ImageRUID: { DataId: r["panel-row-ivory"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 0.92 } });
b.patchComponent(tag, T, { FontSize: 17, MaxSize: 17, MinSize: 12, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });

// Sync status sits inside the panel's bottom-left corner instead of under the frame.
const status = "ScreenRoot/Window/StatusText";
b.patch(status, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-520, -310], rect_size: [400, 48] });
b.patchComponent(status, U, { UIScale: unit, Scale: unit });
b.patchComponent(status, T, { FontSize: 20, MaxSize: 20, MinSize: 14, BestFit: true, FontColor: { r: 0.28, g: 0.38, b: 0.52, a: 1 },
  HorizontalAlignment: 1, VerticalAlignment: 512, OutlineWidth: 0 });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/FacilityManagementUI", picker: pick }));
