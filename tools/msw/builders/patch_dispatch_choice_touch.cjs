"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const C = "ScreenRoot/Window/Content", D = `${C}/DungeonStep`, M = `${C}/MembersStep`;
const GRADES = ["LowerButton", "IntermediateButton", "UpperButton", "HighestButton", "MutationButton"];
const TOOLS = ["RecommendButton", "Preset1", "Preset2", "Preset3", "SavePreset"];
function applyDispatchChoiceTouch(b) {
  const topY = b.getComponent(`${D}/Dungeon1Button`, 'MOD.Core.UITransformComponent').anchoredPosition.y;
  for (let i = 0; i < 5; i++) {
    for (const name of [GRADES[i], `Dungeon${i + 1}Button`]) {
      const p = `${D}/${name}`, t = b.getComponent(p, "MOD.Core.UITransformComponent");
      const scale = Math.abs(t.UIScale?.y ?? 1);
      if (!Number.isFinite(scale) || scale <= 0) throw new Error(`Invalid touch scale: ${p}`);
      patchAuthoredLayout(b, p, { pos: [t.anchoredPosition.x, topY - i * 104], rect_size: [t.RectSize.x, 88 / scale] });
    }
  }
  for (const name of TOOLS) patchAuthoredLayout(b, `${M}/Toolbar/${name}`, { rect_size: [168, 88] });
  const popup = `${D}/DropPopup`;
  patchAuthoredLayout(b, `${popup}/Close`, { pos: [214, 238], rect_size: [88, 88] });
  patchAuthoredLayout(b, `${popup}/Title`, { pos: [0, 238], rect_size: [308, 40] });
  const text = b.getComponent(`${popup}/Title`, "MOD.Core.TextGUIRendererComponent");
  b.patchComponent(`${popup}/Title`, "MOD.Core.TextGUIRendererComponent", {
    BestFit: true, MinSize: 20, MaxSize: Math.max(20, text.FontSize), Overflow: 1, SizeFit: false,
  });
  // Leaves room above the list for the owned-skill row (patch_dispatch_monster_info.cjs).
  patchAuthoredLayout(b, `${popup}/List`, { pos: [0, -105], rect_size: [438, 330] });
  if (b.find(`${popup}/SkillsLabel`)) require("./patch_dispatch_monster_info.cjs").alignDispatchMonsterInfo(b);
  // Text/content selection layout has its own producer; touch repair preserves it.
  return b;
}
module.exports = { applyDispatchChoiceTouch, C, D, M, GRADES, TOOLS };
if (require.main === module) applyDispatchChoiceTouch(UIBuilder.read("ui/ExpeditionDispatchUI.ui")).write("ui/ExpeditionDispatchUI.ui");
