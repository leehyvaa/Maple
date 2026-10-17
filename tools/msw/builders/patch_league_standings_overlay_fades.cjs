"use strict";
// League result overlays fade instead of switching in one frame (2026-10-17/18 playtests). In
// LeagueStandingsTransitionUI the season reward popup, the tier change card and the standings table carry a
// CanvasGroup; in LeagueMatchSettlementUI the reward chest popup does. Idempotent; existing groups are left as they are.
// Usage: node tools/msw/builders/patch_league_standings_overlay_fades.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");

const CANVAS = "MOD.Core.CanvasGroupComponent";
const FADED = ["ScreenRoot/SeasonRewardPopup", "ScreenRoot/TierChangeCard", "ScreenRoot/Window/StandingsPanel"];
const MATCH_FADED = ["ScreenRoot/Window/RewardChestPopup"];

function addFades(b, entityPaths) {
  for (const entityPath of entityPaths) {
    if (!b.find(entityPath)) throw new Error("Missing " + entityPath);
    if (!b.hasComponent(entityPath, CANVAS)) {
      b.addComponent(entityPath, CANVAS, { "@type": CANVAS, Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
    }
  }
  return b;
}

function patchStandingsOverlayFades(b) {
  return addFades(b, FADED);
}

function patchMatchOverlayFades(b) {
  return addFades(b, MATCH_FADED);
}

module.exports = { patchStandingsOverlayFades, patchMatchOverlayFades, FADED, MATCH_FADED };
if (require.main === module) {
  const standings = path.join(root, "ui", "LeagueStandingsTransitionUI" + ".ui");
  patchStandingsOverlayFades(UIBuilder.read(standings)).write(standings);
  const match = path.join(root, "ui", "LeagueMatchSettlementUI" + ".ui");
  patchMatchOverlayFades(UIBuilder.read(match)).write(match);
}
