const {UIBuilder}=require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R={dim:"6dfb3edaaaf74ce5966eed140e0e09c2",panel:"25e9e89579644202805f535d038a9edb",inner:"360816ef52c648b788f50821e360e732",paper:"c24adedc9faa457daf4e4aae7cd663bb",button:"9bb8e4d004fb46bb9c1b528b3c1ebf9f",ok:"e22dca176e7c48b39d5b40554b546e22",close:"221e0368e59b4a5981903eb78ac7513d"};
const b=new UIBuilder("M2ProductNavigationUI",11,true);
function text(p,v,o={}){b.text(p,v,o);b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple"});}
function button(p,v,o={}){b.button(p,v,{rect_size:[180,88],font_size:22,image_ruid:R.button,...o});b.patchComponent(p,"MOD.Core.TextGUIRendererComponent",{Font:"Maple",FontStyle:1});}
button("OpenButton","탐험대 메뉴",{anchor:"bottom-right",pos:[-210,235],rect_size:[280,92],image_ruid:R.ok});
b.empty("ScreenRoot",{anchor:"stretch",enable:false}); b.sprite("ScreenRoot/Dim",{anchor:"stretch",image_ruid:R.dim,alpha:.75,raycast:true});
b.sprite("ScreenRoot/Window",{rect_size:[1400,800],image_ruid:R.panel,color:"#FFFFFF",alpha:1,raycast:true});
text("ScreenRoot/Window/HeaderText","원정대 운영실",{anchor:"top-left",pos:[70,-55],rect_size:[850,65],size:38,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3});
text("ScreenRoot/Window/StateText","서버 연결됨",{anchor:"top-right",pos:[-170,-60],rect_size:[300,55],size:23,bold:true,color:"#DDF4D2"});
button("ScreenRoot/Window/CloseButton","",{anchor:"top-right",pos:[-55,-55],rect_size:[88,88],image_ruid:R.close});
b.sprite("ScreenRoot/Window/ContentRoot",{pos:[0,-15],rect_size:[1220,590],image_ruid:R.paper,color:"#FFFFFF",alpha:1});
const screens=["HOME","CHARACTER_LIST","CHARACTER_DETAIL","GROWTH_POLICY","EQUIPMENT","SQUAD","DUNGEON_SELECT","MANUAL_MAP","ENCOUNTER","REPLAY","SETTLEMENT","REPORT","AUTO_DISPATCH","AUTO_WAIT","SCOUT","CLINIC","INSTRUCTOR","ALLIANCE","CHAMPIONS","OPERATIONS"];
const copy={
  HOME:["원정대 운영실","관리할 기능을 선택하세요. 현재 화면에 필요한 창만 하나씩 표시됩니다."],
  ALLIANCE:["연맹","연맹 창설 · 가입 · 기여 · 공동 목표의 서버 구조가 연결되어 있습니다.\nM2 공개 범위에서는 상태 조회와 기능 안내를 제공합니다."],
  CHAMPIONS:["시즌 챔피언십","시즌 등록 · 순위 집계 · 보상 스냅샷 구조를 확인합니다.\n정식 시즌이 열리기 전에는 안전하게 준비 상태로 표시됩니다."],
  REPORT:["최근 원정 기록","서버 저장 기준 최근 20건의 정산 사실을 최신 순으로 표시합니다."],
  OPERATIONS:["운영 현황","수동 탐험 · 자동 파견 · 정산 · 저장 상태를 한곳에서 확인합니다.\n서버 응답 이후에만 확정 상태를 표시합니다."],
};
for(const [i,id] of screens.entries()){
  const p=`ScreenRoot/Window/ContentRoot/${id}`; b.empty(p,{anchor:"stretch",enable:i===0});
  const page=copy[id]||[`${String(i+1).padStart(2,"0")} · ${id}`,"CLOSED · LOADING · CONTENT · EMPTY · ERROR · SUBMITTING\n서버 응답 이후에만 확정 상태를 표시합니다."];
  text(`${p}/Title`,page[0],{anchor:"top-center",pos:[0,-54],rect_size:[980,64],size:36,bold:true,color:"#55351B"});
  const bodyLayout=id==="REPORT"
    ? {anchor:"top-center",pos:[0,-195],rect_size:[960,250],size:21,color:"#5B432D"}
    : {anchor:"top-center",pos:[0,-132],rect_size:[1020,82],size:24,color:"#5B432D"};
  text(`${p}/Body`,page[1],bodyLayout);
}
button("ScreenRoot/Window/ContentRoot/HOME/ManagementButton","캐릭터 · 장비\n성장과 장비 관리",{pos:[-340,28],rect_size:[310,112],font_size:24,image_ruid:R.ok});
button("ScreenRoot/Window/ContentRoot/HOME/ManualButton","수동 탐험\n직접 경로 선택",{pos:[0,28],rect_size:[310,112],font_size:24,image_ruid:R.ok});
button("ScreenRoot/Window/ContentRoot/HOME/AutoButton","자동 파견\n지시 후 보상 수령",{pos:[340,28],rect_size:[310,112],font_size:24,image_ruid:R.ok});
button("ScreenRoot/Window/ContentRoot/HOME/AllianceButton","연맹\n공동 목표와 기여",{pos:[-340,-112],rect_size:[310,112],font_size:24});
button("ScreenRoot/Window/ContentRoot/HOME/ChampionsButton","시즌\n챔피언십 현황",{pos:[0,-112],rect_size:[310,112],font_size:24});
button("ScreenRoot/Window/ContentRoot/HOME/OperationsButton","시설 · 직업\n정찰·치료·훈련",{pos:[340,-112],rect_size:[310,112],font_size:24});
button("ScreenRoot/Window/ContentRoot/HOME/HistoryButton","원정 기록\n최근 정산 20건",{pos:[0,-238],rect_size:[310,112],font_size:24});
text("ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticText","개인 거점 장식 · 기본",{pos:[-390,-255],rect_size:[380,36],size:20,color:"#725335"});
button("ScreenRoot/Window/ContentRoot/REPORT/ReportPreviousButton","이전 기록",{pos:[-180,-190],rect_size:[260,88]});
button("ScreenRoot/Window/ContentRoot/REPORT/ReportNextButton","다음 기록",{pos:[180,-190],rect_size:[260,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/PublishSnapshotButton","소대 공개",{pos:[-390,35],rect_size:[220,88],image_ruid:R.ok});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/QuerySnapshotsButton","공개 소대",{pos:[-130,35],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/AllianceRefreshButton","연맹 조회",{pos:[130,35],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/CreateAllianceButton","연맹 창설",{pos:[390,35],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/JoinAllianceButton","가입",{pos:[-390,-70],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/LeaveAllianceButton","탈퇴",{pos:[-130,-70],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/AttendAllianceButton","출석",{pos:[130,-70],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/MissionAllianceButton","미션 반영",{pos:[390,-70],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/DonateAllianceButton","기부 +10",{pos:[-390,-175],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/ShopAllianceButton","공헌도 상점",{pos:[-130,-175],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/WarDispatchButton","대항전 파견",{pos:[130,-175],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/ALLIANCE/WarClaimButton","개인 보상",{pos:[390,-175],rect_size:[220,88]});
button("ScreenRoot/Window/ContentRoot/CHAMPIONS/RegisterSeasonButton","이번 주 등록",{pos:[-260,15],rect_size:[240,88],image_ruid:R.ok});
button("ScreenRoot/Window/ContentRoot/CHAMPIONS/ChampionsRefreshButton","시즌 조회",{pos:[0,15],rect_size:[240,88]});
button("ScreenRoot/Window/ContentRoot/CHAMPIONS/ResolveSeasonButton","대진 결과",{pos:[260,15],rect_size:[240,88]});
button("ScreenRoot/Window/ContentRoot/CHAMPIONS/ResetSeasonButton","시즌 초기화",{pos:[-150,-100],rect_size:[260,88]});
button("ScreenRoot/Window/ContentRoot/CHAMPIONS/SeasonCosmeticButton","외형 보상",{pos:[150,-100],rect_size:[260,88]});
button("ScreenRoot/Window/ContentRoot/OPERATIONS/QueryOperationsButton","공유 저장 상태 확인",{pos:[0,-115],rect_size:[360,88],image_ruid:R.ok});
button("ScreenRoot/Window/BackButton","운영 메뉴로",{anchor:"bottom-left",pos:[120,55],rect_size:[260,88],enable:false});
button("ScreenRoot/Window/PrimaryButton","선택",{anchor:"bottom-right",pos:[-120,55],rect_size:[260,88],image_ruid:R.ok,enable:false});
text("ScreenRoot/ToastText","알림",{anchor:"top-center",pos:[0,-120],rect_size:[700,76],size:28,bold:true,color:"#FFF1C8",outline:true,outline_color:"#4A2E18",outline_width:3,enable:false});
b.write("ui/M2ProductNavigationUI.ui",{lint:true,strict:true,lint_verbose:true,bind:{mlua:"RootDesk/MyDesk/M2NavigationUILogic.mlua",props:{ScreenRoot:"ScreenRoot",ContentRoot:"ScreenRoot/Window/ContentRoot",HeaderText:"ScreenRoot/Window/HeaderText",StateText:"ScreenRoot/Window/StateText",ToastText:"ScreenRoot/ToastText",OpenButton:"OpenButton",CloseButton:"ScreenRoot/Window/CloseButton",BackButton:"ScreenRoot/Window/BackButton",PrimaryButton:"ScreenRoot/Window/PrimaryButton",ManagementButton:"ScreenRoot/Window/ContentRoot/HOME/ManagementButton",ManualButton:"ScreenRoot/Window/ContentRoot/HOME/ManualButton",AutoButton:"ScreenRoot/Window/ContentRoot/HOME/AutoButton",AllianceButton:"ScreenRoot/Window/ContentRoot/HOME/AllianceButton",ChampionsButton:"ScreenRoot/Window/ContentRoot/HOME/ChampionsButton",HistoryButton:"ScreenRoot/Window/ContentRoot/HOME/HistoryButton",OperationsButton:"ScreenRoot/Window/ContentRoot/HOME/OperationsButton",ReportBody:"ScreenRoot/Window/ContentRoot/REPORT/Body",ReportPreviousButton:"ScreenRoot/Window/ContentRoot/REPORT/ReportPreviousButton",ReportNextButton:"ScreenRoot/Window/ContentRoot/REPORT/ReportNextButton",HomeCosmeticText:"ScreenRoot/Window/ContentRoot/HOME/HomeCosmeticText",AllianceBody:"ScreenRoot/Window/ContentRoot/ALLIANCE/Body",ChampionsBody:"ScreenRoot/Window/ContentRoot/CHAMPIONS/Body",OperationsBody:"ScreenRoot/Window/ContentRoot/OPERATIONS/Body",PublishSnapshotButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/PublishSnapshotButton",QuerySnapshotsButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/QuerySnapshotsButton",CreateAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/CreateAllianceButton",AllianceRefreshButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/AllianceRefreshButton",JoinAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/JoinAllianceButton",LeaveAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/LeaveAllianceButton",AttendAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/AttendAllianceButton",MissionAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/MissionAllianceButton",ShopAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/ShopAllianceButton",WarDispatchButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/WarDispatchButton",WarClaimButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/WarClaimButton",DonateAllianceButton:"ScreenRoot/Window/ContentRoot/ALLIANCE/DonateAllianceButton",RegisterSeasonButton:"ScreenRoot/Window/ContentRoot/CHAMPIONS/RegisterSeasonButton",ChampionsRefreshButton:"ScreenRoot/Window/ContentRoot/CHAMPIONS/ChampionsRefreshButton",ResolveSeasonButton:"ScreenRoot/Window/ContentRoot/CHAMPIONS/ResolveSeasonButton",ResetSeasonButton:"ScreenRoot/Window/ContentRoot/CHAMPIONS/ResetSeasonButton",SeasonCosmeticButton:"ScreenRoot/Window/ContentRoot/CHAMPIONS/SeasonCosmeticButton",QueryOperationsButton:"ScreenRoot/Window/ContentRoot/OPERATIONS/QueryOperationsButton"}}});
console.log(JSON.stringify({output:"ui/M2ProductNavigationUI.ui",screens:screens.length,entities:b.listEntities().length}));
