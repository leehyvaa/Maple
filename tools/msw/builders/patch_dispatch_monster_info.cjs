"use strict";

// Dispatch dungeon preview: the monster drop popup gains an owned-skill icon row ("?" slot for a normal
// boss's random extra skill), hoverable drop rows and a shared info tooltip. Runtime:
// ExpeditionDispatchRosterViewSupportLogic + MonsterInfoTooltipPresenterLogic.
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { authorInfoTooltip, authorSkillSlot } = require("./lib/monster_info_tooltip_layout.cjs");
const { D } = require("./patch_dispatch_choice_touch.cjs");

const POPUP = `${D}/DropPopup`;
const LIST = { pos: [0, -105], rect_size: [438, 330] };
const LABEL_COLOR = { r: 0.12, g: 0.2, b: 0.35, a: 1 };

function applyDispatchMonsterInfo(b) {
  const label = (name, y) => {
    b.text(`${POPUP}/${name}`, "", { anchor: "middle-center", pos: [-150, y], rect_size: [130, 30], size: 20,
      color: LABEL_COLOR, bold: true, alignment: 3 });
    b.patchComponent(`${POPUP}/${name}`, "MOD.Core.TextGUIRendererComponent", { Font: "Maple" });
  };
  label("SkillsLabel", 190);
  b.empty(`${POPUP}/Skills`, { anchor: "middle-center", pos: [0, 140], rect_size: [438, 64] });
  for (let i = 1; i <= 6; i++) authorSkillSlot(b, `${POPUP}/Skills/Slot${i}`, [-175 + (i - 1) * 70, 0], 56);
  label("DropsLabel", 88);
  patchAuthoredLayout(b, `${POPUP}/List`, LIST);

  // Recycled rows become Buttons: ButtonStateChangeEvent(Hover/Normal) drives the item card and a Button
  // does not capture the scroll drag. A transparent raycast sprite gives the row its hit area.
  const row = `${POPUP}/List/ItemTemplate`;
  const icon = b.getComponent(`${row}/Icon`, "MOD.Core.SpriteGUIRendererComponent");
  const hit = structuredClone(icon);
  Object.assign(hit, { Color: { r: 1, g: 1, b: 1, a: 0 }, RaycastTarget: true, Type: 1 });
  b.upsertComponent(row, "MOD.Core.SpriteGUIRendererComponent", hit);
  b.upsertComponent(row, "MOD.Core.ButtonComponent", {
    "@type": "MOD.Core.ButtonComponent",
    Colors: { NormalColor: { r: 1, g: 1, b: 1, a: 1 }, HighlightedColor: { r: 0.96, g: 0.98, b: 1, a: 1 },
      PressedColor: { r: 0.78, g: 0.84, b: 0.94, a: 1 }, SelectedColor: { r: 1, g: 1, b: 1, a: 1 },
      DisabledColor: { r: 0.7, g: 0.73, b: 0.79, a: 0.75 }, ColorMultiplier: 1, FadeDuration: 0.1 },
    IgnoreMapLayerCheck: false,
    ImageRUIDs: { HighlightedSprite: null, PressedSprite: null, SelectedSprite: null, DisabledSprite: null },
    KeyCode: 0, OrderInLayer: 0, OverrideSorting: false, SortingLayer: "UI", Transition: 1, Enable: true,
  });

  authorInfoTooltip(b, `${D}/InfoTooltip`);
  return b;
}

module.exports = { applyDispatchMonsterInfo, POPUP, LIST };
if (require.main === module) {
  const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  applyDispatchMonsterInfo(b).write("ui/ExpeditionDispatchUI.ui", { lint: true, strict: true, lint_verbose: true });
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length }) + "\n");
}
