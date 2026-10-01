"use strict";

// Shared monster-info tooltip card (Icon / Title / Grade / Level / Divider / Description), the same shape
// and palette as the maintenance SkillTooltip so MonsterInfoTooltipPresenterLogic can fill any copy of it.
// The root is middle-center anchored with a top-left pivot: the presenter positions it at the pointer in
// parent-local coordinates. It never takes raycasts, so it cannot steal the hover it belongs to.
const TOOLTIP_SKIN = "c26a3cc43a2347979a54ad4d35292271";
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
  return b;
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

module.exports = { authorInfoTooltip, authorSkillSlot, TOOLTIP_SKIN, ICON_PLACEHOLDER };
