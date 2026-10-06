'use strict';
// Keep every skill card on the dungeon-preview design, without changing input ownership or position.
const path = require('node:path');
const {UIBuilder} = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {standardizeInfoTooltip} = require('./lib/monster_info_tooltip_layout.cjs');
const root = path.resolve(__dirname, '../../..');
const cards = [
  ['ExpeditionDispatchUI', 'ScreenRoot/Window/Content/DungeonStep/InfoTooltip'],
  ['ExpeditionMaintenanceUI', 'ScreenRoot/SkillTooltip'],
  ['ExpeditionPresentationUI', 'SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/Inspection/Tooltip'],
  ['PartyStatusHudUI', 'ScreenRoot/BossSkillTooltip'],
  ['RewardSummaryUI', 'ScreenRoot/Window/ItemTooltip'],
  ['SkillChoiceUI', 'ScreenRoot/SkillTooltip'],
];
function apply() {
  for (const [group, card] of cards) {
    const file = path.join(root, 'ui', group + '.ui');
    standardizeInfoTooltip(UIBuilder.read(file), card).write(file);
  }
}
module.exports = {cards, apply};
if (require.main === module) apply();
