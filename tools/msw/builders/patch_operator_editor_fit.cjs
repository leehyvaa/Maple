"use strict";
// Operations editor fit (2026-10-20). The editor had grown to 748 tall inside a 626-tall Content panel and spilled
// 61px past its top and bottom edges on the event/notice/flag/mail tabs. Content now uses the window height left
// below the category bar (top 240, bottom -480) and the editor fits inside it with a 12px inset.
// Editor rows keep their spacing and move up by LIFT; positions are absolute, so reruns are idempotent.
// Usage: node tools/msw/builders/patch_operator_editor_fit.cjs
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const W = "ScreenRoot/SafeArea/Window";
const CONTENT = W + "/Content", EDITOR = CONTENT + "/Editor";
const CONTENT_POS = [128, -120], CONTENT_SIZE = [1450, 720];
const EDITOR_SIZE = [1050, 696], LIFT = 38;
// Pre-fit editor-local y of each row (BodyText top 297 .. apply button bottom -374 = 671px of content).
const BASE_Y = {
  BodyText: 261, KeyInput: 191, Label0: 191, ValueInput: 132, Label1: 132, Field2: 73, Label2: 73,
  Field3: 14, Label3: 14, Field4: -45, Label4: -45, Field5: -104, Label5: -104, Field6: -238, Label6: -238,
  Toggle: -104, TemplateSummary: -74, ApplyButton: -330, DeleteButton: -330,
};

function editorY(baseY) {
  // Editor-local y after the fit; the global mail compose rows use the same lift.
  return baseY + LIFT;
}

function applyOperatorEditorFit(b) {
  const T = "MOD.Core.UITransformComponent";
  b.patch(CONTENT, { pos: CONTENT_POS, rect_size: CONTENT_SIZE });
  // List column: 12px inset at the top; the "new" button below it stays inside Content's bottom edge.
  b.patch(CONTENT + "/Grid", { pos: [-535, 49], rect_size: [328, 598] });
  b.patch(W + "/New", { pos: [-407, -422] });
  b.patch(EDITOR, { pos: [190, 0], rect_size: EDITOR_SIZE });
  for (const [name, y] of Object.entries(BASE_Y)) {
    const x = b.getComponent(EDITOR + "/" + name, T).anchoredPosition.x;
    b.patch(EDITOR + "/" + name, { pos: [x, editorY(y)] });
  }
  return b;
}

module.exports = { applyOperatorEditorFit, editorY, EDITOR_SIZE };
if (require.main === module) {
  const target = process.argv[2] || "ui/OperationsAdminUI" + String.fromCharCode(46) + "ui";
  const b = UIBuilder.read(target);
  applyOperatorEditorFit(b);
  b.write(target);
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length }) + "\n");
}
