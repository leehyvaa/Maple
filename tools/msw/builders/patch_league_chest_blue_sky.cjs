"use strict";
// League match reward chest popup (2026-10-03). The window and chest cards were already volume parts, but the
// header bar was the flat rounded solid tinted navy with a navy title on it (unreadable), and the confirm was the
// same flat solid tinted yellow. Header now uses header-window-soft-blue with a white title and the confirm the
// yellow accent part with navy text. PickedHighlight stays a translucent tint over the picked card. Idempotent.
// Usage: node tools/msw/builders/patch_league_chest_blue_sky.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "LeagueMatchSettlementUI" + ".ui");
const P = "ScreenRoot/Window/RewardChestPopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };

function applyLeagueChestBlueSky(b) {
  b.patchComponent(`${P}/HeaderBackground`, S, { ImageRUID: { DataId: r["header-window-soft-blue"] }, Type: 1, Color: white });
  b.patchComponent(`${P}/HeaderBackground/Title`, T, { FontColor: white, OutlineWidth: 0 });
  b.patchComponent(`${P}/ConfirmButton`, S, { ImageRUID: { DataId: r["button-accent-safe"] }, Type: 1, Color: white });
  b.patchComponent(`${P}/ConfirmButton`, T, { FontColor: navy, OutlineWidth: 0 });
  return b;
}

module.exports = { applyLeagueChestBlueSky };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyLeagueChestBlueSky(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/LeagueMatchSettlementUI", rewardChest: true }));
}
