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
  const grid = 'ScreenRoot/SafeArea/Window/PageHost/GridPage';
  for (const name of ['Code', 'Name', 'Level', 'Gold', 'Crystal', 'Token', 'Members', 'State']) {
    builder.patchComponent(grid + '/Head' + name, TEXT, {
      FontSize: 20, BestFit: true, MinSize: 16, MaxSize: 20, SizeFit: false, Overflow: 1,
    });
    // RowTemplate is cloned at runtime; older full-row layouts are also supported by the authoring chain.
    for (const row of ['RowTemplate', 'Row1', 'Row2', 'Row3', 'Row4', 'Row5']) {
      const path = grid + '/' + row + '/' + name;
      if (builder.find(path)) builder.patchComponent(path, TEXT, {
        FontSize: 22, BestFit: true, MinSize: 16, MaxSize: 22, SizeFit: false, Overflow: 1,
      });
    }
  }
  return builder;
}
module.exports = { applyOperatorLongText, TARGETS };
if (require.main === module) {
  applyOperatorLongText(UIBuilder.read("ui/OperationsAdminUI.ui")).write("ui/OperationsAdminUI.ui");
}
