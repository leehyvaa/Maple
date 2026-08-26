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
  if (b.find("EntryRoot")) b.remove("EntryRoot");
  shell(b, "ui.autobattler.report.title");
  text(b, "ScreenRoot/SafeArea/Window/SummaryText", "", { anchor: "top-center", pos: [0, -122], rect_size: [1240, 52], size: 27, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/BossText", "", { anchor: "top-center", pos: [0, -176], rect_size: [1240, 46], size: 23, color: "#8A5B22" });
  b.panel("ScreenRoot/SafeArea/Window/MemberList", { pos: [0, -55], rect_size: [1160, 440], color: "#FFF3D6", alpha: 1, raycast: true });
  b.panel("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate", { rect_size: [1080, 166], color: "#F6E2B8", alpha: 0.94, raycast: false, enable: false });
  text(b, "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/Name", "", { pos: [-455, 18], rect_size: [150, 46], size: 25, bold: true, color: "#55351B" });
  text(b, "ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/HP", "", { pos: [-455, -26], rect_size: [150, 40], size: 20, color: "#6A4325" });
  if (b.find("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/Stats")) {
    b.remove("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/Stats");
  }
  const metricRows = [
    { name: "Damage", key: "ui.autobattler.report.damage", y: 50, color: "#D94B43" },
    { name: "Taken", key: "ui.autobattler.report.taken", y: 0, color: "#7A6EA8" },
    { name: "Support", key: "ui.autobattler.report.support", y: -50, color: "#59BE78" },
  ];
  for (const metric of metricRows) {
    text(b, `ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/${metric.name}Label`, metric.key,
      { pos: [-300, metric.y], rect_size: [150, 34], size: 19, bold: true, color: "#55351B" });
    b.sprite(`ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/${metric.name}Bar`,
      { pos: [5, metric.y], rect_size: [520, 18], image_ruid: R.inner, color: "#D5C19A", alpha: 0.72, raycast: false });
    if (metric.name !== "Support") {
      b.sprite(`ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/${metric.name}Bar/Fill`,
        { pivot: [0, 0.5], pos: [-260, 0], rect_size: [0, 18], image_ruid: R.inner,
          color: metric.color, alpha: 1, raycast: false });
    }
    text(b, `ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/${metric.name}Value`, "",
      { pos: [405, metric.y], rect_size: [260, 34], size: metric.name === "Support" ? 17 : 20,
        color: "#4B3A28", min_size: 14 });
  }
  b.sprite("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/SupportBar/HealingFill",
    { pivot: [0, 0.5], pos: [-260, 0], rect_size: [0, 18], image_ruid: R.inner,
      color: "#59BE78", alpha: 1, raycast: false });
  b.sprite("ScreenRoot/SafeArea/Window/MemberList/ItemTemplate/SupportBar/ShieldFill",
    { pivot: [0, 0.5], pos: [-260, 0], rect_size: [0, 18], image_ruid: R.inner,
      color: "#55A9E8", alpha: 1, raycast: false });
  b.upsertComponent("/ui/CombatReportUI/ScreenRoot/SafeArea/Window/MemberList", "script.RecycleScrollView", { ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1 });
  // The persistent codex entry belongs to the exploration map. Combat report keeps only
  // the context-sensitive advice action that is derived from the current battle result.
  if (b.find("ScreenRoot/SafeArea/Window/HelpButton")) b.remove("ScreenRoot/SafeArea/Window/HelpButton");
  button(b, "ScreenRoot/SafeArea/Window/AdviceButton", "ui.autobattler.report.advice", { anchor: "bottom-center", pos: [0, 36], rect_size: [280, 88], image_ruid: R.ok, color: "#653122", enable: false });
  b.write(uiPath, { lint: true, strict: true, lint_verbose: true, bind: { mlua: "RootDesk/MyDesk/Replay/Presentation/CombatReportUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot",
    CloseButton: "ScreenRoot/SafeArea/Window/CloseButton",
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
