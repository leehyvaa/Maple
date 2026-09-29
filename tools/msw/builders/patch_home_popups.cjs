"use strict";
const fs = require("fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const U="MOD.Core.UITransformComponent", S="MOD.Core.SpriteGUIRendererComponent", T="MOD.Core.TextGUIRendererComponent";
function patchHomePopups() {
 const file="ui/HeadquartersUI.ui", b=UIBuilder.read(file), mail=UIBuilder.read("ui/MailboxUI.ui");
 const old="/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/SETTINGS", dest="/ui/HeadquartersUI/SettingsRoot/Window/Content";
 function copyNode(source,from,to) {
  const j=source.find(from).jsonString;
  b.empty(to,{enable:j.enable,display_order:j.displayOrder});
  for(const c of j["@components"]) b.upsertComponent(to,c["@type"],structuredClone(c));
 }
 if(b.find(old)) {
  copyNode(mail,"ScreenRoot","SettingsRoot");
  b.patch("SettingsRoot",{enable:false,display_order:100});
  copyNode(mail,"ScreenRoot/Dim","SettingsRoot/Dim");
  copyNode(mail,"ScreenRoot/SafeArea/Window","SettingsRoot/Window");
  const items=b.listEntities().filter(e=>e.path===old||e.path.startsWith(old+"/")).sort((a,c)=>a.depth-c.depth);
  const map={};
  for(const e of items) {copyNode(b,e.path,e.path.replace(old,dest));map[b.getId(e.path)]=b.getId(e.path.replace(old,dest));}
  function remap(v) {if(typeof v==="string") {for(const [a,c] of Object.entries(map)) v=v.split(a).join(c); return v;} if(Array.isArray(v))return v.map(remap); if(v&&typeof v==="object")return Object.fromEntries(Object.entries(v).map(([k,val])=>[k,remap(val)]));return v;}
  for(const e of items) {const to=e.path.replace(old,dest); for(const c of b.find(to).jsonString["@components"].slice())b.upsertComponent(to,c["@type"],remap(c));}
  const mlua="RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", props={};
  for(const m of fs.readFileSync(mlua,"utf8").matchAll(/property\s+\w+\s+(\w+)\s*=\s*"([^"]+)"/g)) {
   const e=items.find(e=>b.getId(e.path)===m[2]);if(e)props[m[1]]=e.path.replace(old,dest);
  }
  b.remove(old);
  b.patch(dest,{anchor:"center",pivot:[.5,.5],pos:[0,0],rect_size:[1440,780],enable:true});
  b.text(dest+"/Title","ui.settings.001",{pos:[0,330],rect_size:[1100,64],size:38,color:"#304258",bold:true});
  b.patchComponent(dest+"/Title",T,{IsLocalizationKey:true,Font:"Maple"});
  b.text(dest+"/LanguageLabel","ui.settings.006",{pos:[0,202],rect_size:[700,40],size:26,color:"#304258"});
  b.patchComponent(dest+"/LanguageLabel",T,{IsLocalizationKey:true,Font:"Maple"});
  props.LanguageFieldLabel=dest+"/LanguageLabel";
  for(const [name,y] of [["Body",260],["LanguageDropdown",142],["VolumeSlider",35],["BGMVolumeSlider",-45],["SFXVolumeSlider",-125],["ReducedMotionButton",-225],["BackButton",-325]])b.patch(dest+"/"+name,{anchor:"center",pivot:[.5,.5],pos:[0,y]});
  b.patchComponent(dest+"/Body",T,{FontColor:{r:.19,g:.26,b:.35,a:1},FontSize:26});
  b.write(file,{bind:{mlua,props}});
  const bindings="RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv";
  let csv=fs.readFileSync(bindings,"utf8").split(old).join(dest);
  csv=csv.trimEnd()+"\n"+dest+"/Title,ui.settings.001\n"+dest+"/LanguageLabel,ui.settings.006\n";
  fs.writeFileSync(bindings,csv);
 }
 // Reapply the popup layout after any base builder; keep labels clear of sliders.
 const settings=UIBuilder.read(file), c="SettingsRoot/Window/Content";
 settings.patchComponent(c+"/Title",T,{FontColor:{r:1,g:1,b:1,a:1}});
 for(const name of ["VolumeSlider","BGMVolumeSlider","SFXVolumeSlider"]) {
  settings.patch(c+"/"+name+"/Label",{anchor:"center",pivot:[.5,.5],pos:[-265,0],rect_size:[190,48]});
  settings.patch(c+"/"+name+"/Text",{anchor:"center",pivot:[.5,.5],pos:[305,0],rect_size:[100,48]});
  for(const child of ["Label","Text"])settings.patchComponent(c+"/"+name+"/"+child,T,{FontColor:{r:.19,g:.26,b:.35,a:1},FontSize:26});
 }
 settings.patchComponent(c+"/LanguageDropdown/Btn",S,{ImageRUID:{DataId:"50426b5b1ee44bc5a1c10355b0e9ad03"},Type:1,Color:{r:1,g:1,b:1,a:1}});
 settings.patch(c+"/LanguageDropdown",{display_order:200});
 settings.write(file);
 const event=UIBuilder.read("ui/LiveOpsEventBoardUI.ui"), w="ScreenRoot/SafeArea/Window";
 const size=event.getComponent(w,U).RectSize, scale={x:1720/size.x,y:900/size.y,z:1};
 event.patch(w,{anchor:"center",pivot:[.5,.5],pos:[0,0]});
 event.patchComponent(w,U,{UIScale:scale,Scale:scale});
 event.patchComponent(w,S,{LocalScale:{x:1,y:1}});
 require('./patch_modal_close_scale.cjs').compensateCloseScale(event,w);
 event.write("ui/LiveOpsEventBoardUI.ui");
}
module.exports={patchHomePopups};
if(require.main===module)patchHomePopups();
