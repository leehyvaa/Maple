"use strict";
// Energy purchase popup blue-sky skin (2026-10-03). The popup was still the flat style: one rounded solid sprite
// tinted cream for the panel and summary, flat navy header and +/- squares, a flat yellow buy button. It now uses
// the volume parts of the other hub popups (combat report, rule codex): glossy window, soft blue header bar,
// glossy square steppers, light summary card, glossy secondary cancel and yellow accent buy with navy text.
// Includes icon-and-number exchange/summary rows with stable runtime bindings. Idempotent.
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
  applyEnergyPurchaseIcons(b);
  return b;
}

function applyEnergyPurchaseIcons(b) {
  const crystal = b.getComponent("ScreenRoot/Window/DimensionCrystalIcon", S).ImageRUID.DataId;
  const energy = b.getComponent(`${P}/EnergyIcon`, S).ImageRUID.DataId;
  b.patch(`${P}/Desc`, { enable: false });
  b.patch(`${P}/EnergyIcon`, { enable: false });
  const rate = `${P}/RateRow`;
  b.empty(rate, { pos: [0, 150], rect_size: [620, 72] });
  const icon = (p, ruid, pos, size) => {
    b.sprite(p, { image_ruid: ruid, sprite_type: 0, color: white, pos, rect_size: [size, size], raycast: false });
    b.patchComponent(p, S, { PreserveSprite: 1 });
  };
  const number = (p, x, width, size = 28, color = navy) => {
    b.text(p, "", { pos: [x, 0], rect_size: [width, 64], size, color, alignment: 4 });
    b.patchComponent(p, T, { Font: "Maple", AllowAutomaticTranslation: false, IsLocalizationKey: false });
  };
  icon(`${rate}/CrystalIcon`, crystal, [-160, 0], 52);
  number(`${rate}/CrystalAmount`, -105, 70);
  b.text(`${rate}/Arrow`, "→", { pos: [-15, 0], rect_size: [48, 64], size: 28, color: slate });
  b.patchComponent(`${rate}/Arrow`, T, { AllowAutomaticTranslation: false, IsLocalizationKey: false });
  icon(`${rate}/EnergyIcon`, energy, [65, 0], 52);
  number(`${rate}/EnergyAmount`, 127, 92);
  b.patch(`${P}/Summary/Energy`, { pos: [30, 26], rect_size: [310, 44] });
  icon(`${P}/Summary/EnergyIcon`, energy, [-160, 26], 38);
  b.patchComponent(`${P}/Summary/Energy`, T, { HorizontalAlignment: 1 });
  b.patch(`${P}/Summary/Cost`, { pos: [35, -26], rect_size: [540, 44] });
  b.patchComponent(`${P}/Summary/Cost`, T, { HorizontalAlignment: 1 });
  icon(`${P}/Summary/CrystalIcon`, crystal, [-260, -26], 36);
  for (const leaf of ["Energy", "Cost"]) b.patchComponent(`${P}/Summary/${leaf}`, T, { AllowAutomaticTranslation: false, IsLocalizationKey: false });
  return b;
}

const bindings = { DescText: `${P}/RateRow/CrystalAmount`, GainText: `${P}/RateRow/EnergyAmount` };
module.exports = { applyEnergyPurchaseBlueSky, applyEnergyPurchaseIcons, bindings };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyEnergyPurchaseBlueSky(b);
  b.write(FILE, { lint: true, strict: true, bind: {
    mlua: path.join(root, "RootDesk/MyDesk/Expedition/UI/HeadquartersEnergyPurchaseUILogic.mlua"), props: bindings,
  } });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", energyPurchase: true }));
}
