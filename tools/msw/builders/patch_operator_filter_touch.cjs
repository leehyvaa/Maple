"use strict";
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const FILTER = "ScreenRoot/SafeArea/Window/PageHost/GridPage/FilterEditor";
const BUTTONS = ["OpGte", "OpLte", "OpBetween", "Apply", "ChooseField", "Clear"];
function applyOperatorFilterTouch(b) {
  patchAuthoredLayout(b, FILTER, { rect_size: [1400, 332] });
  for (const [i, name] of BUTTONS.slice(0, 4).entries()) {
    patchAuthoredLayout(b, `${FILTER}/${name}`, { pos: [116 + i * 146, 0], rect_size: [130, 88] });
  }
  for (const name of ["Field", "Value", "ChooseField", "Clear"]) {
    const p = `${FILTER}/${name}`, t = b.getComponent(p, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(b, p, { pos: [t.anchoredPosition.x, ["ChooseField", "Clear"].includes(name) ? -104 : 0], rect_size: [t.RectSize.x, 88] });
  }
  for (const name of ["FieldLabel", "ValueLabel"]) {
    const p = `${FILTER}/${name}`, t = b.getComponent(p, "MOD.Core.UITransformComponent");
    patchAuthoredLayout(b, p, { pos: [t.anchoredPosition.x, 78] });
  }
  return b;
}
module.exports = { applyOperatorFilterTouch, FILTER, BUTTONS };
if (require.main === module) applyOperatorFilterTouch(UIBuilder.read("ui/OperationsAdminUI.ui")).write("ui/OperationsAdminUI.ui");
