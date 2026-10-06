const fs = require('fs');
const path = require('path');
const { UIBuilder } = require('./project_ui_builder.cjs');
const ICON = 'ScreenRoot/Window/HeaderStatus/SupplyChip/Icon';
const WARNING = `${ICON}/SupplyWarning`;

function addSupplyWarning(b) {
  const manifest = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../../../Assets/UI/Exploration/supply-warning.json'), 'utf8'));
  if (manifest.owner?.groupCode !== 'D3vBO') throw new Error('Supply warning requires group D3vBO');
  const rect = b.getComponent(ICON, 'MOD.Core.UITransformComponent');
  if (!rect) throw new Error('Missing supply icon');
  b.sprite(WARNING, { anchor: 'top-center', pivot: [0.5, 0], pos: [0, 6],
    rect_size: [rect.RectSize.x, rect.RectSize.y], image_ruid: manifest.ruid,
    sprite_type: 0, color: '#FFFFFF', alpha: 1, raycast: false, enable: false });
  b.patchComponent(WARNING, 'MOD.Core.SpriteGUIRendererComponent', { PreserveSprite: 1 });
  return b;
}

module.exports = { addSupplyWarning, WARNING };
if (require.main === module) {
  addSupplyWarning(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui');
}
