"use strict";
// In-dungeon boss detail panel (PartyStatusHudUI ScreenRoot/BossDetail) skill icon row.
// 1. The 3x2 icon grid starts at the row's left edge, the same x as the Title/Stats/SkillsLabel text
//    (2026-10-11: the grid was centered and sat 58px right of the text).
// 2. Each slot and its 88px TouchArea (the topmost raycast graphic over the 56px slot) carry a
//    UITouchReceiveComponent so UITouchEnter/Exit reach BossStatusCardPresenterLogic, the same hover
//    wiring as the dispatch preview skill slots and the maintenance skill boxes.
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");

const T = "MOD.Core.UITransformComponent";
const TOUCH = "MOD.Core.UITouchReceiveComponent";
const ROW = "ScreenRoot/BossDetail/Skills";
const COLUMNS = 3;
const PITCH = 104; // 88px touch areas + 16px gap
const ROW_Y = 52;

// Slot center inside the Skills row (middle-center anchored slot, top-left anchored row).
function bossSkillSlotPos(rowWidth, slotWidth, index) {
  const column = (index - 1) % COLUMNS;
  return [-rowWidth / 2 + slotWidth / 2 + column * PITCH, index <= COLUMNS ? ROW_Y : -ROW_Y];
}

function applyBossSkillRow(b) {
  const rowWidth = b.getComponent(ROW, T).RectSize.x;
  for (let i = 1; i <= 6; i++) {
    const slot = `${ROW}/Slot${i}`;
    const slotWidth = b.getComponent(slot, T).RectSize.x;
    layout(b, slot, { pos: bossSkillSlotPos(rowWidth, slotWidth, i) });
    for (const node of [slot, `${slot}/TouchArea`]) {
      if (b.find(node) && !b.hasComponent(node, TOUCH)) b.addComponent(node, TOUCH);
    }
  }
  return b;
}

module.exports = { applyBossSkillRow, bossSkillSlotPos, ROW, PITCH };
if (require.main === module) {
  const file = "ui/PartyStatusHudUI" + String.fromCharCode(46) + "ui";
  applyBossSkillRow(UIBuilder.read(file)).write(file);
  process.stdout.write("BOSS_SKILL_ROW_WRITTEN\n");
}
