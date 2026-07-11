const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const files = [
  "ui/M1GameUI.ui",
  "ui/M2ManagementUI.ui",
  "ui/M2ManualDungeonUI.ui",
  "ui/M2AutoExplorationUI.ui",
  "ui/M2LifecycleUI.ui",
  "ui/M2ProductNavigationUI.ui",
];

const failures = [];
const facts = [];
for (const file of files) {
  const builder = UIBuilder.load(file);
  const entities = builder.listEntities();
  let buttons = 0;
  for (const entity of entities) {
    if (entity.kind === "BTN") {
      buttons += 1;
      if (entity.size[0] < 88 || entity.size[1] < 88) {
        failures.push(`${file}:TOUCH_TARGET:${entity.path}:${entity.size.join("x")}`);
      }
    }
    if (entity.kind === "SPR" && !["Dim", "Backdrop", "LoadingOverlay", "SubmittingOverlay"].includes(entity.name)) {
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      if (sprite?.Color?.a != null && sprite.Color.a < 0.99) {
        failures.push(`${file}:UNEXPECTED_ALPHA:${entity.path}:${sprite.Color.a}`);
      }
    }
  }
  const rootName = file.split("/").pop().replace(".ui", "");
  const root = builder.getComponent(`/ui/${rootName}`, "MOD.Core.CanvasGroupComponent");
  if (root?.GroupAlpha !== 1) failures.push(`${file}:ROOT_ALPHA:${root?.GroupAlpha}`);
  facts.push({ file, entities: entities.length, buttons });
}

console.log(JSON.stringify({
  ok: failures.length === 0,
  referenceLandscape: [1920, 1080],
  referencePortrait: [1080, 1920],
  safeAreaStrategy: "anchor/stretch + 88px minimum touch target",
  facts,
  failures,
}, null, 2));
process.exitCode = failures.length === 0 ? 0 : 1;
