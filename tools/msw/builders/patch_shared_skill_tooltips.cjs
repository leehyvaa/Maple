'use strict';
// Keep every skill card on the dungeon-preview design, without changing input ownership or position.
const path = require('node:path');
const {UIBuilder} = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {standardizeInfoTooltip, applyInfoTooltipSkin} = require('./lib/monster_info_tooltip_layout.cjs');
const root = path.resolve(__dirname, '../../..');
const cards = [
  ['ExpeditionDispatchUI', 'ScreenRoot/Window/Content/DungeonStep/InfoTooltip'],
  ['ExpeditionMaintenanceUI', 'ScreenRoot/SkillTooltip'],
  ['ExpeditionPresentationUI', 'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection/Tooltip'],
  ['PartyStatusHudUI', 'ScreenRoot/BossSkillTooltip'],
  ['RewardSummaryUI', 'ScreenRoot/Window/ItemTooltip'],
  ['SkillChoiceUI', 'ScreenRoot/SkillTooltip'],
];
function applyMaintenanceTooltipTheme(b, card) {
  // Preserve the existing producer entry point while using the shared card skin.
  return applyInfoTooltipSkin(b, card);
}
function apply() {
  for (const [group, card] of cards) {
    const file = path.join(root, 'ui', group + '.ui');
    const b = standardizeInfoTooltip(UIBuilder.read(file), card);
    b.write(file);
  }
}
module.exports = {cards, apply, applyMaintenanceTooltipTheme};
if (require.main === module) apply();
