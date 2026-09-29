"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const TEXT = "MOD.Core.TextGUIRendererComponent";
const TARGETS = [
  "ScreenRoot/SafeArea/Window/Content/Editor/BodyText",
  "ScreenRoot/SafeArea/Window/ConfirmPopup/Message",
];
function applyOperatorLongText(builder) {
  for (const path of TARGETS) {
    const text = builder.getComponent(path, TEXT);
    builder.patchComponent(path, TEXT, {
      BestFit: true, MinSize: Math.max(18, text.MinSize),
      MaxSize: Math.max(text.FontSize, text.MaxSize, text.MinSize),
      Overflow: 1, SizeFit: false,
    });
  }
  return builder;
}
module.exports = { applyOperatorLongText, TARGETS };
if (require.main === module) {
  applyOperatorLongText(UIBuilder.read("ui/OperationsAdminUI.ui")).write("ui/OperationsAdminUI.ui");
}
