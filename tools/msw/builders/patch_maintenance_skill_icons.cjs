const path = require('node:path');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const root = path.resolve(__dirname, '../../..');
const S = 'MOD.Core.SpriteGUIRendererComponent', T = 'MOD.Core.TextGUIRendererComponent';

function applyMaintenanceSkillIcons(b) {
  const a = 'ScreenRoot/Window/CharacterTab/AvatarPanel';
  const slot = a + '/SkillBoxContainer/SkillBoxTemplate';
  const tip = 'ScreenRoot/SkillTooltip';
  const flat = 'c26a3cc43a2347979a54ad4d35292271';
  // The existing slot palette tints only the exposed four-pixel outer rim.
  b.patchComponent(slot, S, {ImageRUID:{DataId:flat}, Type:0, Color:{r:1,g:1,b:1,a:1}, Outline:false});
  b.patchComponent(slot, T, {Text:'', Enable:false});
  b.patchComponent(slot, 'MOD.Core.ButtonComponent', {Transition:0});
  b.sprite(slot+'/Inset', {image_ruid:flat, sprite_type:0, rect_size:[76,76], color:'#152334', raycast:false});
  b.sprite(slot+'/Icon', {image_ruid:'4f30579266774c469f4b867cecb74f10', sprite_type:0,
    rect_size:[76,76], color:'#FFFFFF', raycast:false, enable:false});
  b.patchComponent(slot+'/Icon', S, {PreserveSprite:1});
  if (b.find(a+'/SelectedSkill')) {
    b.patch(a+'/SelectedSkill', {enable:false});
    b.patchComponent(a+'/SelectedSkill', T, {Text:''});
  }
  b.patch(tip, {anchor:'middle-center', pivot:[0,1], pos:[0,0], rect_size:[480,300], enable:false, display_order:10000});
  b.patchComponent(tip, S, {ImageRUID:{DataId:flat}, Type:0, Color:{r:.035,g:.14,b:.20,a:.91},
    RaycastTarget:false, Outline:true, OutlineColor:{r:.62,g:.79,b:.86,a:.8}, OutlineWidth:1});
  b.patchComponent(tip, T, {Text:'', Enable:false});
  b.upsertComponent(tip, 'MOD.Core.CanvasGroupComponent', {Enable:true, GroupAlpha:1, Interactable:false, BlocksRaycasts:false});
  b.sprite(tip+'/Icon', {anchor:'top-left', pivot:[0,1],pos:[20,-20],rect_size:[72,72],
    image_ruid:'4f30579266774c469f4b867cecb74f10',sprite_type:0,color:'#FFFFFF',raycast:false});
  b.patchComponent(tip+'/Icon', S, {PreserveSprite:1});
  b.text(tip+'/Title','',{anchor:'top-left',pivot:[0,1],pos:[110,-18],rect_size:[350,44],
    size:26,bold:true,color:'#FFFFFF',alignment:3,bestfit:true,min_size:20,max_size:26});
  b.text(tip+'/Grade','',{anchor:'top-left',pivot:[0,1],pos:[110,-62],rect_size:[350,30],
    size:20,color:'#D4EAF4',alignment:3});
  b.text(tip+'/Level','',{anchor:'top-left',pivot:[0,1],pos:[110,-94],rect_size:[350,30],
    size:20,color:'#B9DEEF',alignment:3});
  b.sprite(tip+'/Divider',{anchor:'top-left',pivot:[0,1],pos:[20,-138],rect_size:[440,1],
    image_ruid:flat,sprite_type:0,color:{r:.65,g:.81,b:.9,a:.4},raycast:false});
  b.text(tip+'/Description','',{anchor:'top-left',pivot:[0,1],pos:[22,-158],rect_size:[436,140],
    size:22,color:'#F0F6FA',alignment:0,overflow:0,bestfit:false});
  for (const leaf of ['Title','Grade','Level','Description']) {
    b.patchComponent(tip+'/'+leaf,T,{Padding:{left:0,right:0,top:0,bottom:0},IsRichText:true});
    b.patchComponent(tip+'/'+leaf,S,{RaycastTarget:false});
  }
  return b;
}
module.exports = {applyMaintenanceSkillIcons};
if (require.main === module) {
  const target = path.join(root,'ui/ExpeditionMaintenanceUI.ui');
  applyMaintenanceSkillIcons(UIBuilder.read(target)).write(target);
  console.log('Maintenance skill icons and pointer tooltip authored.');
}
