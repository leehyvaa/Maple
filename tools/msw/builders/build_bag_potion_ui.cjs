"use strict";
// Healing potion bag item UI (2026-10-24). Re-running is idempotent; run after build_tactical_gear_ui.cjs, whose
// three-slot dispatch row this narrows to make room for the potion slot.
//  - Dispatch member step: a fourth "potion" slot in the tactical row and a potion picker (count per tier).
//  - Manual exploration bag: a 사용하기 button under the item detail for a selected healing potion.
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
process.chdir(root);
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
// Short Sliced buttons and squeezed panels move to the slice-safe copies (slice_safe_button_regression).
const { migrate } = require("./migrate_slice_safe_buttons.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const r = Object.fromEntries(assets.assets.map((a) => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const EXT = "." + "ui";
const NAVY = "#2B4466", SOFT = "#5E7698", EFFECT = "#1F6FB2";
const POTION_ICON = "13111d76481843aca7ef1c0b67e1a608";
const TIERS = 3;

function textOn(b, p, value, opts = {}) {
  b.text(p, value, {
    pos: opts.pos, rect_size: opts.size, size: opts.font ?? 22, color: opts.color ?? NAVY,
    bold: opts.bold ?? false, alignment: opts.alignment ?? 4,
  });
  b.patchComponent(p, T, {
    Font: "Maple", IsRichText: false, BestFit: true, MinSize: Math.min(14, opts.font ?? 22), MaxSize: opts.font ?? 22,
    Overflow: opts.overflow ?? 2, IsLocalizationKey: String(value).startsWith("ui."),
    // Locale keys translate through the native table (ui_localization_contract).
    AllowAutomaticTranslation: String(value).startsWith("ui."),
  });
}

function keyButton(b, p, key, opts) {
  b.button(p, key, { pos: opts.pos, rect_size: opts.size, image_ruid: opts.image, bg_color: "#FFFFFF", font_size: opts.font ?? 24 });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 14, MaxSize: opts.font ?? 24, Overflow: 2, IsLocalizationKey: String(key).startsWith("ui."), AllowAutomaticTranslation: String(key).startsWith("ui.") });
}

function iconOn(b, p, opts) {
  b.sprite(p, { pos: opts.pos, rect_size: opts.size, image_ruid: POTION_ICON, sprite_type: 0, color: "#FFFFFF", enable: opts.enable ?? true });
  // Maple item sprites carry their own pivot; AspectOnly pushes them off the slot.
  b.patchComponent(p, S, { PreserveSprite: 0 });
}

function slotButton(b, p, opts) {
  b.button(p, "", { pos: opts.pos, rect_size: opts.size, image_ruid: r["slot-empty"], bg_color: "#FFFFFF" });
  b.patchComponent(p, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
}

// Controls below 88px get a transparent 88px hit area (ui_touch_hit_area, audit_ui_qa TOUCH_TARGET).
function touchArea(b, p, size) {
  const tp = p + "/TouchArea", rs = [Math.max(size[0], 88), Math.max(size[1], 88)];
  if (!b.find(tp)) b.sprite(tp, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: rs, image_ruid: r["button-square"],
    sprite_type: 0, color: { r: 1, g: 1, b: 1, a: 0 }, raycast: true });
  else b.patch(tp, { pos: [0, 0], rect_size: rs });
}

// ---- Dispatch member step: four slots (three tactical + potion) and the potion picker ----
const DISPATCH = "ui/ExpeditionDispatchUI" + EXT;
const d = UIBuilder.read(DISPATCH);
const members = "ScreenRoot/Window/Content/MembersStep";
const row = members + "/SquadAnalysis/Tactical";
const SLOT_W = 96, SLOT_STEP = 104;
for (let i = 1; i <= 4; i++) {
  const sp = `${row}/Slot${i}`;
  const x = (i - 2.5) * SLOT_STEP;
  if (i === 4) slotButton(d, sp, { pos: [x, -14], size: [SLOT_W, 80] });
  else d.patch(sp, { pos: [x, -14], rect_size: [SLOT_W, 80] });
  if (i === 4) iconOn(d, sp + "/Icon", { pos: [-18, 2], size: [44, 44], enable: false });
  else d.patch(sp + "/Icon", { pos: [-18, 2], rect_size: [44, 44] });
  if (i === 4) textOn(d, sp + "/Tier", "", { pos: [22, -20], size: [52, 26], font: 18, bold: true, color: EFFECT });
  else d.patch(sp + "/Tier", { pos: [24, 14], rect_size: [48, 26] });
  if (i === 4) textOn(d, sp + "/Empty", "+", { pos: [0, 0], size: [84, 60], font: 40, bold: true, color: SOFT });
  else d.patch(sp + "/Empty", { pos: [0, 0], rect_size: [84, 60] });
  touchArea(d, sp, [SLOT_W, 80]);
}
// The potion picker covers the member list frame like the tactical gear picker.
const picker = members + "/PotionPicker";
d.panel(picker, { pos: [-238, -70], rect_size: [944, 460], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true, enable: false });
textOn(d, picker + "/Title", "ui.dispatch.potion.picker_title", { pos: [-60, 186], size: [700, 40], font: 28, bold: true });
d.button(picker + "/Close", "", { pos: [420, 186], rect_size: [72, 72], image_ruid: r["button-square"], bg_color: "#FFFFFF", sprite_type: 0 });
d.patchComponent(picker + "/Close", T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
d.sprite(picker + "/Close/Icon", { rect_size: [44, 44], image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF" });
touchArea(d, picker + "/Close", [72, 72]);
for (let t = 1; t <= TIERS; t++) {
  const rp = `${picker}/Row${t}`;
  d.sprite(rp, { pos: [0, 104 - (t - 1) * 96], rect_size: [900, 86], image_ruid: r["panel-row-ivory"], color: "#FFFFFF" });
  iconOn(d, rp + "/Icon", { pos: [-396, 0], size: [56, 56] });
  textOn(d, rp + "/Name", "", { pos: [-226, 12], size: [260, 34], font: 24, bold: true, alignment: 3 });
  d.patchComponent(rp + "/Name", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
  textOn(d, rp + "/Effect", "", { pos: [-226, -20], size: [260, 28], font: 18, color: EFFECT, alignment: 3 });
  d.patchComponent(rp + "/Effect", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
  textOn(d, rp + "/Owned", "", { pos: [20, 0], size: [180, 34], font: 20, color: SOFT });
  keyButton(d, rp + "/Minus", "-", { pos: [190, 0], size: [76, 76], image: r["button-secondary"], font: 36 });
  textOn(d, rp + "/Count", "0", { pos: [290, 0], size: [100, 50], font: 30, bold: true });
  keyButton(d, rp + "/Plus", "+", { pos: [390, 0], size: [76, 76], image: r["button-secondary"], font: 36 });
  touchArea(d, rp + "/Minus", [76, 76]);
  touchArea(d, rp + "/Plus", [76, 76]);
}
keyButton(d, picker + "/Clear", "ui.dispatch.tactical.clear", { pos: [-300, -204], size: [220, 44], image: r["button-secondary"], font: 22 });
touchArea(d, picker + "/Clear", [220, 44]);
textOn(d, picker + "/Note", "ui.dispatch.potion.hint", { pos: [120, -196], size: [620, 60], font: 18, color: SOFT });
migrate(d);
d.write(DISPATCH);
console.log(JSON.stringify({ output: DISPATCH, potionSlot: d.getId(row + "/Slot4"), picker: d.getId(picker) }));

// ---- Manual exploration bag: 사용하기 under the selected item's detail ----
const MANUAL = "ui/ManualExplorationUI" + EXT;
const m = UIBuilder.read(MANUAL);
const inv = "ScreenRoot/Window/InventoryRoot";
// Top-left anchor and pivot like the detail text above it: right edge of its 388px column, 8px below its 64px box.
const use = inv + "/UsePotionButton";
m.button(use, "ui.manual.potion.use", { anchor: "top-left", pos: [22 + 388 - 180, -618 - 64 - 8], rect_size: [180, 72],
  image_ruid: r["button-primary"], bg_color: "#FFFFFF", font_size: 26 });
m.patchComponent(use, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 14, MaxSize: 26, Overflow: 2, IsLocalizationKey: true, AllowAutomaticTranslation: true });
m.patch(use, { enable: false });
touchArea(m, use, [180, 72]);
// strict off: this file already carries one off-canvas lint error (ActivityRoot/Title) at HEAD.
migrate(m);
m.write(MANUAL, { strict: false });
console.log(JSON.stringify({ output: MANUAL, usePotion: m.getId(inv + "/UsePotionButton") }));
