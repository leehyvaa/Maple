const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",inner:"360816ef52c648b788f50821e360e732",paper:"c24adedc9faa457daf4e4aae7cd663bb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const b=new UIBuilder("M2AutoExplorationUI",8,true);
function text(path,value,o={}){b.text(path,value,o);b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(path,value,o={}){b.button(path,value,{rect_size:[240,88],font_size:24,image_ruid:R.button,...o});b.patchComponent(path,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
button("OpenButton","자동 탐험",{anchor:"bottom-left",pos:[510,235],rect_size:[280,92],image_ruid:R.ok});
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.sprite("ScreenRoot/Dim",{anchor:"stretch",image_ruid:R.dim,color:"#16130D",alpha:0.72,raycast:true});
b.sprite("ScreenRoot/Window",{rect_size:[1120,720],image_ruid:R.panel,raycast:true});
text("ScreenRoot/Window/Title","자동 탐험 파견",{anchor:"top-center",pos:[0,-55],rect_size:[700,70],size:40,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-58,-55],rect_size:[88,88],image_ruid:R.close});
b.sprite("ScreenRoot/Window/DispatchPanel",{pos:[0,-15],rect_size:[940,500],image_ruid:R.paper});
text("ScreenRoot/Window/DispatchPanel/Guide","소대의 행동 지침을 선택하세요",{anchor:"top-center",pos:[0,-45],rect_size:[700,55],size:29,bold:true,color:"#55351B"});
button("ScreenRoot/Window/DispatchPanel/SafeButton","안전 우선",{pos:[-250,80]});
button("ScreenRoot/Window/DispatchPanel/FastButton","신속 돌파",{pos:[0,80]});
button("ScreenRoot/Window/DispatchPanel/TreasureButton","보물 탐색",{pos:[250,80]});
button("ScreenRoot/Window/DispatchPanel/BossButton","보스 공략",{pos:[-220,-30]});
text("ScreenRoot/Window/DispatchPanel/DirectiveText","선택 지침: SAFE",{pos:[190,-30],rect_size:[360,70],size:27,bold:true,color:"#55351B"});
button("ScreenRoot/Window/DispatchPanel/DispatchButton","파견 시작",{anchor:"bottom-center",pos:[0,45],rect_size:[300,92],image_ruid:R.ok});
b.sprite("ScreenRoot/Window/WaitingPanel",{pos:[0,-15],rect_size:[940,500],image_ruid:R.inner,enable:false});
text("ScreenRoot/Window/WaitingPanel/WaitingText","파견 상태 확인 중...",{pos:[0,40],rect_size:[780,150],size:32,bold:true,color:"#FFF1C8"});
button("ScreenRoot/Window/WaitingPanel/RefreshButton","상태 새로고침",{pos:[-155,-120]});
button("ScreenRoot/Window/WaitingPanel/ClaimButton","결과 받기",{pos:[155,-120],image_ruid:R.ok});
b.sprite("ScreenRoot/Window/CompletePanel",{pos:[0,-15],rect_size:[940,500],image_ruid:R.paper,enable:false});
text("ScreenRoot/Window/CompletePanel/CompleteText","자동 탐험 정산 완료",{pos:[0,55],rect_size:[780,180],size:32,bold:true,color:"#55351B"});
button("ScreenRoot/Window/CompletePanel/ReturnButton","소대 재편성",{pos:[0,-130],rect_size:[300,92],image_ruid:R.ok});
b.write("ui/M2AutoExplorationUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/Dungeon/Phase8/M2AutoExplorationUILogic.mlua",props:{ScreenRoot:"ScreenRoot",DispatchPanel:"ScreenRoot/Window/DispatchPanel",WaitingPanel:"ScreenRoot/Window/WaitingPanel",CompletePanel:"ScreenRoot/Window/CompletePanel",OpenButton:"OpenButton",CloseButton:"ScreenRoot/Window/CloseButton",SafeButton:"ScreenRoot/Window/DispatchPanel/SafeButton",FastButton:"ScreenRoot/Window/DispatchPanel/FastButton",TreasureButton:"ScreenRoot/Window/DispatchPanel/TreasureButton",BossButton:"ScreenRoot/Window/DispatchPanel/BossButton",DispatchButton:"ScreenRoot/Window/DispatchPanel/DispatchButton",RefreshButton:"ScreenRoot/Window/WaitingPanel/RefreshButton",ClaimButton:"ScreenRoot/Window/WaitingPanel/ClaimButton",ReturnButton:"ScreenRoot/Window/CompletePanel/ReturnButton",DirectiveText:"ScreenRoot/Window/DispatchPanel/DirectiveText",WaitingText:"ScreenRoot/Window/WaitingPanel/WaitingText",CompleteText:"ScreenRoot/Window/CompletePanel/CompleteText"}}});
console.log(JSON.stringify({output:"ui/M2AutoExplorationUI.ui",entities:b.listEntities().length}));
