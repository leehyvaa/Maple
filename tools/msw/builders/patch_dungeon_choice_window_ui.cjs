"use strict";
// Dungeon choice popups in the event window's "abyss bronze" skin (2026-10-09). The node-function choice
// ("주변에 광산이 있는 것 같습니다. 채굴할까요?") was a plain black box with no sign of the dungeon: it now shows a
// small framed scene of the find on the left and a gold kicker, the question and bronze buttons on the right.
// The abandon / bag-discard confirm takes the same panel and buttons without a picture.
// Runtime: ManualExplorationNodeFunctionChoicePresenterLogic.ApplyLook writes Window/Kicker and
// Window/Stage/Illustration (the event artwork of the same place) and mirrors Yes around Body's x.
// Idempotent; runs after build_manual_exploration_ui.cjs. Usage: node tools/msw/builders/patch_dungeon_choice_window_ui.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { loadManifest, hex } = require("./patch_dungeon_event_window_ui.cjs");

const root = path.resolve(__dirname, "../../..");
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const TEXT = "MOD.Core.TextGUIRendererComponent";
const WHITE = { r: 1, g: 1, b: 1, a: 1 };
const CHOICE_WINDOW = [1040, 560];
// Picture column on the left, question column on the right (window x -520..520).
const STAGE = { x: -250, y: 0, frameW: 460 };
const COLUMN = { x: 240, w: 440 };
const CONFIRM_WINDOW = [900, 500];

function bronzeButton(b, name, image, textColor, pos, size) {
  // Event-window button art; the text keeps the button's own copy and only takes the bronze colors.
  b.patch(name, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size });
  b.patchComponent(name, SPRITE, { ImageRUID: { DataId: image }, Type: 1, Color: WHITE });
  b.patchComponent(name, TEXT, { FontSize: 30, MaxSize: 32, MinSize: 20, BestFit: true, FontColor: hex(textColor), Overflow: 1 });
}

function patchChoiceWindow(b, manifest, R) {
  const W = "ScreenRoot/NodeFunctionChoiceRoot/Window";
  b.patch(W, { rect_size: CHOICE_WINDOW });
  b.patchComponent(W, SPRITE, { ImageRUID: { DataId: R["panel-window"] }, Type: 1, Color: WHITE });

  // Left stage: the event art overfills the frame opening by a few pixels, exactly like the event window.
  const frame = manifest.frame;
  const frameH = Math.round(STAGE.frameW * frame.height / frame.width);
  const artW = Math.round(STAGE.frameW * (frame.opening.right - frame.opening.left) / frame.width + 12);
  const artH = Math.round(artW * 2 / 3);
  const stage = `${W}/Stage`;
  if (!b.find(stage)) b.empty(stage, { pos: [STAGE.x, STAGE.y], rect_size: [STAGE.frameW, frameH] });
  b.patch(stage, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [STAGE.x, STAGE.y], rect_size: [STAGE.frameW, frameH] });
  b.sprite(`${stage}/Backplate`, { pos: [0, 0], rect_size: [artW, artH], image_ruid: R["panel-inset"],
    sprite_type: 1, color: "#FFFFFF", alpha: 1, raycast: false });
  // Default art (the mine); ApplyLook swaps in the scene of the current find.
  b.sprite(`${stage}/Illustration`, { pos: [0, 0], rect_size: [artW, artH], image_ruid: "7f7c2f85836b437e869f0a25906149f7",
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.sprite(`${stage}/Frame`, { pos: [0, 0], rect_size: [STAGE.frameW, frameH], image_ruid: R["illust-frame"],
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });

  // Right column: gold kicker naming the find, an ornamental divider, then the question.
  b.text(`${W}/Kicker`, "", { pos: [COLUMN.x, 168], rect_size: [COLUMN.w, 34], size: 24, color: "#C9A45C", bold: true,
    alignment: 4, bestfit: true, min_size: 16, max_size: 24 });
  b.sprite(`${W}/Divider`, { pos: [COLUMN.x, 136], rect_size: [COLUMN.w - 40, 18], image_ruid: R.divider,
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(`${W}/Body`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [COLUMN.x, 22], rect_size: [COLUMN.w, 180] });
  b.patchComponent(`${W}/Body`, TEXT, { FontSize: 30, MaxSize: 32, MinSize: 22, BestFit: true, HorizontalAlignment: 2,
    VerticalAlignment: 512, FontColor: hex("#F4DFB0"), OutlineColor: hex("#120C06") });
  // Unused title (Policy keeps titleVisible=false) stays inside the column if it is ever shown.
  b.patch(`${W}/Title`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [COLUMN.x, 210], rect_size: [COLUMN.w, 52], enable: false });
  bronzeButton(b, `${W}/YesButton`, R["button-primary"], "#2A1706", [COLUMN.x - 120, -172], [220, 88]);
  bronzeButton(b, `${W}/NoButton`, R["button-secondary"], "#EADCC0", [COLUMN.x + 120, -172], [220, 88]);

  const order = ["Stage", "Kicker", "Divider", "Title", "Body", "YesButton", "NoButton"];
  order.forEach((name, index) => b.patch(`${W}/${name}`, { display_order: index }));
}

function patchConfirmWindow(b, R) {
  // Abandon / discard confirm: same bronze panel, a divider under the title, the safe "no" as the primary button.
  const W = "ScreenRoot/AbandonConfirmRoot/Window";
  b.patch(W, { rect_size: CONFIRM_WINDOW });
  b.patchComponent(W, SPRITE, { ImageRUID: { DataId: R["panel-window"] }, Type: 1, Color: WHITE });
  b.patch(`${W}/Title`, { anchor: "top-center", pivot: [0.5, 0.5], pos: [0, -74], rect_size: [700, 60] });
  b.patchComponent(`${W}/Title`, TEXT, { FontSize: 38, MaxSize: 40, MinSize: 26, BestFit: true, FontColor: hex("#F2A08A"),
    OutlineColor: hex("#1A0806") });
  b.sprite(`${W}/Divider`, { anchor: "top-center", pos: [0, -116], rect_size: [600, 18], image_ruid: R.divider,
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patch(`${W}/Body`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 10], rect_size: [740, 170] });
  b.patchComponent(`${W}/Body`, TEXT, { FontColor: hex("#E6DDCB"), OutlineColor: hex("#0B0E14") });
  for (const [name, image, color, x] of [["YesButton", "button-secondary", "#EADCC0", -140], ["NoButton", "button-primary", "#2A1706", 140]]) {
    b.patch(`${W}/${name}`, { anchor: "bottom-center", pivot: [0.5, 0.5], pos: [x, 82], rect_size: [240, 88] });
    b.patchComponent(`${W}/${name}`, SPRITE, { ImageRUID: { DataId: R[image] }, Type: 1, Color: WHITE });
    b.patchComponent(`${W}/${name}`, TEXT, { FontSize: 28, MaxSize: 30, MinSize: 18, BestFit: true, FontColor: hex(color), Overflow: 1 });
  }
  const order = ["Title", "Divider", "Body", "YesButton", "NoButton"];
  order.forEach((name, index) => b.patch(`${W}/${name}`, { display_order: index }));
}

function patchDungeonChoiceWindowUi() {
  const { manifest, R } = loadManifest();
  const file = path.join(root, "ui", "ManualExplorationUI" + ".ui");
  const b = UIBuilder.read(file);
  patchChoiceWindow(b, manifest, R);
  patchConfirmWindow(b, R);
  b.write(file, { lint: true, strict: true });
}

if (require.main === module) patchDungeonChoiceWindowUi();
module.exports = { patchDungeonChoiceWindowUi, COLUMN };
