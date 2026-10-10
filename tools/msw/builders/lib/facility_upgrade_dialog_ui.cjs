"use strict";
// Facility upgrade quote (2026-10-09). The scout HQ / clinic upgrade used one centred paragraph for the level,
// benefits and costs. It now owns FacilityDialog/Panel/Upgrade: a "Lv.N → Lv.N+1" row, a card of aligned benefit
// rows (icon · label · before → after) and a card of cost tiles (framed icon · need · have, red when short).
// FacilityClinicUILogic.RenderUpgrade fills and centres the rows/tiles from their authored sizes; row icons come
// from PresentationAssetData UI.FACILITY_UPGRADE.* (Assets/UI/FacilityUpgrade). The dialog is also kept as the last
// window child so the header chips (ScoutTicketChip) never draw over it. Applied on every project UIBuilder write.
const assets = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const skins = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const rowIcons = Object.fromEntries(require("../../../../Assets/UI/FacilityUpgrade/manifest.json").assets.map(a => [a.id, a.ruid]));
const W = "ScreenRoot/Window", D = W + "/FacilityDialog", U = D + "/Panel/Upgrade";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const BENEFIT_ROWS = 5, COST_TILES = 6, ROW_STEP = 44, TILE_STEP = 150;
const navy = "#1F3359", slate = "#4A5978", accent = "#2468C8", short = "#D24040", white = "#FFFFFF";

function text(b, p, pos, size, fontSize, color, align, bold = false) {
  // align: 1 left, 2 centre, 4 right (TextGUIRenderer HorizontalAlignment).
  b.text(p, "", { pos, rect_size: size, size: fontSize, color, bestfit: true, min_size: Math.round(fontSize * 0.7), max_size: fontSize });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: bold ? 1 : 0, HorizontalAlignment: align, VerticalAlignment: 512,
    OutlineWidth: 0, IsLocalizationKey: false, AllowAutomaticTranslation: false });
  b.patch(p, { localize: false });
}

function arrow(b, p, pos, size, fontSize) {
  text(b, p, pos, size, fontSize, slate, 2);
  b.patchComponent(p, T, { Text: "→" });
}

function icon(b, p, ruid, pos, size, preserve) {
  b.sprite(p, { image_ruid: ruid, sprite_type: 0, color: white, pos, rect_size: [size, size], raycast: false });
  b.patchComponent(p, S, { PreserveSprite: preserve });
}

function orderDialogLast(b) {
  // Header chips are created by later passes; keep the reveal overlay and the dialog above every window child.
  const parent = "/ui/FacilityManagementUI/" + W;
  const depth = parent.split("/").length + 1;
  const children = b.listEntities().filter(e => e.path.startsWith(parent + "/") && e.path.split("/").length === depth)
    .map(e => ({ name: e.name, order: b.find(e.path).jsonString.displayOrder || 0 }))
    .sort((x, y) => x.order - y.order);
  const top = ["ScoutRevealOverlay", "FacilityDialog"];
  const ordered = [...children.filter(c => !top.includes(c.name)), ...top.map(n => children.find(c => c.name === n)).filter(Boolean)];
  ordered.forEach((c, i) => { if (c.order !== i) b.patch(W + "/" + c.name, { display_order: i }); });
}

function applyFacilityUpgradeDialog(b) {
  if (!b.find(D + "/Panel")) return b;
  orderDialogLast(b);
  // The dialog's primary action uses the yellow accent button of the energy / league purchase popups.
  b.patchComponent(D + "/Panel/Confirm", S, { ImageRUID: { DataId: skins["button-accent-safe"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patchComponent(D + "/Panel/Confirm", T, { FontColor: { r: 0.12, g: 0.2, b: 0.35, a: 1 }, OutlineWidth: 0 });
  b.empty(U, { pos: [0, 0], rect_size: [1000, 620], enable: false });
  b.patch(U, { enable: false });
  // Level row: right-aligned current level, arrow, left-aligned next level around the panel centre.
  b.empty(U + "/Level", { pos: [0, 272], rect_size: [600, 56] });
  text(b, U + "/Level/Before", [-140, 0], [200, 56], 38, navy, 4, true);
  arrow(b, U + "/Level/Arrow", [0, 0], [56, 56], 34);
  text(b, U + "/Level/After", [140, 0], [200, 56], 38, accent, 1, true);
  text(b, U + "/BenefitTitle", [0, 222], [940, 32], 24, slate, 1, true);
  b.sprite(U + "/Benefits", { image_ruid: skins["panel-row-safe"], sprite_type: 1, color: white, pos: [0, 84], rect_size: [940, 236], raycast: false });
  for (let i = 1; i <= BENEFIT_ROWS; i++) {
    const row = `${U}/Benefits/Row${i}`;
    b.empty(row, { pos: [0, (3 - i) * ROW_STEP], rect_size: [900, ROW_STEP] });
    icon(b, row + "/Icon", rowIcons.time, [-420, 0], 40, 1);
    text(b, row + "/Label", [-170, 0], [420, ROW_STEP], 25, navy, 1);
    text(b, row + "/Before", [125, 0], [170, ROW_STEP], 25, slate, 4);
    arrow(b, row + "/Arrow", [242, 0], [44, ROW_STEP], 24);
    text(b, row + "/After", [355, 0], [170, ROW_STEP], 25, accent, 1, true);
  }
  text(b, U + "/CostTitle", [0, -66], [940, 32], 24, slate, 1, true);
  b.sprite(U + "/Costs", { image_ruid: skins["panel-row-safe"], sprite_type: 1, color: white, pos: [0, -164], rect_size: [940, 160], raycast: false });
  for (let i = 1; i <= COST_TILES; i++) {
    const tile = `${U}/Costs/Cost${i}`;
    b.empty(tile, { pos: [(i - 3.5) * TILE_STEP, 0], rect_size: [TILE_STEP, 150] });
    b.sprite(tile + "/Frame", { image_ruid: skins["slot-empty"], sprite_type: 1, color: white, pos: [0, 30], rect_size: [76, 76], raycast: false });
    // Maple item sprites keep their own pivot, so the cost icon stays unscaled (PreserveSprite None).
    icon(b, tile + "/Frame/Icon", skins["icon-gold"], [0, 0], 56, 0);
    text(b, tile + "/Need", [0, -26], [146, 26], 21, navy, 2, true);
    text(b, tile + "/Have", [0, -54], [146, 26], 19, slate, 2);
    text(b, tile + "/Short", [0, -54], [146, 26], 19, short, 2, true);
    b.patch(tile + "/Short", { enable: false });
  }
  return b;
}

module.exports = { applyFacilityUpgradeDialog, BENEFIT_ROWS, COST_TILES };
