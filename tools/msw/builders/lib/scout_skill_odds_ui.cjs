"use strict";
// Scout unique-skill probability disclosure (2026-10-07). Under the potential-rate caption of the scout focus
// panel a blue "skill odds" link opens a card listing, per evolution stage, when the stage is drawn (recruit or
// promotion), the recruit level band, the equal per-skill chance and every candidate skill icon. Hovering an icon
// (tap on touch) opens the shared skill card. ScoutSkillOddsPresenterLogic fills it from the server-projected
// `facilityRules.uniqueSkillOdds`; this file only authors fixed slots. Idempotent.
const assets = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const { authorInfoTooltip, authorSkillSlot } = require("./monster_info_tooltip_layout.cjs");

const r = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const PANEL = "ScreenRoot/Window/ScoutFocusPanel";
const RATES = PANEL + "/Rates";
const LINK = RATES + "/SkillOddsLink";
const CARD = PANEL + "/SkillOddsCard";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const TOUCH = "MOD.Core.UITouchReceiveComponent";

const NAVY = "#1F3359", SLATE = "#4A5978", LINK_BLUE = "#2A6BDB", WHITE = "#FFFFFF";
// The presenter fits the complete card to its parent-local viewport without changing slot ownership.
const CARD_W = 1420, PAD = 24, HEADER_H = 88;
const ROWS = 5, ROW_TOP = 156, ROW_H = 88, ROW_GAP = 16, ROW_W = CARD_W - 2 * PAD;
const CARD_H = ROW_TOP + ROWS * ROW_H + (ROWS - 1) * ROW_GAP + PAD;
const SLOTS = 10, SLOT = 88, SLOT_STEP = 104, INFO_W = 300;
// Icons are centred in the space right of the stage title and chance chip.
const SLOT_LEFT = INFO_W + (ROW_W - INFO_W - ((SLOTS - 1) * SLOT_STEP + SLOT)) / 2;
const STRIPE = { r: 0.93, g: 0.96, b: 1, a: 1 }, IVORY = { r: 0.99, g: 0.98, b: 0.95, a: 1 };
const CLEAR = { r: 1, g: 1, b: 1, a: 0 };

function hex(value) {
  const n = parseInt(value.slice(1), 16);
  return { r: ((n >> 16) & 255) / 255, g: ((n >> 8) & 255) / 255, b: (n & 255) / 255, a: 1 };
}

function topLeft(pos, size) {
  return { anchor: "top-left", pivot: [0, 1], pos, rect_size: size };
}

function label(b, p, size, color, box, alignment, extra = {}) {
  b.text(p, "", { size, alignment, overflow: 0, bestfit: true, min_size: Math.max(14, size - 6), max_size: size, ...box });
  b.patchComponent(p, T, { Font: "Maple", FontColor: hex(color), OutlineWidth: 0, IsLocalizationKey: false, ...extra });
  b.patchComponent(p, S, { RaycastTarget: false });
  b.patch(p, { localize: false });
}

function solid(b, p, box, color) {
  b.sprite(p, { ...box, image_ruid: r["solid-rectangle"], sprite_type: 0, raycast: false });
  b.patchComponent(p, S, { Color: color });
}

function buildLink(b) {
  // The caption keeps its column; the link sits under it, left of the first legend entry.
  b.patchComponent(RATES + "/Caption", T, { BestFit: true, MinSize: 16, MaxSize: 24 });
  b.button(LINK, "", { anchor: "middle-center", pivot: [0, 0.5], pos: [-655, -26], rect_size: [140, 36],
    bg_color: CLEAR, font_size: 1 });
  b.patchComponent(LINK, B, { Transition: 0 });
  b.patchComponent(LINK, T, { Text: "", FontColor: CLEAR });
  if (!b.hasComponent(LINK, TOUCH)) b.addComponent(LINK, TOUCH);
  b.sprite(LINK + "/Icon", { anchor: "middle-left", pivot: [0, 0.5], pos: [0, 0], rect_size: [22, 22],
    image_ruid: r["icon-info"], sprite_type: 0, raycast: false });
  b.patchComponent(LINK + "/Icon", S, { Color: hex(LINK_BLUE) });
  label(b, LINK + "/Label", 21, LINK_BLUE, { anchor: "middle-left", pivot: [0, 0.5], pos: [28, 0], rect_size: [112, 36] }, 3,
    { FontStyle: 1, MinSize: 15 });
  solid(b, LINK + "/Underline", { anchor: "bottom-left", pivot: [0, 0], pos: [28, 3], rect_size: [80, 2] }, hex(LINK_BLUE));
  b.sprite(LINK + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [140, 88], alpha: 0, color: WHITE, raycast: true });
}

function buildRow(b, index) {
  const row = `${CARD}/Row${index}`;
  solid(b, row, topLeft([PAD, -(ROW_TOP + (index - 1) * (ROW_H + ROW_GAP))], [ROW_W, ROW_H]), index % 2 === 1 ? STRIPE : IVORY);
  // The accent takes the stage's grade colour at runtime.
  solid(b, row + "/Accent", topLeft([0, 0], [8, ROW_H]), hex(SLATE));
  label(b, row + "/Title", 22, NAVY, topLeft([22, -6], [134, 38]), 3, { FontStyle: 1 });
  label(b, row + "/Sub", 18, SLATE, topLeft([22, -54], [266, 28]), 3);
  b.sprite(row + "/Chance", { ...topLeft([164, -12], [118, 40]), image_ruid: r["chip-navy"], sprite_type: 1,
    raycast: false });
  b.patchComponent(row + "/Chance", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, row + "/Chance/Text", 20, WHITE, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [110, 36] }, 4,
    { FontStyle: 1 });
  const centerOffset = SLOT_LEFT + SLOT / 2 - ROW_W / 2;
  for (let slot = 1; slot <= SLOTS; slot++) {
    const path = `${row}/Skill${slot}`;
    authorSkillSlot(b, path, [centerOffset + (slot - 1) * SLOT_STEP, 0], SLOT);
    b.patchComponent(path, S, { Color: hex(WHITE) });
    b.patchComponent(path, B, { Transition: 0 });
    b.patch(path, { enable: false });
  }
}

function buildCard(b) {
  // Opens just under the link; ScoutSkillOddsPresenterLogic lifts it when a short viewport would clip the bottom.
  b.sprite(CARD, { anchor: "middle-center", pivot: [0.5, 1], pos: [0, 140], rect_size: [CARD_W, CARD_H],
    image_ruid: r["panel-window"], sprite_type: 1, raycast: true });
  b.patchComponent(CARD, S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  // Opaque raycast keeps clicks off the scout slots underneath; enter/exit keep the card open while it is hovered.
  if (!b.hasComponent(CARD, TOUCH)) b.addComponent(CARD, TOUCH);
  b.sprite(CARD + "/Header", { ...topLeft([0, 0], [CARD_W, HEADER_H]), image_ruid: r["header-window-soft-blue"], sprite_type: 1,
    raycast: false });
  b.patchComponent(CARD + "/Header", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, CARD + "/Header/Title", 26, WHITE, { anchor: "middle-left", pivot: [0, 0.5], pos: [28, 0], rect_size: [CARD_W - 156, HEADER_H] }, 3,
    { FontStyle: 1 });
  b.button(CARD + "/Header/Close", "", { anchor: "middle-right", pivot: [1, 0.5], pos: [-16, 0], rect_size: [88, 88],
    bg_color: CLEAR, font_size: 1 });
  b.patchComponent(CARD + "/Header/Close", B, { Transition: 0 });
  b.patchComponent(CARD + "/Header/Close", T, { Text: "", FontColor: CLEAR });
  b.sprite(CARD + "/Header/Close/Icon", { anchor: "middle-center", pos: [0, 0], rect_size: [30, 30], image_ruid: r["icon-close"],
    sprite_type: 0, raycast: false });
  b.patchComponent(CARD + "/Header/Close/Icon", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, CARD + "/Summary", 19, SLATE, topLeft([28, -96], [CARD_W - 56, 50]), 0);
  for (let index = 1; index <= ROWS; index++) buildRow(b, index);
  // 2026-10-07 playtest: the rounding / free-ticket footer was dropped; the card ends below the last row.
  if (b.find(CARD + "/Footer")) b.remove(CARD + "/Footer");
  // The shared skill card is the last child so it draws above the rows it describes.
  if (!b.find(CARD + "/SkillTooltip")) authorInfoTooltip(b, CARD + "/SkillTooltip");
  b.patch(CARD, { enable: false, display_order: 100 });
}

function applyScoutSkillOdds(b) {
  buildLink(b);
  buildCard(b);
  return b;
}

// Project-builder write policy: a regenerated scout panel gets the disclosure back without touching an authored one.
function ensureScoutSkillOdds(b) {
  if (!b.find(RATES + "/Caption") || (b.find(LINK) && b.find(CARD + "/SkillTooltip"))) return b;
  return applyScoutSkillOdds(b);
}

module.exports = { applyScoutSkillOdds, ensureScoutSkillOdds, LINK, CARD, ROWS, SLOTS };
