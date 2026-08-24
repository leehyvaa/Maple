"use strict";

const fs = require("fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R, applyCloseChrome } = require("./lib/dungeon_explorers_theme.cjs");

function text(builder, path, value, options = {}) {
  builder.text(path, value, { ...options, is_localization_key: String(value).startsWith("ui.") });
  builder.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", BestFit: options.best_fit ?? true, MinSize: options.min_size ?? 18,
    MaxSize: options.size ?? 26, Overflow: options.overflow ?? 2,
    IsLocalizationKey: String(value).startsWith("ui."),
  });
}

function button(builder, path, value, options = {}) {
  builder.button(path, value, { rect_size: [240, 82], font_size: 24, image_ruid: R.button,
    bg_color: "#FFFFFF", color: "#FFF1C8", ...options,
    is_localization_key: String(value).startsWith("ui.") });
  builder.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 18,
    MaxSize: options.font_size ?? 24, Overflow: 2,
  });
}

function shell(builder, title) {
  builder.empty("ScreenRoot", { anchor: "stretch", enable: false });
  builder.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#17120D", alpha: 0.76, raycast: true });
  builder.empty("ScreenRoot/SafeArea", { anchor: "stretch" });
  builder.patch("ScreenRoot/SafeArea", { offset_min: [48, 32], offset_max: [-48, -32] });
  builder.sprite("ScreenRoot/SafeArea/Window", { pos: [0, -25], rect_size: [1360, 800], image_ruid: R.panel, color: "#FFFFFF", raycast: true });
  text(builder, "ScreenRoot/SafeArea/Window/Title", title, { anchor: "top-center", pos: [-390, -50], rect_size: [600, 64], size: 40, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
  applyCloseChrome(builder, "ScreenRoot/SafeArea/Window/CloseButton");
}

{
  const uiPath = "ui/CombatReportUI.ui";
  const b = fs.existsSync(uiPath) ? UIBuilder.read(uiPath) : new UIBuilder("CombatReportUI", 8, true);
  b.patchComponent("/", "MOD.Core.UIGroupComponent", { DefaultShow: true, GroupOrder: 28, GroupType: 1 });
  b.empty("EntryRoot", { anchor: "stretch", enable: false });
  button(b, "EntryRoot/OpenButton", "ui.autobattler.report.open", { anchor: "bottom-right", pivot: [1, 0], pos: [-72, 70], rect_size: [250, 88], image_ruid: R.ok, color: "#653122" });
  shell(b, "ui.autobattler.report.title");
  text(b, "ScreenRoot/SafeArea/Window/SummaryText", "", { anchor: "top-center", pos: [0, -122], rect_size: [1240, 52], size: 27, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/BossText", "", { anchor: "top-center", pos: [0, -176], rect_size: [1240, 46], size: 23, color: "#8A5B22" });
  b.panel("ScreenRoot/SafeArea/Window/MemberList", { pos: [0, -55], rect_size: [1160, 430], color: "#FFF3D6", alpha: 1, raycast: true });
  b.panel("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate", { rect_size: [1080, 102], color: "#F6E2B8", alpha: 0.94, raycast: false, enable: false });
  text(b, "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/Name", "", { pos: [-430, 0], rect_size: [180, 46], size: 25, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/HP", "", { pos: [-235, 0], rect_size: [170, 46], size: 22, color: "#6A4325" });
  text(b, "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/Stats", "", { pos: [170, 0], rect_size: [620, 50], size: 21, color: "#4B3A28" });
  b.upsertComponent("/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  button(b, "ScreenRoot/SafeArea/Window/HelpButton", "ui.autobattler.report.help", { anchor: "bottom-center", pos: [-170, 36], rect_size: [280, 88] });
  button(b, "ScreenRoot/SafeArea/Window/AdviceButton", "ui.autobattler.report.advice", { anchor: "bottom-center", pos: [170, 36], rect_size: [280, 88], image_ruid: R.ok, color: "#653122", enable: false });
  b.write(uiPath, { lint: true, strict: true, lint_verbose: true, bind: { mlua: "RootDesk/MyDesk/Replay/Presentation/CombatReportUILogic.mlua", props: {
    EntryRoot: "EntryRoot", EntryButton: "EntryRoot/OpenButton", ScreenRoot: "ScreenRoot",
    CloseButton: "ScreenRoot/SafeArea/Window/CloseButton", HelpButton: "ScreenRoot/SafeArea/Window/HelpButton",
    AdviceButton: "ScreenRoot/SafeArea/Window/AdviceButton", TitleText: "ScreenRoot/SafeArea/Window/Title",
    SummaryText: "ScreenRoot/SafeArea/Window/SummaryText", BossText: "ScreenRoot/SafeArea/Window/BossText",
    MemberRecyclerEntity: "ScreenRoot/SafeArea/Window/MemberList",
  } } });
}

{
  const uiPath = "ui/RuleCodexUI.ui";
  const b = fs.existsSync(uiPath) ? UIBuilder.read(uiPath) : new UIBuilder("RuleCodexUI", 8, true);
  b.patchComponent("/", "MOD.Core.UIGroupComponent", { DefaultShow: true, GroupOrder: 29, GroupType: 1 });
  shell(b, "ui.autobattler.codex.title");
  b.panel("ScreenRoot/SafeArea/Window/TopicList", { pos: [-440, -40], rect_size: [430, 570], color: "#FFF3D6", alpha: 1, raycast: true });
  button(b, "ScreenRoot/SafeArea/Window/TopicList/ItemTemplate", "ui.autobattler.codex.topic", { rect_size: [360, 88], font_size: 22, enable: false });
  b.upsertComponent("/ui/RuleCodexUI/ScreenRoot/SafeArea/Window/TopicList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  b.panel("ScreenRoot/SafeArea/Window/Detail", { pos: [255, -40], rect_size: [840, 570], color: "#FFF8E8", alpha: 1, raycast: true });
  text(b, "ScreenRoot/SafeArea/Window/Detail/CategoryText", "", { anchor: "top-center", pos: [0, -40], rect_size: [730, 42], size: 22, color: "#8A5B22" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/TitleText", "", { anchor: "top-center", pos: [0, -92], rect_size: [730, 60], size: 34, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/Detail/BodyText", "", { anchor: "top-center", pos: [0, -185], rect_size: [700, 230], size: 26, color: "#4B3A28", alignment: 0, best_fit: true, min_size: 21 });
  button(b, "ScreenRoot/SafeArea/Window/Detail/RelatedButton", "ui.autobattler.codex.related", { anchor: "bottom-center", pos: [0, 38], rect_size: [300, 88] });
  b.write(uiPath, { lint: true, strict: true, lint_verbose: true, bind: { mlua: "RootDesk/MyDesk/Shared/UIShell/RuleCodexUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot", CloseButton: "ScreenRoot/SafeArea/Window/CloseButton",
    RelatedButton: "ScreenRoot/SafeArea/Window/Detail/RelatedButton", TopicRecyclerEntity: "ScreenRoot/SafeArea/Window/TopicList",
    TitleText: "ScreenRoot/SafeArea/Window/Detail/TitleText", BodyText: "ScreenRoot/SafeArea/Window/Detail/BodyText",
    CategoryText: "ScreenRoot/SafeArea/Window/Detail/CategoryText",
  } } });
}

console.log(JSON.stringify({ ok: true, ui: ["CombatReportUI", "RuleCodexUI"] }));
