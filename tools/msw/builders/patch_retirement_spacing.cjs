"use strict";
// Retirement panel spacing (SkillChoiceUI RETIREMENT mode, 2026-10-03 UI pass). The two-line guide sat against
// the window header and the five 88-high candidate rows left no room to lower it. The guide drops 20 and the
// rows keep the 88 touch minimum on a 92 pitch, ending 3 above the selected-skill line (80-high rows failed
// the audit_ui_qa touch target).
// SkillChoiceUI is a shared group: rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards so HubThemeCatalogLogic carries the new geometry.
// Usage: node tools/msw/builders/patch_retirement_spacing.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "SkillChoiceUI" + ".ui");
const R = "ScreenRoot/Window/Retirement";
const b = UIBuilder.read(FILE);
const keepScale = (p, edit) => {
  const t = b.getComponent(`/ui/SkillChoiceUI/${p}`, "MOD.Core.UITransformComponent");
  const ui = { ...t.UIScale }, scale = { ...t.Scale };
  b.patch(p, edit);
  b.patchComponent(p, "MOD.Core.UITransformComponent", { UIScale: ui, Scale: scale });
};
keepScale(`${R}/Guide`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 278], rect_size: [1200, 78] });
const rows = [192, 100, 8, -84, -176];
for (let i = 0; i < 10; i++) {
  keepScale(`${R}/Candidate${i + 1}`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [i < 5 ? -304 : 304, rows[i % 5]], rect_size: [582, 88] });
}
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillChoiceUI", guideY: 278, rowPitch: 92 }));
