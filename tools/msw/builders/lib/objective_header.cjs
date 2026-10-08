'use strict';
const assets = require('../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json').assets;
const HEADER = 'ScreenRoot/SafeArea/Window/ThemeHeader';
const SPRITE = 'MOD.Core.SpriteGUIRendererComponent';
const cleanHeaderRuid = assets.find(a => a.id === 'header-blue').ruid;

function applyObjectiveHeader(b) {
  if (!b.listEntities().some(e => e.path === '/ui/QuestAchievementUI/' + HEADER)) return b;
  b.patchComponent(HEADER, SPRITE, {ImageRUID: {DataId: cleanHeaderRuid}, Type: 1});
  if (b.find(HEADER + '/ThemeLeaf')) b.remove(HEADER + '/ThemeLeaf');
  return b;
}
module.exports = {applyObjectiveHeader};
