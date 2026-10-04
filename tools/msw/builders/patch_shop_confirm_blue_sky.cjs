"use strict";
// Shop purchase confirm blue-sky skin (2026-10-03). Same flat style as the energy purchase popup: one rounded
// solid sprite tinted cream/navy/yellow for the panel, header, icon frame, cost box, steppers and buttons. It now
// uses the hub popup volume parts (see patch_energy_purchase_blue_sky.cjs). Geometry, texts and ShopUILogic
// bindings are unchanged; only sprites and ink colours move to the light theme. Idempotent.
// Usage: node tools/msw/builders/patch_shop_confirm_blue_sky.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");

const FILE = path.join(root, "ui", "ShopUI" + ".ui");
const P = "ScreenRoot/ConfirmPopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };

function applyShopConfirmBlueSky(b) {
  const skin = (p, art, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: r[art] }, Type: type, Color: white });
  const ink = (p, color) => b.patchComponent(p, T, { FontColor: color, OutlineWidth: 0 });
  skin(P, "panel-window");
  skin(`${P}/HeaderBackground`, "header-window-soft-blue");
  ink(`${P}/Name`, white);
  skin(`${P}/IconFrame`, "panel-content");
  ink(`${P}/Desc`, slate);
  ink(`${P}/Owned`, navy);
  // The steppers were authored without a label and ShopUILogic never writes one; they showed as blank squares.
  for (const [n, glyph] of [["Minus", "-"], ["Plus", "+"]]) {
    skin(`${P}/QuantityRow/${n}`, "button-square", 0);
    b.patchComponent(`${P}/QuantityRow/${n}`, T, { Text: glyph, FontColor: white, FontSize: 40, OutlineWidth: 0,
      HorizontalAlignment: 2, VerticalAlignment: 512, BestFit: false });
  }
  ink(`${P}/QuantityRow/Count`, navy);
  skin(`${P}/CostRows`, "panel-content");
  for (const n of ["Price", "PayBalance", "Prompt"]) ink(`${P}/${n}`, navy);
  // The card's bevel is ~40 wide; the 24 inset left the cost lines on the border, so they start 44 inside it.
  layout(b, `${P}/Price`, { anchor: "top-left", pivot: [0, 1], pos: [76, -316], rect_size: [516, 44] });
  layout(b, `${P}/PayBalance`, { anchor: "top-left", pivot: [0, 1], pos: [76, -366], rect_size: [820, 44] });
  skin(`${P}/NoButton`, "button-secondary-safe");
  ink(`${P}/NoButton`, white);
  skin(`${P}/YesButton`, "button-accent-safe");
  ink(`${P}/YesButton`, navy);
  return b;
}

module.exports = { applyShopConfirmBlueSky };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyShopConfirmBlueSky(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ShopUI", confirmPopup: true }));
}
