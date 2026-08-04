const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const OUTPUT = "ui/RewardSummaryUI.ui";
// defaultShow=true: this is a concrete screen UIGroup (like every other screen .ui),
// not a runtime-populated container such as PopupGroup/ToastGroup. With DefaultShow=false
// the engine never presents the group, so ScreenRoot.Enable = true has no visible effect
// and the reward popup opens "successfully" while the screen stays blank.
const b = new UIBuilder("RewardSummaryUI", 55, true);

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
b.addComponent("ScreenRoot/Window/ScrollViewport", "MOD.Core.MaskComponent", {
  "@type": "MOD.Core.MaskComponent", ShowMaskGraphic: true, Enable: true,
});
b.empty("ScreenRoot/Window/ScrollViewport/Content", {
  anchor: "stretch", rect_size: [620, 340],
});
b.addComponent("ScreenRoot/Window/ScrollViewport/Content", "MOD.Core.ScrollLayoutGroupComponent", {
  "@type": "MOD.Core.ScrollLayoutGroupComponent",
  CellSize: { x: 590, y: 76 }, ChildAlignment: 0, Constraint: 0, ConstraintCount: 1,
  GridChildAlignment: 0, GridSpacing: { x: 0, y: 0 }, HorizontalScrollBarDirection: 0,
  IgnoreMapLayerCheck: false, OrderInLayer: 0, OverrideSorting: false,
  Padding: { left: 12, right: 24, top: 12, bottom: 12 }, ReverseArrangement: false,
  ScrollBarBackgroundColor: { r: 0.2, g: 0.12, b: 0.07, a: 0.45 },
  ScrollBarBgImageRUID: { DataId: "" }, ScrollBarHandleColor: { r: 0.3, g: 0.55, b: 0.75, a: 1 },
  ScrollBarHandleImageRUID: { DataId: "" }, ScrollBarThickness: 12, ScrollBarVisible: 1,
  SortingLayer: "UI", Spacing: 10, StartAxis: 0, StartCorner: 0, Type: 1,
  UseScroll: true, VerticalScrollBarDirection: 3, Enable: true,
});
b.panel("ScreenRoot/Window/ScrollViewport/Content/RowTemplate", {
  rect_size: [590, 76], color: "#E8F3FA", alpha: 1, raycast: false, enable: false,
});
b.sprite("ScreenRoot/Window/ScrollViewport/Content/RowTemplate/Icon", {
  anchor: "middle-left", pos: [22, 0], pivot: [0, 0.5], rect_size: [52, 52],
  image_ruid: "", sprite_type: 0, alpha: 0, raycast: false, enable: false,
});
text("ScreenRoot/Window/ScrollViewport/Content/RowTemplate/Label", "", {
  anchor: "middle-left", pos: [92, 0], pivot: [0, 0.5], rect_size: [286, 52], size: 27, bold: true, color: "#244F78",
});
text("ScreenRoot/Window/ScrollViewport/Content/RowTemplate/Quantity", "", {
  anchor: "middle-right", pos: [-28, 0], pivot: [1, 0.5], rect_size: [130, 52], size: 30, bold: true, color: "#3A7A42",
});
text("ScreenRoot/Window/EmptyText", "No immediate rewards", {
  pos: [0, -22], rect_size: [600, 80], size: 27, color: "#52738D", enable: false,
});
button("ScreenRoot/Window/ConfirmButton", "Confirm", {
  anchor: "bottom-center", pos: [0, 52], rect_size: [320, 96], font_size: 29,
});

b.write(OUTPUT, {
  lint: true, strict: true, lint_verbose: true,
  bind: { mlua: "RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot",
    TitleText: "ScreenRoot/Window/Title",
    SubtitleText: "ScreenRoot/Window/Subtitle",
    ScrollLayout: "ScreenRoot/Window/ScrollViewport/Content",
    RowTemplate: "ScreenRoot/Window/ScrollViewport/Content/RowTemplate",
    EmptyText: "ScreenRoot/Window/EmptyText",
    ConfirmButton: "ScreenRoot/Window/ConfirmButton",
  }},
});
console.log(JSON.stringify({ output: OUTPUT, entities: b.listEntities().length, groupOrder: 55 }));
