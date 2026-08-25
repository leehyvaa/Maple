const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const OUTPUT = "ui/RewardSummaryUI.ui";
// defaultShow=true: this is a concrete screen UIGroup (like every other screen .ui),
// not a runtime-populated container such as PopupGroup/ToastGroup. With DefaultShow=false
// the engine never presents the group, so ScreenRoot.Enable = true has no visible effect
// and the reward popup opens "successfully" while the screen stays blank.
const b = UIBuilder.read("ui/RewardSummaryUI.ui");

function text(path, value, options = {}) {
  b.text(path, value, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", BestFit: true, MinSize: Math.max(18, (options.size || 26) - 6),
    MaxSize: options.size || 26, Overflow: 1,
  });
}
function button(path, value, options = {}) {
  b.button(path, value, { color: "#173D67", bg_color: "#FFFFFF", ...options });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 22,
    MaxSize: options.font_size || 28, Overflow: 1,
  });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", { anchor: "stretch", color: "#071321", alpha: 0.72, raycast: true });
b.panel("ScreenRoot/Window", { rect_size: [760, 720], color: "#F5E8C8", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "Reward Summary", {
  anchor: "top-center", pos: [0, -58], rect_size: [650, 64], size: 38, bold: true, color: "#244F78",
});
text("ScreenRoot/Window/Subtitle", "Committed rewards from this action", {
  anchor: "top-center", pos: [0, -120], rect_size: [650, 50], size: 25, color: "#52738D",
});
b.panel("ScreenRoot/Window/ScrollViewport", {
  anchor: "top-center", pos: [0, -190], pivot: [0.5, 1], rect_size: [650, 360],
  color: "#FFF9E9", alpha: 0.92, raycast: true,
});
b.upsertComponent("/ui/RewardSummaryUI/ScreenRoot/Window/ScrollViewport", "MOD.Core.MaskComponent", {
  "@type": "MOD.Core.MaskComponent", ShowMaskGraphic: true, Enable: true,
});
b.empty("ScreenRoot/Window/ScrollViewport/Content", {
  anchor: "stretch", rect_size: [620, 340],
});
const rewardContent = "/ui/RewardSummaryUI/ScreenRoot/Window/ScrollViewport/Content";
if (b.getComponent(rewardContent, "MOD.Core.ScrollLayoutGroupComponent")) {
  b.removeComponent(rewardContent, "MOD.Core.ScrollLayoutGroupComponent");
}
b.upsertComponent(rewardContent, "script.RecycleScrollView", {
  ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1,
});
b.panel("ScreenRoot/Window/ScrollViewport/Content/ItemTemplate", {
  rect_size: [590, 76], color: "#E8F3FA", alpha: 1, raycast: false, enable: false,
});
b.sprite("ScreenRoot/Window/ScrollViewport/Content/ItemTemplate/Icon", {
  anchor: "middle-left", pos: [22, 0], pivot: [0, 0.5], rect_size: [52, 52],
  image_ruid: "", sprite_type: 0, alpha: 0, raycast: false, enable: false,
});
text("ScreenRoot/Window/ScrollViewport/Content/ItemTemplate/Label", "", {
  anchor: "middle-left", pos: [92, 0], pivot: [0, 0.5], rect_size: [286, 52], size: 27, bold: true, color: "#244F78",
});
text("ScreenRoot/Window/ScrollViewport/Content/ItemTemplate/Quantity", "", {
  anchor: "middle-right", pos: [-28, 0], pivot: [1, 0.5], rect_size: [130, 52], size: 30, bold: true, color: "#3A7A42",
});
text("ScreenRoot/Window/EmptyText", "No immediate rewards", {
  pos: [0, -22], rect_size: [600, 80], size: 27, color: "#52738D", enable: false,
});
button("ScreenRoot/Window/CombatReportButton", "Combat Analysis", {
  anchor: "bottom-center", pos: [-170, 52], rect_size: [300, 96], font_size: 27,
  enable: false,
});
button("ScreenRoot/Window/ConfirmButton", "Confirm", {
  anchor: "bottom-center", pos: [170, 52], rect_size: [300, 96], font_size: 29,
});

b.write(OUTPUT, {
  lint: true, strict: true, lint_verbose: true,
  bind: { mlua: "RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot",
    TitleText: "ScreenRoot/Window/Title",
    SubtitleText: "ScreenRoot/Window/Subtitle",
    RewardRecyclerEntity: "ScreenRoot/Window/ScrollViewport/Content",
    EmptyText: "ScreenRoot/Window/EmptyText",
    CombatReportButton: "ScreenRoot/Window/CombatReportButton",
    ConfirmButton: "ScreenRoot/Window/ConfirmButton",
  }},
});
console.log(JSON.stringify({ output: OUTPUT, entities: b.listEntities().length, groupOrder: 55 }));
