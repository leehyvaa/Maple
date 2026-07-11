const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const files = [
  "ui/M1GameUI.ui",
  "ui/M2ManagementUI.ui",
  "ui/M2ManualDungeonUI.ui",
  "ui/M2AutoExplorationUI.ui",
  "ui/M2ProductNavigationUI.ui",
  "ui/M2LifecycleUI.ui",
];

const intentionalTransparency = new Set([
  "Dim",
  "Backdrop",
  "LoadingOverlay",
  "SubmittingOverlay",
]);

for (const file of files) {
  const builder = UIBuilder.load(file);
  let patched = 0;
  for (const entity of builder.listEntities()) {
    if (entity.kind !== "SPR" && entity.kind !== "BTN") continue;
    if (intentionalTransparency.has(entity.name)) continue;
    const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
    if (sprite == null) continue;
    builder.patchComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent", {
      Color: { r: 1, g: 1, b: 1, a: 1 },
    });
    patched += 1;
  }
  builder.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ file, patched }));
}
