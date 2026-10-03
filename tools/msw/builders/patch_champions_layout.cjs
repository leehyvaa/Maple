"use strict";
// Season championship screen layout (playtest 2026-10-02: "챔피언십 버튼 위치 이상").
// The CHAMPIONS root was a stretch box with 694/349 offsets, i.e. a 484x100 strip in the middle of the
// 1872x798 content area, so the top-anchored title/body landed mid-screen and the 3x3 roster grid
// (rows 64 apart, 88 high) overlapped the strategy buttons. The root now fills the content area and the
// screen reads top to bottom:
//   status text (navy, 6 lines) -> league tabs + "대회 현황" -> roster panel | strategy panel -> actions.
// Horizontal values are authored before the large-screen widening (~1.26x on PC), like the other hub screens.
// HeadquartersUILogic.GetChampionsRosterButtons clones Roster1Button into the same 3x3 grid at runtime.
// Usage: node tools/msw/builders/patch_champions_layout.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { orderedChildren } = require("./lib/ui_display_order.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const P = "ScreenRoot/Window/ContentRoot/CHAMPIONS";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const unit = { x: 1, y: 1, z: 1 };

const b = UIBuilder.read(FILE);

function place(p, pos, size, anchor = "middle-center") {
  b.patch(p, { anchor, pivot: [0.5, 0.5], pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}

function text(p, size, color, { bold = false, h = 2 } = {}) {
  b.patchComponent(p, T, { FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: h,
    VerticalAlignment: 512, BestFit: true, MinSize: Math.min(16, size), MaxSize: size, OutlineWidth: 0 });
}

function button(p, pos, size, art, fontSize, color) {
  place(p, pos, size);
  b.patchComponent(p, S, { ImageRUID: { DataId: r[art] }, Type: 1, Color: white });
  text(p, fontSize, color, { bold: true });
}

// Fill the content area. The engine rebuilds stretch offsets from RectSize on load ((parent - size) / 2),
// so RectSize must equal the authored ContentRoot size, not just zero offsets.
const content = b.getComponent(`/ui/HeadquartersUI/${P.split("/").slice(0, -1).join("/")}`, U);
b.patchComponent(P, U, { OffsetMin: { x: 0, y: 0 }, OffsetMax: { x: 0, y: 0 },
  RectSize: { x: content.RectSize.x, y: content.RectSize.y } });

// The hub header already names the screen; the status text takes the top band in navy.
b.patch(`${P}/Title`, { enable: false });
// 2026-10-03: the shared 798-tall ContentRoot frame stopped 162 units above the screen bottom. Like the run
// history (patch_run_history_fill_height.cjs) the section draws its own 952-tall panel whose top meets the
// 102-tall header (ContentRoot sits 21 above centre), and the text, panels and actions spread into it.
if (!b.find(`${P}/ThemePanel`)) b.sprite(`${P}/ThemePanel`, { image_ruid: r["panel-content"], sprite_type: 1, color: "#FFFFFF", pos: [0, -61], rect_size: [1488, 952], raycast: false });
place(`${P}/ThemePanel`, [0, -61], [1488, 952]);
b.patchComponent(`${P}/ThemePanel`, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white, RaycastTarget: false });
place(`${P}/Body`, [0, -110], [1400, 230], "top-center");
text(`${P}/Body`, 24, navy);

// League tabs on the left, competition status on the right.
button(`${P}/MajorLeagueButton`, [-590, 120], [210, 88], "button-secondary-safe", 24, white);
button(`${P}/MinorLeagueButton`, [-370, 120], [210, 88], "button-secondary-safe", 24, white);
button(`${P}/ChampionsRefreshButton`, [590, 120], [210, 88], "button-secondary-safe", 24, white);

// Two panels with a heading line each.
const panels = [["RosterPanel", -370], ["StrategyPanel", 370]];
for (const [name, x] of panels) {
  const p = `${P}/${name}`;
  if (!b.find(p)) b.sprite(p, { image_ruid: r["panel-content"], sprite_type: 1, color: "#FFFFFF", pos: [x, -125], rect_size: [700, 400], raycast: false });
  place(p, [x, -125], [700, 400]);
  b.patchComponent(p, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white, RaycastTarget: false });
}
for (const [name, x, copy] of [["RosterHeading", -370, "출전 명단 · 1~3번이 이번 라운드에 출전"], ["StrategyHeading", 370, "전략 선택"]]) {
  const p = `${P}/${name}`;
  if (!b.find(p)) b.text(p, copy, { pos: [x, 41], rect_size: [640, 40] });
  place(p, [x, 41], [640, 40]);
  text(p, 22, slate, { bold: true });
}

// 3x3 grids (88-tall touch targets, 110 apart; headings sit 4 higher to clear the first row): roster slot 1 (template for the runtime clones) on the left, strategies on the right.
const cols = [-220, 0, 220], rows = [-30, -140, -250];
button(`${P}/Roster1Button`, [-370 + cols[0], rows[0]], [200, 88], "button-secondary-safe", 22, white);
const strategy = [
  ["StrategyBossButton", "StrategyMonsterHuntButton", "StrategyTreasureButton"],
  ["StrategyBalanceButton", "StrategyPartyHuntButton", "StrategyFarmToggleButton"],
  ["StrategyHuntTokenButton", "StrategyAvoidTokenButton", "StrategyCooperateTokenButton"],
];
strategy.forEach((row, ri) => row.forEach((name, ci) =>
  button(`${P}/${name}`, [370 + cols[ci], rows[ri]], [200, 88], "button-secondary-safe", 22, white)));

// Actions: submit the 9-player roster, queue for a match, submit this round's plan.
button(`${P}/RegisterSeasonButton`, [-300, -420], [260, 88], "button-accent-safe", 24, navy);
button(`${P}/JoinChampionsQueueButton`, [0, -420], [260, 88], "button-primary-safe", 24, white);
button(`${P}/SubmitChampionsRoundButton`, [300, -420], [260, 88], "button-primary-safe", 24, white);

// Window-level home square beside the back button on hub sections: blank dark legacy square -> volume home icon.
const home = "ScreenRoot/Window/DismissHomeButton";
b.patchComponent(home, S, { ImageRUID: { DataId: r["button-square"] }, Type: 0, Color: white });
for (const child of ["House", "Roof"]) if (b.find(`${home}/${child}`)) b.patch(`${home}/${child}`, { enable: false });
if (!b.find(`${home}/ThemeIcon`)) b.sprite(`${home}/ThemeIcon`, { image_ruid: r["icon-home"], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });

// Panels draw first so every control stays above them.
const order = ["ThemePanel", "RosterPanel", "StrategyPanel", "Title", "Body", "RosterHeading", "StrategyHeading"];
const rest = orderedChildren(b, `/ui/HeadquartersUI/${P}`).filter(n => !order.includes(n));
[...order, ...rest].forEach((name, i) => b.patch(`${P}/${name}`, { display_order: i }));

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/HeadquartersUI.ui" }));
