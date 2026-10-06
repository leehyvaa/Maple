"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");
const tiers = ["BRONZE", "SILVER", "GOLD", "PLATINUM", "DIAMOND"];
const panel = "ScreenRoot/Window/ContentRoot/HOME/LeaguePanel";

function patchLeagueTierBadges(b) {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
  if (manifest.groupCode !== "D3vBO") throw new Error("League badges must use D3vBO group assets");
  const assets = new Map(manifest.assets.map(a => [a.id, a]));
  for (const tier of tiers) {
    if (!assets.get("icon-league-" + tier.toLowerCase())?.ruid) throw new Error("Missing league badge: " + tier);
  }
  const text = b.getComponent(panel, "MOD.Core.TextGUIRendererComponent");
  b.patchComponent(panel, "MOD.Core.TextGUIRendererComponent", {
    Padding: { ...text.Padding, left: 84 },
  });
  b.empty(panel + "/TierBadge", {
    anchor: "top-left", pivot: [0, 1], pos: [20, -10], rect_size: [56, 56], enable: false,
  });
  for (const tier of tiers) {
    b.sprite(panel + "/TierBadge/" + tier, {
      image_ruid: assets.get("icon-league-" + tier.toLowerCase()).ruid,
      rect_size: [56, 56], sprite_type: 0, color: "#FFFFFF", alpha: 1,
      raycast: false, enable: false,
    });
    b.patchComponent(panel + "/TierBadge/" + tier, "MOD.Core.SpriteGUIRendererComponent", { PreserveSprite: 1 });
  }
  return b;
}

module.exports = { patchLeagueTierBadges };
if (require.main === module) {
  patchLeagueTierBadges(UIBuilder.read(path.join(root, "ui/HeadquartersUI.ui")))
    .write(path.join(root, "ui/HeadquartersUI.ui"));
}
