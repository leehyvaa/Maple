"use strict";
// Shop purchase confirm probability disclosure (2026-10-07). Paid random engraving items (chaos scroll, refine
// stone) show a blue "odds" link under the item info; hovering it (tap on touch) opens a tooltip whose tables
// ShopProbabilityDisclosurePresenterLogic fills from the server-projected `engravingOdds`. Rows are authored here
// with fixed slots; the presenter only fills text, toggles rows and fits the height. Idempotent.
// Usage: node tools/msw/builders/patch_shop_probability_disclosure.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ShopUI" + ".ui");
const POPUP = "ScreenRoot/ConfirmPopup";
const LINK = POPUP + "/Panel/OddsLink";
const TIP = POPUP + "/OddsTooltip";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));

const NAVY = "#1F3359", SLATE = "#4A5978", LINK_BLUE = "#2A6BDB", WHITE = "#FFFFFF";
const TIP_WIDTH = 880, PAD = 28, ROW_H = 32, HEAD_H = 40, TABLE_TOP = 186;
const TABLE_A = { x: PAD, width: 248, columns: 2, rows: 10 };
const TABLE_B = { x: PAD + 248 + 24, width: TIP_WIDTH - (PAD + 248 + 24) - PAD, columns: 3, rows: 14 };
const STRIPE = { r: 0.93, g: 0.96, b: 1, a: 1 }, CLEAR = { r: 1, g: 1, b: 1, a: 0 };

function ink(b, p, color, extra = {}) {
  b.patchComponent(p, T, { Font: "Maple", FontColor: hex(color), OutlineWidth: 0, IsLocalizationKey: false, ...extra });
  b.patch(p, { localize: false });
}

function hex(value) {
  const n = parseInt(value.slice(1), 16);
  return { r: ((n >> 16) & 255) / 255, g: ((n >> 8) & 255) / 255, b: (n & 255) / 255, a: 1 };
}

function topLeft(pos, size) {
  return { anchor: "top-left", pivot: [0, 1], pos, rect_size: size };
}

function label(b, p, size, color, box, alignment, extra = {}) {
  b.text(p, "", { size, alignment, overflow: 0, bestfit: true, min_size: Math.max(14, size - 6), max_size: size, ...box });
  ink(b, p, color, extra);
}

function solid(b, p, box, color) {
  b.sprite(p, { ...box, image_ruid: r["solid-rectangle"], sprite_type: 0, raycast: false });
  b.patchComponent(p, S, { Color: color });
}

function buildLink(b) {
  b.button(LINK, "", { ...topLeft([224, -266], [220, 44]), bg_color: CLEAR, font_size: 1, enable: false });
  b.patchComponent(LINK, B, { Transition: 0 });
  b.patchComponent(LINK, T, { Text: "", FontColor: CLEAR });
  if (!b.hasComponent(LINK, "MOD.Core.UITouchReceiveComponent")) b.addComponent(LINK, "MOD.Core.UITouchReceiveComponent");
  b.sprite(LINK + "/Icon", { anchor: "middle-left", pivot: [0, 0.5], pos: [0, 0], rect_size: [28, 28],
    image_ruid: r["icon-info"], sprite_type: 0, raycast: false });
  b.patchComponent(LINK + "/Icon", S, { Color: hex(LINK_BLUE) });
  label(b, LINK + "/Label", 24, LINK_BLUE, { anchor: "middle-left", pivot: [0, 0.5], pos: [36, 0], rect_size: [184, 44] }, 3,
    { FontStyle: 1 });
  solid(b, LINK + "/Underline", { anchor: "bottom-left", pivot: [0, 0], pos: [36, 4], rect_size: [72, 2] }, hex(LINK_BLUE));
  b.sprite(LINK + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [220, 88], alpha: 0, color: "#FFFFFF", raycast: true });
}

function buildTable(b, name, spec, captionPos) {
  const table = TIP + "/" + name;
  label(b, TIP + "/Caption" + name.slice(-1), 20, NAVY, topLeft(captionPos, [spec.width, 30]), 3, { FontStyle: 1 });
  b.empty(table, topLeft([spec.x, -TABLE_TOP], [spec.width, HEAD_H + spec.rows * ROW_H]));
  const columnWidth = spec.width / spec.columns;
  const cells = (row, color, size) => {
    for (let c = 1; c <= spec.columns; c++) {
      label(b, `${row}/C${c}`, size, color, topLeft([(c - 1) * columnWidth, 0], [columnWidth, row.endsWith("Head") ? HEAD_H : ROW_H]), 4);
    }
  };
  solid(b, table + "/Head", topLeft([0, 0], [spec.width, HEAD_H]), hex(NAVY));
  cells(table + "/Head", WHITE, 19);
  for (let i = 1; i <= spec.rows; i++) {
    const row = `${table}/R${i}`;
    solid(b, row, topLeft([0, -HEAD_H - (i - 1) * ROW_H], [spec.width, ROW_H]), i % 2 === 1 ? STRIPE : CLEAR);
    cells(row, NAVY, 19);
    b.patch(row, { enable: false });
  }
}

function buildTooltip(b) {
  const height = TABLE_TOP + HEAD_H + 13 * ROW_H + 92;
  b.sprite(TIP, { anchor: "middle-center", pivot: [0, 0.5], pos: [-80, 0], rect_size: [TIP_WIDTH, height],
    image_ruid: r["panel-window"], sprite_type: 1, raycast: true });
  b.patchComponent(TIP, S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  // Taps on the card close it, and the opaque raycast keeps them from reaching the purchase buttons underneath.
  if (!b.hasComponent(TIP, B)) b.addComponent(TIP, B);
  b.patchComponent(TIP, B, { Transition: 0 });
  b.sprite(TIP + "/Header", { ...topLeft([0, 0], [TIP_WIDTH, 72]), image_ruid: r["header-window-soft-blue"], sprite_type: 1, raycast: false });
  b.patchComponent(TIP + "/Header", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, TIP + "/Header/Title", 26, WHITE, { anchor: "middle-left", pivot: [0, 0.5], pos: [PAD, 0], rect_size: [TIP_WIDTH - 2 * PAD, 72] }, 3,
    { FontStyle: 1 });
  label(b, TIP + "/Summary", 20, SLATE, topLeft([PAD, -84], [TIP_WIDTH - 2 * PAD, 60]), 0);
  buildTable(b, "TableA", TABLE_A, [TABLE_A.x, -152]);
  buildTable(b, "TableB", TABLE_B, [TABLE_B.x, -152]);
  label(b, TIP + "/Footer", 18, SLATE, { anchor: "bottom-left", pivot: [0, 0], pos: [PAD, 20], rect_size: [TIP_WIDTH - 2 * PAD, 52] }, 0);
  b.patch(TIP, { enable: false, display_order: 100 });
}

function applyShopProbabilityDisclosure(b) {
  buildLink(b);
  buildTooltip(b);
  return b;
}

module.exports = { applyShopProbabilityDisclosure };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyShopProbabilityDisclosure(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ShopUI", entities: b.listEntities().length }));
}
