"use strict";
// Shared S cost-confirm panel (2026-10-11). A 760-wide S popup body (NoticePopup / ScoutPanel width) for
// "spend currency to do X?" questions: title + close X, a cost block of icon rows in the promotion-popup chip
// style (row panel · 44 icon · bold 26 label · bold 28 amount right, red when short), one question line and
// [예] [아니오]. Runtime filling lives in CostConfirmPopupPresenterLogic.Render (rows Cost/Row1..N, Question,
// Yes, No, Close); the owner screen keeps its own dim, dismiss and request ownership.
// First user: the clinic instant-complete confirmation, FacilityManagementUI FacilityDialog/CostConfirmPanel,
// re-applied on every project UIBuilder write through scout_confirmation_ui.cjs.
const assets = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");
const skins = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const NAVY = "#1F3359";
const WIDTH = 760, HEIGHT = 480, ROW_SIZE = [600, 64], ROW_STEP = 76, ROW_TOP = 86;

function label(b, p, opts) {
  // Runtime-filled Maple label; never a localization key so the presenter owns the copy.
  b.text(p, "", { anchor: opts.anchor || "middle-center", pos: opts.pos, rect_size: opts.size, size: opts.fs, color: NAVY,
    alignment: opts.align ?? 4, bestfit: true, min_size: Math.round(opts.fs * 0.7), max_size: opts.fs });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: opts.bold ? 1 : 0, OutlineWidth: 0, IsLocalizationKey: false,
    AllowAutomaticTranslation: false });
  b.patch(p, { localize: false });
}

function ensureCostConfirmPanel(b, P, options = {}) {
  // Idempotent: every creator upserts by path with absolute geometry, so re-running only re-asserts the layout.
  const rows = options.rows || 2;
  const iconRuid = options.iconRuid || skins["icon-gold"];
  const enable = b.find(P) ? b.find(P).jsonString.enable : false;
  b.panel(P, { rect_size: [WIDTH, HEIGHT], image_ruid: skins["panel-content"], color: "#FFFFFF", raycast: true, enable });
  label(b, P + "/Title", { pos: [0, 180], size: [560, 60], fs: 32, bold: true });
  b.empty(P + "/Cost", { pos: [0, 0], rect_size: [ROW_SIZE[0], HEIGHT] });
  for (let i = 1; i <= rows; i++) {
    const r = `${P}/Cost/Row${i}`;
    b.sprite(r, { pos: [0, ROW_TOP - (i - 1) * ROW_STEP], rect_size: ROW_SIZE, image_ruid: skins["panel-row-safe"],
      color: "#FFFFFF", sprite_type: 1, raycast: false });
    b.sprite(r + "/Icon", { anchor: "middle-left", pos: [22, 0], rect_size: [44, 44], image_ruid: iconRuid, color: "#FFFFFF",
      sprite_type: 0, raycast: false });
    b.patchComponent(r + "/Icon", S, { PreserveSprite: 0 });
    label(b, r + "/Label", { anchor: "middle-left", pos: [80, 0], size: [250, 44], fs: 26, bold: true, align: 3 });
    label(b, r + "/Amount", { anchor: "middle-right", pos: [-24, 0], size: [250, 44], fs: 28, bold: true, align: 5 });
  }
  // The question sits one row step below the last cost row (2 rows: y -66, 16 under the block).
  label(b, P + "/Question", { pos: [0, ROW_TOP - rows * ROW_STEP], size: [680, 56], fs: 26, bold: true });
  // [예] [아니오]: the yellow accent CTA of the purchase popups on the left, the neutral answer on the right.
  for (const [name, x, skin, color] of [["Yes", -145, "button-accent-safe", NAVY], ["No", 145, "button-secondary-safe", "#FFFFFF"]]) {
    b.button(P + "/" + name, "", { pos: [x, -160], rect_size: [250, 88], font_size: 28, image_ruid: skins[skin], bg_color: "#FFFFFF", color });
    b.patchComponent(P + "/" + name, S, { ImageRUID: { DataId: skins[skin] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
    b.patchComponent(P + "/" + name, T, { Font: "Maple", FontStyle: 1, BestFit: true, MaxSize: 28, MinSize: 20, OutlineWidth: 0,
      IsLocalizationKey: false });
    b.patch(P + "/" + name, { localize: false });
  }
  // The close X matches the FacilityDialog M close: square art, icon child, 88 touch target.
  b.button(P + "/Close", "", { pos: [326, 196], rect_size: [88, 88], image_ruid: skins["button-square"], bg_color: "#FFFFFF" });
  b.patchComponent(P + "/Close", S, { ImageRUID: { DataId: skins["button-square"] }, Type: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.setComponentEnabled(P + "/Close", T, false);
  b.sprite(P + "/Close/Icon", { rect_size: [52, 52], image_ruid: skins["icon-close"], color: "#FFFFFF", sprite_type: 0, raycast: false });
  ["Title", "Cost", "Question", "Yes", "No", "Close"].forEach((name, index) => b.patch(P + "/" + name, { display_order: index }));
  return b;
}

function applyClinicCostConfirmUI(b) {
  // FacilityManagementUI only: the clinic instant-complete confirmation (보유 메소 / 소모 메소).
  const D = "ScreenRoot/Window/FacilityDialog";
  if (!b.find(D + "/Panel")) return b;
  ensureCostConfirmPanel(b, D + "/CostConfirmPanel", { rows: 2 });
  // Sibling order is draw order: the dim first, then the M panel and the two S panels.
  ["Dim", "Panel", "ScoutPanel", "CostConfirmPanel"].forEach((name, index) => {
    if (b.find(D + "/" + name)) b.patch(D + "/" + name, { display_order: index });
  });
  return b;
}

module.exports = { ensureCostConfirmPanel, applyClinicCostConfirmUI, WIDTH, HEIGHT };
