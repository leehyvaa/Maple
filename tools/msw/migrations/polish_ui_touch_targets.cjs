const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const files = [
  "ui/ExpeditionPresentationUI.ui",
  "ui/ExpeditionMaintenanceUI.ui",
  "ui/ManualExplorationUI.ui",
  "ui/AutoExplorationUI.ui",
  "ui/FacilityManagementUI.ui",
  "ui/HeadquartersUI.ui",
];

for (const file of files) {
  const builder = UIBuilder.load(file);
  let patched = 0;
  for (const entity of builder.listEntities()) {
    if (entity.kind !== "BTN") continue;
    const transform = builder.getComponent(entity.path, "MOD.Core.UITransformComponent");
    if (transform == null || transform.RectSize == null) continue;
    const width = Math.max(88, Number(transform.RectSize.x || 0));
    const height = Math.max(88, Number(transform.RectSize.y || 0));
    if (width === transform.RectSize.x && height === transform.RectSize.y) continue;
    builder.patchComponent(entity.path, "MOD.Core.UITransformComponent", {
      RectSize: { x: width, y: height },
    });
    patched += 1;
  }
  builder.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ file, patched, minimumTouchTarget: 88 }));
}
