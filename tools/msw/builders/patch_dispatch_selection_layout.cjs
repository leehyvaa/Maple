"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: patch } = require("./lib/patch_authored_layout.cjs");
const D = "ScreenRoot/Window/Content/DungeonStep";
const X = "MOD.Core.UITransformComponent", T = "MOD.Core.TextGUIRendererComponent";

function apply(b) {
  // A dedicated band above Content keeps the guide clear of the 88-high first row.
  patch(b, `${D}/Guide`, { anchor: "top-center", pivot: [0.5, 1], pos: [-235, 54], rect_size: [930, 44] });
  for (let i = 1; i <= 5; i++) {
    const p = `${D}/Dungeon${i}Button`, t = b.getComponent(p, X);
    const sx = Math.abs(t.UIScale.x), sy = Math.abs(t.UIScale.y);
    const width = t.RectSize.x * sx;
    for (const [name, anchor, x, w, alignment] of [
      ["DungeonName", "middle-left", 18, width - 300, 3],
      ["DungeonSummary", "middle-right", -18, 248, 5],
    ]) {
      b.text(`${p}/${name}`, "", { anchor, pivot: [anchor === "middle-left" ? 0 : 1, 0.5],
        pos: [x / sx, 0], rect_size: [w / sx, 72 / sy], size: 25 / sy,
        min_size: 22 / sy, max_size: 25 / sy, bestfit: true, overflow: 1, alignment, color: "#FFFFFF" });
      b.patchComponent(`${p}/${name}`, T, { Font: "Maple", FontStyle: 1, RaycastTarget: false });
    }
    b.patchComponent(p, T, { Text: "", HorizontalAlignment: 2, VerticalAlignment: 512,
      Padding: { left: 0, right: 0, top: 0, bottom: 0 } });
    if (b.find(`${p}/ThemeLeaf`)) b.patch(`${p}/ThemeLeaf`, { enable: false });
  }
  const info = `${D}/DungeonInfo`;
  patch(b, `${info}/Boss`, { pos: [0, 195], rect_size: [180, 112] });
  patch(b, `${info}/BossName`, { pos: [0, 107], rect_size: [420, 28] });
  for (let i = 1; i <= 12; i++) patch(b, `${info}/Monster${i}`, {
    pos: [-156 + ((i - 1) % 4) * 104, 62 - Math.floor((i - 1) / 4) * 58], rect_size: [84, 52],
  });
  for(const name of ['Boss',...Array.from({length:12},(_,i)=>'Monster'+(i+1))]) {
    b.patchComponent(`${info}/${name}`,'MOD.Core.SpriteGUIRendererComponent',{Type:0,PreserveSprite:1});
  }
  patch(b, `${info}/Description`, { pos: [0, -148], rect_size: [414, 108] });
  b.patchComponent(`${info}/Description`, T, { BestFit: true, MinSize: 18, MaxSize: 22, Overflow: 1 });
  patch(b, `${info}/EditDifficultyButton`, { anchor: "bottom-center", pivot: [0.5, 0],
    pos: [0, 8], rect_size: [300, 88] });
  return b;
}
module.exports = { apply };
if (require.main === module) apply(UIBuilder.read("ui/ExpeditionDispatchUI.ui")).write("ui/ExpeditionDispatchUI.ui");
