'use strict';
const path = require('node:path');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const ROOT = path.resolve(__dirname, '../../..');
const COMMON_RUID = 'e4d8d71d4c9449c18a55ae1f0f275deb';
const TARGETS = {
  ExpeditionMaintenanceUI: [
    'ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/MotionContent/Icon',
    'ScreenRoot/Window/GrowthItemsTab/GrowthItemTooltip/IconBox',
  ],
  ExpeditionDispatchUI: [
    'ScreenRoot/Window/Content/DungeonStep/DropPopup/List/ItemTemplate/Icon',
    'ScreenRoot/Window/Content/DungeonStep/InfoTooltip/Icon',
  ],
  ManualExplorationUI: [
    'ScreenRoot/Window/InventoryRoot/ItemTemplate/Icon',
    'ScreenRoot/Window/InventoryRoot/LossEffects/Template/Icon',
    'ScreenRoot/BagDragGhost/Icon',
  ],
  RewardSummaryUI: ['ScreenRoot/Window/ScrollViewport/Content/ItemTemplate/Icon', 'ScreenRoot/Window/ItemTooltip/Icon'],
  ShopUI: ['ScreenRoot/ConfirmPopup/Panel/Icon', ...Array.from({length: 6}, (_, i) =>
    `ScreenRoot/Window/ProductCard${i + 1}/IconFrame/Icon`)],
  SkillLoadoutUI: Array.from({length: 4}, (_, i) => `ScreenRoot/Window/Stone${i + 1}/Icon`),
  ExpeditionPresentationUI: [
    'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface/DropFx/IconTemplate',
  ],
  // 2026-10-19: every icon that SkillStoneIconPresentationLogic.Apply paints needs the inset, or a stone shows
  // only its empty shell (settlement detail popup and hover tooltip, boss victory, mail, notices, missions).
  ItemDetailPopupUI: ['ScreenRoot/Dim/Card/Icon'],
  BossVictoryUI: ['ScreenRoot/Stage/RewardsGroup/Rewards/RewardTemplate/Body/Icon'],
  MailboxUI: ['ScreenRoot/SafeArea/Window/DetailPanel/AttachmentItemTemplate/Icon',
    ...Array.from({length: 3}, (_, i) => `ScreenRoot/SafeArea/Window/ListPanel/ItemTemplate/Preview${i + 1}/Icon`)],
  PopupGroup: ['PopupBack/PopupPanel/RewardPreview/RowTemplate/Icon'],
  QuestAchievementUI: [
    ...Array.from({length: 12}, (_, i) =>
      `ScreenRoot/SafeArea/Window/DailyPanel/Milestone${Math.floor(i / 3) + 1}/Reward/Icon${i % 3 + 1}`),
    ...Array.from({length: 3}, (_, i) => `ScreenRoot/SafeArea/Window/ObjectiveList/ItemTemplate/Reward/Icon${i + 1}`),
  ],
};

function authorSkillStoneIcon(b, iconPath) {
  if (!b.find(iconPath)) return b;
  const inset = `${iconPath}/SkillStoneSkillIcon`;
  // An authored inset is left untouched, so re-runs rewrite nothing.
  if (b.find(`${inset}/Backing`) && b.find(`${inset}/Image`)) return b;
  if (!b.find(inset)) b.empty(inset, {anchor: 'middle-center', pivot: [0.5, 0.5],
    pos: [0, 0], rect_size: [1, 1], enable: false});
  if (!b.find(`${inset}/Backing`)) b.polygon(`${inset}/Backing`, {
    anchor: 'middle-center', pivot: [0.5, 0.5], pos: [0, 0], rect_size: [1, 1],
    points: [[-0.5, -0.5], [0.5, -0.5], [0.5, 0.5], [-0.5, 0.5]], color: '#FFFFFF',
  });
  if (!b.find(`${inset}/Image`)) b.sprite(`${inset}/Image`, {
    anchor: 'middle-center', pivot: [0.5, 0.5], pos: [0, 0], rect_size: [1, 1],
    image_ruid: COMMON_RUID, sprite_type: 0, color: '#FFFFFF', alpha: 1, raycast: false,
  });
  b.patch(`${inset}/Backing`, {display_order: 1});
  b.patch(`${inset}/Image`, {display_order: 2});
  b.patchComponent(`${inset}/Image`, 'MOD.Core.SpriteGUIRendererComponent',
    {Type: 0, PreserveSprite: 0, RaycastTarget: false});
  return b;
}

function applySkillStoneIcons(b) {
  const name = b.find('/').jsonString.name;
  if (name === 'SkillLoadoutUI') {
    for (let i = 1; i <= 4; i++) {
      const button = `ScreenRoot/Window/Stone${i}`;
      if (!b.find(button)) continue;
      if (!b.find(`${button}/Icon`)) b.sprite(`${button}/Icon`, {
        anchor: 'middle-left', pivot: [0, 0.5], pos: [8, 0], rect_size: [72, 72],
        image_ruid: COMMON_RUID, sprite_type: 0, color: '#FFFFFF', alpha: 1,
        raycast: false, enable: false,
      });
      b.patchComponent(button, 'MOD.Core.TextGUIRendererComponent', {
        HorizontalAlignment: 1, Padding: {left: 88, right: 12, top: 0, bottom: 0},
      });
    }
  }
  for (const iconPath of TARGETS[name] || []) authorSkillStoneIcon(b, iconPath);
  return b;
}

module.exports = {authorSkillStoneIcon, applySkillStoneIcons, TARGETS};
if (require.main === module) {
  for (const name of Object.keys(TARGETS)) {
    const file = path.join(ROOT, 'ui', `${name}.ui`);
    const b = UIBuilder.read(file);
    const before = b.listEntities().length;
    // Only files that gained an inset are written; untouched files keep their bytes.
    if (applySkillStoneIcons(b).listEntities().length > before) b.write(file);
  }
}
