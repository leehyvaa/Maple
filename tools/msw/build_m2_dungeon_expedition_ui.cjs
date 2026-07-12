const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",inner:"360816ef52c648b788f50821e360e732",paper:"c24adedc9faa457daf4e4aae7cd663bb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const b=new UIBuilder("M2DungeonExpeditionUI",1,true);
function text(p,v,o={}){b.text(p,v,o);b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(p,v,o={}){b.button(p,v,{rect_size:[260,88],font_size:23,image_ruid:R.button,...o});b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.panel("ScreenRoot/Dim",{anchor:"stretch",color:"#000000",alpha:0,raycast:true});
b.panel("ScreenRoot/Window",{rect_size:[1420,740],color:"#4A2E18",alpha:1,raycast:true});
text("ScreenRoot/Window/Title","던전 탐험하기",{anchor:"top-left",pos:[70,-54],rect_size:[700,68],size:40,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
text("ScreenRoot/Window/StepText","1 / 3  던전 선택",{anchor:"top-right",pos:[-180,-58],rect_size:[420,55],size:25,bold:true,color:"#DDF4D2"});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-58,-55],rect_size:[88,88],image_ruid:R.close});
b.panel("ScreenRoot/Window/Content",{pos:[0,-10],rect_size:[1260,550],color:"#FFF3D6",alpha:1,raycast:true});
text("ScreenRoot/Window/Content/DetailText","던전을 선택하세요.",{anchor:"bottom-center",pos:[0,20],rect_size:[1060,70],size:22,color:"#5B432D"});
text("ScreenRoot/Window/StatusText","서버 연결 중",{anchor:"bottom-left",pos:[90,35],rect_size:[700,42],size:20,color:"#E9D7B1"});
button("ScreenRoot/Window/BackButton","이전",{anchor:"bottom-right",pos:[-100,50],rect_size:[220,88],enable:false});

b.empty("ScreenRoot/Window/Content/DungeonStep",{anchor:"stretch"});
text("ScreenRoot/Window/Content/DungeonStep/Guide","등급과 테마를 선택하세요",{anchor:"top-center",pos:[110,-48],rect_size:[760,54],size:30,bold:true,color:"#55351B"});
for(const [id,label,y] of [["LowerButton","하급",145],["IntermediateButton","중급",45],["UpperButton","상급",-55],["HighestButton","최상급",-155]]) button(`ScreenRoot/Window/Content/DungeonStep/${id}`,label,{pos:[-465,y],rect_size:[220,88],image_ruid:id==="LowerButton"?R.ok:R.button});
for(const [i,y] of [[1,95],[2,-20],[3,-135]]) button(`ScreenRoot/Window/Content/DungeonStep/Dungeon${i}Button`,`던전 ${i}`,{pos:[105,y],rect_size:[760,100],font_size:25,image_ruid:i===1?R.ok:R.button});

b.empty("ScreenRoot/Window/Content/SquadStep",{anchor:"stretch",enable:false});
text("ScreenRoot/Window/Content/SquadStep/Guide","출전 대원 3명을 선택하세요",{anchor:"top-center",pos:[0,-55],rect_size:[800,58],size:31,bold:true,color:"#55351B"});
button("ScreenRoot/Window/Content/SquadStep/Slot1Button","1번 대원",{pos:[-365,65],rect_size:[320,150]});
button("ScreenRoot/Window/Content/SquadStep/Slot2Button","2번 대원",{pos:[0,65],rect_size:[320,150]});
button("ScreenRoot/Window/Content/SquadStep/Slot3Button","3번 대원",{pos:[365,65],rect_size:[320,150]});
text("ScreenRoot/Window/Content/SquadStep/Hint","각 슬롯을 누르면 보유 캐릭터가 순서대로 교체됩니다.",{pos:[0,-75],rect_size:[900,50],size:22,color:"#6B5137"});
button("ScreenRoot/Window/Content/SquadStep/SquadConfirmButton","이 편성 확정",{pos:[0,-155],rect_size:[330,88],image_ruid:R.ok});

b.empty("ScreenRoot/Window/Content/ModeStep",{anchor:"stretch",enable:false});
text("ScreenRoot/Window/Content/ModeStep/Guide","탐험 방식을 선택하세요",{anchor:"top-center",pos:[0,-62],rect_size:[760,58],size:32,bold:true,color:"#55351B"});
button("ScreenRoot/Window/Content/ModeStep/ManualButton","수동 탐험\n행동마다 멈추고 직접 지휘",{pos:[-265,35],rect_size:[430,190],font_size:27,image_ruid:R.ok});
button("ScreenRoot/Window/Content/ModeStep/AutoButton","자동 탐험\n완료 후 전체 경로 재생",{pos:[265,35],rect_size:[430,190],font_size:27,image_ruid:R.ok});

b.write("ui/M2DungeonExpeditionUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2DungeonExpeditionUILogic.mlua",props:{ScreenRoot:"ScreenRoot",DungeonStep:"ScreenRoot/Window/Content/DungeonStep",SquadStep:"ScreenRoot/Window/Content/SquadStep",ModeStep:"ScreenRoot/Window/Content/ModeStep",CloseButton:"ScreenRoot/Window/CloseButton",BackButton:"ScreenRoot/Window/BackButton",LowerButton:"ScreenRoot/Window/Content/DungeonStep/LowerButton",IntermediateButton:"ScreenRoot/Window/Content/DungeonStep/IntermediateButton",UpperButton:"ScreenRoot/Window/Content/DungeonStep/UpperButton",HighestButton:"ScreenRoot/Window/Content/DungeonStep/HighestButton",Dungeon1Button:"ScreenRoot/Window/Content/DungeonStep/Dungeon1Button",Dungeon2Button:"ScreenRoot/Window/Content/DungeonStep/Dungeon2Button",Dungeon3Button:"ScreenRoot/Window/Content/DungeonStep/Dungeon3Button",Slot1Button:"ScreenRoot/Window/Content/SquadStep/Slot1Button",Slot2Button:"ScreenRoot/Window/Content/SquadStep/Slot2Button",Slot3Button:"ScreenRoot/Window/Content/SquadStep/Slot3Button",SquadConfirmButton:"ScreenRoot/Window/Content/SquadStep/SquadConfirmButton",ManualButton:"ScreenRoot/Window/Content/ModeStep/ManualButton",AutoButton:"ScreenRoot/Window/Content/ModeStep/AutoButton",StepText:"ScreenRoot/Window/StepText",DetailText:"ScreenRoot/Window/Content/DetailText",StatusText:"ScreenRoot/Window/StatusText"}}});
console.log(JSON.stringify({output:"ui/M2DungeonExpeditionUI.ui",entities:b.listEntities().length}));
