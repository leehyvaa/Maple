'use strict';
const {ruid} = require('../../../../Assets/UI/EnergyRecharge/manifest.json');
const P = '/ui/HeadquartersUI/ScreenRoot/Window/EnergyPurchaseButton';
function applyHomeEnergyButton(b) {
  if (!b.listEntities().some(e => e.path === P)) return false;
  const spriteType = 'MOD.Core.SpriteGUIRendererComponent';
  const textType = 'MOD.Core.TextGUIRendererComponent';
  const sprite = b.getComponent(P, spriteType);
  const text = b.getComponent(P, textType);
  const updates = {ImageRUID: {DataId: ruid}, Type: 0, PreserveSprite: 1,
    Color: {r: 1, g: 1, b: 1, a: 1}, Outline: false, DropShadow: false};
  if (sprite && Object.entries(updates).some(([k,v]) => JSON.stringify(sprite[k]) !== JSON.stringify(v)))
    b.patchComponent(P, spriteType, updates);
  // The plus is a hole in the PNG, so text would cover its transparent center.
  if (text && (text.Text !== '' || text.Enable !== false))
    b.patchComponent(P, textType, {Text: '', Enable: false});
  return true;
}
module.exports = {applyHomeEnergyButton};
