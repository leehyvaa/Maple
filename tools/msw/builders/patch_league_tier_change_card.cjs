"use strict";
// League standings transition (LeagueStandingsTransitionUI): the season-end tier change card shown after the
// season reward popup ("승격!" Bronze ▶ Silver / "강등" / "잔류"), plus a wider rich-text StatusText for
// the season verdict. Ordinary rounds leave this footer empty. The card reuses the reward popup's
// window, header, dim and confirm-button skins so both season-end popups read as one sequence.
// Usage: node tools/msw/builders/patch_league_tier_change_card.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");
const assets = new Map(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a]));

const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const CANVAS = "MOD.Core.CanvasGroupComponent";
const TIERS = ["BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"];
const POPUP = "ScreenRoot/SeasonRewardPopup";
const CARD = "ScreenRoot/TierChangeCard";
const PANEL = `${CARD}/Panel`;
const navy = "#1F3359";

function ruidOf(b, entityPath) {
  const sprite = b.getComponent(entityPath, S);
  if (!sprite || !sprite.ImageRUID || !sprite.ImageRUID.DataId) throw new Error("No skin on " + entityPath);
  return sprite.ImageRUID.DataId;
}

function addCanvas(b, entityPath) {
  if (!b.hasComponent(entityPath, CANVAS)) {
    b.addComponent(entityPath, CANVAS, { "@type": CANVAS, Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
  }
}

function tierColumn(b, name, x) {
  const column = `${PANEL}/Tiers/${name}`;
  b.empty(column, { anchor: "middle-center", pos: [x, 0], rect_size: [260, 240] });
  addCanvas(b, column);
  if (name === "ToTier") {
    // Promotion only: the reward glow behind the new tier's badge.
    b.sprite(`${column}/Glow`, { anchor: "middle-center", pos: [0, 30], rect_size: [280, 280],
      image_ruid: assets.get("reward-card-glow").ruid, sprite_type: 0, color: "#FFFFFF", raycast: false, enable: false });
    b.patchComponent(`${column}/Glow`, S, { PreserveSprite: 1 });
  }
  b.empty(`${column}/Badge`,{ anchor: "middle-center", pos: [0, 30], rect_size: [150, 150] });
  for (const tier of TIERS) {
    const asset = assets.get("icon-league-" + tier.toLowerCase());
    if (!asset || !asset.ruid) throw new Error("Missing league badge " + tier);
    b.sprite(`${column}/Badge/${tier}`, { anchor: "middle-center", pos: [0, 0], rect_size: [150, 150],
      image_ruid: asset.ruid, sprite_type: 0, color: "#FFFFFF", raycast: false, enable: false });
    b.patchComponent(`${column}/Badge/${tier}`, S, { PreserveSprite: 1 });
  }
  b.text(`${column}/Name`, "", { anchor: "middle-center", pos: [0, -80], rect_size: [260, 40], size: 28, color: navy });
  b.patchComponent(`${column}/Name`, T, { Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 18, MaxSize: 28 });
}

function patchTierChangeCard(b) {
  if (!b.find(POPUP)) throw new Error("SeasonRewardPopup missing");
  const skins = {
    dim: ruidOf(b, `${POPUP}/Dim`), panel: ruidOf(b, `${POPUP}/Panel`), header: ruidOf(b, `${POPUP}/Panel/Header`),
    button: ruidOf(b, `${POPUP}/Panel/ConfirmButton`),
  };
  // The root is a transparent full-screen holder; the dim blocks the standings behind it.
  b.sprite(CARD, { anchor: "middle-center", pos: [0, 0], rect_size: [1920, 1080], color: { r: 0, g: 0, b: 0, a: 0 },
    raycast: false, enable: false });
  // The whole card, dim included, fades in and out (patch_league_standings_overlay_fades.cjs).
  addCanvas(b, CARD);
  b.sprite(`${CARD}/Dim`, { anchor: "middle-center", pos: [0, 0], rect_size: [7680, 4320], image_ruid: skins.dim,
    sprite_type: 1, color: { r: 0, g: 0, b: 0, a: 0.6 }, raycast: true });
  b.sprite(PANEL, { anchor: "middle-center", pos: [0, 0], rect_size: [940, 620], image_ruid: skins.panel,
    sprite_type: 1, color: "#FFFFFF", raycast: true });
  addCanvas(b, PANEL);
  b.sprite(`${PANEL}/Header`, { anchor: "top-center", pivot: [0.5, 1], pos: [0, 0], rect_size: [940, 104],
    image_ruid: skins.header, sprite_type: 1, color: "#FFFFFF", raycast: false });
  b.text(`${PANEL}/Header/Title`, "", { anchor: "middle-center", pos: [0, 0], rect_size: [800, 70], size: 40, color: "#FFFFFF" });
  b.patchComponent(`${PANEL}/Header/Title`, T, { Font: "Maple", FontStyle: 1 });

  b.empty(`${PANEL}/Tiers`, { anchor: "middle-center", pos: [0, 55], rect_size: [800, 240] });
  tierColumn(b, "FromTier", -250);
  b.text(`${PANEL}/Tiers/Arrow`, "▶", { anchor: "middle-center", pos: [0, 30], rect_size: [120, 90], size: 64, color: "#3DC76B" });
  b.patchComponent(`${PANEL}/Tiers/Arrow`, T, { Font: "Maple", FontStyle: 1 });
  addCanvas(b, `${PANEL}/Tiers/Arrow`);
  tierColumn(b, "ToTier", 250);

  b.text(`${PANEL}/Detail`, "", { anchor: "middle-center", pos: [0, -105], rect_size: [860, 36], size: 26, color: navy });
  b.patchComponent(`${PANEL}/Detail`, T, { Font: "Maple" });
  b.text(`${PANEL}/NextSeason`, "", { anchor: "middle-center", pos: [0, -150], rect_size: [860, 36], size: 26, color: navy });
  b.patchComponent(`${PANEL}/NextSeason`, T, { Font: "Maple", FontStyle: 1, IsRichText: true });

  b.button(`${PANEL}/ConfirmButton`, "ui.league.047", { anchor: "bottom-center", pivot: [0.5, 0.5], pos: [0, 76],
    rect_size: [320, 88], font_size: 28, color: "#FFFFFF", image_ruid: skins.button, sprite_type: 1,
    bg_color: "#FFFFFF" });
  b.patchComponent(`${PANEL}/ConfirmButton`, T, { Font: "Maple", IsLocalizationKey: true, AllowAutomaticTranslation: true });

  // Status line under the table: wide enough for the season verdict (ordinary rounds leave it empty).
  b.patch("ScreenRoot/Window/StatusText", { rect_size: [1000, 34] });
  b.patchComponent("ScreenRoot/Window/StatusText", T, { IsRichText: true });
  return b;
}

module.exports = { patchTierChangeCard };
if (require.main === module) {
  const file = path.join(root, "ui", "LeagueStandingsTransitionUI" + ".ui");
  patchTierChangeCard(UIBuilder.read(file)).write(file);
}
