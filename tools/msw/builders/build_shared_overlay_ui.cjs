const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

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

const results = [
  raiseOverlay("ui/PopupGroup.ui", "/ui/PopupGroup", 50, true),
  raiseOverlay("ui/ToastGroup.ui", "/ui/ToastGroup", 60, false),
];

console.log(JSON.stringify({ overlays: results }));
