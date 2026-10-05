"use strict";
// Settings "화면 움직임 줄이기" toggle touch area (2026-10-03). The 240x64 button sits in the 1.19x settings
// window, so its effective height was ~74 (audit_ui_qa TOUCH_TARGET). It takes the same transparent TouchArea
// child as AccountCodeSelectButton (patch_touch_hit_area.cjs pattern): the visible button is unchanged and the
// hit area reaches 88. Idempotent.
// Usage: node tools/msw/builders/patch_settings_motion_touch.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { hitAreaSize } = require("./patch_touch_hit_area.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const BUTTON = "SettingsRoot/Window/Content/ReducedMotionButton";

function applySettingsMotionTouch(b) {
  const [w, h] = hitAreaSize(b, `/ui/HeadquartersUI/${BUTTON}`);
  const area = `${BUTTON}/TouchArea`;
  if (!b.find(area)) b.sprite(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h], alpha: 0, raycast: true });
  else b.patch(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h] });
  return b;
}

module.exports = { applySettingsMotionTouch };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applySettingsMotionTouch(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", settingsMotionTouch: true }));
}
