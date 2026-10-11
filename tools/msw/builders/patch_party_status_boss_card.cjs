"use strict";

// In-dungeon boss card on the party-status HUD, top right where the rival strip sits in PvP battles.
// BossCard: portrait, role, name, HP. BossDetail (directly under the card): stats + six skill slots.
// BossSkillTooltip: shared info card for a hovered skill icon. Card and panel are Buttons so
// ButtonStateChangeEvent(Hover/Normal) drives them; skill slots also take UITouchEnter/Exit on the slot
// and its TouchArea (final grid: patch_remaining_ui_qa repairBoss -> patch_boss_detail_skill_hover).
// Runtime: BossStatusCardPresenterLogic.
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { authorInfoTooltip, authorSkillSlot, TOOLTIP_SKIN } = require("./lib/monster_info_tooltip_layout.cjs");

const ROOT = "ScreenRoot";
const CARD = `${ROOT}/BossCard`;
const DETAIL = `${ROOT}/BossDetail`;
const CARD_SIZE = [420, 176];
const DARK = { r: 0.035, g: 0.14, b: 0.2, a: 0.88 };

function applyPartyStatusBossCard(b) {
  b.button(CARD, "", { anchor: "top-right", pos: [-24, -24], rect_size: CARD_SIZE, bg_color: DARK,
    image_ruid: TOOLTIP_SKIN, enable: false });
  b.sprite(`${CARD}/PortraitFrame`, { anchor: "top-left", pos: [14, -14], rect_size: [148, 148],
    image_ruid: TOOLTIP_SKIN, sprite_type: 1, color: { r: 1, g: 1, b: 1, a: 0.12 }, raycast: false });
  b.sprite(`${CARD}/PortraitFrame/Portrait`, { anchor: "middle-center", pos: [0, 0], rect_size: [136, 136],
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patchComponent(`${CARD}/PortraitFrame/Portrait`, "MOD.Core.SpriteGUIRendererComponent", { PreserveSprite: 1 });
  b.text(`${CARD}/Role`, "", { anchor: "top-left", pos: [178, -16], rect_size: [228, 26], size: 18,
    color: "#F7C94B", bold: true, alignment: 3 });
  b.text(`${CARD}/Name`, "", { anchor: "top-left", pos: [178, -44], rect_size: [228, 40], size: 26,
    color: "#FFFFFF", bold: true, alignment: 3, bestfit: true, min_size: 16, max_size: 26 });
  b.sprite(`${CARD}/HPBar`, { anchor: "top-left", pos: [178, -100], rect_size: [228, 30],
    image_ruid: TOOLTIP_SKIN, sprite_type: 1, color: { r: 0, g: 0, b: 0, a: 0.55 }, raycast: false });
  b.sprite(`${CARD}/HPBar/Fill`, { anchor: "middle-left", pos: [3, 0], rect_size: [222, 24],
    image_ruid: TOOLTIP_SKIN, sprite_type: 1, color: { r: 0.86, g: 0.24, b: 0.22, a: 1 }, raycast: false });
  b.text(`${CARD}/HPBar/Text`, "", { anchor: "middle-center", pos: [0, 0], rect_size: [228, 30], size: 18,
    color: "#FFFFFF", bold: true, alignment: 4, outline: true });
  b.text(`${CARD}/Hint`, "", { anchor: "top-left", pos: [178, -140], rect_size: [228, 24], size: 15,
    color: "#B9DEEF", alignment: 3 });

  b.button(DETAIL, "", { anchor: "top-right", pos: [-24, -24 - CARD_SIZE[1]], rect_size: [420, 360],
    bg_color: DARK, image_ruid: TOOLTIP_SKIN, enable: false });
  b.text(`${DETAIL}/Title`, "", { anchor: "top-left", pos: [20, -16], rect_size: [380, 36], size: 24,
    color: "#FFFFFF", bold: true, alignment: 3 });
  b.text(`${DETAIL}/Stats`, "", { anchor: "top-left", pos: [20, -58], rect_size: [380, 190], size: 20,
    color: "#F0F6FA", alignment: 0 });
  b.text(`${DETAIL}/SkillsLabel`, "", { anchor: "top-left", pos: [20, -254], rect_size: [380, 28], size: 20,
    color: "#F7C94B", bold: true, alignment: 3 });
  b.empty(`${DETAIL}/Skills`, { anchor: "top-left", pos: [20, -288], rect_size: [380, 60] });
  for (let i = 1; i <= 6; i++) authorSkillSlot(b, `${DETAIL}/Skills/Slot${i}`, [-160 + (i - 1) * 64, 0], 56);

  authorInfoTooltip(b, `${ROOT}/BossSkillTooltip`);
  return b;
}

module.exports = { applyPartyStatusBossCard, CARD, DETAIL };
if (require.main === module) {
  const b = UIBuilder.read("ui/PartyStatusHudUI.ui");
  applyPartyStatusBossCard(b).write("ui/PartyStatusHudUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length }) + "\n");
}
