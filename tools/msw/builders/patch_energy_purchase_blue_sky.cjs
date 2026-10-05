"use strict";
// Energy purchase popup blue-sky skin (2026-10-03). The popup was still the flat style: one rounded solid sprite
// tinted cream for the panel and summary, flat navy header and +/- squares, a flat yellow buy button. It now uses
// the volume parts of the other hub popups (combat report, rule codex): glossy window, soft blue header bar,
// glossy square steppers, light summary card, glossy secondary cancel and yellow accent buy with navy text.
// Geometry, texts and HeadquartersEnergyPurchaseUILogic bindings are unchanged. Idempotent.
// Usage: node tools/msw/builders/patch_energy_purchase_blue_sky.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const P = "ScreenRoot/EnergyPurchasePopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };

function applyEnergyPurchaseBlueSky(b) {
  const skin = (p, art, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: r[art] }, Type: type, Color: white });
  const ink = (p, color, extra = {}) => b.patchComponent(p, T, { FontColor: color, OutlineWidth: 0, ...extra });
  skin(P, "panel-window");
  skin(`${P}/Header`, "header-window-soft-blue");
  ink(`${P}/Header/Title`, white);
  ink(`${P}/Desc`, slate);
  for (const n of ["Minus", "Plus"]) { skin(`${P}/QuantityRow/${n}`, "button-square", 0); ink(`${P}/QuantityRow/${n}`, white); }
  ink(`${P}/QuantityRow/Count`, navy);
  skin(`${P}/Summary`, "panel-content");
  ink(`${P}/Summary/Energy`, navy);
  ink(`${P}/Summary/Cost`, slate);
  skin(`${P}/CancelButton`, "button-secondary-safe");
  ink(`${P}/CancelButton`, white);
  skin(`${P}/ConfirmButton`, "button-accent-safe");
  ink(`${P}/ConfirmButton`, navy);
  return b;
}

module.exports = { applyEnergyPurchaseBlueSky };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyEnergyPurchaseBlueSky(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", energyPurchase: true }));
}
