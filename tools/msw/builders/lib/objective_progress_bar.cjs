'use strict';
const {SOLID_RUID} = require('./ui_solid_strip_policy.cjs');
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const P = 'MOD.Core.PixelGUIRendererComponent';
const GAUGE = 'ScreenRoot/SafeArea/Window/ObjectiveList/ItemTemplate/Gauge';

function applyObjectiveProgressBar(b) {
  if (!b.find(GAUGE)) return b;
  const old = b.getComponent(GAUGE, U);
  const width = old.RectSize.x, height = 16;
  if (b.find(GAUGE + '/Track')) b.remove(GAUGE + '/Track');
  if (b.hasComponent(GAUGE, 'MOD.Core.MaskComponent')) b.removeComponent(GAUGE, 'MOD.Core.MaskComponent');
  b.sprite(GAUGE, {anchor: 'middle-center', pivot: [0.5, 0.5],
    pos: [old.anchoredPosition.x, old.anchoredPosition.y], rect_size: [width, height],
    alpha: 1, image_ruid: SOLID_RUID, sprite_type: 1, color: '#344150', raycast: false});
  b.sprite(GAUGE + '/Fill', {anchor: 'middle-left', pivot: [0, 0.5], pos: [2, 0],
    rect_size: [width - 4, height - 4], image_ruid: SOLID_RUID, sprite_type: 1,
    color: '#57C4AF', alpha: 1, raycast: false, enable: false});
  for (const p of [GAUGE, GAUGE + '/Fill']) {
    b.patchComponent(p, S, {Enable: false, PreserveSprite: 0, FillMethod: 0, FillOrigin: 0, FillAmount: 1,
      LocalPosition: {x: 0, y: 0}, LocalScale: {x: 1, y: 1}, Outline: false, DropShadow: false});
    // One solid pixel has no texture border, transparent cap or slice metadata to stretch.
    b.upsertComponent(p, P, {'@type': P, Enable: true, Width: 1, Height: 1, RaycastTarget: false});
  }
  const progress = GAUGE.replace(/Gauge$/, 'Progress');
  // Keep the label above the actual track with an 8px gap, including moved rows.
  if (b.find(progress)) b.patch(progress, {pos: [old.anchoredPosition.x, old.anchoredPosition.y + height / 2 + 8 + 11], rect_size: [width, 22]});
  return b;
}

module.exports = {applyObjectiveProgressBar, GAUGE};
