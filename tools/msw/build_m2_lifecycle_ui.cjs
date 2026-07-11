const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",paper:"c24adedc9faa457daf4e4aae7cd663bb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const b=new UIBuilder("M2LifecycleUI",9,true);
function text(p,v,o={}){b.text(p,v,o);b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(p,v,o={}){b.button(p,v,{rect_size:[220,88],font_size:20,image_ruid:R.button,bg_color:"#FFFFFF",...o});b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
b.empty("ScreenRoot",{anchor:"stretch",enable:false});
b.sprite("ScreenRoot/Dim",{anchor:"stretch",image_ruid:R.dim,color:"#17120D",alpha:.82,raycast:true});
b.sprite("ScreenRoot/Window",{rect_size:[1360,800],image_ruid:R.panel,color:"#FFFFFF",alpha:1,raycast:true});
text("ScreenRoot/Window/Title","원정대 성장 · 시설 관리",{anchor:"top-center",pos:[0,-52],rect_size:[850,60],size:39,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-62,-55],rect_size:[88,88],image_ruid:R.close});
b.panel("ScreenRoot/Window/FacilityPanel",{pos:[-340,-40],rect_size:[580,700],color:"#FFF3D6",alpha:1,raycast:true});
text("ScreenRoot/Window/FacilityPanel/Header","시설과 보유 재화",{anchor:"top-center",pos:[0,-44],rect_size:[490,48],size:30,bold:true,color:"#55351B"});
text("ScreenRoot/Window/FacilityPanel/FacilityText","불러오는 중...",{anchor:"top-center",pos:[0,-105],rect_size:[480,300],size:22,color:"#4B3A28"});
button("ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton","스카우트 본부 강화",{pos:[0,-120],rect_size:[430,88]});
button("ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton","치료소 강화",{pos:[0,-215],rect_size:[430,88]});
button("ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton","선호 방침 변경",{pos:[0,-310],rect_size:[430,88]});
b.panel("ScreenRoot/Window/JobPanel",{pos:[335,-40],rect_size:[660,700],color:"#FFF3D6",alpha:1,raycast:true});
text("ScreenRoot/Window/JobPanel/Header","작업 · 교관",{anchor:"top-center",pos:[0,-44],rect_size:[400,48],size:30,bold:true,color:"#55351B"});
text("ScreenRoot/Window/JobPanel/SelectedText","대상: 불러오는 중...",{anchor:"top-center",pos:[0,-92],rect_size:[420,38],size:21,bold:true,color:"#5E3417"});
text("ScreenRoot/Window/JobPanel/JobText","진행 중인 작업이 없습니다.",{anchor:"top-center",pos:[0,-142],rect_size:[560,115],size:19,color:"#4B3A28"});
button("ScreenRoot/Window/JobPanel/SelectCharacterButton","다음 캐릭터",{pos:[-150,45]});
button("ScreenRoot/Window/JobPanel/ScoutJobButton","스카우트 시작",{pos:[150,45]});
button("ScreenRoot/Window/JobPanel/HealJobButton","경상 치료",{pos:[-150,-45]});
button("ScreenRoot/Window/JobPanel/TrainJobButton","중상 치료",{pos:[150,-45]});
button("ScreenRoot/Window/JobPanel/PromoteJobButton","승급 준비",{pos:[-150,-135]});
button("ScreenRoot/Window/JobPanel/RetireButton","은퇴 · 교관 전환",{pos:[150,-135]});
button("ScreenRoot/Window/JobPanel/ClaimButton","완료 수령",{pos:[-150,-225],image_ruid:R.ok});
button("ScreenRoot/Window/JobPanel/CancelButton","작업 취소",{pos:[150,-225]});
button("ScreenRoot/Window/JobPanel/AssignButton","교관 배정",{pos:[-150,-315]});
button("ScreenRoot/Window/JobPanel/UnassignButton","교관 해제",{pos:[150,-315]});
button("ScreenRoot/Window/JobPanel/RefreshButton","갱신",{pos:[275,280],rect_size:[88,88]});
text("ScreenRoot/Window/StatusText","서버 데이터 확인 중",{anchor:"bottom-center",pos:[0,24],rect_size:[1120,44],size:22,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:2});
b.write("ui/M2LifecycleUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2LifecycleUILogic.mlua",props:{
ScreenRoot:"ScreenRoot",CloseButton:"ScreenRoot/Window/CloseButton",RefreshButton:"ScreenRoot/Window/JobPanel/RefreshButton",
ScoutUpgradeButton:"ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton",ClinicUpgradeButton:"ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton",AcademyUpgradeButton:"ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton",
SelectCharacterButton:"ScreenRoot/Window/JobPanel/SelectCharacterButton",ScoutJobButton:"ScreenRoot/Window/JobPanel/ScoutJobButton",HealJobButton:"ScreenRoot/Window/JobPanel/HealJobButton",TrainJobButton:"ScreenRoot/Window/JobPanel/TrainJobButton",PromoteJobButton:"ScreenRoot/Window/JobPanel/PromoteJobButton",RetireButton:"ScreenRoot/Window/JobPanel/RetireButton",
ClaimButton:"ScreenRoot/Window/JobPanel/ClaimButton",CancelButton:"ScreenRoot/Window/JobPanel/CancelButton",AssignButton:"ScreenRoot/Window/JobPanel/AssignButton",UnassignButton:"ScreenRoot/Window/JobPanel/UnassignButton",
FacilityText:"ScreenRoot/Window/FacilityPanel/FacilityText",SelectedText:"ScreenRoot/Window/JobPanel/SelectedText",JobText:"ScreenRoot/Window/JobPanel/JobText",StatusText:"ScreenRoot/Window/StatusText"}}});
console.log(JSON.stringify({output:"ui/M2LifecycleUI.ui",entities:b.listEntities().length}));