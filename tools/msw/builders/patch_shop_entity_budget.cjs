"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function trimGradeFrame(builder, frame) {
  // One saturated grade band keeps the grade cue; the other eleven bands only
  // approximate a vertical gradient and are not addressed by runtime code.
  for (let index = 2; index <= 12; index += 1) {
    const path = `${frame}/Shade${index}`;
    if (builder.find(path)) builder.remove(path);
  }
}

function apply(builder) {
  for (let index = 1; index <= 6; index += 1) {
    trimGradeFrame(builder, `ScreenRoot/Window/ProductCard${index}/IconFrame/GradeFrame`);
  }
  trimGradeFrame(builder, "ScreenRoot/ConfirmPopup/Panel/IconFrame/GradeFrame");
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ShopUI.ui");
  apply(builder);
  builder.write("ui/ShopUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
