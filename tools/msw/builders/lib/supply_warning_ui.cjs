const fs = require('fs');
const path = require('path');
const { UIBuilder } = require('./project_ui_builder.cjs');
const CHIP = 'ScreenRoot/Window/HeaderStatus/SupplyChip';
const LEGACY_WARNING = `${CHIP}/Icon/SupplyWarning`;
const WARNING = `${CHIP}/SupplyWarning`;
const TIP = `${CHIP}/SupplyWarningTip`;

// 2026-10-11: the sign sits inside the food bar's right end and shows its tooltip on hover/tap
// (ManualExplorationUILogic.WireSupplyWarningTip); the tooltip text is set at runtime from
// ui.p2.common.help.supply_warning.tooltip.
function addSupplyWarning(b) {
  const manifest = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../../../Assets/UI/Exploration/supply-warning.json'), 'utf8'));
  if (manifest.owner?.groupCode !== 'D3vBO') throw new Error('Supply warning requires group D3vBO');
  if (!b.getComponent(CHIP, 'MOD.Core.UITransformComponent')) throw new Error('Missing supply chip');
  if (b.find(LEGACY_WARNING)) b.remove(LEGACY_WARNING);
  b.sprite(WARNING, { anchor: 'middle-right', pivot: [1, 0.5], pos: [-6, 0], rect_size: [52, 52],
    image_ruid: manifest.ruid, sprite_type: 0, color: '#FFFFFF', alpha: 1, raycast: true, enable: false });
  b.patchComponent(WARNING, 'MOD.Core.SpriteGUIRendererComponent', { PreserveSprite: 1 });
  if (!b.getComponent(WARNING, 'MOD.Core.UITouchReceiveComponent')) b.addComponent(WARNING, 'MOD.Core.UITouchReceiveComponent');
  b.panel(TIP, { anchor: 'top-right', pivot: [1, 0], pos: [0, 8], rect_size: [560, 100],
    color: { r: 0.11, g: 0.08, b: 0.06, a: 0.95 }, enable: false });
  b.text(`${TIP}/Text`, '', { size: 22, color: '#FFF4D6', alignment: 4, anchor: 'middle-center', pos: [0, 0], rect_size: [520, 84] });
  return b;
}

module.exports = { addSupplyWarning, WARNING, TIP };
if (require.main === module) {
  addSupplyWarning(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui');
}
