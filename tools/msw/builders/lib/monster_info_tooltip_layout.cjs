"use strict";

// Shared monster-info tooltip card (Icon / Title / Grade / Level / Divider / Description), the same shape
// and palette as the maintenance SkillTooltip so MonsterInfoTooltipPresenterLogic can fill any copy of it.
// The root is middle-center anchored with a top-left pivot: the presenter positions it at the pointer in
// parent-local coordinates. It never takes raycasts, so it cannot steal the hover it belongs to.
const TOOLTIP_SKIN = "c26a3cc43a2347979a54ad4d35292271";
const {SOLID_RUID} = require('./ui_solid_strip_policy.cjs');
const {safePanelFor} = require('./ui_nine_slice_policy.cjs');
const sharedPanel = require('../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json').assets.find(a => a.id === 'panel-content').ruid;
const sharedFrame = safePanelFor[sharedPanel];
if (!sharedFrame) throw new Error('Missing slice-safe shared tooltip frame');
const ICON_PLACEHOLDER = "4f30579266774c469f4b867cecb74f10";

function authorInfoTooltip(b, path) {
  b.panel(path, {anchor:'middle-center',pivot:[0,1],pos:[0,0],rect_size:[420,220],
    image_ruid:TOOLTIP_SKIN,sprite_type:0,color:{r:.97,g:.95,b:.90,a:1},raycast:false,enable:false});
  const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
  b.patchComponent(path,S,{Outline:true,OutlineColor:{r:.58,g:.62,b:.68,a:1},OutlineWidth:1});
  b.sprite(path+'/IconFrame',{anchor:'top-left',pos:[14,-14],rect_size:[72,72],image_ruid:TOOLTIP_SKIN,sprite_type:0,color:'#AAA795',raycast:false});
  b.sprite(path+'/IconFrame/Inset',{rect_size:[68,68],image_ruid:TOOLTIP_SKIN,sprite_type:0,color:'#242730',raycast:false});
  b.sprite(path+'/Icon',{anchor:'top-left',pos:[18,-18],rect_size:[64,64],image_ruid:ICON_PLACEHOLDER,sprite_type:0,color:'#FFFFFF',raycast:false});
  b.patchComponent(path+'/Icon',S,{PreserveSprite:0,LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1}});
  for(const [name,y,h,size,color] of [['Title',12,38,28,'#20334F'],['Grade',50,27,22,'#38475D'],['Level',77,27,22,'#38475D']]) {
    b.text(path+'/'+name,'',{anchor:'top-left',pos:[100,-y],rect_size:[306,h],size,color,alignment:3,bold:name==='Title',bestfit:name==='Title',min_size:24,max_size:28});
  }
  b.sprite(path+'/Divider',{anchor:'top-left',pos:[16,-112],rect_size:[388,1],image_ruid:TOOLTIP_SKIN,sprite_type:0,color:'#6A6F7C',raycast:false});
  b.text(path+'/Description','',{anchor:'top-left',pos:[16,-124],rect_size:[388,80],size:26,color:'#202B3B',alignment:0});
  for(const name of ['Title','Grade','Level','Description']) {
    b.patchComponent(path+'/'+name,T,{Font:'Maple',Padding:{left:0,right:0,top:0,bottom:0},IsRichText:true,SizeFit:false,OutlineWidth:0,Underlay:false});
    b.patchComponent(path+'/'+name,S,{RaycastTarget:false});
  }
  // Existing entities keep their order when upserted; put the new frame behind the art.
  b.patch(path+'/IconFrame',{display_order:1});b.patch(path+'/Icon',{display_order:2});
  return standardizeInfoTooltip(b, path);
}

// One hover target holding a skill icon and the "?" mark of a random skill. A Button (not a touch
// receiver) so the hover works inside scroll views without taking the drag.
function authorSkillSlot(b, path, pos, size) {
  b.button(path, "", {
    anchor: "middle-center", pos, rect_size: [size, size], font_size: 20,
    bg_color: { r: 0.12, g: 0.2, b: 0.35, a: 0.18 },
  });
  b.sprite(`${path}/Icon`, {
    anchor: "middle-center", pos: [0, 0], rect_size: [size - 8, size - 8], image_ruid: ICON_PLACEHOLDER,
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false,
  });
  b.text(`${path}/Mark`, "", {
    anchor: "middle-center", pos: [0, 0], rect_size: [size, size], size: Math.round(size * 0.6),
    color: "#1F3359", bold: true, alignment: 4, enable: false,
  });
  return b;
}

// Owns only the common card skin; typography, geometry and root raycasts remain with their callers.
function applyInfoTooltipSkin(b, path) {
  const S='MOD.Core.SpriteGUIRendererComponent',white={r:1,g:1,b:1,a:1};
  b.patchComponent(path,S,{ImageRUID:{DataId:sharedPanel},Type:1,Color:white,Outline:false});
  for(const suffix of ['/IconFrame','/IconFrame/Inset'])
    b.patchComponent(path+suffix,S,{ImageRUID:{DataId:sharedFrame},Type:1,Color:white,Outline:false,RaycastTarget:false});
  return b;
}

// Patch the shared visual contract without replacing input components, bindings or root position.
function standardizeInfoTooltip(b, path) {
  const S='MOD.Core.SpriteGUIRendererComponent', T='MOD.Core.TextGUIRendererComponent';
  applyInfoTooltipSkin(b, path);
  b.patchComponent(path+'/Icon',S,{Type:0,Color:{r:1,g:1,b:1,a:1},PreserveSprite:0,LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1},RaycastTarget:false});
  b.patchComponent(path+'/Divider',S,{ImageRUID:{DataId:SOLID_RUID},Type:1,Color:{r:106/255,g:111/255,b:124/255,a:1},RaycastTarget:false});
  // Item cards show skill stones too; without the inset a stone renders as its empty shell (2026-10-19).
  require('../patch_skill_stone_icons.cjs').authorSkillStoneIcon(b, path+'/Icon');
  for (const [name,y,h,size,color] of [['Title',12,38,28,'#20334F'],['Grade',50,27,22,'#38475D'],['Level',77,27,22,'#38475D'],['Description',124,80,26,'#202B3B']]) {
    const rgb=color.match(/[a-f0-9]{2}/gi).map(v=>parseInt(v,16)/255);
    b.patch(path+'/'+name,{anchor:'top-left',pivot:[0,1],pos:[name==='Description'?16:100,-y],rect_size:[name==='Description'?388:306,h]});
    b.patchComponent(path+'/'+name,T,{Font:'Maple',FontSize:size,FontColor:{r:rgb[0],g:rgb[1],b:rgb[2],a:1},
      HorizontalAlignment:1,VerticalAlignment:name==='Description'?256:512,FontStyle:name==='Title'?1:0,
      BestFit:name==='Title',MinSize:24,MaxSize:28,Overflow:0,AllowAutomaticTranslation:false,
      IsRichText:true,SizeFit:false,Padding:{left:0,right:0,top:0,bottom:0},OutlineWidth:0,Underlay:false});
    b.patchComponent(path+'/'+name,S,{RaycastTarget:false});
  }
  return b;
}
module.exports = { authorInfoTooltip, standardizeInfoTooltip, applyInfoTooltipSkin, authorSkillSlot, TOOLTIP_SKIN, ICON_PLACEHOLDER };
