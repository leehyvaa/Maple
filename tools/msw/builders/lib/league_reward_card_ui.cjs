"use strict";
// League lineup 리그보상 disclosure (2026-10-11). A small link at the bottom left of the lineup footer opens, on hover
// (tap on touch), a card styled like the scout skill-odds card (scout_skill_odds_ui.cjs): the per-match chest odds
// (one cell per enabled LeagueRewardChestData row: icon, amount, chance per chest) and the season-end reward table
// (one row per tier, one cell per rank band, up to four item icons). LeagueRewardTablePresenterLogic fills it from
// the server projection `league.rewardTable`; this file only authors fixed slots. Idempotent.
const assets = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");

const r = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const TOUCH = "MOD.Core.UITouchReceiveComponent";

const NAVY = "#1F3359", SLATE = "#4A5978", LINK_BLUE = "#2A6BDB", WHITE = "#FFFFFF", GOLD = "#E2A83A";
const CARD_W = 1420, PAD = 24, HEADER_H = 88, ROW_W = CARD_W - 2 * PAD;
// Per-match chest row: ten cells (nine enabled chest rows today; the presenter hides unused cells).
const MATCH_SLOTS = 10, MATCH_TOP = 148, CELL_W = 124, CELL_H = 156, CELL_STEP = 136;
const MATCH_LEFT = PAD + (ROW_W - ((MATCH_SLOTS - 1) * CELL_STEP + CELL_W)) / 2;
// Season table: five tiers × five rank bands × four items, including GOLD+ awakening stones.
const TIERS = 5, BANDS = 5, ITEMS = 4;
const SEASON_TITLE_TOP = MATCH_TOP + CELL_H + 14, ROW_TOP = SEASON_TITLE_TOP + 48, ROW_H = 76, ROW_GAP = 6;
const NAME_LEFT = 80, NAME_W = 150, BAND_LEFT = 240, BAND_STEP = Math.floor((ROW_W - BAND_LEFT - 8) / BANDS), BAND_W = BAND_STEP - 8;
const ITEM_W = Math.floor((BAND_W - 4) / ITEMS), ICON = 28;
const TIER_IDS = ["BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"];
const CARD_H = ROW_TOP + TIERS * ROW_H + (TIERS - 1) * ROW_GAP + PAD;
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
  b.text(p, "", { size, alignment, overflow: 0, bestfit: true, min_size: Math.max(11, size - 6), max_size: size, ...box });
  b.patchComponent(p, T, { Font: "Maple", FontColor: hex(color), OutlineWidth: 0, IsLocalizationKey: false, ...extra });
  b.patchComponent(p, S, { RaycastTarget: false });
  b.patch(p, { localize: false });
}

function solid(b, p, box, color) {
  b.sprite(p, { ...box, image_ruid: r["solid-rectangle"], sprite_type: 0, raycast: false });
  b.patchComponent(p, S, { Color: color });
}

function icon(b, p, box) {
  // Maple item sprites keep their own pivot; PreserveSprite None keeps them inside the frame.
  b.sprite(p, { ...box, image_ruid: r["solid-rectangle"], sprite_type: 0, raycast: false });
  b.patchComponent(p, S, { Color: { r: 1, g: 1, b: 1, a: 1 }, PreserveSprite: 0 });
  b.patch(p, { enable: false });
}

function buildLink(b, link) {
  // Bottom-left of the footer, where the dispatch footer keeps its history button.
  b.button(link, "", { anchor: "middle-left", pivot: [0, 0.5], pos: [20, 0], rect_size: [200, 80],
    bg_color: CLEAR, font_size: 1 });
  b.patchComponent(link, B, { Transition: 0 });
  b.patchComponent(link, T, { Text: "", FontColor: CLEAR });
  if (!b.hasComponent(link, TOUCH)) b.addComponent(link, TOUCH);
  b.sprite(link + "/Icon", { anchor: "middle-left", pivot: [0, 0.5], pos: [0, 0], rect_size: [24, 24],
    image_ruid: r["icon-info"], sprite_type: 0, raycast: false });
  b.patchComponent(link + "/Icon", S, { Color: hex(LINK_BLUE) });
  label(b, link + "/Label", 22, LINK_BLUE, { anchor: "middle-left", pivot: [0, 0.5], pos: [30, 0], rect_size: [168, 40] }, 3,
    { FontStyle: 1, MinSize: 16 });
  solid(b, link + "/Underline", { anchor: "middle-left", pivot: [0, 0.5], pos: [30, -18], rect_size: [100, 2] }, hex(LINK_BLUE));
  b.sprite(link + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [200, 88], alpha: 0, color: WHITE, raycast: true });
}

function buildMatchCell(b, card, index) {
  const cell = `${card}/MatchSlot${index}`;
  b.empty(cell, topLeft([MATCH_LEFT + (index - 1) * CELL_STEP, -MATCH_TOP], [CELL_W, CELL_H]));
  b.sprite(cell + "/Frame", { anchor: "top-center", pivot: [0.5, 1], pos: [0, 0], rect_size: [88, 88],
    image_ruid: r["slot-empty"], sprite_type: 1, raycast: false });
  b.patchComponent(cell + "/Frame", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  icon(b, cell + "/Frame/Icon", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [64, 64] });
  label(b, cell + "/Amount", 20, NAVY, { anchor: "top-center", pivot: [0.5, 1], pos: [0, -92], rect_size: [CELL_W, 28] }, 4,
    { FontStyle: 1 });
  b.sprite(cell + "/Chance", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -122], rect_size: [116, 32],
    image_ruid: r["chip-navy"], sprite_type: 1, raycast: false });
  b.patchComponent(cell + "/Chance", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, cell + "/Chance/Text", 18, WHITE, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [108, 30] }, 4,
    { FontStyle: 1 });
  b.patch(cell, { enable: false });
}

function buildTierRow(b, card, index) {
  const row = `${card}/Tier${index}`;
  solid(b, row, topLeft([PAD, -(ROW_TOP + (index - 1) * (ROW_H + ROW_GAP))], [ROW_W, ROW_H]), index % 2 === 1 ? STRIPE : IVORY);
  // The player's current tier gets a gold accent.
  solid(b, row + "/Current", topLeft([0, 0], [8, ROW_H]), hex(GOLD));
  b.patch(row + "/Current", { enable: false });
  label(b, row + "/Name", 22, NAVY, topLeft([NAME_LEFT, 0], [NAME_W, ROW_H]), 3, { FontStyle: 1 });
  for (let band = 1; band <= BANDS; band++) {
    const cell = `${row}/Band${band}`;
    b.empty(cell, topLeft([BAND_LEFT + (band - 1) * BAND_STEP, 0], [BAND_W, ROW_H]));
    label(b, cell + "/Rank", 17, SLATE, topLeft([4, -4], [BAND_W - 8, 24]), 3, { FontStyle: 1 });
    layoutSeasonItems(b, cell);
    b.patch(cell, { enable: false });
  }
  layoutTierRow(b, row);
  b.patch(row, { enable: false });
}

function layoutSeasonItems(b, cell) {
  for (let item = 1; item <= ITEMS; item++) {
    const slot = `${cell}/Item${item}`;
    if (!b.find(slot)) {
      b.empty(slot, topLeft([2 + (item - 1) * ITEM_W, -30], [ITEM_W, 44]));
      icon(b, slot + "/Icon", { anchor: "middle-left", pivot: [0, 0.5], pos: [0, 0], rect_size: [ICON, ICON] });
      label(b, slot + "/Amount", 15, NAVY, { anchor: "middle-left", pivot: [0, 0.5], pos: [ICON + 1, 0], rect_size: [ITEM_W - ICON - 2, 30] }, 3,
        { FontStyle: 1 });
      b.patch(slot, { enable: false });
    }
    b.patch(slot, { pos: [2 + (item - 1) * ITEM_W, -30], rect_size: [ITEM_W, 44] });
    b.patch(slot + "/Icon", { rect_size: [ICON, ICON] });
    b.patch(slot + "/Amount", { pos: [ICON + 1, 0], rect_size: [ITEM_W - ICON - 2, 30] });
  }
}

function applyLeagueRewardItemCapacity(b, card) {
  for (let tier = 1; tier <= TIERS; tier++) {
    for (let band = 1; band <= BANDS; band++) layoutSeasonItems(b, `${card}/Tier${tier}/Band${band}`);
  }
  return b;
}

function layoutTierRow(b, row) {
  // Reusable for an existing card: preserve its bindings, rewards and entity identities.
  if (assets.groupCode !== "D3vBO") throw new Error("League badges must use D3vBO group assets");
  b.empty(row + "/TierBadge", topLeft([20, -14], [48, 48]));
  for (const tier of TIER_IDS) {
    const ruid = r["icon-league-" + tier.toLowerCase()];
    if (!ruid) throw new Error("Missing league badge: " + tier);
    const badge = row + "/TierBadge/" + tier;
    b.sprite(badge, { image_ruid: ruid, rect_size: [48, 48], sprite_type: 0,
      color: WHITE, raycast: false, enable: false });
    b.patchComponent(badge, S, { PreserveSprite: 1 });
  }
  b.patch(row + "/Name", { pos: [NAME_LEFT, 0], rect_size: [NAME_W, ROW_H] });
  for (let band = 1; band <= BANDS; band++) {
    const cell = `${row}/Band${band}`;
    b.patch(cell, { pos: [BAND_LEFT + (band - 1) * BAND_STEP, 0], rect_size: [BAND_W, ROW_H] });
    b.patch(cell + "/Rank", { rect_size: [BAND_W - 8, 24] });
    layoutSeasonItems(b, cell);
  }
}

function applyLeagueRewardTierBadges(b, card) {
  for (let index = 1; index <= TIERS; index++) layoutTierRow(b, `${card}/Tier${index}`);
  return b;
}

function buildCard(b, card) {
  // Opens over the lineup; LeagueRewardTablePresenterLogic shrinks it when a short viewport would clip it.
  b.sprite(card, { anchor: "middle-center", pivot: [0.5, 1], pos: [0, 400], rect_size: [CARD_W, CARD_H],
    image_ruid: r["panel-window"], sprite_type: 1, raycast: true });
  b.patchComponent(card, S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  // Opaque raycast keeps clicks off the member cards underneath; enter/exit keep the card open while hovered.
  if (!b.hasComponent(card, TOUCH)) b.addComponent(card, TOUCH);
  b.sprite(card + "/Header", { ...topLeft([0, 0], [CARD_W, HEADER_H]), image_ruid: r["header-window-soft-blue"], sprite_type: 1,
    raycast: false });
  b.patchComponent(card + "/Header", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, card + "/Header/Title", 26, WHITE, { anchor: "middle-left", pivot: [0, 0.5], pos: [28, 0], rect_size: [CARD_W - 156, HEADER_H] }, 3,
    { FontStyle: 1 });
  b.button(card + "/Header/Close", "", { anchor: "middle-right", pivot: [1, 0.5], pos: [-16, 0], rect_size: [88, 88],
    bg_color: CLEAR, font_size: 1 });
  b.patchComponent(card + "/Header/Close", B, { Transition: 0 });
  b.patchComponent(card + "/Header/Close", T, { Text: "", FontColor: CLEAR });
  b.sprite(card + "/Header/Close/Icon", { anchor: "middle-center", pos: [0, 0], rect_size: [30, 30], image_ruid: r["icon-close"],
    sprite_type: 0, raycast: false });
  b.patchComponent(card + "/Header/Close/Icon", S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  label(b, card + "/MatchTitle", 22, NAVY, topLeft([28, -(HEADER_H + 10)], [CARD_W - 56, 44]), 3, { FontStyle: 1 });
  for (let index = 1; index <= MATCH_SLOTS; index++) buildMatchCell(b, card, index);
  label(b, card + "/SeasonTitle", 22, NAVY, topLeft([28, -SEASON_TITLE_TOP], [CARD_W - 56, 44]), 3, { FontStyle: 1 });
  for (let index = 1; index <= TIERS; index++) buildTierRow(b, card, index);
  b.patch(card, { enable: false, display_order: 100 });
}

function applyLeagueRewardCard(b, { link, card }) {
  if (b.find(link)) b.remove(link);
  if (b.find(card)) b.remove(card);
  buildLink(b, link);
  buildCard(b, card);
  return b;
}

module.exports = { applyLeagueRewardCard, applyLeagueRewardTierBadges, applyLeagueRewardItemCapacity,
  MATCH_SLOTS, TIERS, BANDS, ITEMS, CARD_W, CARD_H };
