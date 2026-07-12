const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R = { dim:"6dfb3edaaaf74ce5966eed140e0e09c2", panel:"25e9e89579644202805f535d038a9edb", inner:"360816ef52c648b788f50821e360e732", paper:"c24adedc9faa457daf4e4aae7cd663bb", button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f", ok:"e22dca176e7c48b39d5b40554b546e22", close:"221e0368e59b4a5981903eb78ac7513d" };
const b = new UIBuilder("M2ManualDungeonUI", 7, true);
function text(path,value,o={}){b.text(path,value,o);b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(path,value,o={}){b.button(path,value,{rect_size:[220,76],font_size:24,image_ruid:R.button,bg_color:"#FFFFFF",...o});b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
button("OpenButton","수동 탐험",{anchor:"bottom-left",pos:[190,235],rect_size:[300,92],image_ruid:R.ok});
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#000000",alpha:0,raycast:true});
b.panel("ScreenRoot/Window",{rect_size:[1340,780],color:"#4A2E18",alpha:1,raycast:true});
text("ScreenRoot/Window/Title","하급 숲 원정 지도",{anchor:"top-center",pos:[0,-58],rect_size:[800,70],size:42,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-62,-58],rect_size:[88,88],image_ruid:R.close});
b.panel("ScreenRoot/Window/MapPanel",{pos:[-235,-20],rect_size:[800,600],color:"#F5E7C0",alpha:1,raycast:true});
b.panel("ScreenRoot/Window/CommandPanel",{pos:[430,-20],rect_size:[420,600],color:"#FFF3D6",alpha:1,raycast:true});
const nodes=[
["N01",-430,0],["N02",-340,120],["N03",-340,-120],["N04",-245,240],["N05",-245,0],["N06",-245,-240],
["N07",-145,280],["N08",-145,95],["N09",-145,-95],["N10",-145,-280],["N11",-40,220],["N12",-40,0],
["N13",-40,-220],["N14",70,280],["N15",70,90],["N16",70,-90],["N17",70,-280],["N18",190,170],
["N19",190,-80],["N20",310,30],["N21",430,30]];
const nodePos=Object.fromEntries(nodes.map(([id,x,y])=>[id,[x*.8,y*.8]]));
const edges=[
["N01","N02"],["N02","N03"],["N03","N04"],["N04","N05"],["N05","N06"],["N06","N07"],["N07","N08"],["N08","N09"],["N09","N10"],["N10","N11"],["N11","N12"],["N12","N13"],["N13","N14"],["N14","N15"],["N15","N16"],["N16","N17"],["N17","N18"],["N18","N19"],["N19","N20"],["N20","N21"],
["N01","N03"],["N01","N04"],["N02","N04"],["N02","N05"],["N03","N05"],["N03","N06"],["N04","N06"],["N04","N07"],["N05","N07"],["N05","N08"],["N06","N08"],["N06","N09"],["N07","N09"],["N07","N10"],["N08","N10"],["N08","N11"],["N09","N11"],["N09","N12"],["N10","N12"],["N10","N13"],["N11","N13"],["N12","N14"],["N13","N15"],["N15","N18"]];
for(const [index,[a,c]] of edges.entries()){
  const [x1,y1]=nodePos[a], [x2,y2]=nodePos[c]; const dx=x2-x1,dy=y2-y1; const angle=Math.atan2(dy,dx);
  const p=`ScreenRoot/Window/MapPanel/Edge${String(index+1).padStart(2,"0")}`;
  b.panel(p,{pos:[(x1+x2)/2,(y1+y2)/2],rect_size:[Math.sqrt(dx*dx+dy*dy),4],color:"#B79862",alpha:1,raycast:false});
  b.patchComponent(p,"MOD.Core.UITransformComponent",{QuaternionRotation:{x:0,y:0,z:Math.sin(angle/2),w:Math.cos(angle/2)}});
}
for(const [id,x,y] of nodes){
  const path=`ScreenRoot/Window/MapPanel/${id}`;
  b.sprite(path,{pos:[x*0.8,y*0.8],rect_size:[72,58],image_ruid:id==="N21"?R.ok:R.button,raycast:false});
  text(`${path}/Label`,id,{pos:[0,0],rect_size:[68,48],size:18,bold:true,color:"#4A2E18"});
}
text("ScreenRoot/Window/CommandPanel/StatusText","탐험 상태",{anchor:"top-center",pos:[0,-55],rect_size:[340,70],size:27,bold:true,color:"#55351B"});
text("ScreenRoot/Window/CommandPanel/GaugeText","보급 · 기동 · 지식 · 흔적",{anchor:"top-center",pos:[0,-135],rect_size:[340,70],size:23,color:"#5B432D"});
button("ScreenRoot/Window/CommandPanel/Move1Button","이동 1",{pos:[-130,42],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Move2Button","이동 2",{pos:[0,42],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Move3Button","이동 3",{pos:[130,42],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Move4Button","이동 4",{pos:[-130,-55],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Move5Button","이동 5",{pos:[0,-55],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Move6Button","이동 6",{pos:[130,-55],rect_size:[118,88],font_size:20});
button("ScreenRoot/Window/CommandPanel/Action1Button","정찰",{pos:[-98,-158],rect_size:[184,88],image_ruid:R.ok,font_size:21});
button("ScreenRoot/Window/CommandPanel/Action2Button","대기",{pos:[98,-158],rect_size:[184,88],font_size:21});
button("ScreenRoot/Window/CommandPanel/EscapeButton","비상 탈출",{anchor:"bottom-center",pos:[0,10],rect_size:[230,88],image_ruid:R.ok});
b.write("ui/M2ManualDungeonUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2ManualDungeonUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",OpenButton:"OpenButton",CloseButton:"ScreenRoot/Window/CloseButton",TitleText:"ScreenRoot/Window/Title",
Move1Button:"ScreenRoot/Window/CommandPanel/Move1Button",Move2Button:"ScreenRoot/Window/CommandPanel/Move2Button",Move3Button:"ScreenRoot/Window/CommandPanel/Move3Button",
Move4Button:"ScreenRoot/Window/CommandPanel/Move4Button",Move5Button:"ScreenRoot/Window/CommandPanel/Move5Button",Move6Button:"ScreenRoot/Window/CommandPanel/Move6Button",
EscapeButton:"ScreenRoot/Window/CommandPanel/EscapeButton",
Action1Button:"ScreenRoot/Window/CommandPanel/Action1Button",Action2Button:"ScreenRoot/Window/CommandPanel/Action2Button",
StatusText:"ScreenRoot/Window/CommandPanel/StatusText",GaugeText:"ScreenRoot/Window/CommandPanel/GaugeText"}}});
console.log(JSON.stringify({output:"ui/M2ManualDungeonUI.ui",entities:b.listEntities().length}));
