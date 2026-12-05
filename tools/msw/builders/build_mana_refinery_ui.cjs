"use strict";
// Mana refinery (마나 정제소, 2026-10-26): Blue Sky window with ten resonator slots on the left (level N opens N),
// a moving conveyor belt and the finished mana stone piles on the right, a sell button, the meso chip in the header,
// the upgrade quote under the slots and a resonator picker popup. Re-running is idempotent.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
process.chdir(root);
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { migrate } = require("./migrate_slice_safe_buttons.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const r = Object.fromEntries(assets.assets.map((a) => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const FILE = "ui/ManaRefineryUI.ui";
const NAVY = "#2B4466", SOFT = "#5E7698", EFFECT = "#1F6FB2";
const DIM_RUID = "d7982a45762a4fb2b74cdbecf65dff17";

function csvCell(file, keyColumn, key, column) {
  const rows = fs.readFileSync(file, "utf8").replace(/^﻿/, "").split(/\r?\n/);
  const header = rows[0].split(",");
  const row = rows.find((line) => line.split(",")[header.indexOf(keyColumn)] === key);
  if (!row) throw new Error(file + " row missing: " + key);
  return row.split(",")[header.indexOf(column)];
}
const growthIcon = (id) => csvCell("RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv", "itemId", id, "iconImageRuid");
const assetRuid = (key) => csvCell("RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv", "assetKey", key, "ruid");

const RESONATOR = growthIcon("mana_resonator_high");
const STONES = ["LOW", "MID", "HIGH"].map((tier) => assetRuid(`UI.REWARD_ITEM.${tier}_MANA_STONE`));

const b = fs.existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("ManaRefineryUI", 20);
const w = "ScreenRoot/Window";
// Same modal band as the workshop and facility screens: always below PopupGroup notices and toasts.
const GROUP_ORDER = 20;
b.patchComponent("ManaRefineryUI", "MOD.Core.UIGroupComponent", { GroupOrder: GROUP_ORDER });
b.patch("ManaRefineryUI", { display_order: GROUP_ORDER });

function text(p, value, opts = {}) {
  b.text(p, value, {
    pos: opts.pos, rect_size: opts.size, size: opts.font ?? 24, color: opts.color ?? NAVY,
    bold: opts.bold ?? false, alignment: opts.alignment ?? 4, is_localization_key: String(value).startsWith("ui."),
  });
  b.patchComponent(p, T, {
    Font: "Maple", IsRichText: false, BestFit: true, MinSize: Math.min(14, opts.font ?? 24), MaxSize: opts.font ?? 24,
    Overflow: opts.overflow ?? 2,
  });
}

function button(p, value, opts) {
  b.button(p, value, {
    pos: opts.pos, rect_size: opts.size, font_size: opts.font ?? 28, image_ruid: opts.image, bg_color: "#FFFFFF",
    color: opts.color ?? "#FFFFFF", is_localization_key: String(value).startsWith("ui."),
  });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 14, MaxSize: opts.font ?? 28, Overflow: 2 });
}

function icon(p, ruid, pos, size) {
  b.sprite(p, { pos, rect_size: [size, size], image_ruid: ruid, sprite_type: 0, color: "#FFFFFF", raycast: false });
  // Maple item sprites carry their own pivot; AspectOnly pushes them off the slot.
  b.patchComponent(p, S, { PreserveSprite: 0 });
}

// Root, dim and window surface.
b.empty("ScreenRoot", { rect_size: [1920, 1080], enable: false });
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", { Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
b.panel("ScreenRoot/Dim", { rect_size: [7680, 4320], image_ruid: DIM_RUID, color: "#17120D", raycast: true });
b.patchComponent("ScreenRoot/Dim", S, { Color: { r: 0.09, g: 0.07, b: 0.05, a: 0.84 } });
b.panel(w, { rect_size: [1640, 860], image_ruid: r["panel-window"], color: "#FFFFFF", raycast: true });

b.sprite(w + "/ThemeHeader", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -6], rect_size: [1628, 104], image_ruid: r["header-blue"], color: "#FFFFFF" });
icon(w + "/HeaderIcon", RESONATOR, [-756, 372], 72);
text(w + "/Title", "ui.facility.refinery.title", { pos: [-430, 372], size: [560, 64], font: 38, bold: true, color: "#FFFFFF", alignment: 3 });
b.patchComponent(w + "/Title", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
// Meso chip: the balance the sale pays into and the upgrade spends.
b.sprite(w + "/MesoChip", { pos: [500, 372], rect_size: [300, 64], image_ruid: r["panel-inset"], color: "#FFFFFF" });
icon(w + "/MesoChip/Icon", r["icon-gold"], [-112, 0], 46);
text(w + "/MesoChip/Amount", "0", { pos: [28, 0], size: [210, 44], font: 26, bold: true });
b.button(w + "/Close", "", { pos: [756, 372], rect_size: [88, 88], image_ruid: r["button-square"], bg_color: "#FFFFFF", sprite_type: 0 });
b.patchComponent(w + "/Close", T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
b.sprite(w + "/Close/ThemeCloseIcon", { rect_size: [52, 52], image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF" });

text(w + "/Hint", "ui.facility.refinery.hint", { pos: [0, 286], size: [1540, 48], font: 24, color: SOFT });
text(w + "/Status", "", { pos: [0, -384], size: [1540, 44], font: 22, color: NAVY });

// Slots: 2 x 5, level N opens slots 1..N. Each slot shows its resonator, finished stones and the next-stone timer;
// an open empty slot shows the + button that opens the picker; a locked slot is shaded with its unlock level.
const sp = w + "/SlotPanel";
b.panel(sp, { pos: [-390, -40], rect_size: [780, 600], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true });
text(sp + "/Level", "", { pos: [0, 262], size: [720, 40], font: 26, bold: true });
for (let index = 1; index <= 10; index++) {
  const col = (index - 1) % 5, row = Math.floor((index - 1) / 5);
  const s = `${sp}/Slot${index}`;
  b.sprite(s, { pos: [-296 + col * 148, 145 - row * 200], rect_size: [136, 190], image_ruid: r["slot-empty"], color: "#FFFFFF" });
  icon(s + "/Icon", RESONATOR, [0, 42], 72);
  text(s + "/Stored", "", { pos: [0, -6], size: [126, 28], font: 20, bold: true });
  text(s + "/Timer", "", { pos: [0, -32], size: [126, 24], font: 16, color: SOFT });
  button(s + "/Unequip", "ui.facility.refinery.unequip", { pos: [0, -70], size: [112, 42], image: r["button-secondary"], font: 18 });
  button(s + "/Add", "+", { pos: [0, 12], size: [96, 96], image: r["button-secondary"], font: 56 });
  text(s + "/EmptyLabel", "ui.facility.refinery.empty", { pos: [0, -62], size: [126, 28], font: 17, color: SOFT });
  b.sprite(s + "/LockShade", { rect_size: [136, 190], image_ruid: r["solid-rectangle"], color: "#22344F", raycast: false });
  b.patchComponent(s + "/LockShade", S, { Color: { r: 0.13, g: 0.2, b: 0.31, a: 0.62 } });
  icon(s + "/LockShade/LockIcon", r["icon-lock"], [0, 22], 56);
  text(s + "/LockShade/UnlockLevel", "", { pos: [0, -40], size: [126, 30], font: 18, bold: true, color: "#FFFFFF" });
}
b.sprite(sp + "/Divider", { pos: [0, -165], rect_size: [720, 6], image_ruid: r.divider, color: "#FFFFFF" });
text(sp + "/UpgradeTitle", "", { pos: [0, -194], size: [720, 34], font: 21, bold: true, color: EFFECT });
// Upgrade quote tiles: meso, the three ores and facility points; only the ones the next level costs are shown.
const costIcons = [r["icon-gold"], growthIcon("low_ore"), growthIcon("high_ore"), growthIcon("rare_resource"),
  assetRuid("UI.FACILITY_UPGRADE.FACILITY_POINT")];
costIcons.forEach((ruid, index) => {
  const cp = `${sp}/UpCost${index + 1}`;
  b.sprite(cp, { pos: [-300 + index * 120, -244], rect_size: [114, 56], image_ruid: r["panel-inset"], color: "#FFFFFF" });
  icon(cp + "/Icon", ruid, [-34, 0], 38);
  text(cp + "/Amount", "", { pos: [18, 0], size: [72, 34], font: 17, bold: true });
});
button(sp + "/Upgrade", "ui.facility.refinery.upgrade", { pos: [300, -244], size: [150, 70], image: r["button-primary"], font: 24 });

// Belt side: conveyor carrying stones into three piles (lesser, standard, greater), the sale value and sell button.
const bp = w + "/BeltPanel";
b.panel(bp, { pos: [430, -40], rect_size: [700, 600], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true });
text(bp + "/BeltTitle", "ui.facility.refinery.belt_title", { pos: [0, 262], size: [640, 40], font: 26, bold: true });
b.sprite(bp + "/Belt", { pos: [0, 182], rect_size: [640, 92], image_ruid: r["panel-dark"], color: "#FFFFFF" });
b.mask(bp + "/Belt/Track", { rect_size: [604, 64], image_ruid: r["solid-rectangle"], color: "#3A4E6B", alpha: 1 });
for (let index = 1; index <= 11; index++) {
  b.sprite(`${bp}/Belt/Track/Stripe${index}`, { pos: [-352 + (index - 1) * 64, 0], rect_size: [26, 64], image_ruid: r["solid-rectangle"], color: "#5A7194", raycast: false });
}
for (let index = 1; index <= 3; index++) {
  icon(`${bp}/Belt/Track/Rider${index}`, STONES[index - 1], [-300 + (index - 1) * 226, 2], 46);
}
b.sprite(bp + "/Belt/RollerLeft", { pos: [-318, 0], rect_size: [30, 92], image_ruid: r["slot-dark"], color: "#FFFFFF", raycast: false });
b.sprite(bp + "/Belt/RollerRight", { pos: [318, 0], rect_size: [30, 92], image_ruid: r["slot-dark"], color: "#FFFFFF", raycast: false });
// Each pile is a small heap: 3 + 2 + 1 icons, filled in as the count grows, with the exact count under it.
const heap = [[-48, -26], [0, -26], [48, -26], [-24, 8], [24, 8], [0, 42]];
STONES.forEach((ruid, tier) => {
  const pp = `${bp}/Pile${tier + 1}`;
  b.sprite(pp, { pos: [-215 + tier * 215, 30], rect_size: [196, 180], image_ruid: r["panel-inset"], color: "#FFFFFF" });
  heap.forEach(([x, y], index) => icon(`${pp}/Stone${index + 1}`, ruid, [x, y + 12], 50));
  text(pp + "/Count", "0", { pos: [0, -68], size: [176, 32], font: 24, bold: true });
});
text(bp + "/SellValue", "", { pos: [0, -100], size: [640, 44], font: 26, bold: true, color: EFFECT });
button(bp + "/Sell", "ui.facility.refinery.sell", { pos: [0, -180], size: [420, 84], image: r["button-primary"], font: 30 });

// Resonator picker: three owned-resonator cards, equip and close.
const pk = w + "/Picker";
b.empty(pk, { rect_size: [1640, 860], enable: false });
b.panel(pk + "/Shade", { rect_size: [1640, 860], image_ruid: DIM_RUID, color: "#17120D", raycast: true });
b.patchComponent(pk + "/Shade", S, { Color: { r: 0.09, g: 0.07, b: 0.05, a: 0.6 } });
b.panel(pk + "/Panel", { pos: [0, -10], rect_size: [900, 560], image_ruid: r["panel-window"], color: "#FFFFFF", raycast: true });
b.sprite(pk + "/Panel/ThemeHeader", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -6], rect_size: [888, 92], image_ruid: r["header-blue"], color: "#FFFFFF" });
text(pk + "/Panel/Title", "ui.facility.refinery.picker_title", { pos: [0, 228], size: [760, 56], font: 32, bold: true, color: "#FFFFFF" });
for (let index = 1; index <= 3; index++) {
  const cp = `${pk}/Panel/Card${index}`;
  b.button(cp, "", { pos: [-280 + (index - 1) * 280, 40], rect_size: [240, 250], image_ruid: r["slot-empty"], bg_color: "#FFFFFF" });
  b.patchComponent(cp, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
  icon(cp + "/Icon", growthIcon(["mana_resonator_low", "mana_resonator_mid", "mana_resonator_high"][index - 1]), [0, 40], 110);
  text(cp + "/Name", "", { pos: [0, -52], size: [220, 34], font: 22, bold: true });
  text(cp + "/Owned", "", { pos: [0, -90], size: [220, 30], font: 20, color: SOFT });
  b.sprite(cp + "/SelectedRing", { rect_size: [254, 264], image_ruid: r["slot-selected-ring"], color: "#FFFFFF", enable: false, raycast: false });
}
text(pk + "/Panel/None", "ui.facility.refinery.picker_none", { pos: [0, -128], size: [820, 40], font: 20, color: SOFT });
button(pk + "/Panel/Equip", "ui.facility.refinery.equip", { pos: [-150, -208], size: [300, 80], image: r["button-primary"], font: 28 });
button(pk + "/Panel/Cancel", "ui.facility.refinery.close", { pos: [170, -208], size: [260, 80], image: r["button-secondary"], font: 28 });

migrate(b);
b.write(FILE, { bind: { mlua: "RootDesk/MyDesk/Facility/UI/ManaRefineryUILogic.mlua", props: { ScreenRoot: "ScreenRoot" } } });
console.log(JSON.stringify({ output: FILE, entities: b.listEntities().length }));
