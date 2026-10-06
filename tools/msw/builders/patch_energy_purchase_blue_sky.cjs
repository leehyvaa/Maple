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
const TICKET = r["icon-ticket"];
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
  // The slice-safe card: plain panel-content shows side nubs once 9-sliced to the summary width.
  skin(`${P}/Summary`, "panel-content-safe");
  ink(`${P}/Summary/Energy`, navy);
  ink(`${P}/Summary/Cost`, slate);
  skin(`${P}/CancelButton`, "button-secondary-safe");
  ink(`${P}/CancelButton`, white);
  skin(`${P}/ConfirmButton`, "button-accent-safe");
  ink(`${P}/ConfirmButton`, navy);
  applyEnergyPurchaseIcons(b);
  return b;
}

// The same popup also confirms a league pass recharge (2026-10-07). Nothing inside it moves at runtime: moving
// transforms while the popup was hidden still showed the old positions for a frame after it was enabled, so each
// mode owns fixed, pre-centred content and HeadquartersEnergyPurchaseUILogic only toggles which set is enabled.
// Shared: Header, Status, Cancel/Confirm. Energy: RateRow, QuantityRow, Summary. League: LeagueContent/*.
// Numbers hug their icon (left aligned) so a longer value grows rightwards without shifting any icon; both summary
// cards use the same icon column and text edge. Rows share one vertical rhythm; buttons keep a 26px bottom margin.
function applyEnergyPurchaseIcons(b) {
  const crystal = b.getComponent("ScreenRoot/Window/DimensionCrystalIcon", S).ImageRUID.DataId;
  const energy = b.getComponent(`${P}/EnergyIcon`, S).ImageRUID.DataId;
  b.patch(`${P}/Desc`, { enable: false });
  b.patch(`${P}/EnergyIcon`, { enable: false });
  // Earlier shared-row variant: drop the ticket icons and remaining line that lived inside the energy rows.
  for (const stale of ["RateRow/TicketIcon", "Summary/TicketIcon", "QuantityRow/Remaining"]) {
    if (b.find(`${P}/${stale}`)) b.remove(`${P}/${stale}`);
  }
  const icon = (p, ruid, pos, size) => {
    b.sprite(p, { image_ruid: ruid, sprite_type: 0, color: white, pos, rect_size: [size, size], raycast: false });
    b.patchComponent(p, S, { PreserveSprite: 1 });
  };
  // Left-aligned number whose rect starts `left` px from the row centre.
  const number = (p, left, y, width, size = 28, color = navy) => {
    b.text(p, "", { pos: [left + width / 2, y], rect_size: [width, y === 0 ? 64 : 44], size, color, alignment: 3 });
    b.patchComponent(p, T, { Font: "Maple", HorizontalAlignment: 1, AllowAutomaticTranslation: false, IsLocalizationKey: false });
  };
  const arrow = (p, x) => {
    b.text(p, "→", { pos: [x, 0], rect_size: [36, 64], size: 28, color: slate });
    b.patchComponent(p, T, { AllowAutomaticTranslation: false, IsLocalizationKey: false });
  };
  // Exchange row, centred for its fixed per-bundle values (energy 1 -> 100, league 1~3 -> 5).
  const rate = `${P}/RateRow`;
  b.empty(rate, { pos: [0, 146], rect_size: [620, 72] });
  icon(`${rate}/CrystalIcon`, crystal, [-104, 0], 52);
  number(`${rate}/CrystalAmount`, -68, 0, 40);
  arrow(`${rate}/Arrow`, -18.5);
  icon(`${rate}/EnergyIcon`, energy, [44, 0], 52);
  number(`${rate}/EnergyAmount`, 80, 0, 100);
  b.patch(`${P}/QuantityRow`, { pos: [0, 46] });
  // Summary card: icon column at -116.5, text from -88.5, the block centred for "1개 사용 (보유 1000)".
  const summary = (card, firstIcon, firstText, costIcon, costText) => {
    icon(`${card}/${firstIcon}`, firstIcon === "TicketIcon" ? TICKET : energy, [-116.5, 26], 38);
    number(`${card}/${firstText}`, -88.5, 26, 380);
    b.patchComponent(`${card}/${firstText}`, T, { FontStyle: 1 });
    icon(`${card}/${costIcon}`, crystal, [-116.5, -26], 38);
    number(`${card}/${costText}`, -88.5, -26, 380, 26, slate);
  };
  b.patch(`${P}/Summary`, { pos: [0, -74], rect_size: [640, 116] });
  summary(`${P}/Summary`, "EnergyIcon", "Energy", "CrystalIcon", "Cost");
  const league = `${P}/LeagueContent`;
  b.empty(league, { pos: [0, 0], rect_size: [760, 600] });
  b.empty(`${league}/RateRow`, { pos: [0, 146], rect_size: [620, 72] });
  icon(`${league}/RateRow/CrystalIcon`, crystal, [-85, 0], 52);
  number(`${league}/RateRow/CrystalAmount`, -49, 0, 30);
  arrow(`${league}/RateRow/Arrow`, 0);
  icon(`${league}/RateRow/TicketIcon`, TICKET, [61, 0], 52);
  number(`${league}/RateRow/TicketAmount`, 97, 0, 60);
  b.text(`${league}/Remaining`, "", { pos: [0, 46], rect_size: [560, 56], size: 26, color: slate, alignment: 4 });
  b.patchComponent(`${league}/Remaining`, T, { Font: "Maple", AllowAutomaticTranslation: false, IsLocalizationKey: false });
  b.sprite(`${league}/Summary`, { image_ruid: r["panel-content-safe"], sprite_type: 1, color: white, pos: [0, -74], rect_size: [640, 116] });
  summary(`${league}/Summary`, "TicketIcon", "Tickets", "CrystalIcon", "Cost");
  b.patch(league, { enable: false });
  b.patch(`${P}/Status`, { pos: [0, -160] });
  b.patch(`${P}/CancelButton`, { pos: [-150, -230] });
  b.patch(`${P}/ConfirmButton`, { pos: [150, -230] });
  return b;
}

const bindings = {
  DescText: `${P}/RateRow/CrystalAmount`, GainText: `${P}/RateRow/EnergyAmount`,
  EnergyRateRow: `${P}/RateRow`, QuantityRow: `${P}/QuantityRow`, EnergySummary: `${P}/Summary`,
  LeagueRoot: `${P}/LeagueContent`,
  LeagueCostText: `${P}/LeagueContent/RateRow/CrystalAmount`, LeagueGainText: `${P}/LeagueContent/RateRow/TicketAmount`,
  RemainingText: `${P}/LeagueContent/Remaining`,
  LeagueTicketsText: `${P}/LeagueContent/Summary/Tickets`, LeagueCostSummaryText: `${P}/LeagueContent/Summary/Cost`,
};
module.exports = { applyEnergyPurchaseBlueSky, applyEnergyPurchaseIcons, bindings };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyEnergyPurchaseBlueSky(b);
  b.write(FILE, { lint: true, strict: true, bind: {
    mlua: path.join(root, "RootDesk/MyDesk/Expedition/UI/HeadquartersEnergyPurchaseUILogic.mlua"), props: bindings,
  } });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", energyPurchase: true }));
}
