"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { applyOperatorLongText, TARGETS } = require("../../builders/patch_operator_long_text.cjs");
const TEXT = "MOD.Core.TextGUIRendererComponent";
test("operator long text preserves content geometry and readable fitting bounds", () => {
  const builder = UIBuilder.read("ui/OperationsAdminUI.ui");
  for (const path of TARGETS) builder.patchComponent(path, TEXT, { BestFit: false, MinSize: 10, MaxSize: 16, FontSize: 25 });
  const expected = structuredClone(builder.build());
  applyOperatorLongText(builder);
  for (const path of TARGETS) {
    const row = expected.ContentProto.Entities.find(e => e.path === "/ui/OperationsAdminUI/" + path);
    const text = row.jsonString["@components"].find(c => c["@type"] === TEXT);
    Object.assign(text, { BestFit: true, MinSize: 18, MaxSize: 25, Overflow: 1, SizeFit: false });
  }
  assert.deepEqual(builder.build(), expected);
  applyOperatorLongText(builder);
  assert.deepEqual(builder.build(), expected);
});
