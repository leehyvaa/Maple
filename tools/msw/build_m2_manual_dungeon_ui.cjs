const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R = { dim:"6dfb3edaaaf74ce5966eed140e0e09c2", panel:"25e9e89579644202805f535d038a9edb", inner:"360816ef52c648b788f50821e360e732", paper:"c24adedc9faa457daf4e4aae7cd663bb", button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f", ok:"e22dca176e7c48b39d5b40554b546e22", close:"221e0368e59b4a5981903eb78ac7513d" };
const b = new UIBuilder("M2ManualDungeonUI", 7, true);
function text(path,value,o={}){b.text(path,value,o);b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(path,value,o={}){b.button(path,value,{rect_size:[220,76],font_size:24,image_ruid:R.button,bg_color:"#FFFFFF",...o});b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
button("OpenButton","수동 탐험",{anchor:"bottom-left",pos:[190,235],rect_size:[300,92],image_ruid:R.ok});
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#000000",alpha:0,raycast:true});
b.panel("ScreenRoot/Window",{rect_size:[1840,1000],color:"#4A2E18",alpha:1,raycast:true});
text("ScreenRoot/Window/Title","하급 숲 원정 지도",{anchor:"top-center",pos:[0,-54],rect_size:[1050,70],size:44,bold:true,color:"#FFF1C8",outline:true,outline_color:"#241308",outline_width:4});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-62,-58],rect_size:[88,88],image_ruid:R.close});
b.panel("ScreenRoot/Window/MapPanel",{pos:[-245,-20],rect_size:[1320,820],color:"#F5E7C0",alpha:1,raycast:true});
b.panel("ScreenRoot/Window/CommandPanel",{pos:[650,-20],rect_size:[430,820],color:"#FFF3D6",alpha:1,raycast:true});
b.empty("ScreenRoot/Window/MapPanel/EdgeLayer",{anchor:"stretch",display_order:1});
b.empty("ScreenRoot/Window/MapPanel/NodeLayer",{anchor:"stretch",display_order:100});
const nodes=[
["N01",-430,0],["N02",-340,120],["N03",-340,-120],["N04",-245,240],["N05",-245,0],["N06",-245,-240],
["N07",-145,280],["N08",-145,95],["N09",-145,-95],["N10",-145,-280],["N11",-40,220],["N12",-40,0],
["N13",-40,-220],["N14",70,280],["N15",70,90],["N16",70,-90],["N17",70,-280],["N18",190,170],
["N19",190,-80],["N20",310,30],["N21",430,30]];
const nodePos=Object.fromEntries(nodes.map(([id,x,y])=>[id,[x*1.35,y*1.2]]));
const edges=[
["N01","N02"],["N02","N03"],["N03","N04"],["N04","N05"],["N05","N06"],["N06","N07"],["N07","N08"],["N08","N09"],["N09","N10"],["N10","N11"],["N11","N12"],["N12","N13"],["N13","N14"],["N14","N15"],["N15","N16"],["N16","N17"],["N17","N18"],["N18","N19"],["N19","N20"],["N20","N21"],
["N01","N03"],["N01","N04"],["N02","N04"],["N02","N05"],["N03","N05"],["N03","N06"],["N04","N06"],["N04","N07"],["N05","N07"],["N05","N08"],["N06","N08"],["N06","N09"],["N07","N09"],["N07","N10"],["N08","N10"],["N08","N11"],["N09","N11"],["N09","N12"],["N10","N12"],["N10","N13"],["N11","N13"],["N12","N14"],["N13","N15"],["N15","N18"]];
for(const [index,[a,c]] of edges.entries()){
  const [x1,y1]=nodePos[a], [x2,y2]=nodePos[c]; const dx=x2-x1,dy=y2-y1;
  const fullLength=Math.sqrt(dx*dx+dy*dy), inset=Math.min(52,fullLength/2-2);
  const ux=dx/fullLength,uy=dy/fullLength;
  const sx=x1+ux*inset,sy=y1+uy*inset,ex=x2-ux*inset,ey=y2-uy*inset;
  const angle=Math.atan2(dy,dx);
  const p=`ScreenRoot/Window/MapPanel/EdgeLayer/Edge${String(index+1).padStart(2,"0")}`;
  b.panel(p,{pos:[(sx+ex)/2,(sy+ey)/2],rect_size:[Math.max(2,fullLength-inset*2),5],color:"#B79862",alpha:0.9,raycast:false,display_order:index+1});
  b.patchComponent(p,"MOD.Core.UITransformComponent",{QuaternionRotation:{x:0,y:0,z:Math.sin(angle/2),w:Math.cos(angle/2)}});
}
for(const [id,x,y] of nodes){
  const path=`ScreenRoot/Window/MapPanel/NodeLayer/${id}`;
  button(path,"",{pos:[x*1.35,y*1.2],rect_size:[112,96],font_size:1,image_ruid:R.button,alpha:0,display_order:100+Number(id.slice(1))});
  b.sprite(`${path}/Occluder`,{pos:[0,0],rect_size:[106,88],image_ruid:R.button,color:"#F5E7C0",alpha:1,raycast:false,display_order:1});
  b.sprite(`${path}/Visual`,{pos:[0,0],rect_size:[102,84],image_ruid:R.button,color:"#6D4427",raycast:false,display_order:2});
  b.sprite(`${path}/Visited`,{pos:[0,0],rect_size:[104,86],image_ruid:R.button,color:"#5C81A8",raycast:false,enable:false,display_order:3});
  b.sprite(`${path}/Ready`,{pos:[0,0],rect_size:[108,90],image_ruid:R.ok,color:"#73D85A",raycast:false,enable:false,display_order:4});
  b.sprite(`${path}/Current`,{pos:[0,0],rect_size:[112,94],image_ruid:R.ok,color:"#FFD43B",raycast:false,enable:false,display_order:5});
  text(`${path}/Label`,id,{pos:[0,13],rect_size:[96,38],size:23,bold:true,color:"#FFFFFF",outline:true,outline_color:"#2A160B",outline_width:3});
  b.panel(`${path}/TypeBadge`,{pos:[0,-25],rect_size:[88,30],color:"#21160F",alpha:0.94,raycast:false,enable:false,display_order:7});
  text(`${path}/TypeBadge/TypeText`,"",{rect_size:[84,28],size:18,bold:true,color:"#FFFFFF",outline:true,outline_color:"#000000",outline_width:2});
}
text("ScreenRoot/Window/CommandPanel/StatusText","탐험 상태",{anchor:"top-center",pos:[0,-60],rect_size:[370,82],size:28,bold:true,color:"#55351B"});
text("ScreenRoot/Window/CommandPanel/GaugeText","보급 · 기동 · 지식 · 흔적",{anchor:"top-center",pos:[0,-155],rect_size:[370,82],size:23,color:"#5B432D"});
text("ScreenRoot/Window/CommandPanel/LegendText","노랑  현재 위치\n초록  이동 가능\n파랑  확인한 노드",{anchor:"top-center",pos:[0,-270],rect_size:[340,120],size:22,bold:true,color:"#5B432D",align:"left"});
text("ScreenRoot/Window/CommandPanel/MoveGuideText","확인한 노드는 종류가 기록됩니다.\n초록색 인접 노드를 눌러 이동하세요.",{pos:[0,-35],rect_size:[360,86],size:21,bold:true,color:"#6A4B2B"});
button("ScreenRoot/Window/CommandPanel/Action1Button","정찰",{pos:[-100,-155],rect_size:[186,92],image_ruid:R.ok,font_size:22});
button("ScreenRoot/Window/CommandPanel/Action2Button","대기",{pos:[100,-155],rect_size:[186,92],font_size:22});
button("ScreenRoot/Window/CommandPanel/EscapeButton","비상 탈출",{anchor:"bottom-center",pos:[0,22],rect_size:[250,94],image_ruid:R.ok});
b.write("ui/M2ManualDungeonUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2ManualDungeonUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",OpenButton:"OpenButton",CloseButton:"ScreenRoot/Window/CloseButton",TitleText:"ScreenRoot/Window/Title",
EscapeButton:"ScreenRoot/Window/CommandPanel/EscapeButton",
Action1Button:"ScreenRoot/Window/CommandPanel/Action1Button",Action2Button:"ScreenRoot/Window/CommandPanel/Action2Button",
StatusText:"ScreenRoot/Window/CommandPanel/StatusText",GaugeText:"ScreenRoot/Window/CommandPanel/GaugeText"}}});
console.log(JSON.stringify({output:"ui/M2ManualDungeonUI.ui",entities:b.listEntities().length}));
