"use strict";

// Dispatch dungeon preview: the monster drop popup gains an owned-skill icon row ("?" slot for a normal
// boss's random extra skill), hoverable drop rows and a shared info tooltip. Runtime:
// ExpeditionDispatchRosterViewSupportLogic + MonsterInfoTooltipPresenterLogic.
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const { authorInfoTooltip, authorSkillSlot } = require("./lib/monster_info_tooltip_layout.cjs");
const { D } = require("./patch_dispatch_choice_touch.cjs");

const POPUP = `${D}/DropPopup`;
const LIST = { pos: [0, -88], rect_size: [466, 282] };
const LABEL_COLOR = { r: 0.12, g: 0.2, b: 0.35, a: 1 };

function alignDispatchMonsterInfo(b) {
  // One inset aligns headings, the first skill tile and the recycled drop icon.
  const T = "MOD.Core.TextGUIRendererComponent";
  patchAuthoredLayout(b, `${POPUP}/Title`, { pos: [0, 238], rect_size: [308, 40] });
  b.patchComponent(`${POPUP}/Title`, T, { HorizontalAlignment: 2, VerticalAlignment: 512,
    Padding: { left: 0, right: 0, top: 0, bottom: 0 }, BestFit: true, MinSize: 22, MaxSize: 28 });
  for (const [name, y] of [["SkillsLabel", 184], ["DropsLabel", 88]]) {
    patchAuthoredLayout(b, `${POPUP}/${name}`, { anchor: "middle-left", pivot: [0, 0.5],
      pos: [28, y], rect_size: [440, 30] });
    b.patchComponent(`${POPUP}/${name}`, T, { HorizontalAlignment: 1, VerticalAlignment: 512,
      Padding: { left: 0, right: 0, top: 0, bottom: 0 } });
  }
  patchAuthoredLayout(b, `${POPUP}/Skills`, { pos: [0, 134], rect_size: [464, 64] });
  for (let i = 1; i <= 6; i++) {
    const slot = `${POPUP}/Skills/Slot${i}`;
    patchAuthoredLayout(b, slot, { pos: [-204 + (i - 1) * 72, 0] });
    const sprite = b.getComponent(slot, 'MOD.Core.SpriteGUIRendererComponent');
    b.patchComponent(slot, 'MOD.Core.SpriteGUIRendererComponent', {Color:{...sprite.Color,a:1}});
  }
  patchAuthoredLayout(b, `${POPUP}/List`, { pos: [0, -104], rect_size: [464, 312] });
  patchAuthoredLayout(b, `${POPUP}/List/ItemTemplate/Icon`, { pos: [-208, 0] });
  patchAuthoredLayout(b, `${POPUP}/List/ItemTemplate/Name`, { anchor: "middle-left", pivot: [0, 0.5],
    pos: [56, 0], rect_size: [390, 48] });
  b.patchComponent(`${POPUP}/List/ItemTemplate/Name`, T, { HorizontalAlignment: 1,
    Padding: { left: 0, right: 0, top: 0, bottom: 0 } });
  return b;
}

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
  b.patch(POPUP,{rect_size:[520,570]});
  b.patch(`${POPUP}/Title`,{pos:[-22,238],rect_size:[396,40]});
  b.patch(`${POPUP}/Close`,{pos:[214,238],rect_size:[64,64]});
  b.patch(`${POPUP}/SkillsLabel`,{pos:[-166,184]});
  b.patch(`${POPUP}/Skills`,{pos:[0,134],rect_size:[466,64]});
  for(let i=1;i<=6;i++) {
    const slot=`${POPUP}/Skills/Slot${i}`;
    b.patch(slot,{pos:[-175+(i-1)*70,0]});
    b.upsertComponent(slot,'MOD.Core.UITouchReceiveComponent',{Enable:true});
    if(b.find(slot+'/TouchArea')) {
      // Match the visible slot; overlapping 88px receivers hide adjacent 56px skill targets.
      b.patch(slot+'/TouchArea',{rect_size:[56,56]});
      b.upsertComponent(slot+'/TouchArea','MOD.Core.UITouchReceiveComponent',{Enable:true});
    }
  }
  b.patch(row,{rect_size:[456,56]});
  b.patch(`${row}/Icon`,{pos:[-200,0],rect_size:[40,40]});
  b.patch(`${row}/Name`,{pos:[28,0],rect_size:[370,48]});
  b.patchComponent(`${row}/Name`,'MOD.Core.TextGUIRendererComponent',{FontSize:22});
  b.upsertComponent(row,'MOD.Core.UITouchReceiveComponent',{Enable:true});
  b.patchComponent(`${POPUP}/List`,'MOD.Core.ScrollLayoutGroupComponent',{CellSize:{x:456,y:56},Spacing:4});
  b.patchComponent(`${D}/InfoTooltip`,'MOD.Core.SpriteGUIRendererComponent',{RaycastTarget:true});
  b.upsertComponent(`${D}/InfoTooltip`,'MOD.Core.UITouchReceiveComponent',{Enable:true});
  return alignDispatchMonsterInfo(b);
}

module.exports = { applyDispatchMonsterInfo, alignDispatchMonsterInfo, POPUP, LIST };
if (require.main === module) {
  const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
  applyDispatchMonsterInfo(b).write("ui/ExpeditionDispatchUI.ui", { lint: true, strict: true, lint_verbose: true });
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length }) + "\n");
}
