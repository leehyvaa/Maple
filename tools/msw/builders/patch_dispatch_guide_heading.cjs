"use strict";
// Dungeon step guide line (2026-10-03). The guide sat on panel-row-ivory, which the nine-slice policy keeps as
// whole-image art (Simple) because slicing it showed seams; stretched to the 930x44 band it read as a flat cream
// bar with squashed ends, the only non-volume surface on the screen. Like the other panel headings
// ("장비 선택", "출전 대원 3명 선택") it is now plain bold navy text on the panel. Idempotent.
// Usage: node tools/msw/builders/patch_dispatch_guide_heading.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionDispatchUI" + ".ui");
const GUIDE = "ScreenRoot/Window/Content/DungeonStep/Guide";

function applyDispatchGuideHeading(b) {
  b.patchComponent(GUIDE, "MOD.Core.SpriteGUIRendererComponent", { Enable: false, RaycastTarget: false });
  b.patchComponent(GUIDE, "MOD.Core.TextGUIRendererComponent", {
    FontColor: { r: 0.12, g: 0.2, b: 0.35, a: 1 }, FontStyle: 1, OutlineWidth: 0 });
  return b;
}

module.exports = { applyDispatchGuideHeading };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyDispatchGuideHeading(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI", guideHeading: true }));
}
