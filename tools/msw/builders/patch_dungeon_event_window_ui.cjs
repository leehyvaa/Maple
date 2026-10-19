"use strict";
// Dungeon event window: dark "abyss bronze" skin, framed art on the left,
// story / odds / stacked choices on the right. Runtime layout of the story,
// odds panel and buttons lives in ManualExplorationEventPresentationSupportLogic.
const path = require("node:path");
const fs = require("node:fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const TEXT = "MOD.Core.TextGUIRendererComponent";
const WHITE = { r: 1, g: 1, b: 1, a: 1 };
// Window top 204 / bottom 1004 on the 1080 canvas: 20 below the strip's HP bars (bottom 184).
const EVENT_WINDOW_POS = [0, -64];
const hex = (h, a = 1) => ({ r: parseInt(h.slice(1, 3), 16) / 255, g: parseInt(h.slice(3, 5), 16) / 255,
  b: parseInt(h.slice(5, 7), 16) / 255, a });

function loadManifest() {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "Assets/UI/DungeonEvent/manifest.json"), "utf8"));
  const R = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));
  for (const id of ["panel-window", "illust-frame", "button-primary", "button-secondary", "panel-inset", "divider"]) {
    if (!/^[a-f0-9]{32}$/.test(R[id] || "")) throw new Error(`Dungeon event asset is not registered: ${id}`);
  }
  return { manifest, R };
}

function patchDungeonEventWindowUi() {
  const { manifest, R } = loadManifest();
  const file = path.join(root, "ui/ManualExplorationUI.ui");
  const b = UIBuilder.read(file);
  const W = "ScreenRoot/EventRoot/Window";

  b.patchComponent("ScreenRoot/EventRoot/Dim", SPRITE, { Color: hex("#04060B", 0.86) });
  // Centered and lowered below the top-left party strip (PartyStatusHudUILogic.ApplyEventLayout, HP bars end at 184):
  // the left map rail is no longer shown under an open event (2026-10-05).
  b.patch(W, { pos: EVENT_WINDOW_POS, rect_size: [1460, 800] });
  b.patchComponent(W, SPRITE, { ImageRUID: { DataId: R["panel-window"] }, Type: 1, Color: WHITE });
  // The old tinted forest backdrop competed with the event art; the theme presenter only recolors it.
  b.patch(`${W}/Forest`, { enable: false });
  b.patch(`${W}/Shade`, { enable: false });

  // Left stage (window x -686..134, y 192..-342): the art overfills the frame opening by a few pixels.
  const frame = manifest.frame;
  const frameW = 820;
  const frameH = Math.round(frameW * frame.height / frame.width);
  const stage = [-276, -75];
  const openW = frameW * (frame.opening.right - frame.opening.left) / frame.width;
  const artW = Math.round(openW + 12);
  const artH = Math.round(artW * 2 / 3);
  b.sprite(`${W}/StageBackplate`, { pos: stage, rect_size: [artW, artH], image_ruid: R["panel-inset"],
    sprite_type: 1, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(`${W}/EventFx`, { pos: stage });
  b.patch(`${W}/Illustration`, { pos: stage, rect_size: [artW, artH] });
  b.sprite(`${W}/StageFrame`, { pos: stage, rect_size: [frameW, frameH], image_ruid: R["illust-frame"],
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });

  // Header: kicker + centered title + ornamental divider across the top.
  b.empty(`${W}/InfoHeader`, { anchor: "top-center", pos: [0, -44], rect_size: [1000, 120] });
  b.text(`${W}/InfoHeader/Kicker`, "탐험 이벤트", { anchor: "top-center", pos: [0, 0], rect_size: [600, 28],
    size: 22, color: "#C9A45C", bold: true, alignment: 4 });
  b.sprite(`${W}/InfoHeader/Divider`, { anchor: "top-center", pos: [0, -90], rect_size: [760, 18],
    image_ruid: R.divider, sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(`${W}/EventTitle`, { anchor: "top-center", pos: [0, -74], rect_size: [800, 52] });
  b.patchComponent(`${W}/EventTitle`, TEXT, { FontSize: 44, MaxSize: 46, MinSize: 30, BestFit: true,
    HorizontalAlignment: 2, VerticalAlignment: 512, FontColor: hex("#F4DFB0"), OutlineColor: hex("#120C06") });

  // Right column (window x 178..686, y 192..-342). Defaults only; the presenter re-flows them per view.
  const col = { x: 432, w: 508 };
  b.patch(`${W}/EventLog`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [col.x, 31], rect_size: [col.w, 322] });
  b.patchComponent(`${W}/EventLog`, TEXT, { FontSize: 28, MaxSize: 28, MinSize: 20, BestFit: true,
    HorizontalAlignment: 1, VerticalAlignment: 256, FontColor: hex("#E6DDCB"), OutlineColor: hex("#0B0E14") });
  // Corner tag: which stat the event checks and whether the best member or the whole party counts.
  if (b.find(`${W}/CheckPanel`)) b.remove(`${W}/CheckPanel`);
  b.sprite(`${W}/CheckTag`, { anchor: "top-right", pos: [-44, -40], rect_size: [260, 46], image_ruid: R["panel-inset"],
    sprite_type: 1, color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
  b.text(`${W}/CheckTag/Text`, "", { rect_size: [236, 40], size: 22, color: "#E8C77A", bold: true,
    alignment: 4, bestfit: true, min_size: 14, max_size: 22 });

  for (const [name, image, color, y] of [["ContinueButton", "button-primary", "#2A1706", 158],
    ["PassButton", "button-secondary", "#EADCC0", 58]]) {
    b.patch(`${W}/${name}`, { anchor: "bottom-center", pivot: [0.5, 0], pos: [col.x - 66, y], rect_size: [col.w - 132, 88] });
    b.patchComponent(`${W}/${name}`, SPRITE, { ImageRUID: { DataId: R[image] }, Type: 1, Color: WHITE });
    b.patchComponent(`${W}/${name}`, TEXT, { FontSize: 30, MaxSize: 32, MinSize: 20, BestFit: true,
      FontColor: hex(color), Overflow: 1 });
    // Success-chance chip beside the choice; a child so it follows the presenter's button layout.
    // Simple, not Sliced: the 20px-border inset sliced down to 120x88 smeared its side edges brown (2026-10-18).
    b.sprite(`${W}/${name}/Chance`, { anchor: "middle-right", pivot: [0, 0.5], pos: [12, 0], rect_size: [120, 88],
      image_ruid: R["panel-inset"], sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
    b.text(`${W}/${name}/Chance/Text`, "", { rect_size: [112, 80], size: 38, color: "#E8C46A", bold: true,
      alignment: 4, bestfit: true, min_size: 24, max_size: 38 });
  }

  const order = ["Forest", "Shade", "StageBackplate", "EventFx", "Illustration", "StageFrame", "InfoHeader",
    "EventTitle", "EventLog", "CheckTag", "ContinueButton", "PassButton", "AltarPanel"];
  order.forEach((name, index) => b.patch(`${W}/${name}`, { display_order: index }));

  b.write(file, { bind: { mlua: path.join(root, "RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua"),
    props: { EventStageBackplate: `${W}/StageBackplate`, EventStageFrame: `${W}/StageFrame`,
      EventInfoHeader: `${W}/InfoHeader`, EventKicker: `${W}/InfoHeader/Kicker`,
      EventCheckTag: `${W}/CheckTag`, EventCheckTagText: `${W}/CheckTag/Text`,
      EventChance1: `${W}/ContinueButton/Chance`, EventChance1Text: `${W}/ContinueButton/Chance/Text`,
      EventChance2: `${W}/PassButton/Chance`, EventChance2Text: `${W}/PassButton/Chance/Text` } } });
}
if (require.main === module) patchDungeonEventWindowUi();
module.exports = { patchDungeonEventWindowUi, EVENT_WINDOW_POS, loadManifest, hex };
