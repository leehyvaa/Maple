"use strict";
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");
const marker = "ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab/BossMarker";

function addBossCombatBadge(b) {
  if (!b.find(marker)) throw new Error("Boss node marker prefab is missing");
  const badge = `${marker}/CombatBadge`;
  if (!b.find(badge)) {
    b.panel(badge, { pos: [0, -32], rect_size: [94, 24], color: "#B34022", alpha: 1,
      text: "", text_size: 18, text_color: "#FFFFFF", text_bold: true, raycast: false, enable: false });
  }
  b.patch(badge, { display_order: 20 });
  return b;
}

function patchBossCombatBadge() {
  const file = path.join(root, "ui/ManualExplorationUI.ui");
  addBossCombatBadge(UIBuilder.read(file)).write(file);
}

if (require.main === module) patchBossCombatBadge();
module.exports = { addBossCombatBadge, patchBossCombatBadge };
