const fs = require('fs');
const path = require('path');
const { UIBuilder } = require('./project_ui_builder.cjs');
const HEADER = 'ScreenRoot/Window/HeaderStatus';
function applyDungeonClock(b) {
  const manifest = JSON.parse(fs.readFileSync(path.resolve(__dirname, '../../../../Assets/UI/Exploration/dungeon-clock.json'), 'utf8'));
  if (manifest.owner?.groupCode !== 'D3vBO') throw new Error('Dungeon clock requires group D3vBO');
  b.patchComponent(`${HEADER}/ClosureChip/Icon`, 'MOD.Core.SpriteGUIRendererComponent', {
    ImageRUID: {DataId: manifest.ruid}, Type: 0, PreserveSprite: 1, Color: {r:1,g:1,b:1,a:1}, RaycastTarget: false });
  b.patchComponent(`${HEADER}/ClosureChip/Value`, 'MOD.Core.TextGUIRendererComponent', {
    Text: '', IsLocalizationKey: false, AllowAutomaticTranslation: false });
  b.sprite(`${HEADER}/PortStatusBadge/ClockIcon`, {anchor:'middle-left',pivot:[0.5,0.5],pos:[20,0],
    rect_size:[28,28],image_ruid:manifest.ruid,sprite_type:0,color:'#FFFFFF',alpha:1,raycast:false,enable:false});
  b.patchComponent(`${HEADER}/PortStatusBadge/ClockIcon`, 'MOD.Core.SpriteGUIRendererComponent', {PreserveSprite:1});
  b.patchComponent(`${HEADER}/PortStatusBadge`, 'MOD.Core.TextGUIRendererComponent', {
    Text:'', IsLocalizationKey:false, AllowAutomaticTranslation:false, Padding:{left:40,right:2,top:0,bottom:0} });
  return b;
}
module.exports = {applyDungeonClock};
if (require.main === module) applyDungeonClock(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui');
