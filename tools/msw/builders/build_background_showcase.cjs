"use strict";
const fs = require("node:fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { addLandscapeStages } = require("./patch_manual_activity_landscapes.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { readCsv, serializeCsv, existingTextFormat } = require("./dataset_generation_support.cjs");
const file = "ui/BackgroundShowcaseUI.ui";
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder("BackgroundShowcaseUI", 34, true);
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {GroupAlpha:1,Interactable:true,BlocksRaycasts:true});
b.panel("ScreenRoot/Backdrop", { anchor: "stretch", color: "#102338", alpha: 1, raycast: true });
b.text("ScreenRoot/Title", "배경 시연", {pos:[-490,480],rect_size:[640,64],size:40,color:"#EAF5FF",alignment:3});
function button(name, text, x, y, w=190) {
  b.button("ScreenRoot/"+name, text, {pos:[x,y],rect_size:[w,88],font_size:25,color:"#FFFFFF",bg_color:"#294963"});
}
button("Close", "홈으로", 730, 480, 180);
const variants = ["FOREST","LAVA","CANYON","SNOW_FOREST","RUINS"];
const labels = ["숲","용암","협곡","설원 A","유적"];
if(b.find("ScreenRoot/TabSNOW_HARBOR")) b.remove("ScreenRoot/TabSNOW_HARBOR");
variants.forEach((key,i)=>button("Tab"+key,labels[i],-460+i*230,385,210));
for (const name of ["ActivityPreview","EventPreview"]) b.empty("ScreenRoot/"+name,{pos:[0,-35],rect_size:[1344,756],enable:name==="ActivityPreview"});
addLandscapeStages(b, [
  ["ScreenRoot/ActivityPreview/Forest",1344,756,[0,0]],
  ["ScreenRoot/EventPreview/Forest",742,495,[0,0]],
]);
const source = UIBuilder.read("ui/ManualExplorationUI.ui");
for(let i=1;i<=3;i++) {
  const sprite=source.getComponent("ScreenRoot/ActivityRoot/Ore"+i,"MOD.Core.SpriteGUIRendererComponent");
  b.sprite("ScreenRoot/ActivityPreview/Ore"+i,{pos:[(i-2)*301,-217],rect_size:[133,91],pivot:[.5,0],
    image_ruid:sprite.ImageRUID.DataId,sprite_type:0,color:"#FFFFFF",alpha:1,display_order:20});
}
const art=readCsv("RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv").rows.find(r=>r.assetKey==="EVENT.evt_abandoned_cart.ILLUSTRATION");
b.sprite("ScreenRoot/EventPreview/Illustration",{pos:[0,-17],rect_size:[400,250],image_ruid:art.ruid,
  sprite_type:0,color:"#FFFFFF",alpha:1,display_order:20});
button("ModeORE","광맥",-610,-478,180);
button("ModeEVENT","이벤트",-410,-478,180);
b.text("ScreenRoot/Selection","",{pos:[175,-478],rect_size:[850,76],size:25,color:"#EAF5FF",alignment:3});
b.write(file);

// Reuse the lower developer-tool row; the two existing showcase entries stay in place.
const home=UIBuilder.read("ui/HeadquartersUI.ui");
const skin=home.getComponent("ScreenRoot/Window/SkillShowcaseButton","MOD.Core.SpriteGUIRendererComponent");
home.button("ScreenRoot/Window/BackgroundShowcaseButton","배경\n시연",{pos:[341,-146.6187],rect_size:[116,94],
  image_ruid:skin.ImageRUID.DataId,sprite_type:0,color:"#FFFFFF",font_size:24,enable:false});
home.patchComponent("ScreenRoot/Window/BackgroundShowcaseButton","MOD.Core.SpriteGUIRendererComponent",{Color:{r:1,g:1,b:1,a:1}});
home.patchComponent("ScreenRoot/Window/BackgroundShowcaseButton","MOD.Core.TextGUIRendererComponent",{Font:"Maple",Padding:{left:4,right:4,top:4,bottom:4}});
patchAuthoredLayout(home, "ScreenRoot/Window/MiniGameTestButton",{pos:[469,-146.6187],rect_size:[116,94]});
home.patch("ScreenRoot/Window/MiniGameTestButton/ThemeIcon",{enable:false});
home.patchComponent("ScreenRoot/Window/MiniGameTestButton","MOD.Core.TextGUIRendererComponent",{Text:"미니게임\n시연",FontSize:22,HorizontalAlignment:2,Padding:{left:4,right:4,top:4,bottom:4}});
home.write("ui/HeadquartersUI.ui");

const copies = {
  title:["배경 시연","Background preview"], entry:["배경\n시연","Background\npreview"],
  minigame:["미니게임\n시연","Minigame\npreview"],
  FOREST:["숲","Forest"], LAVA:["용암","Lava"], CANYON:["협곡","Canyon"],
  SNOW_FOREST:["설원 A","Snow A"], RUINS:["유적","Ruins"],
  ORE:["광맥","Ore vein"], EVENT:["이벤트","Event"],
  hint:["배경과 발판 미리보기 · 보상 없음","Scenery and platform preview · No rewards"],
};
function updateCsv(name, key, additions) {
  const csv="RootDesk/MyDesk/Data/Catalogs/"+name+".csv";
  const d=readCsv(csv);
  d.rows=d.rows.filter(row=>!Object.values(row).some(value=>String(value).includes("SNOW_HARBOR")));
  for(const row of additions) {
    const index=d.rows.findIndex(old=>old[key]===row[key]);
    if(index<0)d.rows.push(row);else d.rows[index]={...d.rows[index],...row};
  }
  d.rows.sort((a,b)=>a[key].localeCompare(b[key], "en"));
  fs.writeFileSync(csv,serializeCsv(d.headers,d.rows,existingTextFormat(csv)));
}
updateCsv("LocaleOperationsData","Key",Object.entries(copies).map(([key,[ko,en]])=>({Key:"ui.background_showcase."+key,Source:ko,Note:"Maker background preview",ko,en})));
updateCsv("ContentLocaleKeys","localeKey",Object.keys(copies).map(key=>({localeKey:"ui.background_showcase."+key})));
const bindings = [
  ["/ui/HeadquartersUI/ScreenRoot/Window/BackgroundShowcaseButton","ui.background_showcase.entry","STATIC"],
  ["/ui/HeadquartersUI/ScreenRoot/Window/MiniGameTestButton","ui.background_showcase.minigame","STATIC"],
  ["/ui/BackgroundShowcaseUI/ScreenRoot/Title","ui.background_showcase.title","DYNAMIC"],
  ["/ui/BackgroundShowcaseUI/ScreenRoot/Close","ui.asset.native.ffe893bace2a","DYNAMIC"],
  ...variants.map(key=>["/ui/BackgroundShowcaseUI/ScreenRoot/Tab"+key,"ui.background_showcase."+key,"DYNAMIC"]),
  ...["ORE","EVENT"].map(key=>["/ui/BackgroundShowcaseUI/ScreenRoot/Mode"+key,"ui.background_showcase."+key,"DYNAMIC"]),
];
updateCsv("LocalizedUIBindingData","uiPath",bindings.map(([uiPath,localeKey,textMode])=>({uiPath,localeKey,textMode,textField:"Text"})));
