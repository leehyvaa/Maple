"use strict";
// League match settlement (LeagueMatchSettlementUI) and standings transition (LeagueStandingsTransitionUI):
// back/home use the square button with icon art like the other blue-sky screens (they were blank legacy
// dark squares), the reward-chest popup and its three chest cards move from the flat cream fill to the
// glossy window/content parts, and the score breakdown card is titled as a breakdown instead of
// reusing the reward-chest caption.
// Usage: node tools/msw/builders/patch_league_results_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };

function squareButtons(b, W) {
  const has = (p) => !!b.find(p);
  for (const [name, id, old] of [["DismissBackButton", "icon-back", ["BackArrow", "Icon"]], ["DismissHomeButton", "icon-home", ["House", "Roof"]]]) {
    const p = `${W}/${name}`;
    b.patchComponent(p, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
    for (const child of old) if (has(`${p}/${child}`)) b.patch(`${p}/${child}`, { enable: false });
    if (!has(`${p}/ThemeIcon`)) b.sprite(`${p}/ThemeIcon`, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });
  }
}

{
  const FILE = path.join(root, "ui", "LeagueMatchSettlementUI" + ".ui");
  const W = "ScreenRoot/Window", P = `${W}/RewardChestPopup/Panel`;
  const b = UIBuilder.read(FILE);
  squareButtons(b, W);
  b.patchComponent(P, S, { ImageRUID: { DataId: r["panel-window"] }, Type: 1, Color: white });
  for (let i = 1; i <= 3; i++) {
    const chest = `${P}/Chest${i}`;
    if (!b.find(chest)) continue;
    b.patchComponent(chest, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white });
    for (const t of ["AmountText", "StateText"]) b.patchComponent(`${chest}/${t}`, T, { FontColor: navy, OutlineWidth: 0 });
  }
  b.patchComponent(`${W}/PlayerSummary/BreakdownPanel/Title`, T, { Text: "ui.league.score_breakdown", IsLocalizationKey: true });
  b.write(FILE, { lint: true, strict: true });
}
{
  const FILE = path.join(root, "ui", "LeagueStandingsTransitionUI" + ".ui");
  const b = UIBuilder.read(FILE);
  squareButtons(b, "ScreenRoot/Window");
  b.write(FILE, { lint: true, strict: true });
}
console.log(JSON.stringify({ output: ["ui/LeagueMatchSettlementUI", "ui/LeagueStandingsTransitionUI"] }));
