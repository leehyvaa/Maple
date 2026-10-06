"use strict";
// Product home (HeadquartersUI), 2026-10-06: the published client draws its friends/menu buttons at 30..110 from
// the screen top (MakerSystemOverlayUI mirrors them) and they hung 8 units below the 102-unit top bar. The bar
// grows to 126 (UIViewportLayoutLogic.HomeHeaderHeight) and every header control moves to its new middle line
// (y -63). The body below gives up the same 24 units from its top edge:
// - LeaguePanel 800 -> 776 tall (bottom edge unchanged): column labels -74, rows start at -118 with a 52 pitch
//   (HeadquartersLeaguePresenterLogic.EnsureRows), the zone legend stays in the panel's top-right header;
// - FacilityPanel 640 -> 616 tall (bottom edge unchanged) and its shortcut rows step down to keep their gaps.
// Usage: node tools/msw/builders/patch_home_header_clearance.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const W = "ScreenRoot/Window", HOME = `${W}/ContentRoot/HOME`, L = `${HOME}/LeaguePanel`;
const TR = "MOD.Core.UITransformComponent";
const HEADER = 126, MID = -HEADER / 2;
const b = UIBuilder.read(FILE);

// patch() rebuilds the transform and resets UIScale/Scale to 1; keep each entity's authored scale.
function move(p, { x, y, w, h }) {
  const t = b.getComponent(p, TR);
  if (!t) throw new Error("missing " + p);
  const uiScale = { ...t.UIScale }, scale = { ...t.Scale };
  const pos = [x ?? t.anchoredPosition.x, y ?? t.anchoredPosition.y];
  const size = [w ?? t.RectSize.x, h ?? t.RectSize.y];
  b.patch(p, { pos, rect_size: size });
  b.patchComponent(p, TR, { UIScale: uiScale, Scale: scale });
}
const shiftY = (p, dy) => move(p, { y: b.getComponent(p, TR).anchoredPosition.y + dy });

// Several steps below are relative shifts, so the pass runs once.
if (b.getComponent(`${W}/HeaderBg`, TR).RectSize.y === HEADER) {
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", skipped: "already applied" }));
  process.exit(0);
}

// Top bar and its controls.
move(`${W}/HeaderBg`, { y: MID, h: HEADER });
for (const name of ["ExpeditionHeader", "ResourceChip", "MesoIcon", "ResourceHudText", "EnergyIcon", "EnergyHudText",
  "EnergyPurchaseButton", "DimensionCrystalIcon", "DimensionCrystalHudText", "CrystalHoverArea", "LiveOpsButton",
  "SettingsButton", "StateText"]) {
  const p = `${W}/${name}`;
  const t = b.getComponent(p, TR);
  // Controls authored one unit off the old middle line (-50 vs -51) keep that offset.
  move(p, { y: MID + (t.anchoredPosition.y + 51) });
}
move(`${HOME}/MailboxButton`, { y: MID });
shiftY(`${W}/CrystalTooltip`, MID + 51);

// League standings panel: same bottom edge, 24 shorter.
const leagueT = b.getComponent(L, TR);
move(L, { y: leagueT.anchoredPosition.y - 12, h: 776 });
// Title "원정대 리그 (브론즈)" carries the round progress in a muted <color> run.
b.patchComponent(L, "MOD.Core.TextGUIRendererComponent", { IsRichText: true });
for (const c of ["ColumnRank", "ColumnName", "ColumnPlayed", "ColumnPoints", "ColumnScore", "HeaderText"]) {
  move(`${L}/${c}`, { y: -74 });
}
move(`${L}/RowTemplate`, { y: -118, h: 50 });
move(`${L}/RowZoneTemplate`, { y: -118, h: 50 });
for (const c of ["RowNameTemplate", "RowPlayedTemplate", "RowPointsTemplate", "RowScoreTemplate"]) {
  move(`${L}/${c}`, { y: -120, h: 46 });
}
move(`${L}/RowEmblemTemplate`, { y: -126 });
require("./patch_home_league_zone_bands.cjs").positionLeagueZoneLegend(b);

// Facility shortcuts: same bottom edge, 24 shorter; rows step down so the header keeps its clearance.
const facilityT = b.getComponent(`${HOME}/FacilityPanel`, TR);
move(`${HOME}/FacilityPanel`, { y: facilityT.anchoredPosition.y - 12, h: 616 });
for (const p of [`${HOME}/AllianceButton`, `${HOME}/ChampionsButton`]) shiftY(p, -16);
for (const p of [`${HOME}/TransferMarketButton`, `${HOME}/OperationsButton`]) shiftY(p, -12);
for (const p of [`${W}/SupportButton`, `${W}/SkillShowcaseButton`, `${W}/SoundShowcaseButton`]) shiftY(p, -6);
for (const p of [`${W}/AdminButton`, `${W}/MiniGameTestButton`]) shiftY(p, -4);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/HeadquartersUI", header: HEADER }));
