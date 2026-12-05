"use strict";
// League duel entry popup (2026-10-23): the small S popup the home league button opens in duel seasons.
// LeagueEntryUI/DuelPopup next to ScreenRoot: dim, 760x600 content panel, title, opponent row (mark · VS ·
// name · rank line), one info line, the pass block (보유 진행권 / 소모) in the cost-confirm chip style, the close X
// and one 대전 시작 CTA. Runtime copy: LeagueDuelEntryPopupUILogic.Render. Re-running gives the same result.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const assets = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");

const root = path.resolve(__dirname, "../../..");
const file = path.join(root, "ui/LeagueEntryUI" + ".ui");
const skins = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", C = "MOD.Core.CanvasGroupComponent";
const NAVY = "#1F3359", MUTED = "#4C628A";
const P = "DuelPopup", W = `${P}/Panel`;
const b = UIBuilder.read(file);

function label(p, opts) {
  // Runtime-filled Maple label; the logic owns the copy, so it is never a localization key.
  b.text(p, "", { anchor: "middle-center", pos: opts.pos, rect_size: opts.size, size: opts.fs, color: opts.color || NAVY,
    alignment: opts.align ?? 4, bestfit: true, min_size: Math.round(opts.fs * 0.7), max_size: opts.fs });
  b.patchComponent(p, T, { Font: "Maple", FontStyle: opts.bold ? 1 : 0, OutlineWidth: 0, IsLocalizationKey: false,
    AllowAutomaticTranslation: false });
  b.patch(p, { localize: false });
}
function icon(p, ruid, size, pos) {
  b.sprite(p, { anchor: "middle-center", pos, rect_size: size, image_ruid: ruid, color: "#FFFFFF", sprite_type: 0, raycast: false });
  b.patchComponent(p, S, { Type: 0, PreserveSprite: 1, RaycastTarget: false });
}

const enable = b.find(P) ? b.find(P).jsonString.enable : false;
b.empty(P, { anchor: "stretch", rect_size: [1920, 1080], enable });
// The dim swallows taps outside the panel; the dismiss catalog turns a tap on it into the X (like other S popups).
b.button(`${P}/Dim`, "", { anchor: "middle-center", pos: [0, 0], rect_size: [7680, 4320], bg_color: "#000000" });
b.patchComponent(`${P}/Dim`, S, { ImageRUID: { DataId: "" }, Color: { r: 0, g: 0, b: 0, a: 0.55 }, RaycastTarget: true });
b.setComponentEnabled(`${P}/Dim`, T, false);

b.panel(W, { anchor: "middle-center", pos: [0, 0], rect_size: [760, 600], image_ruid: skins["panel-content"], color: "#FFFFFF", raycast: true });
if (b.getComponent(W, C)) b.patchComponent(W, C, { GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
else b.addComponent(W, C, { GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });

label(`${W}/Title`, { pos: [0, 236], size: [560, 60], fs: 32, bold: true });
// Opponent row: mark, VS badge, name and the rank/points line, on an inset row so it reads as one card.
b.sprite(`${W}/Opponent`, { anchor: "middle-center", pos: [0, 112], rect_size: [640, 150], image_ruid: skins["panel-row-safe"],
  color: "#FFFFFF", sprite_type: 1, raycast: false });
label(`${W}/Opponent/Versus`, { pos: [-252, 0], size: [96, 60], fs: 40, bold: true, color: "#D2553A" });
icon(`${W}/Opponent/Emblem`, skins["icon-trophy"], [104, 104], [-138, 0]);
label(`${W}/Opponent/Name`, { pos: [104, 24], size: [380, 54], fs: 34, bold: true, align: 3 });
label(`${W}/Opponent/Detail`, { pos: [104, -30], size: [380, 40], fs: 24, bold: true, align: 3, color: MUTED });
label(`${W}/Info`, { pos: [0, 2], size: [640, 48], fs: 24, bold: true, color: MUTED });
// The pass block, same chip rows as the cost-confirm popups: icon, bold label, amount on the right.
for (const [name, y] of [["Balance", -62], ["Cost", -138]]) {
  const r = `${W}/${name}`;
  b.sprite(r, { anchor: "middle-center", pos: [0, y], rect_size: [600, 64], image_ruid: skins["panel-row-safe"], color: "#FFFFFF",
    sprite_type: 1, raycast: false });
  b.sprite(`${r}/Icon`, { anchor: "middle-left", pos: [22, 0], rect_size: [44, 44], image_ruid: skins["icon-ticket"], color: "#FFFFFF",
    sprite_type: 0, raycast: false });
  b.patchComponent(`${r}/Icon`, S, { PreserveSprite: 0, RaycastTarget: false });
  b.text(`${r}/Label`, "", { anchor: "middle-left", pos: [80, 0], rect_size: [300, 44], size: 26, color: NAVY, alignment: 3,
    bestfit: true, min_size: 18, max_size: 26 });
  b.text(`${r}/Amount`, "", { anchor: "middle-right", pos: [-24, 0], rect_size: [200, 44], size: 28, color: NAVY, alignment: 5,
    bestfit: true, min_size: 20, max_size: 28 });
  for (const child of ["Label", "Amount"]) {
    b.patchComponent(`${r}/${child}`, T, { Font: "Maple", FontStyle: 1, OutlineWidth: 0, IsLocalizationKey: false, AllowAutomaticTranslation: false });
    b.patch(`${r}/${child}`, { localize: false });
  }
}
b.button(`${W}/Start`, "", { anchor: "middle-center", pos: [0, -236], rect_size: [320, 88], font_size: 30,
  image_ruid: skins["button-accent-safe"], bg_color: "#FFFFFF", color: NAVY });
b.patchComponent(`${W}/Start`, S, { ImageRUID: { DataId: skins["button-accent-safe"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
b.patchComponent(`${W}/Start`, T, { Font: "Maple", FontStyle: 1, BestFit: true, MaxSize: 30, MinSize: 20, OutlineWidth: 0, IsLocalizationKey: false });
b.patch(`${W}/Start`, { localize: false });
// The close X matches the S cost-confirm close: square art, icon child, 88 touch target.
b.button(`${W}/Close`, "", { anchor: "middle-center", pos: [326, 256], rect_size: [88, 88], image_ruid: skins["button-square"], bg_color: "#FFFFFF" });
b.patchComponent(`${W}/Close`, S, { ImageRUID: { DataId: skins["button-square"] }, Type: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
b.setComponentEnabled(`${W}/Close`, T, false);
b.sprite(`${W}/Close/Icon`, { rect_size: [52, 52], image_ruid: skins["icon-close"], color: "#FFFFFF", sprite_type: 0, raycast: false });

["Dim", "Panel"].forEach((name, index) => b.patch(`${P}/${name}`, { display_order: index }));
["Title", "Opponent", "Info", "Balance", "Cost", "Start", "Close"].forEach((name, index) => b.patch(`${W}/${name}`, { display_order: index }));
["Versus", "Emblem", "Name", "Detail"].forEach((name, index) => b.patch(`${W}/Opponent/${name}`, { display_order: index }));
// The popup draws above the lineup screen root of the same group.
["ScreenRoot", P].forEach((name, index) => b.patch(name, { display_order: index }));

b.write(file, { bind: { mlua: path.join(root, "RootDesk/MyDesk/League/UI/LeagueDuelEntryPopupUILogic.mlua"),
  props: {
    Root: P, Panel: W, TitleText: `${W}/Title`, OpponentEmblem: `${W}/Opponent/Emblem`, OpponentName: `${W}/Opponent/Name`,
    OpponentDetail: `${W}/Opponent/Detail`, VersusLabel: `${W}/Opponent/Versus`, InfoText: `${W}/Info`,
    BalanceLabel: `${W}/Balance/Label`, BalanceAmount: `${W}/Balance/Amount`, CostLabel: `${W}/Cost/Label`, CostAmount: `${W}/Cost/Amount`,
    StartButton: `${W}/Start`, CloseButton: `${W}/Close`,
  } } });
