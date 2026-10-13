"use strict";
const path = require('node:path');
const manifest = require('../../../output/imagegen/ore-break-stages-20261012/manifest.json');
const ORE = 'ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel/OreArt';

function apply(b) {
  // Preserve the pulse anchor and stage UUIDs across repeated UI builds.
  const prefix = `${b.find(ORE).path}/`;
  const names = new Set(['Shadow', ...manifest.stages.map(stage => `Stage${stage.stage}`)]);
  for (const entry of b.listEntities()) {
    if (!entry.path.startsWith(prefix)) continue;
    const child = entry.path.slice(prefix.length);
    if (!child.includes('/') && !names.has(child)) b.remove(entry.path);
  }
  b.empty(ORE, {pos:[0,0], rect_size:manifest.uiSize, enable:true});
  for (const stage of manifest.stages) {
    const target = `${ORE}/Stage${stage.stage}`;
    b.sprite(target, {pos:[0,0], rect_size:manifest.uiSize, pivot:[.5,.5],
      image_ruid:stage.ruid, sprite_type:0, color:'#FFFFFF', alpha:1,
      raycast:false, enable:stage.stage===1});
    b.patchComponent(target, 'MOD.Core.SpriteGUIRendererComponent', {PreserveSprite:1});
    b.patch(target, {display_order:stage.stage});
  }
  return b;
}

module.exports = {apply};
if (require.main === module) {
  const {UIBuilder} = require('./lib/project_ui_builder.cjs');
  const target = path.resolve(__dirname, '../../../ui/ManualExplorationUI.ui');
  apply(UIBuilder.read(target)).write(target, {lint:true, strict:true});
}
