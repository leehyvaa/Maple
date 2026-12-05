"use strict";
// Workshop (제작소) screen: Blue Sky window, 6 x 3 recipe grid on the left (four tactical gear kinds, the bag
// healing potion row added 2026-10-24, and the blank soul stone row, 2026-10-22), recipe detail and craft on the right.
// Also adds the product-home entry button to the left of 문의하기 (SupportButton). Re-running is idempotent.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
process.chdir(root);
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
// Short Sliced buttons move to the slice-safe copies (slice_safe_button_regression).
const { migrate } = require("./migrate_slice_safe_buttons.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const r = Object.fromEntries(assets.assets.map((a) => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const FILE = "ui/WorkshopUI.ui";
const NAVY = "#2B4466", SOFT = "#5E7698", EFFECT = "#1F6FB2";
// Workshop entry icon (MapleStory blacksmith hammer, item sprite).
const HAMMER_RUID = "821e43a11068455a9fb823b7fa21ac60";
const DIM_RUID = "d7982a45762a4fb2b74cdbecf65dff17";

function growthIcon(itemId) {
  const rows = fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv", "utf8").replace(/^﻿/, "").split(/\r?\n/);
  const header = rows[0].split(",");
  const row = rows.find((line) => line.split(",")[header.indexOf("itemId")] === itemId);
  if (!row) throw new Error("GrowthItemCatalogData row missing: " + itemId);
  return row.split(",")[header.indexOf("iconImageRuid")];
}

const b = fs.existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("WorkshopUI", 20);
const w = "ScreenRoot/Window";
// Same modal band as the facility screens: always below PopupGroup notices and toasts.
const GROUP_ORDER = 20;
b.patchComponent("WorkshopUI", "MOD.Core.UIGroupComponent", { GroupOrder: GROUP_ORDER });
b.patch("WorkshopUI", { display_order: GROUP_ORDER });

function text(p, value, opts = {}) {
  b.text(p, value, {
    pos: opts.pos, rect_size: opts.size, size: opts.font ?? 24, color: opts.color ?? NAVY,
    bold: opts.bold ?? false, alignment: opts.alignment ?? 4, is_localization_key: String(value).startsWith("ui."),
  });
  b.patchComponent(p, T, {
    Font: "Maple", IsRichText: false, BestFit: true, MinSize: Math.min(16, opts.font ?? 24), MaxSize: opts.font ?? 24,
    Overflow: opts.overflow ?? 2,
  });
}

function button(p, value, opts) {
  b.button(p, value, {
    pos: opts.pos, rect_size: opts.size, font_size: opts.font ?? 28, image_ruid: opts.image, bg_color: "#FFFFFF",
    color: opts.color ?? "#FFFFFF", is_localization_key: String(value).startsWith("ui."),
  });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 18, MaxSize: opts.font ?? 28, Overflow: 2 });
}

// Root, dim and window surface (same Blue Sky family as the mission window).
b.empty("ScreenRoot", { rect_size: [1920, 1080], enable: false });
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", { Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
b.panel("ScreenRoot/Dim", { rect_size: [7680, 4320], image_ruid: DIM_RUID, color: "#17120D", raycast: true });
b.patchComponent("ScreenRoot/Dim", S, { Color: { r: 0.09, g: 0.07, b: 0.05, a: 0.84 } });
b.panel(w, { rect_size: [1640, 860], image_ruid: r["panel-window"], color: "#FFFFFF", raycast: true });

b.sprite(w + "/ThemeHeader", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -6], rect_size: [1628, 104], image_ruid: r["header-blue"], color: "#FFFFFF" });
b.sprite(w + "/HeaderIcon", { pos: [-756, 372], rect_size: [72, 72], image_ruid: HAMMER_RUID, sprite_type: 0, color: "#FFFFFF" });
b.patchComponent(w + "/HeaderIcon", S, { PreserveSprite: 0 });
text(w + "/Title", "ui.facility.workshop.title", { pos: [-430, 372], size: [560, 64], font: 38, bold: true, color: "#FFFFFF", alignment: 3 });
b.patchComponent(w + "/Title", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
b.button(w + "/Close", "", { pos: [756, 372], rect_size: [88, 88], image_ruid: r["button-square"], bg_color: "#FFFFFF", sprite_type: 0 });
b.patchComponent(w + "/Close", T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
b.sprite(w + "/Close/ThemeCloseIcon", { rect_size: [52, 52], image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF" });

text(w + "/Hint", "ui.facility.workshop.hint", { pos: [0, 286], size: [1540, 48], font: 24, color: SOFT });
text(w + "/Status", "ui.facility.workshop.rule", { pos: [0, -384], size: [1540, 44], font: 22, color: NAVY });

// Recipe grid: one ivory row per kind, three tier slots per row. The last row holds the red/blue/green soul stones,
// whose slot label names the engraving position, so it gets a wider label than the gear tier tag.
const ROWS = 6, ROW_H = 90, ROW_STEP = 96;
b.panel(w + "/GearPanel", { pos: [-375, -40], rect_size: [810, 600], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true });
for (let row = 1; row <= ROWS; row++) {
  const rp = `${w}/GearPanel/Row${row}`;
  b.sprite(rp, { pos: [0, ROW_STEP * (ROWS - 1) / 2 - (row - 1) * ROW_STEP], rect_size: [770, ROW_H], image_ruid: r["panel-row-ivory"], color: "#FFFFFF" });
  text(rp + "/KindName", "", { pos: [-285, 14], size: [196, 38], font: 26, bold: true });
  text(rp + "/KindUse", "", { pos: [-285, -20], size: [196, 30], font: 19, color: SOFT });
  for (let tier = 1; tier <= 3; tier++) {
    const sp = `${rp}/Tier${tier}`;
    b.button(sp, "", { pos: [-90 + (tier - 1) * 182, 0], rect_size: [168, 84], image_ruid: r["slot-empty"], bg_color: "#FFFFFF" });
    b.patchComponent(sp, T, { FontColor: { r: 1, g: 1, b: 1, a: 0 } });
    b.sprite(sp + "/Icon", { pos: [0, 4], rect_size: [46, 46], image_ruid: HAMMER_RUID, sprite_type: 0, color: "#FFFFFF" });
    b.patchComponent(sp + "/Icon", S, { PreserveSprite: 0 });
    if (row === ROWS) text(sp + "/TierLabel", "", { pos: [0, 29], size: [156, 22], font: 15, bold: true, color: EFFECT });
    else text(sp + "/TierLabel", "", { pos: [-44, 29], size: [72, 22], font: 17, bold: true, color: EFFECT });
    text(sp + "/Owned", "", { pos: [0, -27], size: [156, 24], font: 18, color: NAVY });
    b.sprite(sp + "/SelectedRing", { rect_size: [180, 96], image_ruid: r["slot-selected-ring"], color: "#FFFFFF", enable: false });
  }
}
// Each soul stone slot starts with its own color's icon so the row reads before the first projection arrives.
const soulIcons = fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/SoulStoneRecipeData.csv", "utf8").replace(/^﻿/, "").split(/\r?\n/).filter(Boolean);
const soulHeader = soulIcons[0].split(",");
soulIcons.slice(1).forEach((line, index) => {
  const ruid = line.split(",")[soulHeader.indexOf("iconImageRuid")];
  b.patchComponent(`${w}/GearPanel/Row${ROWS}/Tier${index + 1}/Icon`, S, { ImageRUID: { DataId: ruid } });
});

// Detail: selected recipe, effect, materials, quantity and craft.
const d = w + "/Detail";
b.panel(d, { pos: [430, -40], rect_size: [700, 600], image_ruid: r["panel-content"], color: "#FFFFFF", raycast: true });
b.sprite(d + "/IconFrame", { pos: [-240, 190], rect_size: [150, 150], image_ruid: r["slot-dark"], color: "#FFFFFF" });
b.sprite(d + "/IconFrame/Icon", { rect_size: [112, 112], image_ruid: HAMMER_RUID, sprite_type: 0, color: "#FFFFFF" });
b.patchComponent(d + "/IconFrame/Icon", S, { PreserveSprite: 0 });
text(d + "/Name", "", { pos: [80, 225], size: [440, 54], font: 34, bold: true, alignment: 3 });
text(d + "/Meta", "", { pos: [80, 175], size: [440, 36], font: 22, color: SOFT, alignment: 3 });
for (const p of [d + "/Name", d + "/Meta"]) b.patchComponent(p, T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
text(d + "/Effect", "", { pos: [0, 82], size: [640, 56], font: 25, bold: true, color: EFFECT });
text(d + "/Desc", "", { pos: [0, 26], size: [640, 56], font: 22, color: NAVY });
b.sprite(d + "/Divider", { pos: [0, -12], rect_size: [620, 6], image_ruid: r.divider, color: "#FFFFFF" });
text(d + "/MaterialsLabel", "ui.facility.workshop.materials", { pos: [0, -40], size: [620, 34], font: 24, bold: true });
const costIcons = [r["icon-gold"], growthIcon("low_ore"), growthIcon("high_ore"), growthIcon("rare_resource")];
costIcons.forEach((ruid, index) => {
  const cp = `${d}/Cost${index + 1}`;
  b.sprite(cp, { pos: [-300 + index * 200, -94], rect_size: [190, 70], image_ruid: r["panel-inset"], color: "#FFFFFF" });
  b.sprite(cp + "/Icon", { pos: [-62, 0], rect_size: [50, 50], image_ruid: ruid, sprite_type: 0, color: "#FFFFFF" });
  b.patchComponent(cp + "/Icon", S, { PreserveSprite: 0 });
  text(cp + "/Amount", "", { pos: [26, 0], size: [124, 40], font: 20, bold: true });
  b.patchComponent(cp + "/Amount", T, { MinSize: 12 });
});
text(d + "/QuantityLabel", "ui.facility.workshop.quantity", { pos: [-180, -172], size: [260, 40], font: 24, bold: true });
button(d + "/Minus", "-", { pos: [40, -172], size: [76, 76], image: r["button-secondary"], font: 40 });
text(d + "/Quantity", "1", { pos: [150, -172], size: [120, 56], font: 32, bold: true });
button(d + "/Plus", "+", { pos: [260, -172], size: [76, 76], image: r["button-secondary"], font: 40 });
button(d + "/Craft", "ui.facility.workshop.craft", { pos: [0, -250], size: [420, 84], image: r["button-primary"], font: 30 });

migrate(b);
b.write(FILE, { bind: { mlua: "RootDesk/MyDesk/Workshop/UI/WorkshopUILogic.mlua", props: { ScreenRoot: "ScreenRoot" } } });
console.log(JSON.stringify({ output: FILE, entities: b.listEntities().length }));

// Product-home entry: same facility-size button family as 문의하기, one slot to its left.
const home = UIBuilder.read("ui/HeadquartersUI.ui");
const base = "ScreenRoot/Window/";
const support = home.getComponent(base + "SupportButton", U);
if (!support) throw new Error("SupportButton missing");
home.button(base + "WorkshopButton", "ui.facility.workshop.title", {
  pos: [support.anchoredPosition.x - support.RectSize.x - 12, support.anchoredPosition.y],
  rect_size: [support.RectSize.x, support.RectSize.y], font_size: 32, is_localization_key: true,
});
for (const c of ["SpriteGUIRendererComponent", "ButtonComponent", "TextGUIRendererComponent"]) {
  home.upsertComponent(base + "WorkshopButton", "MOD.Core." + c, structuredClone(home.getComponent(base + "SupportButton", "MOD.Core." + c)));
}
home.patchComponent(base + "WorkshopButton", U, { UIScale: { ...support.UIScale }, Scale: { ...support.Scale } });
home.patchComponent(base + "WorkshopButton", T, { Text: "ui.facility.workshop.title", IsLocalizationKey: true });
home.sprite(base + "WorkshopButton/ThemeIcon", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [-support.RectSize.x / 2 + 40, 0], rect_size: [56, 56],
  image_ruid: HAMMER_RUID, sprite_type: 0, color: "#FFFFFF", raycast: false,
});
// Maple item sprites carry their own pivot; AspectOnly pushes them off the slot, so render unscaled-aspect.
home.patchComponent(base + "WorkshopButton/ThemeIcon", S, { PreserveSprite: 0 });
home.write("ui/HeadquartersUI.ui");
console.log(JSON.stringify({ output: "ui/HeadquartersUI.ui", workshopButton: home.getId(base + "WorkshopButton") }));
