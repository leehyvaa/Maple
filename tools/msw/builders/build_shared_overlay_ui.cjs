const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

function raiseOverlay(file, rootPath, order, blocksRaycasts) {
  const builder = UIBuilder.load(file);
  builder.patch(rootPath, { display_order: order });
  builder.patchComponent(rootPath, "MOD.Core.UIGroupComponent", {
    GroupOrder: order,
    DefaultShow: false,
  });
  builder.patchComponent(rootPath, "MOD.Core.CanvasGroupComponent", {
    GroupAlpha: 1,
    BlocksRaycasts: blocksRaycasts,
    Interactable: blocksRaycasts,
  });
  builder.write(file, { lint: true, strict: true, lint_verbose: true });
  return { file, order, entities: builder.listEntities().length };
}

function buildOfficialToastHost() {
  const file = "ui/ToastGroup.ui";
  const root = "/ui/ToastGroup";
  const toast = `${root}/MaplestoryToast`;
  const builder = UIBuilder.load(file);

  if (builder.find(`${root}/Toast_message`)) builder.remove(`${root}/Toast_message`);
  builder.empty(toast, {
    anchor: "top-center",
    pos: [0, -210],
    rect_size: [1920, 200],
    enable: true,
  });
  builder.upsertComponent(toast, "MOD.Core.CanvasGroupComponent", {
    GroupAlpha: 1,
    BlocksRaycasts: false,
    Interactable: false,
    Enable: true,
  });
  builder.sprite(`${toast}/Left`, {
    pos: [-250, 40], rect_size: [100, 107], image_ruid: R.toastLeft,
    color: C.white, alpha: 1, raycast: false,
  });
  builder.sprite(`${toast}/Middle`, {
    pos: [0, 40], rect_size: [500, 107], image_ruid: R.toastMiddle,
    color: C.white, alpha: 1, raycast: false,
  });
  builder.text(`${toast}/Middle/InformText`, "", {
    pos: [0, 0], rect_size: [500, 70], size: 30,
    color: C.cream, bold: true, bestfit: true, min_size: 22,
    max_size: 30, overflow: 2, outline: true,
    outline_color: C.ink, outline_width: 2,
  });
  builder.sprite(`${toast}/Right`, {
    pos: [250, 40], rect_size: [50, 107], image_ruid: R.toastRight,
    color: C.white, alpha: 1, raycast: false,
  });
  builder.sprite(`${toast}/Right/Portrait`, {
    pos: [-10, 0], rect_size: [150, 150], image_ruid: R.toastPortrait,
    color: C.white, alpha: 1, raycast: false, enable: false,
  });

  builder.patch(root, { display_order: 60 });
  builder.patchComponent(root, "MOD.Core.UIGroupComponent", {
    GroupOrder: 60,
    DefaultShow: false,
  });
  builder.patchComponent(root, "MOD.Core.CanvasGroupComponent", {
    GroupAlpha: 1,
    BlocksRaycasts: false,
    Interactable: false,
  });
  builder.write(file, { lint: true, strict: true, lint_verbose: true });
  return { file, order: 60, entities: builder.listEntities().length };
}

const results = [
  raiseOverlay("ui/PopupGroup.ui", "/ui/PopupGroup", 50, true),
  buildOfficialToastHost(),
];

console.log(JSON.stringify({ overlays: results }));
