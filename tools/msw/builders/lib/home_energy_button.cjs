'use strict';
const {ruid} = require('../../../../Assets/UI/EnergyRecharge/manifest.json');
const P = '/ui/HeadquartersUI/ScreenRoot/Window/EnergyPurchaseButton';
const L = '/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/HOME/LeagueRechargeButton';
function applyCutoutButton(b, target) {
  if (!b.listEntities().some(e => e.path === target)) return false;
  const spriteType = 'MOD.Core.SpriteGUIRendererComponent';
  const textType = 'MOD.Core.TextGUIRendererComponent';
  const sprite = b.getComponent(target, spriteType);
  const text = b.getComponent(target, textType);
  const updates = {ImageRUID: {DataId: ruid}, Type: 0, PreserveSprite: 1,
    Color: {r: 1, g: 1, b: 1, a: 1}, Outline: false, DropShadow: false};
  if (sprite && Object.entries(updates).some(([k,v]) => JSON.stringify(sprite[k]) !== JSON.stringify(v)))
    b.patchComponent(target, spriteType, updates);
  // The plus is a hole in the PNG, so text would cover its transparent center.
  if (text && (text.Text !== '' || text.Enable !== false))
    b.patchComponent(target, textType, {Text: '', Enable: false});
  const buttonType = 'MOD.Core.ButtonComponent';
  const button = b.getComponent(target, buttonType);
  if (button) {
    const old = button.Colors || {};
    const white = {r: 1, g: 1, b: 1, a: 1};
    const colors = {...old, ColorMultiplier: 1,
      NormalColor: white, HighlightedColor: white, SelectedColor: white, DisabledColor: white,
      PressedColor: {r: 0.784313738, g: 0.784313738, b: 0.784313738, a: 1},
      FadeDuration: old.FadeDuration > 0 ? old.FadeDuration : 0.1};
    if (JSON.stringify(old) !== JSON.stringify(colors)) b.patchComponent(target, buttonType, {Colors: colors});
  }
  return true;
}
function applyHomeEnergyButton(b) { return applyCutoutButton(b, P); }
function applyLeagueRechargeButton(b) {
  if (!applyCutoutButton(b, L)) return false;
  const start = b.getComponent(L.replace('LeagueRechargeButton', 'LeagueStartButton'), 'MOD.Core.UITransformComponent');
  const plus = b.getComponent(L, 'MOD.Core.UITransformComponent');
  const energy = b.getComponent(P, 'MOD.Core.UITransformComponent');
  if (energy && JSON.stringify(plus.RectSize) !== JSON.stringify(energy.RectSize))
    b.patch(L, {rect_size: [energy.RectSize.x, energy.RectSize.y]});
  const uniform = {x: 1, y: 1, z: 1};
  if (JSON.stringify(plus.UIScale) !== JSON.stringify(uniform) || JSON.stringify(plus.Scale) !== JSON.stringify(uniform))
    b.patchComponent(L, 'MOD.Core.UITransformComponent', {UIScale: uniform, Scale: uniform});
  if (start && plus && plus.anchoredPosition.y !== start.anchoredPosition.y)
    b.patch(L, {pos: [plus.anchoredPosition.x, start.anchoredPosition.y]});
  return true;
}
module.exports = {applyHomeEnergyButton, applyLeagueRechargeButton};
