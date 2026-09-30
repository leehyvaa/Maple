'use strict';
const fs = require('node:fs');
const path = require('node:path');
const ROOT = path.resolve(__dirname, '../../../..');
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const GAUGE = 'ScreenRoot/SafeArea/Window/ObjectiveList/ItemTemplate/Gauge';
// Opaque strip bounds (alpha >= 128) in the existing loading PNG, excluding transparent/glow margins.
const ART = Object.freeze({width: 2172, height: 724, x: 100, y: 323, w: 1972, h: 75});

function applyObjectiveProgressBar(b) {
  if (!b.find(GAUGE)) return b;
  const source = JSON.parse(fs.readFileSync(path.join(ROOT, 'Assets/Loading/manifest.json'), 'utf8')).bar;
  const bytes = fs.readFileSync(path.join(ROOT, 'Assets/Loading', source.file));
  if (bytes.readUInt32BE(16) !== ART.width || bytes.readUInt32BE(20) !== ART.height)
    throw new Error('Loading strip dimensions changed; review objective gauge artwork bounds');
  const old = b.getComponent(GAUGE, U);
  const width = old.RectSize.x, height = 16;
  // Keep the gauge's logical viewport compact; clip the original bitmap's transparent canvas.
  b.mask(GAUGE, {anchor: 'middle-center', pivot: [0.5, 0.5],
    pos: [old.anchoredPosition.x, old.anchoredPosition.y], rect_size: [width, height],
    alpha: 0, image_ruid: source.ruid});
  b.patchComponent(GAUGE, S, {Type: 0, PreserveSprite: 0, RaycastTarget: false,
    Color: {r: 1, g: 1, b: 1, a: 0}, LocalScale: {x: 1, y: 1}});
  const imageSize = [width * ART.width / ART.w, height * ART.height / ART.h];
  const position = [-(ART.x + ART.w / 2 - ART.width / 2) * width / ART.w,
    (ART.y + ART.h / 2 - ART.height / 2) * height / ART.h];
  for (const [name, color, order] of [['Track', '#344150', 0], ['Fill', '#FFFFFF', 1]]) {
    b.sprite(GAUGE + '/' + name, {anchor: 'middle-center', pivot: [0.5, 0.5],
      pos: position, rect_size: imageSize, image_ruid: source.ruid, sprite_type: name === 'Fill' ? 3 : 0,
      color, alpha: 1, raycast: false, enable: name !== 'Fill'});
    b.patch(GAUGE + '/' + name, {display_order: order});
    b.patchComponent(GAUGE + '/' + name, S, {PreserveSprite: 0, FillMethod: 0, FillOrigin: 0,
      FillAmount: name === 'Fill' ? ART.x / ART.width : 1,
      LocalPosition: {x: 0, y: 0}, LocalScale: {x: 1, y: 1}, Outline: false, DropShadow: false});
  }
  const progress = GAUGE.replace(/Gauge$/, 'Progress');
  if (b.find(progress)) b.patch(progress, {pos: [old.anchoredPosition.x, -23], rect_size: [width, 22]});
  return b;
}

module.exports = {applyObjectiveProgressBar, GAUGE, ART};
