"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const W = "ScreenRoot/Window";
const S = `${W}/ScoutFocusPanel`;
const D = `${W}/FacilityDialog/Panel`;
const T = "MOD.Core.TextGUIRendererComponent";
function fitLabel(b, path) {
  const text = b.getComponent(path, T);
  b.patchComponent(path, T, { BestFit: true, MinSize: 20,
    MaxSize: Math.max(20, text.FontSize), Overflow: 1, SizeFit: false });
}
function applyClinicActionTouch(b) {
  for (let i = 1; i <= 5; i++) {
    for (const [name, x] of [["Action", -64], ["Cancel", 64]]) {
      patchAuthoredLayout(b, `${W}/Clinic/Slot${i}/${name}`, { pos: [x, -132], rect_size: [112, 88] });
    }
  }
  return b;
}
function applyFacilityActionTouch(b) {
  applyClinicActionTouch(b);
  // The state renderer shows only one action at a time, centred within the slot.
  for (let i = 1; i <= 3; i++) {
    for (const name of ["ActionButton", "InstantButton"]) {
      const path = `${S}/Slot${i}/${name}`;
      patchAuthoredLayout(b, path, { pos: [0, -117], rect_size: [300, 88] });
      fitLabel(b, path);
    }
  }
  patchAuthoredLayout(b, `${S}/Preference`, { pos: [-400, -308], rect_size: [460, 88] });
  patchAuthoredLayout(b, `${S}/Upgrade`, { pos: [505, -308], rect_size: [250, 88] });
  patchAuthoredLayout(b, `${S}/MessageText`, { pos: [105, -308], rect_size: [510, 88] });
  fitLabel(b, `${S}/MessageText`);
  // Preserve the full virtual roster viewport; give the dialog footer its own vertical band.
  patchAuthoredLayout(b, D, { rect_size: [1100, 820] });
  patchAuthoredLayout(b, `${D}/Title`, { pos: [0, 346], rect_size: [850, 58] });
  patchAuthoredLayout(b, `${D}/Close`, { pos: [486, 346], rect_size: [88, 88] });
  patchAuthoredLayout(b, `${D}/Summary`, { pos: [0, -267] });
  patchAuthoredLayout(b, `${D}/Cancel`, { pos: [-270, -350], rect_size: [370, 88] });
  patchAuthoredLayout(b, `${D}/Confirm`, { pos: [270, -350], rect_size: [370, 88] });
  return b;
}
module.exports = { applyFacilityActionTouch, applyClinicActionTouch, W, S, D };
if (require.main === module) applyFacilityActionTouch(UIBuilder.read("ui/FacilityManagementUI.ui")).write("ui/FacilityManagementUI.ui");
