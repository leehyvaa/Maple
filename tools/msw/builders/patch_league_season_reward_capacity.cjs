"use strict";
// Preserve existing UI identities while exposing all four GOLD+ season rewards.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { applyLeagueRewardItemCapacity } = require("./lib/league_reward_card_ui.cjs");
const { readCsv } = require("./dataset_generation_support.cjs");
const X = "MOD.Core.UITransformComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const root = path.resolve(__dirname, "../../..");
const awakeningIcon = readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv"))
  .rows.find(row => row.itemId === "awakening_stone_low").iconImageRuid;

function prepareRewardIcon(b, name) {
  // Hidden until the presenter assigns the actual reward; the authoring placeholder must still be a valid sprite.
  if (!b.getComponent(name, S).ImageRUID?.DataId) b.patchComponent(name, S, { ImageRUID: { DataId: awakeningIcon } });
  b.patch(name, { enable: false });
}

function copyMissingSlot(b, source, target) {
  if (b.find(target)) return;
  const sourcePath = b.find(source).path;
  const entries = b.listEntities().filter(e => e.path === sourcePath || e.path.startsWith(sourcePath + "/"))
    .sort((a, c) => a.depth - c.depth);
  for (const entry of entries) {
    const from = b.find(entry.path);
    const destination = target + entry.path.slice(sourcePath.length);
    b.empty(destination);
    for (const original of from.jsonString["@components"]) {
      const component = JSON.parse(JSON.stringify(original));
      const type = component["@type"];
      delete component["@type"];
      b.upsertComponent(destination, type, component);
    }
    b.patch(destination, { enable: from.jsonString.enable !== false, visible: from.jsonString.visible !== false,
      localize: from.jsonString.localize !== false });
  }
  b.patch(target, { enable: false });
}

function applySettlementCapacity(b) {
  const strip = "ScreenRoot/Window/SeasonRewardStrip";
  const items = "ScreenRoot/SeasonRewardPopup/Panel/Items";
  copyMissingSlot(b, strip + "/Slot1", strip + "/Slot4");
  copyMissingSlot(b, items + "/Slot1", items + "/Slot4");
  for (let i = 1; i <= 4; i++) {
    const cell = strip + "/Slot" + i;
    b.patch(cell, { pos: [180 + (i - 1) * 104, 0], rect_size: [100, 76] });
    b.patch(cell + "/Frame", { rect_size: [48, 48] });
    b.patch(cell + "/Frame/Icon", { rect_size: [40, 40] });
    prepareRewardIcon(b, cell + "/Frame/Icon");
    b.patch(cell + "/Amount", { pos: [50, 0], rect_size: [48, 40] });
    const card = items + "/Slot" + i;
    b.patch(card, { pos: [-337.5 + (i - 1) * 225, 0], rect_size: [210, 270] });
    b.patch(card + "/Name", { rect_size: [194, 32] });
    b.patch(card + "/Amount", { rect_size: [194, 44] });
    prepareRewardIcon(b, card + "/Icon");
  }
  // The production presenter uses this width to keep one through four cards centered.
  b.patchComponent(items, X, { RectSize: { x: 900, y: 280 } });
  return b;
}

module.exports = { applySettlementCapacity };
if (require.main === module) {
  const entryPath = path.join(root, "ui/LeagueEntryUI.ui");
  const settlementPath = path.join(root, "ui/LeagueStandingsTransitionUI.ui");
  applyLeagueRewardItemCapacity(UIBuilder.read(entryPath), "ScreenRoot/Window/RewardPopup")
    .write(entryPath, { lint: true, strict: true });
  applySettlementCapacity(UIBuilder.read(settlementPath)).write(settlementPath, { lint: true, strict: true });
  console.log("League reward table, preview strip and received-reward popup: 4 slots");
}
