const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const S = 'MOD.Core.SpriteGUIRendererComponent', T = 'MOD.Core.TextGUIRendererComponent';

function applyMaintenanceSkillIcons(b) {
  const a = 'ScreenRoot/Window/CharacterTab/AvatarPanel';
  const slot = a + '/SkillBoxContainer/SkillBoxTemplate';
  const tip = 'ScreenRoot/SkillTooltip';
  const flat = 'c26a3cc43a2347979a54ad4d35292271';
  // Lowered from -92 for the soul stone row under the equipment slots (patch_soul_stone_ui.cjs, 2026-10-22).
  b.patch(a+'/SkillBoxContainer',{pos:[500,-128],rect_size:[600,116]});
  b.upsertComponent(a+'/SkillBoxContainer',S,{ImageRUID:{DataId:flat},Type:0,Color:{r:.08,g:.13,b:.2,a:1},RaycastTarget:false});
  b.patch(slot,{anchor:'middle-center',pivot:[.5,.5],pos:[0,0],rect_size:[80,80]});
  // The existing slot palette tints only the exposed four-pixel outer rim.
  b.patchComponent(slot, S, {ImageRUID:{DataId:flat}, Type:0, Color:{r:1,g:1,b:1,a:1}, Outline:false});
  b.patchComponent(slot, T, {Text:'', Enable:false});
  b.patchComponent(slot, 'MOD.Core.ButtonComponent', {Transition:0});
  b.sprite(slot+'/Inset', {image_ruid:flat, sprite_type:0, rect_size:[72,72], color:'#152334', raycast:false});
  b.sprite(slot+'/Icon', {image_ruid:'4f30579266774c469f4b867cecb74f10', sprite_type:0,
    rect_size:[64,64], color:'#FFFFFF', raycast:false, enable:false});
  b.patchComponent(slot+'/Icon', S, {PreserveSprite:1});
  if (b.find(a+'/SelectedSkill')) {
    b.patch(a+'/SelectedSkill', {enable:false});
    b.patchComponent(a+'/SelectedSkill', T, {Text:''});
  }
  require('./lib/monster_info_tooltip_layout.cjs').authorInfoTooltip(b,tip);
  require('./patch_shared_skill_tooltips.cjs').applyMaintenanceTooltipTheme(b,tip);
  b.upsertComponent(tip,'MOD.Core.CanvasGroupComponent',{Enable:true,GroupAlpha:1,Interactable:false,BlocksRaycasts:false});
  b.patchComponent(slot+'/Icon',S,{PreserveSprite:0,LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1}});
  b.patch(slot+'/Inset',{display_order:1}); b.patch(slot+'/Icon',{display_order:2});
  return b;
}
module.exports = {applyMaintenanceSkillIcons};
if (require.main === module) {
  const target = path.join(root,'ui/ExpeditionMaintenanceUI.ui');
  applyMaintenanceSkillIcons(UIBuilder.read(target)).write(target);
  console.log('Maintenance skill icons and pointer tooltip authored.');
}
