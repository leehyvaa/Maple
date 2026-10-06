'use strict';

const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const asset = JSON.parse(fs.readFileSync(path.join(root,
  'Docs/Assets/MakerSystemOverlayAssets.json'), 'utf8'));
const file = path.join(root, 'ui/MakerSystemOverlayUI.ui');
// Hidden by default in release. The global Logic enables the group only in Maker Play.
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder('MakerSystemOverlayUI', 49, false);
b.patchComponent('MakerSystemOverlayUI', 'MOD.Core.UIGroupComponent', {
  DefaultShow: false, GroupType: 2, GroupOrder: 49,
});
b.patchComponent('MakerSystemOverlayUI', 'MOD.Core.CanvasGroupComponent', {
  Interactable: false, BlocksRaycasts: false, GroupAlpha: 1,
});
b.sprite('SystemIcons', {
  anchor: asset.anchor, pivot: [1, 1], pos: asset.position,
  rect_size: [asset.width, asset.height], image_ruid: asset.ruid,
  color: '#FFFFFF', alpha: 1, sprite_type: 0, raycast: false,
});
b.write(file);
