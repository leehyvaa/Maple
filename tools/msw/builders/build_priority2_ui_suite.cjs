"use strict";

const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

function create(name) { return new UIBuilder(name); }
function text(b, path, value, options = {}) {
  b.text(path, value, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", BestFit: options.best_fit ?? true, MinSize: options.min_size ?? 18,
    MaxSize: options.size ?? 28, Overflow: options.overflow ?? 2,
  });
}
function button(b, path, value, options = {}) {
  b.button(path, value, { rect_size: [280, 88], font_size: 26, image_ruid: R.button,
    color: "#FFF1C8", bg_color: "#FFFFFF", ...options });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 20,
    MaxSize: options.font_size ?? 26, Overflow: 2,
  });
}
function shell(b, title, size = [1600, 840]) {
  b.empty("ScreenRoot", { anchor: "stretch", enable: false });
  b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.84, raycast: true });
  b.sprite("ScreenRoot/Window", { pos: size[0] >= 1500 ? [100, -80] : [0, -40], rect_size: size, image_ruid: R.panel, color: "#FFFFFF", raycast: true });
  text(b, "ScreenRoot/Window/Title", title, { anchor: "top-center", pos: [-Math.min(360, (size[0] - 760) / 2), -48], rect_size: [760, 64], size: 42, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  button(b, "ScreenRoot/Window/CloseButton", "닫기", { anchor: "top-right", pos: [-110, -58], rect_size: [180, 88] });
  text(b, "ScreenRoot/Window/StatusText", "", { anchor: "bottom-center", pos: [0, 18], rect_size: [1200, 44], size: 23, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
}
function recycler(b, path, header) {
  b.panel(path, { rect_size: [660, 620], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, `${path}/Header`, header, { anchor: "top-center", pos: [0, -28], rect_size: [590, 50], size: 30, bold: true, color: "#55351B" });
  button(b, `${path}/ItemTemplate`, "항목", { pos: [0, 0], rect_size: [580, 88], font_size: 24 });
  b.upsertComponent(`${b.root_path}/${path}`, "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
}

{
  const b = create("LiveOpsEventBoardUI"); shell(b, "진행 중인 이벤트");
  recycler(b, "ScreenRoot/Window/EventList", "이벤트 목록"); b.patch("ScreenRoot/Window/EventList", { pos: [-390, -12] });
  b.panel("ScreenRoot/Window/Detail", { pos: [380, -12], rect_size: [720, 620], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, "ScreenRoot/Window/Detail/NameText", "이벤트를 선택하세요.", { anchor: "top-center", pos: [0, -40], rect_size: [640, 60], size: 34, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/Window/Detail/BodyText", "", { anchor: "top-center", pos: [0, -125], rect_size: [620, 320], size: 26, color: "#4B3A28" });
  text(b, "ScreenRoot/Window/Detail/TimeText", "", { anchor: "bottom-center", pos: [0, 65], rect_size: [620, 70], size: 25, color: "#6A4325" });
  button(b, "ScreenRoot/Window/RefreshButton", "새로고침", { anchor: "top-right", pos: [-320, -58], rect_size: [220, 88] });
  b.write("ui/LiveOpsEventBoardUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/LiveOps/UI/LiveOpsEventBoardUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton", RefreshButton: "ScreenRoot/Window/RefreshButton", EventRecyclerEntity: "ScreenRoot/Window/EventList", NameText: "ScreenRoot/Window/Detail/NameText", BodyText: "ScreenRoot/Window/Detail/BodyText", TimeText: "ScreenRoot/Window/Detail/TimeText", StatusText: "ScreenRoot/Window/StatusText" } } });
}
{
  const b = create("GMMessageBannerUI");
  b.empty("BannerRoot", { anchor: "top-center", pos: [0, -36], rect_size: [1400, 110], enable: false });
  b.sprite("BannerRoot/Frame", { anchor: "stretch", image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: false });
  text(b, "BannerRoot/Frame/MessageText", "", { anchor: "stretch", size: 30, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  b.write("ui/GMMessageBannerUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/LiveOps/UI/GMMessageBannerUILogic.mlua", props: { BannerRoot: "BannerRoot", MessageText: "BannerRoot/Frame/MessageText" } } });
}
{
  const b = create("QuestAchievementUI"); shell(b, "목표");
  button(b, "ScreenRoot/Window/QuestTab", "퀘스트", { anchor: "top-left", pos: [270, -130], rect_size: [260, 88] });
  button(b, "ScreenRoot/Window/AchievementTab", "업적", { anchor: "top-left", pos: [550, -130], rect_size: [260, 88] });
  recycler(b, "ScreenRoot/Window/ObjectiveList", "진행 목록"); b.patch("ScreenRoot/Window/ObjectiveList", { pos: [-390, -60], rect_size: [660, 540] });
  b.panel("ScreenRoot/Window/Detail", { pos: [380, -60], rect_size: [720, 540], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, "ScreenRoot/Window/Detail/TitleText", "목표를 선택하세요.", { anchor: "top-center", pos: [0, -45], rect_size: [640, 60], size: 34, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/Window/Detail/DescriptionText", "", { anchor: "top-center", pos: [0, -125], rect_size: [620, 180], size: 26, color: "#4B3A28" });
  text(b, "ScreenRoot/Window/Detail/ProgressText", "", { pos: [0, -250], rect_size: [600, 70], size: 30, bold: true, color: "#6A4325" });
  button(b, "ScreenRoot/Window/Detail/ClaimButton", "보상 받기", { anchor: "bottom-center", pos: [0, 55], rect_size: [330, 88], image_ruid: R.ok, color: "#653122" });
  b.write("ui/QuestAchievementUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Objectives/UI/QuestAchievementUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton", QuestTab: "ScreenRoot/Window/QuestTab", AchievementTab: "ScreenRoot/Window/AchievementTab", ObjectiveRecyclerEntity: "ScreenRoot/Window/ObjectiveList", TitleText: "ScreenRoot/Window/Detail/TitleText", DescriptionText: "ScreenRoot/Window/Detail/DescriptionText", ProgressText: "ScreenRoot/Window/Detail/ProgressText", ClaimButton: "ScreenRoot/Window/Detail/ClaimButton", StatusText: "ScreenRoot/Window/StatusText" } } });
}
{
  const b = create("DialogUI");
  b.empty("ScreenRoot", { anchor: "stretch", enable: false });
  b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.46, raycast: true });
  b.sprite("ScreenRoot/DialogPanel", { anchor: "bottom-center", pos: [0, 120], rect_size: [1640, 390], image_ruid: R.panel, color: "#FFFFFF", raycast: true });
  b.sprite("ScreenRoot/DialogPanel/Portrait", { anchor: "bottom-left", pos: [190, 180], rect_size: [280, 280], image_ruid: R.slot, color: "#FFFFFF" });
  text(b, "ScreenRoot/DialogPanel/SpeakerText", "", { anchor: "top-left", pos: [390, -50], rect_size: [700, 58], size: 32, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  text(b, "ScreenRoot/DialogPanel/BodyText", "", { anchor: "top-left", pos: [390, -125], rect_size: [850, 145], size: 29, color: "#4B3A28", alignment: 0 });
  button(b, "ScreenRoot/DialogPanel/NextButton", "다음", { anchor: "bottom-right", pos: [-145, 60], rect_size: [230, 88] });
  b.panel("ScreenRoot/DialogPanel/ChoiceList", { anchor: "top-right", pos: [-250, -60], rect_size: [460, 210], color: "#FFF3D6", alpha: 1, raycast: true, enable: false });
  button(b, "ScreenRoot/DialogPanel/ChoiceList/ItemTemplate", "선택지", { rect_size: [400, 88], font_size: 23 });
  b.upsertComponent("/ui/DialogUI/ScreenRoot/DialogPanel/ChoiceList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  b.write("ui/DialogUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Dialog/UI/DialogUILogic.mlua", props: { ScreenRoot: "ScreenRoot", Portrait: "ScreenRoot/DialogPanel/Portrait", SpeakerText: "ScreenRoot/DialogPanel/SpeakerText", BodyText: "ScreenRoot/DialogPanel/BodyText", NextButton: "ScreenRoot/DialogPanel/NextButton", ChoiceRecyclerEntity: "ScreenRoot/DialogPanel/ChoiceList" } } });
}
{
  const b = create("OperationsAdminUI"); shell(b, "운영 도구");
  for (const [i, label] of ["이벤트", "공지", "플래그", "감사"].entries()) button(b, `ScreenRoot/Window/Tab${i + 1}`, label, { anchor: "top-left", pos: [315 + i * 250, -135], rect_size: [220, 88] });
  b.panel("ScreenRoot/Window/Content", { pos: [0, -55], rect_size: [1420, 520], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, "ScreenRoot/Window/Content/BodyText", "운영 데이터는 서버 권한과 감사 로그를 거쳐 변경됩니다.", { anchor: "top-center", pos: [0, -60], rect_size: [1200, 280], size: 28, color: "#4B3A28" });
  button(b, "ScreenRoot/Window/Content/OpenCommandButton", "명령 콘솔", { anchor: "bottom-center", pos: [0, 60], rect_size: [320, 88] });
  b.write("ui/OperationsAdminUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton", EventTab: "ScreenRoot/Window/Tab1", MessageTab: "ScreenRoot/Window/Tab2", FlagTab: "ScreenRoot/Window/Tab3", AuditTab: "ScreenRoot/Window/Tab4", OpenCommandButton: "ScreenRoot/Window/Content/OpenCommandButton", BodyText: "ScreenRoot/Window/Content/BodyText", StatusText: "ScreenRoot/Window/StatusText" } } });
}
{
  const b = create("OperatorCommandConsoleUI"); shell(b, "운영 명령 콘솔", [1320, 690]);
  b.textInput("ScreenRoot/Window/CommandInput", { pos: [0, 90], rect_size: [1080, 88], placeholder: "명령을 입력하세요" });
  button(b, "ScreenRoot/Window/ExecuteButton", "실행", { pos: [430, -25], rect_size: [240, 88] });
  b.panel("ScreenRoot/Window/CandidateList", { pos: [-250, -105], rect_size: [560, 300], color: "#FFF3D6", alpha: 1, raycast: true });
  button(b, "ScreenRoot/Window/CandidateList/ItemTemplate", "명령", { rect_size: [500, 88], font_size: 22 });
  b.upsertComponent("/ui/OperatorCommandConsoleUI/ScreenRoot/Window/CandidateList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  text(b, "ScreenRoot/Window/ResultText", "", { pos: [280, -180], rect_size: [500, 140], size: 24, color: "#4B3A28" });
  b.write("ui/OperatorCommandConsoleUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Operator/UI/OperatorCommandConsoleUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/Window/CloseButton", CommandInput: "ScreenRoot/Window/CommandInput", ExecuteButton: "ScreenRoot/Window/ExecuteButton", CandidateRecyclerEntity: "ScreenRoot/Window/CandidateList", ResultText: "ScreenRoot/Window/ResultText", StatusText: "ScreenRoot/Window/StatusText" } } });
}

console.log(JSON.stringify({ ok: true, suite: "priority2", uiCount: 6 }));
