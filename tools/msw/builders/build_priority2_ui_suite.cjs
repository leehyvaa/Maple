"use strict";

const fs = require("fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

function create(name) {
  const uiPath = `ui/${name}.ui`;
  return fs.existsSync(uiPath) ? UIBuilder.read(uiPath) : new UIBuilder(name);
}
function text(b, path, value, options = {}) {
  const localized = typeof value === "string" && value.startsWith("ui.p2.");
  b.text(path, value, { ...options, is_localization_key: localized });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", BestFit: options.best_fit ?? true, MinSize: options.min_size ?? 18,
    MaxSize: options.size ?? 28, Overflow: options.overflow ?? 2, IsLocalizationKey: localized,
  });
}
function button(b, path, value, options = {}) {
  const localized = typeof value === "string" && value.startsWith("ui.p2.");
  b.button(path, value, { rect_size: [280, 88], font_size: 26, image_ruid: R.button,
    color: "#FFF1C8", bg_color: "#FFFFFF", is_localization_key: localized, ...options });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 20,
    MaxSize: options.font_size ?? 26, Overflow: 2, IsLocalizationKey: localized,
  });
}
function safeArea(b, path) {
  b.empty(path, { anchor: "stretch" });
  b.patchComponent(path, "MOD.Core.UITransformComponent", {
    OffsetMin: { x: 48, y: 32 }, OffsetMax: { x: -48, y: -170 },
  });
}
function shell(b, title, size = [1440, 780]) {
  b.empty("ScreenRoot", { anchor: "stretch", enable: false });
  b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.84, raycast: true });
  safeArea(b, "ScreenRoot/SafeArea");
  b.sprite("ScreenRoot/SafeArea/Window", { pos: [0, -30], rect_size: size, image_ruid: R.panel, color: "#FFFFFF", raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Title", title, { anchor: "top-center", pos: [-Math.min(300, (size[0] - 720) / 2), -48], rect_size: [720, 64], size: 40, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  button(b, "ScreenRoot/SafeArea/Window/CloseButton", "", { anchor: "top-right", pos: [-58, -54], rect_size: [88, 88], image_ruid: R.close, alpha: 0, display_order: 1000 });
  b.sprite("ScreenRoot/SafeArea/Window/CloseButton/Icon", { rect_size: [48, 48], image_ruid: R.close, color: "#FFFFFF", alpha: 1, raycast: false, display_order: 1001 });
  b.patch("ScreenRoot/SafeArea/Window/CloseButton", { display_order: 1000 });
  b.patch("ScreenRoot/SafeArea/Window/CloseButton/Icon", { display_order: 1001 });
  text(b, "ScreenRoot/SafeArea/Window/StatusText", "", { anchor: "bottom-center", pos: [0, 18], rect_size: [1100, 44], size: 22, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
}
function recycler(b, path, header, itemKey) {
  b.panel(path, { rect_size: [660, 620], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, `${path}/Header`, header, { anchor: "top-center", pos: [0, -28], rect_size: [590, 50], size: 30, bold: true, color: "#55351B" });
  button(b, `${path}/ItemTemplate`, itemKey, { pos: [0, 0], rect_size: [580, 88], font_size: 24 });
  b.upsertComponent(`${b.root_path}/${path}`, "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
}

{
  const b = create("LiveOpsEventBoardUI"); shell(b, "ui.p2.liveops.title");
  recycler(b, "ScreenRoot/SafeArea/Window/EventList", "ui.p2.liveops.list", "ui.p2.liveops.item"); b.patch("ScreenRoot/SafeArea/Window/EventList", { pos: [-350, -12], rect_size: [600, 570] });
  b.panel("ScreenRoot/SafeArea/Window/Detail", { pos: [330, -12], rect_size: [650, 570], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Detail/NameText", "ui.p2.liveops.select", { anchor: "top-center", pos: [0, -40], rect_size: [580, 60], size: 32, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/BodyText", "", { anchor: "top-center", pos: [0, -125], rect_size: [560, 200], size: 25, color: "#4B3A28" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/TimeText", "", { anchor: "bottom-center", pos: [0, 135], rect_size: [560, 70], size: 24, color: "#6A4325" });
  button(b, "ScreenRoot/SafeArea/Window/Detail/EnterButton", "ui.p2.liveops.enter", { anchor: "bottom-center", pos: [0, 42], rect_size: [280, 88], image_ruid: R.ok, enable: false });
  button(b, "ScreenRoot/SafeArea/Window/RefreshButton", "ui.p2.common.refresh", { anchor: "top-right", pos: [-300, -58], rect_size: [210, 88] });
  b.write("ui/LiveOpsEventBoardUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/LiveOps/UI/LiveOpsEventBoardUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/SafeArea/Window/CloseButton", RefreshButton: "ScreenRoot/SafeArea/Window/RefreshButton", EnterButton: "ScreenRoot/SafeArea/Window/Detail/EnterButton", EventRecyclerEntity: "ScreenRoot/SafeArea/Window/EventList", NameText: "ScreenRoot/SafeArea/Window/Detail/NameText", BodyText: "ScreenRoot/SafeArea/Window/Detail/BodyText", TimeText: "ScreenRoot/SafeArea/Window/Detail/TimeText", StatusText: "ScreenRoot/SafeArea/Window/StatusText" } } });
}
{
  const b = create("GMMessageBannerUI");
  b.empty("BannerRoot", { anchor: "stretch", enable: false });
  safeArea(b, "BannerRoot/SafeArea");
  b.sprite("BannerRoot/SafeArea/Frame", { anchor: "top-center", pos: [0, -36], rect_size: [1320, 104], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: false });
  text(b, "BannerRoot/SafeArea/Frame/MessageText", "", { anchor: "stretch", size: 29, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  b.write("ui/GMMessageBannerUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/LiveOps/UI/GMMessageBannerUILogic.mlua", props: { BannerRoot: "BannerRoot", MessageText: "BannerRoot/SafeArea/Frame/MessageText" } } });
}
{
  const b = create("QuestAchievementUI"); shell(b, "ui.p2.objectives.title");
  button(b, "ScreenRoot/SafeArea/Window/QuestTab", "ui.p2.objectives.quest", { anchor: "top-left", pos: [235, -125], rect_size: [240, 88] });
  button(b, "ScreenRoot/SafeArea/Window/AchievementTab", "ui.p2.objectives.achievement", { anchor: "top-left", pos: [495, -125], rect_size: [240, 88] });
  recycler(b, "ScreenRoot/SafeArea/Window/CategoryList", "ui.p2.objectives.category", "ui.p2.objectives.category_item"); b.patch("ScreenRoot/SafeArea/Window/CategoryList", { pos: [-570, -55], rect_size: [240, 500] });
  recycler(b, "ScreenRoot/SafeArea/Window/ObjectiveList", "ui.p2.objectives.list", "ui.p2.objectives.item"); b.patch("ScreenRoot/SafeArea/Window/ObjectiveList", { pos: [-305, -55], rect_size: [270, 500] });
  b.panel("ScreenRoot/SafeArea/Window/Detail", { pos: [330, -55], rect_size: [650, 500], color: "#FFF3D6", alpha: 1, raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Detail/TitleText", "ui.p2.objectives.select", { anchor: "top-center", pos: [0, -45], rect_size: [570, 60], size: 32, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/SeriesText", "", { anchor: "top-center", pos: [0, -112], rect_size: [560, 42], size: 21, color: "#8A5B22" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/DescriptionText", "", { anchor: "top-center", pos: [0, -150], rect_size: [560, 75], size: 24, color: "#4B3A28" });
  b.sprite("ScreenRoot/SafeArea/Window/Detail/ProgressBar", { pos: [0, -35], rect_size: [520, 34], image_ruid: R.progressBack, color: "#FFFFFF", raycast: false });
  b.sprite("ScreenRoot/SafeArea/Window/Detail/ProgressBar/Fill", { anchor: "stretch", image_ruid: R.progressEXP, color: "#FFFFFF", raycast: false });
  b.patchComponent("ScreenRoot/SafeArea/Window/Detail/ProgressBar/Fill", "MOD.Core.SpriteGUIRendererComponent", { Type: 3, FillMethod: 0, FillAmount: 0 });
  b.upsertComponent("/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window/Detail/ProgressBar", "script.UIFilledProgressBar", { Value: 0, MaxValue: 1, RenderTextType: 0, UseAnimation: true, AnimationTime: 0.2 });
  text(b, "ScreenRoot/SafeArea/Window/Detail/ProgressText", "", { pos: [0, -35], rect_size: [560, 50], size: 26, bold: true, color: "#6A4325" });
  b.gridView("ScreenRoot/SafeArea/Window/Detail/RewardGrid", { pos: [0, -105], rect_size: [520, 96], color: "#F6E2B8", alpha: 0.72, raycast: true, total_count: 0, cell_size: { x: 160, y: 88 }, fixed_count: 3, fixed_type: 0, spacing: { x: 12, y: 0 }, padding: [0, 0, 0, 0], use_scroll: false });
  button(b, "ScreenRoot/SafeArea/Window/Detail/RewardItemTemplate", "ui.p2.objectives.reward", { pos: [0, -105], rect_size: [160, 88], font_size: 20, enable: false });
  button(b, "ScreenRoot/SafeArea/Window/Detail/AcceptButton", "ui.p2.objectives.accept", { anchor: "bottom-center", pos: [-225, 10], rect_size: [135, 88], image_ruid: R.ok, color: "#653122" });
  button(b, "ScreenRoot/SafeArea/Window/Detail/AbandonButton", "ui.p2.objectives.abandon", { anchor: "bottom-center", pos: [-75, 10], rect_size: [135, 88] });
  button(b, "ScreenRoot/SafeArea/Window/Detail/TrackButton", "ui.p2.objectives.track", { anchor: "bottom-center", pos: [75, 10], rect_size: [135, 88] });
  button(b, "ScreenRoot/SafeArea/Window/Detail/ClaimButton", "ui.p2.objectives.claim", { anchor: "bottom-center", pos: [225, 10], rect_size: [135, 88], image_ruid: R.ok, color: "#653122" });
  button(b, "ScreenRoot/SafeArea/Window/Detail/ClaimAllButton", "ui.p2.objectives.claim_all", { anchor: "bottom-right", pos: [-105, 105], rect_size: [185, 88], image_ruid: R.ok, color: "#653122" });
  b.write("ui/QuestAchievementUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Objectives/UI/QuestAchievementUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/SafeArea/Window/CloseButton", QuestTab: "ScreenRoot/SafeArea/Window/QuestTab", AchievementTab: "ScreenRoot/SafeArea/Window/AchievementTab", CategoryRecyclerEntity: "ScreenRoot/SafeArea/Window/CategoryList", ObjectiveRecyclerEntity: "ScreenRoot/SafeArea/Window/ObjectiveList", TitleText: "ScreenRoot/SafeArea/Window/Detail/TitleText", SeriesText: "ScreenRoot/SafeArea/Window/Detail/SeriesText", DescriptionText: "ScreenRoot/SafeArea/Window/Detail/DescriptionText", ProgressBarEntity: "ScreenRoot/SafeArea/Window/Detail/ProgressBar", ProgressText: "ScreenRoot/SafeArea/Window/Detail/ProgressText", RewardGrid: "ScreenRoot/SafeArea/Window/Detail/RewardGrid", RewardItemTemplate: "ScreenRoot/SafeArea/Window/Detail/RewardItemTemplate", AcceptButton: "ScreenRoot/SafeArea/Window/Detail/AcceptButton", AbandonButton: "ScreenRoot/SafeArea/Window/Detail/AbandonButton", TrackButton: "ScreenRoot/SafeArea/Window/Detail/TrackButton", ClaimButton: "ScreenRoot/SafeArea/Window/Detail/ClaimButton", ClaimAllButton: "ScreenRoot/SafeArea/Window/Detail/ClaimAllButton", StatusText: "ScreenRoot/SafeArea/Window/StatusText" } } });
}
{
  const b = create("DialogUI");
  b.empty("ScreenRoot", { anchor: "stretch", enable: false });
  b.upsertComponent("/ui/DialogUI/ScreenRoot", "script.Priority2KeyboardInputComponent", { Context: "DIALOG" });
  b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.46, raycast: true });
  safeArea(b, "ScreenRoot/SafeArea");
  b.sprite("ScreenRoot/SafeArea/DialogPanel", { anchor: "bottom-center", pos: [0, 95], rect_size: [1440, 360], image_ruid: R.panel, color: "#FFFFFF", raycast: true });
  b.sprite("ScreenRoot/SafeArea/DialogPanel/Portrait", { anchor: "bottom-left", pos: [165, 165], rect_size: [250, 250], image_ruid: R.characterSlot, color: "#FFFFFF" });
  b.avatar("ScreenRoot/SafeArea/DialogPanel/AvatarPortrait", { anchor: "bottom-left", pos: [165, 40], rect_size: [250, 330], pivot: [0.5, 0], preserve_avatar: 1, raycast: false, enable: false });
  text(b, "ScreenRoot/SafeArea/DialogPanel/SpeakerText", "", { anchor: "top-left", pos: [340, -45], rect_size: [620, 54], size: 30, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  text(b, "ScreenRoot/SafeArea/DialogPanel/BodyText", "", { anchor: "top-left", pos: [340, -112], rect_size: [700, 100], size: 27, color: "#4B3A28", alignment: 0 });
  button(b, "ScreenRoot/SafeArea/DialogPanel/SkipButton", "ui.p2.dialog.skip", { anchor: "bottom-right", pos: [-360, 55], rect_size: [190, 88] });
  button(b, "ScreenRoot/SafeArea/DialogPanel/NextButton", "ui.p2.dialog.next", { anchor: "bottom-right", pos: [-135, 55], rect_size: [210, 88] });
  b.panel("ScreenRoot/SafeArea/DialogPanel/ChoiceList", { anchor: "top-right", pos: [-225, -55], rect_size: [410, 200], color: "#FFF3D6", alpha: 1, raycast: true, enable: false });
  button(b, "ScreenRoot/SafeArea/DialogPanel/ChoiceList/ItemTemplate", "ui.p2.dialog.choice", { rect_size: [360, 88], font_size: 22 });
  b.upsertComponent("/ui/DialogUI/ScreenRoot/SafeArea/DialogPanel/ChoiceList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  b.write("ui/DialogUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Dialog/UI/DungeonDialogUILogic.mlua", props: { ScreenRoot: "ScreenRoot", Portrait: "ScreenRoot/SafeArea/DialogPanel/Portrait", AvatarPortrait: "ScreenRoot/SafeArea/DialogPanel/AvatarPortrait", SpeakerText: "ScreenRoot/SafeArea/DialogPanel/SpeakerText", BodyText: "ScreenRoot/SafeArea/DialogPanel/BodyText", SkipButton: "ScreenRoot/SafeArea/DialogPanel/SkipButton", NextButton: "ScreenRoot/SafeArea/DialogPanel/NextButton", ChoiceRecyclerEntity: "ScreenRoot/SafeArea/DialogPanel/ChoiceList" } } });
}
{
  const b = create("OperationsAdminUI"); shell(b, "ui.p2.admin.title", [1500, 820]);
  for (const [i, label] of ["ui.p2.admin.event", "ui.p2.admin.message", "ui.p2.admin.flag", "ui.p2.admin.mail", "ui.p2.admin.audit"].entries()) {
    button(b, `ScreenRoot/SafeArea/Window/Tab${i + 1}`, label, { anchor: "top-left", pos: [205 + i * 215, -125], rect_size: [195, 88], font_size: 23, image_ruid: R.tab });
    b.sprite(`ScreenRoot/SafeArea/Window/Tab${i + 1}/Selected`, { anchor: "bottom-center", pos: [0, 8], rect_size: [165, 10], image_ruid: R.tabSelected, color: "#FFFFFF", raycast: false, enable: i === 0 });
  }
  b.panel("ScreenRoot/SafeArea/Window/Content", { pos: [0, -55], rect_size: [1280, 500], color: "#FFF3D6", alpha: 1, raycast: true });
  b.panel("ScreenRoot/SafeArea/Window/Content/Grid", { pos: [-350, 0], rect_size: [520, 420], color: "#F6E2B8", alpha: 1, raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Content/Grid/Header", "ui.p2.admin.grid", { anchor: "top-center", pos: [0, -28], rect_size: [460, 48], size: 28, bold: true, color: "#55351B" });
  button(b, "ScreenRoot/SafeArea/Window/Content/Grid/ItemTemplate", "ui.p2.admin.item", { rect_size: [450, 88], font_size: 21 });
  b.upsertComponent("/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Content/Grid", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  b.panel("ScreenRoot/SafeArea/Window/Content/Editor", { pos: [310, 0], rect_size: [700, 420], color: "#FFF8E8", alpha: 1, raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Content/Editor/BodyText", "ui.p2.admin.guide", { anchor: "top-center", pos: [0, -40], rect_size: [620, 105], size: 24, color: "#4B3A28" });
  text(b, "ScreenRoot/SafeArea/Window/Content/Editor/TimezoneText", "ui.p2.admin.utc", { anchor: "top-center", pos: [0, -120], rect_size: [620, 42], size: 22, color: "#8A5B22" });
  b.textInput("ScreenRoot/SafeArea/Window/Content/Editor/KeyInput", { pos: [0, 15], rect_size: [580, 68], placeholder: "Target / ID" });
  b.textInput("ScreenRoot/SafeArea/Window/Content/Editor/ValueInput", { pos: [0, -70], rect_size: [580, 68], placeholder: "Value / Template" });
  button(b, "ScreenRoot/SafeArea/Window/Content/Editor/ApplyButton", "ui.p2.admin.apply", { anchor: "bottom-center", pos: [-220, 10], rect_size: [190, 88] });
  button(b, "ScreenRoot/SafeArea/Window/Content/Editor/DeleteButton", "ui.p2.admin.delete", { anchor: "bottom-center", pos: [0, 10], rect_size: [190, 88], image_ruid: R.danger });
  button(b, "ScreenRoot/SafeArea/Window/Content/Editor/OpenCommandButton", "ui.p2.admin.command", { anchor: "bottom-center", pos: [220, 10], rect_size: [190, 88] });
  b.panel("ScreenRoot/SafeArea/Window/ConfirmPopup", { pos: [0, -20], rect_size: [760, 330], color: "#FFF3D6", alpha: 1, raycast: true, enable: false, display_order: 900 });
  text(b, "ScreenRoot/SafeArea/Window/ConfirmPopup/Message", "ui.p2.admin.confirm", { anchor: "top-center", pos: [0, -65], rect_size: [650, 120], size: 27, color: "#4B3A28" });
  button(b, "ScreenRoot/SafeArea/Window/ConfirmPopup/CancelButton", "ui.p2.common.cancel", { anchor: "bottom-center", pos: [-165, 40], rect_size: [250, 88] });
  button(b, "ScreenRoot/SafeArea/Window/ConfirmPopup/ConfirmButton", "ui.p2.common.confirm", { anchor: "bottom-center", pos: [165, 40], rect_size: [250, 88], image_ruid: R.ok });
  b.write("ui/OperationsAdminUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/SafeArea/Window/CloseButton", EventTab: "ScreenRoot/SafeArea/Window/Tab1", MessageTab: "ScreenRoot/SafeArea/Window/Tab2", FlagTab: "ScreenRoot/SafeArea/Window/Tab3", MailTab: "ScreenRoot/SafeArea/Window/Tab4", AuditTab: "ScreenRoot/SafeArea/Window/Tab5", EventTabSelected: "ScreenRoot/SafeArea/Window/Tab1/Selected", MessageTabSelected: "ScreenRoot/SafeArea/Window/Tab2/Selected", FlagTabSelected: "ScreenRoot/SafeArea/Window/Tab3/Selected", MailTabSelected: "ScreenRoot/SafeArea/Window/Tab4/Selected", AuditTabSelected: "ScreenRoot/SafeArea/Window/Tab5/Selected", GridRecyclerEntity: "ScreenRoot/SafeArea/Window/Content/Grid", KeyInput: "ScreenRoot/SafeArea/Window/Content/Editor/KeyInput", ValueInput: "ScreenRoot/SafeArea/Window/Content/Editor/ValueInput", ApplyButton: "ScreenRoot/SafeArea/Window/Content/Editor/ApplyButton", DeleteButton: "ScreenRoot/SafeArea/Window/Content/Editor/DeleteButton", OpenCommandButton: "ScreenRoot/SafeArea/Window/Content/Editor/OpenCommandButton", BodyText: "ScreenRoot/SafeArea/Window/Content/Editor/BodyText", ConfirmPopup: "ScreenRoot/SafeArea/Window/ConfirmPopup", ConfirmButton: "ScreenRoot/SafeArea/Window/ConfirmPopup/ConfirmButton", CancelButton: "ScreenRoot/SafeArea/Window/ConfirmPopup/CancelButton", StatusText: "ScreenRoot/SafeArea/Window/StatusText" } } });
}
{
  const b = create("OperatorCommandConsoleUI"); shell(b, "ui.p2.command.title", [1240, 660]);
  b.upsertComponent("/ui/OperatorCommandConsoleUI/ScreenRoot", "script.Priority2KeyboardInputComponent", { Context: "OPERATOR_COMMAND" });
  b.textInput("ScreenRoot/SafeArea/Window/CommandInput", { pos: [-80, 90], rect_size: [850, 88], placeholder: "Command" });
  button(b, "ScreenRoot/SafeArea/Window/ExecuteButton", "ui.p2.command.execute", { pos: [480, 90], rect_size: [210, 88] });
  b.panel("ScreenRoot/SafeArea/Window/CandidateList", { pos: [-270, -100], rect_size: [520, 300], color: "#FFF3D6", alpha: 1, raycast: true });
  button(b, "ScreenRoot/SafeArea/Window/CandidateList/ItemTemplate", "ui.p2.command.item", { rect_size: [460, 88], font_size: 21 });
  b.upsertComponent("/ui/OperatorCommandConsoleUI/ScreenRoot/SafeArea/Window/CandidateList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  text(b, "ScreenRoot/SafeArea/Window/ResultText", "", { pos: [290, -120], rect_size: [500, 250], size: 23, color: "#4B3A28" });
  b.write("ui/OperatorCommandConsoleUI.ui", { lint: true, strict: true, bind: { mlua: "RootDesk/MyDesk/Operator/UI/OperatorCommandConsoleUILogic.mlua", props: { ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/SafeArea/Window/CloseButton", CommandInput: "ScreenRoot/SafeArea/Window/CommandInput", ExecuteButton: "ScreenRoot/SafeArea/Window/ExecuteButton", CandidateRecyclerEntity: "ScreenRoot/SafeArea/Window/CandidateList", ResultText: "ScreenRoot/SafeArea/Window/ResultText", StatusText: "ScreenRoot/SafeArea/Window/StatusText" } } });
}

console.log(JSON.stringify({ ok: true, suite: "priority2", uiCount: 6 }));
