"use strict";
// Tactical gear UI (Docs/plan/Tactical_Gear_Workshop_20261022.md §7-§9). Re-running is idempotent.
//  - Dispatch and league member steps: a three-slot loadout row inside the squad analysis card and a gear picker panel.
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
const PLACEHOLDER_ICON = "13111d76481843aca7ef1c0b67e1a608";
const SLOT_COUNT = 3;
const KINDS = 4, TIERS = 3;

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
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 14, MaxSize: opts.font ?? 24, Overflow: 2, IsLocalizationKey: true, AllowAutomaticTranslation: true });
}

function iconOn(b, p, opts) {
  b.sprite(p, { pos: opts.pos, rect_size: opts.size, image_ruid: PLACEHOLDER_ICON, sprite_type: 0, color: "#FFFFFF", enable: opts.enable ?? true });
  // Maple item sprites carry their own pivot; AspectOnly pushes them off the slot.
  b.patchComponent(p, S, { PreserveSprite: 0 });
}

function slotButton(b, p, opts) {
  b.button(p, "", { pos: opts.pos, rect_size: opts.size, image_ruid: r["slot-empty"], bg_color: "#FFFFFF" });
  b.patchComponent(p, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
}

// ---- Member steps (dispatch and league entry share the squad analysis card and member list frame) ----
// The six stat rows tighten to a 40px pitch so the loadout row fits between them and the equipment button.
function compactAnalysis(b, members) {
  const card = members + "/SquadAnalysis";
  for (let i = 1; i <= 6; i++) b.patch(`${card}/Stat${i}`, { pos: [0, 152 - (i - 1) * 40] });
  b.patch(card + "/Equipment", { pos: [0, -220] });
  b.patch(card + "/Hint", { pos: [0, -278] });
}

function memberLoadout(b, members) {
  compactAnalysis(b, members);
  const row = members + "/SquadAnalysis/Tactical";
  b.empty(row, { pos: [0, -124], rect_size: [420, 112] });
  textOn(b, row + "/Title", "ui.dispatch.tactical.title", { pos: [0, 42], size: [410, 26], font: 20, bold: true });
  for (let i = 1; i <= SLOT_COUNT; i++) {
    const sp = `${row}/Slot${i}`;
    slotButton(b, sp, { pos: [(i - 2) * 136, -14], size: [126, 80] });
    iconOn(b, sp + "/Icon", { pos: [-26, 0], size: [52, 52], enable: false });
    textOn(b, sp + "/Tier", "", { pos: [30, 14], size: [60, 26], font: 18, bold: true, color: EFFECT });
    textOn(b, sp + "/Empty", "+", { pos: [0, 0], size: [110, 60], font: 40, bold: true, color: SOFT });
  }
  // The picker covers the member list frame (same rect) while a slot is being filled.
  const picker = members + "/TacticalPicker";
  b.panel(picker, { pos: [-238, -70], rect_size: [944, 460], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true, enable: false });
  textOn(b, picker + "/Title", "ui.dispatch.tactical.picker_title", { pos: [-60, 186], size: [700, 40], font: 28, bold: true });
  b.button(picker + "/Close", "", { pos: [420, 186], rect_size: [72, 72], image_ruid: r["button-square"], bg_color: "#FFFFFF", sprite_type: 0 });
  b.patchComponent(picker + "/Close", T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
  b.sprite(picker + "/Close/Icon", { rect_size: [44, 44], image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF" });
  for (let k = 1; k <= KINDS; k++) {
    const y = 118 - (k - 1) * 84;
    const rp = `${picker}/Row${k}`;
    b.sprite(rp, { pos: [0, y], rect_size: [900, 78], image_ruid: r["panel-row-ivory"], color: "#FFFFFF" });
    textOn(b, rp + "/KindName", "", { pos: [-330, 0], size: [200, 40], font: 24, bold: true });
    for (let t = 1; t <= TIERS; t++) {
      const op = `${rp}/Tier${t}`;
      slotButton(b, op, { pos: [-110 + (t - 1) * 220, 0], size: [206, 70] });
      iconOn(b, op + "/Icon", { pos: [-70, 0], size: [48, 48] });
      textOn(b, op + "/TierLabel", "", { pos: [6, 14], size: [100, 26], font: 18, bold: true, color: EFFECT });
      textOn(b, op + "/Owned", "", { pos: [16, -14], size: [120, 26], font: 18 });
      b.sprite(op + "/SelectedRing", { rect_size: [218, 82], image_ruid: r["slot-selected-ring"], color: "#FFFFFF", enable: false });
    }
  }
  keyButton(b, picker + "/Clear", "ui.dispatch.tactical.clear", { pos: [-300, -204], size: [220, 44], image: r["button-secondary"], font: 22 });
  textOn(b, picker + "/Note", "ui.dispatch.tactical.hint", { pos: [120, -204], size: [620, 44], font: 18, color: SOFT });
  migrate(b);
  return { tactical: b.getId(row), picker: b.getId(picker) };
}

for (const [file, members] of [
  ["ui/ExpeditionDispatchUI" + EXT, "ScreenRoot/Window/Content/MembersStep"],
  ["ui/LeagueEntryUI" + EXT, "ScreenRoot/Window/ContentRoot/MembersStep"],
]) {
  const b = UIBuilder.read(file);
  const ids = memberLoadout(b, members);
  b.write(file);
  console.log(JSON.stringify({ output: file, ...ids }));
}

// ---- Manual exploration bag: tactical gear row under the carried grid + detail/use panel ----
const MANUAL = "ui/ManualExplorationUI" + EXT;
const m = UIBuilder.read(MANUAL);
const inv = "ScreenRoot/Window/InventoryRoot";
const PARCH_TEXT = "#5B432D", GEAR_TINT = "#9FC3E6", GEAR_INSET = "#E8F1FA";
// One carried-grid row gives way to the gear row (the grid still scrolls).
m.patch(inv + "/Grid", { rect_size: [390, 386] });
const tg = inv + "/Tactical";
m.empty(tg, { anchor: "top-left", pos: [22, -494], rect_size: [390, 118] });
textOn(m, tg + "/Title", "ui.manual.tactical_gear.title", { pos: [0, 44], size: [380, 28], font: 20, bold: true, color: PARCH_TEXT });
for (let i = 1; i <= SLOT_COUNT; i++) {
  const sp = `${tg}/Slot${i}`;
  m.button(sp, "", { pos: [(i - 2) * 126, -14], rect_size: [114, 84], bg_color: GEAR_TINT });
  m.patchComponent(sp, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
  m.sprite(sp + "/Inset", { rect_size: [106, 76], color: GEAR_INSET });
  iconOn(m, sp + "/Icon", { pos: [0, 4], size: [60, 60], enable: false });
  textOn(m, sp + "/Tier", "", { pos: [-30, 26], size: [52, 24], font: 16, bold: true, color: EFFECT });
  textOn(m, sp + "/Empty", "ui.manual.tactical_gear.empty", { pos: [0, 0], size: [100, 30], font: 18, color: SOFT });
  textOn(m, sp + "/Used", "ui.combat.tactical.used", { pos: [0, -26], size: [100, 26], font: 18, bold: true, color: "#B03A2E" });
}
const td = inv + "/TacticalDetail";
m.panel(td, { anchor: "top-left", pos: [22, -100], rect_size: [390, 386], color: "#FFF3D6", raycast: true, enable: false });
m.patchComponent(td, S, { Color: { r: 1, g: 0.953, b: 0.839, a: 1 } });
iconOn(m, td + "/Icon", { pos: [-120, 120], size: [96, 96] });
textOn(m, td + "/Name", "", { pos: [56, 140], size: [240, 40], font: 26, bold: true, color: PARCH_TEXT });
textOn(m, td + "/Meta", "", { pos: [56, 100], size: [240, 30], font: 18, color: SOFT });
textOn(m, td + "/Effect", "", { pos: [0, 30], size: [360, 64], font: 22, bold: true, color: EFFECT });
textOn(m, td + "/Note", "", { pos: [0, -40], size: [360, 56], font: 18, color: PARCH_TEXT });
keyButton(m, td + "/Use", "ui.manual.tactical_gear.use", { pos: [-90, -136], size: [160, 72], image: r["button-primary"], font: 26 });
keyButton(m, td + "/Close", "ui.manual.inventory.close", { pos: [90, -136], size: [160, 72], image: r["button-secondary"], font: 26 });
// strict off: this file already carries one off-canvas lint error (ActivityRoot/Title) at HEAD.
migrate(m);
m.write(MANUAL, { strict: false });
console.log(JSON.stringify({ output: MANUAL, tactical: m.getId(tg), detail: m.getId(td) }));

// ---- Battle board: tactical gear hand (fan of combat cards, bottom right of the board frame) ----
const PRESENT = "ui/ExpeditionPresentationUI" + EXT;
const p = UIBuilder.read(PRESENT);
const hand = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/TacticalHand";
const CARD_COUNT = 2, CARD_W = 184, CARD_H = 252;
p.empty(hand, { pos: [600, -330], rect_size: [460, 320], enable: false });
for (let i = 1; i <= CARD_COUNT; i++) {
  const cp = `${hand}/Card${i}`;
  const x = (i - 1.5) * 196;
  p.button(cp, "", { pos: [x, i === 1 ? -8 : -8], rect_size: [CARD_W, CARD_H], image_ruid: r["panel-content"], bg_color: "#FFFFFF" });
  p.patchComponent(cp, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
  p.sprite(cp + "/ImageArea", { pos: [0, 54], rect_size: [CARD_W - 20, CARD_H / 2 - 12], image_ruid: r["panel-inset"], color: "#E8F1FA" });
  iconOn(p, cp + "/Icon", { pos: [0, 56], size: [92, 92] });
  p.sprite(cp + "/TierChip", { pos: [-58, 106], rect_size: [56, 30], image_ruid: r["chip-navy"], color: "#FFFFFF" });
  textOn(p, cp + "/TierChip/Label", "", { pos: [0, 0], size: [52, 26], font: 16, bold: true, color: "#FFFFFF" });
  textOn(p, cp + "/Name", "", { pos: [0, -22], size: [CARD_W - 16, 32], font: 20, bold: true });
  textOn(p, cp + "/Desc", "", { pos: [0, -82], size: [CARD_W - 20, 84], font: 16, color: SOFT });
  p.sprite(cp + "/UsedMask", { rect_size: [CARD_W, CARD_H], image_ruid: r["panel-content"], color: "#2B3A4E", enable: false });
  p.patchComponent(cp + "/UsedMask", S, { Color: { r: 0.17, g: 0.23, b: 0.31, a: 0.62 } });
  textOn(p, cp + "/UsedMask/Label", "ui.combat.tactical.used", { pos: [0, 0], size: [160, 40], font: 26, bold: true, color: "#FFFFFF" });
}
textOn(p, hand + "/Toast", "", { pos: [0, 186], size: [460, 40], font: 20, bold: true, color: "#FFFFFF" });
p.patchComponent(hand + "/Toast", S, { Color: { r: 0.06, g: 0.13, b: 0.22, a: 0.78 } });
p.patch(hand + "/Toast", { enable: false });
migrate(p);
p.write(PRESENT, { strict: false });
console.log(JSON.stringify({ output: PRESENT, hand: p.getId(hand) }));
