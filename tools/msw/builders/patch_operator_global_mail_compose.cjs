"use strict";
// Hand-written global mail (2026-10-19). Adds the title/body/attachment fields and the existing/new-account
// checkboxes to the operations editor's MAIL tab. GlobalMailComposeUILogic owns the draft and these controls;
// OperationsAdminUILogic.ApplyMailMode switches them against the catalog-template view.
// Campaign end (2026-10-21): EndNewButton ("신규 지급 종료") sits on the apply button's place, which a selected
// campaign hides; OperationsAdminUILogic.SetEndNewVisible shows it for an active campaign only.
// Layout (editor-local, center origin): the title takes the template-id row (hidden while writing by hand),
// the body/attachment/audience rows sit between TemplatePicker and the apply button. Rows are written in the
// pre-fit coordinates and lifted with the rest of the editor by patch_operator_editor_fit.editorY.
// Idempotent: an existing compose tree only gets its layout, so entity ids survive reruns.
// Usage: node tools/msw/builders/patch_operator_global_mail_compose.cjs
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { editorY, EDITOR_SIZE } = require("./patch_operator_editor_fit.cjs");

const EDITOR = "ScreenRoot/SafeArea/Window/Content/Editor";
const ROOT = EDITOR + "/MailCompose";
const T = "MOD.Core.TextGUIRendererComponent";
// Same art as the editor's existing inputs, checkbox and blue action buttons.
const INPUT_ART = "f58fab7d5f6f405ea7616f322b3043aa", MARK_ART = "2860136c06ab075439721c027de365af",
  BUTTON_ART = "9d7402423b994eb9b8bc2112b2ded4f9";
const INK = "#253F64";
const LABEL_X = -372, FIELD_X = 126, FIELD_W = 678;
// Every touch target is 88 tall; the three lower rows keep 10px gaps down to the apply button.
const ROWS = { title: editorY(132), message: editorY(-42), attach: editorY(-136), audience: editorY(-232), picker: editorY(51),
  apply: editorY(-330) }, TOUCH = 88;

function label(b, path, y) {
  b.text(path, "", { pos: [LABEL_X, y], rect_size: [252, 48], size: 23, color: INK, alignment: 3, overflow: 1 });
  b.patchComponent(path, T, { Font: "Maple", IsRichText: false });
}

function input(b, path, y, height, limit, lineType, fontSize, vertical) {
  b.textInput(path, { pos: [FIELD_X, y], rect_size: [FIELD_W, height], image_ruid: INPUT_ART, bg_color: "#FFFFFF",
    color: INK, font_size: fontSize, char_limit: limit, line_type: lineType, sprite_type: 0 });
  b.patchComponent(path, T, { Font: "Maple", IsRichText: false, Overflow: 1, HorizontalAlignment: 1,
    VerticalAlignment: vertical, Padding: { left: 16, right: 16, top: vertical === 256 ? 10 : 0, bottom: 0 } });
}

function actionButton(b, path, x, y, width, height) {
  b.button(path, "", { pos: [x, y], rect_size: [width, height], image_ruid: BUTTON_ART, bg_color: "#FFFFFF", sprite_type: 1,
    font_size: 21, color: "#FFFFFF" });
  b.patchComponent(path, T, { Font: "Maple", IsRichText: false });
  // Short row buttons get a transparent 88px hit area (rows are spaced so hit areas never overlap).
  if (height < TOUCH) b.sprite(path + "/TouchArea", { pos: [0, 0], rect_size: [width, TOUCH], image_ruid: MARK_ART, color: "#FFFFFF",
    alpha: 0, sprite_type: 1, raycast: true });
}

function checkbox(b, path, x) {
  // CrystalGrade/Paid structure: transparent button, white box with a dark mark, label, 88px transparent touch area.
  b.button(path, "", { pos: [x, ROWS.audience], rect_size: [220, 58], image_ruid: MARK_ART, bg_color: "#FFFFFF", alpha: 0, sprite_type: 1 });
  b.sprite(path + "/Box", { pos: [-80, 0], rect_size: [40, 40], image_ruid: INPUT_ART, color: "#FFFFFF", sprite_type: 0, raycast: false });
  b.sprite(path + "/Box/Mark", { pos: [0, 0], rect_size: [24, 24], image_ruid: MARK_ART, color: INK, sprite_type: 1, raycast: false, enable: false });
  b.text(path + "/Label", "", { pos: [30, 0], rect_size: [140, 58], size: 23, color: INK, alignment: 3 });
  b.patchComponent(path + "/Label", T, { Font: "Maple", IsRichText: false });
  b.sprite(path + "/TouchArea", { pos: [0, 0], rect_size: [220, TOUCH], image_ruid: MARK_ART, color: "#FFFFFF", alpha: 0, sprite_type: 1, raycast: true });
}

function layout(b) {
  // TemplatePicker shares its row with the "write by hand" button that returns from a chosen template.
  for (const path of [ROOT, ROOT + "/Custom", ROOT + "/Audience"]) b.patch(path, { pos: [0, 0], rect_size: EDITOR_SIZE });
  b.patch(EDITOR + "/TemplatePicker", { pos: [17, ROWS.picker], rect_size: [460, 88] });
  b.patch(ROOT + "/WriteCustom", { pos: [365, ROWS.picker], rect_size: [200, 88] });
  b.patch(ROOT + "/Custom/TitleLabel", { pos: [LABEL_X, ROWS.title], rect_size: [252, 48] });
  b.patch(ROOT + "/Custom/TitleInput", { pos: [FIELD_X, ROWS.title], rect_size: [FIELD_W, 50] });
  b.patch(ROOT + "/Custom/MessageLabel", { pos: [LABEL_X, ROWS.message], rect_size: [252, 48] });
  b.patch(ROOT + "/Custom/MessageInput", { pos: [FIELD_X, ROWS.message], rect_size: [FIELD_W, 80] });
  b.patch(ROOT + "/Custom/AttachLabel", { pos: [LABEL_X, ROWS.attach], rect_size: [252, 48] });
  b.patch(ROOT + "/Custom/AttachSummary", { pos: [-2, ROWS.attach], rect_size: [414, 64] });
  b.patch(ROOT + "/Custom/AddItem", { pos: [285, ROWS.attach], rect_size: [140, 64] });
  b.patch(ROOT + "/Custom/ClearItems", { pos: [412, ROWS.attach], rect_size: [106, 64] });
  for (const name of ["Custom/AddItem", "Custom/ClearItems"]) {
    const width = b.getComponent(ROOT + "/" + name, "MOD.Core.UITransformComponent").RectSize.x;
    b.patch(ROOT + "/" + name + "/TouchArea", { pos: [0, 0], rect_size: [width, TOUCH] });
  }
  b.patch(ROOT + "/Audience/Title", { pos: [LABEL_X, ROWS.audience], rect_size: [252, 48] });
  b.patch(ROOT + "/Audience/Existing", { pos: [40, ROWS.audience], rect_size: [220, 58] });
  b.patch(ROOT + "/Audience/New", { pos: [300, ROWS.audience], rect_size: [220, 58] });
  for (const name of ["Existing", "New"]) b.patch(ROOT + "/Audience/" + name + "/TouchArea", { pos: [0, 0], rect_size: [220, TOUCH] });
  b.patch(EDITOR + "/EndNewButton", { pos: [167, ROWS.apply], rect_size: [450, TOUCH] });
}

function endNewButton(b) {
  // Outside MailCompose: that tree is hidden while a sent campaign is selected, which is when this button is used.
  if (b.find(EDITOR + "/EndNewButton")) return;
  actionButton(b, EDITOR + "/EndNewButton", 167, ROWS.apply, 450, TOUCH);
  b.patchComponent(EDITOR + "/EndNewButton", T, { FontSize: 23 });
  b.patch(EDITOR + "/EndNewButton", { enable: false });
}

function applyGlobalMailCompose(b) {
  endNewButton(b);
  if (b.find(ROOT + "/Audience/New/TouchArea")) { layout(b); return b; }
  if (b.find(ROOT)) b.remove(ROOT);
  // Full-size containers keep children in editor coordinates; disabled until the MAIL tab shows them.
  b.empty(ROOT, { pos: [0, 0], rect_size: EDITOR_SIZE, enable: false });
  b.empty(ROOT + "/Custom", { pos: [0, 0], rect_size: EDITOR_SIZE });
  label(b, ROOT + "/Custom/TitleLabel", ROWS.title);
  input(b, ROOT + "/Custom/TitleInput", ROWS.title, 50, 50, 0, 25, 512);
  label(b, ROOT + "/Custom/MessageLabel", ROWS.message);
  // Multi-line body: Enter inserts a line break (InputLineType.MultiLineNewline).
  input(b, ROOT + "/Custom/MessageInput", ROWS.message, 80, 400, 2, 21, 256);
  label(b, ROOT + "/Custom/AttachLabel", ROWS.attach);
  b.text(ROOT + "/Custom/AttachSummary", "", { pos: [-2, ROWS.attach], rect_size: [414, 64], size: 20, color: INK, alignment: 3, overflow: 1 });
  b.patchComponent(ROOT + "/Custom/AttachSummary", T, { Font: "Maple", IsRichText: false });
  actionButton(b, ROOT + "/Custom/AddItem", 285, ROWS.attach, 140, 64);
  actionButton(b, ROOT + "/Custom/ClearItems", 412, ROWS.attach, 106, 64);
  b.empty(ROOT + "/Audience", { pos: [0, 0], rect_size: EDITOR_SIZE });
  label(b, ROOT + "/Audience/Title", ROWS.audience);
  checkbox(b, ROOT + "/Audience/Existing", 40);
  checkbox(b, ROOT + "/Audience/New", 300);
  actionButton(b, ROOT + "/WriteCustom", 365, ROWS.picker, 200, 88);
  layout(b);
  return b;
}

module.exports = { applyGlobalMailCompose };
if (require.main === module) {
  const target = process.argv[2] || "ui/OperationsAdminUI" + String.fromCharCode(46) + "ui";
  const b = UIBuilder.read(target);
  applyGlobalMailCompose(b);
  b.write(target);
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length }) + "\n");
}
