"use strict";
// Account code copy chip (2026-10-05). MSW exposes no clipboard API, so the chip over the Code cell opens a
// single-line input already holding the ProfileCode; OperatorWorkspaceUILogic focuses it for Ctrl+C. The chip is a
// child of RowTemplate so the five runtime clones (EnsureGridRows) inherit it, and its click does not reach the row
// button that opens account detail. Idempotent. Usage: node tools/msw/builders/patch_operator_code_copy.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { hitAreaSize } = require("./patch_touch_hit_area.cjs");

const ROW = "ScreenRoot/SafeArea/Window/PageHost/GridPage/RowTemplate";
const CHIP = ROW + "/CodeCopy";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", B = "MOD.Core.ButtonComponent";
const I = "MOD.Core.TextGUIRendererInputComponent";
// Row sprite shared with the search input; ui_nine_slice_policy draws it whole-image (Type 0) off the row itself.
// The Code cell sits at x -581, 178 wide; the chip is 8 wider so the cell text cannot peek past its rounded ends.
const ROW_ART = "f58fab7d5f6f405ea7616f322b3043aa";
const CELL_X = -581, CHIP_SIZE = [186, 56];
const INK = { r: 0.15, g: 0.25, b: 0.39, a: 1 };
const rgba = (r, g, bl, a = 1) => ({ r, g, b: bl, a });

function applyOperatorCodeCopy(b) {
  // Entity ids must survive reruns (operations_admin_builder idempotency); an existing chip only gets its layout.
  if (b.find(CHIP + "/Field")) {
    b.patch(CHIP, { pos: [CELL_X, 0], rect_size: CHIP_SIZE });
    b.patch(CHIP + "/TouchArea", { pos: [0, 0], rect_size: hitAreaSize(b, CHIP) });
    b.patch(CHIP + "/Label", { pos: [-24, 0], rect_size: [124, 48] });
    b.patch(CHIP + "/Badge", { pos: [66, 0], rect_size: [44, 48] });
    b.patch(CHIP + "/Field", { pos: [0, 0], rect_size: CHIP_SIZE });
    return b;
  }
  for (const p of [CHIP + "/Badge", CHIP + "/Label", CHIP + "/TouchArea", CHIP]) if (b.find(p)) b.remove(p);
  b.button(CHIP, "", { pos: [CELL_X, 0], rect_size: CHIP_SIZE, image_ruid: ROW_ART, bg_color: "#DCEBFB", enable: false });
  b.upsertComponent(CHIP, B, { "@type": B, Enable: true, Transition: 1, KeyCode: 0,
    Colors: { NormalColor: rgba(1, 1, 1), HighlightedColor: rgba(0.88, 0.93, 1),
      PressedColor: rgba(0.74, 0.83, 0.96), SelectedColor: rgba(1, 1, 1),
      DisabledColor: rgba(0.7, 0.73, 0.79, 0.75), ColorMultiplier: 1, FadeDuration: 0.1 } });
  b.patchComponent(CHIP, T, { Text: "", Enable: false });
  // Invisible 88-tall hit area (same pattern as the category tabs); clicks bubble to the chip's ButtonComponent.
  b.sprite(CHIP + "/TouchArea", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: hitAreaSize(b, CHIP),
    alpha: 0, raycast: true });

  b.text(CHIP + "/Label", "", { pos: [-24, 0], rect_size: [124, 48], size: 22, color: "#26405F", bold: true,
    alignment: 4, bestfit: true, min_size: 16, max_size: 22 });
  b.patchComponent(CHIP + "/Label", T, { Font: "Maple", Overflow: 1, IsRichText: false, IsLocalizationKey: false });
  b.text(CHIP + "/Badge", "", { pos: [66, 0], rect_size: [44, 48], size: 15, color: "#3E7BC8", bold: true,
    alignment: 4, bestfit: true, min_size: 12, max_size: 15 });
  b.patchComponent(CHIP + "/Badge", T, { Font: "Maple", IsLocalizationKey: false });

  // Shown only while copying; covers the chip so the selected text is the only code on screen.
  b.textInput(CHIP + "/Field", { pos: [0, 0], rect_size: CHIP_SIZE, font_size: 22, placeholder: "", char_limit: 32,
    image_ruid: ROW_ART, bg_color: "#FFFFFF", enable: false });
  b.patchComponent(CHIP + "/Field", I, { Text: "", AutoClear: false, LineType: 0 });
  b.patchComponent(CHIP + "/Field", T, { Font: "Maple", FontSize: 22, FontStyle: 1, IsLocalizationKey: false, FontColor: INK });
  return b;
}

module.exports = { applyOperatorCodeCopy };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "OperationsAdminUI" + ".ui");
  const b = UIBuilder.read(file);
  applyOperatorCodeCopy(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/OperationsAdminUI", codeCopy: true }));
}
