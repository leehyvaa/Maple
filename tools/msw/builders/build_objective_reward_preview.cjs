'use strict';
// Shared notice content; the FIFO still owns the existing confirmation button.
const {UIBuilder} = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const fs = require('node:fs');
const path = require('node:path');
function applyObjectiveRewardPreview(b) {
  const root = path.resolve(__dirname, '../../..');
  const assets = JSON.parse(fs.readFileSync(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'), 'utf8'));
  const r = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
  const well = 'PopupBack/PopupPanel/RewardPreview', row = well + '/RowTemplate';
  b.empty(well, {pos: [0, 0], rect_size: [680, 208], enable: false});
  b.empty(row, {pos: [0, 0], rect_size: [320, 96], enable: false});
  b.sprite(row + '/Icon', {pos: [-124, 0], rect_size: [64, 64],
    image_ruid: r['icon-gold'], color: '#FFFFFF', sprite_type: 0, raycast: false});
  b.text(row + '/Amount', '', {pos: [36, 0], rect_size: [208, 64], size: 26,
    color: '#1F3359', bold: true, alignment: 3, overflow: 2});
  b.patchComponent(row + '/Amount', 'MOD.Core.TextGUIRendererComponent',
    {Font: 'Maple', IsRichText: false, AllowAutomaticTranslation: false});
  require('./patch_skill_stone_icons.cjs').authorSkillStoneIcon(b, row + '/Icon');
  return b;
}
if (require.main === module) {
  const file = path.resolve(__dirname, '../../../ui/PopupGroup.ui');
  applyObjectiveRewardPreview(UIBuilder.read(file)).write(file);
}
module.exports = {applyObjectiveRewardPreview};
