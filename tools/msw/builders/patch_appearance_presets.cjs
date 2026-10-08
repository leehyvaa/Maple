"use strict";
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const root = path.resolve(__dirname, "../../..");
const A = "ScreenRoot/Window/AppearanceLayout";
const T = "MOD.Core.TextGUIRendererComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const assets = JSON.parse(fs.readFileSync(path.join(root,"Docs/Assets/HomeBlueSoftVolumeAssets.json"),"utf8"));
const r = Object.fromEntries(assets.assets.map(a=>[a.id,a.ruid]));
function applyAppearancePresets(b) {
  const p = `${A}/Presets`;
  patchAuthoredLayout(b,`${A}/AvatarPreview`,{pos:[-240,116],rect_size:[460,280]});
  for(const [name,x] of [["RemoveLongcoat",-382],["Reset",-100]])
    patchAuthoredLayout(b,`${A}/${name}`,{pos:[x,-84]});
  patchAuthoredLayout(b,`${A}/StatusText`,{pos:[-240,-404],rect_size:[620,36]});
  b.patchComponent(`${A}/StatusText`,T,{BestFit:true,MinSize:16,MaxSize:22,Overflow:1,SizeFit:false});
  b.panel(p,{pos:[-240,-260],rect_size:[620,228],image_ruid:r["panel-row"],color:"#FFFFFF"});
  b.text(`${p}/Title`,"ui.character.preset.title",{pos:[-142,90],rect_size:[312,32],size:24,bold:true,color:"#29374E",alignment:3});
  b.text(`${p}/Free`,"ui.character.preset.free",{pos:[168,90],rect_size:[250,32],size:20,color:"#536982",alignment:5});
  for(let slot=1;slot<=3;slot++) {
    b.button(`${p}/Slot${slot}`,"",{pos:[(slot-2)*196,30],rect_size:[180,88],
      image_ruid:r["button-secondary"],bg_color:"#FFFFFF",font_size:24,sprite_type:0});
    b.patchComponent(`${p}/Slot${slot}`,"MOD.Core.ButtonComponent",{Transition:0});
  }
  for(const [name,key,x] of [["Save","save",-152],["Load","load",152]])
    b.button(`${p}/${name}`,`ui.character.preset.${key}`,{pos:[x,-68],rect_size:[286,88],
      image_ruid:r["button-secondary"],bg_color:"#FFFFFF",font_size:24,sprite_type:0});
  const confirm=`${A}/PresetConfirm`;
  b.empty(confirm,{rect_size:[1920,1080],enable:false});
  b.sprite(`${confirm}/Dimmer`,{rect_size:[1920,1080],color:"#14233D",alpha:.65,raycast:true});
  b.panel(`${confirm}/Panel`,{rect_size:[760,344],image_ruid:r["panel-window"],color:"#FFFFFF",raycast:true});
  b.text(`${confirm}/Panel/Title`,"ui.character.preset.title",{pos:[0,116],rect_size:[680,48],size:32,bold:true,color:"#29374E"});
  b.text(`${confirm}/Panel/Message`,"",{pos:[0,24],rect_size:[672,108],size:27,color:"#29374E"});
  for(const [name,key,x] of [["Yes","confirm",-164],["No","cancel",164]])
    b.button(`${confirm}/Panel/${name}`,`ui.character.preset.${key}`,{pos:[x,-100],rect_size:[296,88],
      image_ruid:r[name==="Yes"?"button-primary":"button-secondary"],bg_color:"#FFFFFF",font_size:28,sprite_type:0});
  for(const item of b.listEntities().filter(e=>e.path.includes("/Presets/")||e.path.includes("/PresetConfirm/"))) {
    if(b.hasComponent(item.path,T)) b.patchComponent(item.path,T,{Font:"Maple",BestFit:true,MinSize:20,MaxSize:b.getComponent(item.path,T).FontSize,
      Overflow:1,Underlay:false,OutlineWidth:0,SizeFit:false});
    if(b.hasComponent(item.path,S)) b.patchComponent(item.path,S,{Outline:false,DropShadow:false});
  }
  for(const name of ["Title","Free","Save","Load"]) b.patch(`${p}/${name}`,{localize:true});
  for(const name of ["Title","Yes","No"]) b.patch(`${confirm}/Panel/${name}`,{localize:true});
  b.patch(confirm,{display_order:1000000});
  return b;
}
module.exports={applyAppearancePresets};
if(require.main===module) applyAppearancePresets(UIBuilder.read("ui/CharacterDetailUI.ui")).write("ui/CharacterDetailUI.ui");
