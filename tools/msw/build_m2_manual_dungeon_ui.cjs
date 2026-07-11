const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R = { dim:"6dfb3edaaaf74ce5966eed140e0e09c2", panel:"25e9e89579644202805f535d038a9edb", inner:"360816ef52c648b788f50821e360e732", paper:"c24adedc9faa457daf4e4aae7cd663bb", button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f", ok:"e22dca176e7c48b39d5b40554b546e22", close:"221e0368e59b4a5981903eb78ac7513d" };
const b = new UIBuilder("M2ManualDungeonUI", 7, true);
function text(path,value,o={}){b.text(path,value,o);b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(path,value,o={}){b.button(path,value,{rect_size:[220,76],font_size:24,image_ruid:R.button,bg_color:"#FFFFFF",...o});b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
button("OpenButton","수동 탐험",{anchor:"bottom-left",pos:[190,235],rect_size:[300,92],image_ruid:R.ok});
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.sprite("ScreenRoot/Dim",{anchor:"stretch",image_ruid:R.dim,color:"#16130D",alpha:0.7,raycast:true});
b.sprite("ScreenRoot/Window",{rect_size:[1340,780],image_ruid:R.panel,raycast:true});
text("ScreenRoot/Window/Title","하급 숲 원정 지도",{anchor:"top-center",pos:[0,-58],rect_size:[800,70],size:42,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-62,-58],rect_size:[88,88],image_ruid:R.close});
b.sprite("ScreenRoot/Window/MapPanel",{pos:[-235,-20],rect_size:[800,600],image_ruid:R.paper,color:"#F5E7C0"});
b.sprite("ScreenRoot/Window/CommandPanel",{pos:[450,-20],rect_size:[380,600],image_ruid:R.inner});
const nodes=[
["N01",-430,0],["N02",-340,120],["N03",-340,-120],["N04",-245,240],["N05",-245,0],["N06",-245,-240],
["N07",-145,280],["N08",-145,95],["N09",-145,-95],["N10",-145,-280],["N11",-40,220],["N12",-40,0],
["N13",-40,-220],["N14",70,280],["N15",70,90],["N16",70,-90],["N17",70,-280],["N18",190,170],
["N19",190,-80],["N20",310,30],["N21",430,30]];
for(const [id,x,y] of nodes){
  const path=`ScreenRoot/Window/MapPanel/${id}`;
  b.sprite(path,{pos:[x*0.8,y*0.8],rect_size:[72,58],image_ruid:id==="N21"?R.ok:R.button,raycast:false});
  text(`${path}/Label`,id,{pos:[0,0],rect_size:[68,48],size:18,bold:true,color:"#4A2E18"});
}
text("ScreenRoot/Window/CommandPanel/StatusText","탐험 상태",{anchor:"top-center",pos:[0,-55],rect_size:[340,70],size:27,bold:true,color:"#55351B"});
text("ScreenRoot/Window/CommandPanel/GaugeText","보급 · 기동 · 지식 · 흔적",{anchor:"top-center",pos:[0,-135],rect_size:[340,70],size:23,color:"#5B432D"});
button("ScreenRoot/Window/CommandPanel/Move1Button","이동 1",{pos:[-85,35],rect_size:[160,92]});
button("ScreenRoot/Window/CommandPanel/Move2Button","이동 2",{pos:[85,35],rect_size:[160,92]});
button("ScreenRoot/Window/CommandPanel/Move3Button","이동 3",{pos:[0,-60],rect_size:[180,88]});
button("ScreenRoot/Window/CommandPanel/ScoutButton","정찰",{pos:[-85,-155],rect_size:[160,88]});
button("ScreenRoot/Window/CommandPanel/RestButton","휴식",{pos:[85,-155],rect_size:[160,88]});
button("ScreenRoot/Window/CommandPanel/EscapeButton","비상 탈출",{anchor:"bottom-center",pos:[0,10],rect_size:[230,88],image_ruid:R.ok});
b.write("ui/M2ManualDungeonUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/Dungeon/Phase7/M2ManualDungeonUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",OpenButton:"OpenButton",CloseButton:"ScreenRoot/Window/CloseButton",
Move1Button:"ScreenRoot/Window/CommandPanel/Move1Button",Move2Button:"ScreenRoot/Window/CommandPanel/Move2Button",Move3Button:"ScreenRoot/Window/CommandPanel/Move3Button",
ScoutButton:"ScreenRoot/Window/CommandPanel/ScoutButton",RestButton:"ScreenRoot/Window/CommandPanel/RestButton",EscapeButton:"ScreenRoot/Window/CommandPanel/EscapeButton",
StatusText:"ScreenRoot/Window/CommandPanel/StatusText",GaugeText:"ScreenRoot/Window/CommandPanel/GaugeText"}}});
console.log(JSON.stringify({output:"ui/M2ManualDungeonUI.ui",entities:b.listEntities().length}));
