"use strict";
// UI tour toolbar: one 88-tall row of five buttons — previous screen group, previous page,
// next page, next screen group, back to operations. The group jumps (UITourUILogic.MoveGroup)
// make the ~150 preview pages reachable in a few presses. New buttons copy the existing
// Previous button's art and text style so the toolbar stays on the blue-soft theme; labels come
// from LocalizedUIBindingData (ui.ops.tour.previous_group / next_group).
// Usage: node tools/msw/builders/patch_ui_tour_toolbar.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "UITourUI" + ".ui");
const TB = "ScreenRoot/Toolbar";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const b = UIBuilder.read(FILE);
const abs = (p) => `/ui/UITourUI/${p}`;

const sprite = b.getComponent(abs(`${TB}/Previous`), S);
const text = b.getComponent(abs(`${TB}/Previous`), T);
// Group jumps carry STATIC locale keys (text = key, IsLocalizationKey) per the UI localization contract.
const row = [["PreviousGroup", "ui.ops.tour.previous_group", 180], ["Previous", null, 332], ["Next", null, 484], ["NextGroup", "ui.ops.tour.next_group", 636], ["Close", null, 788]];
for (const [name, key, x] of row) {
  const p = `${TB}/${name}`;
  if (!b.find(p)) b.button(p, key, { pos: [x, 18], rect_size: [140, 88], font_size: 24 });
  if (key) b.patchComponent(p, T, { Text: key, IsLocalizationKey: true, AllowAutomaticTranslation: true });
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [x, 18], rect_size: [140, 88] });
  b.patchComponent(p, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  b.patchComponent(p, S, { ImageRUID: sprite.ImageRUID, Type: sprite.Type, Color: sprite.Color });
  b.patchComponent(p, T, { Font: text.Font, FontColor: text.FontColor, FontStyle: text.FontStyle, OutlineWidth: text.OutlineWidth,
    FontSize: 24, MaxSize: 24, MinSize: 16, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/UITourUI", buttons: row.map(r => r[0]) }));
