const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const files = [
  "ui/AutoExplorationUI.ui",
  "ui/CharacterDetailUI.ui",
  "ui/ExpeditionDispatchUI.ui",
  "ui/ExpeditionMaintenanceUI.ui",
  "ui/ExpeditionPresentationUI.ui",
  "ui/FacilityManagementUI.ui",
  "ui/HeadquartersUI.ui",
  "ui/MailboxUI.ui",
  "ui/ManualExplorationUI.ui",
  "ui/PopupGroup.ui",
  "ui/SeasonPassUI.ui",
  "ui/ShopUI.ui",
  "ui/SkillChoiceUI.ui",
  "ui/TransferMarketUI.ui",
];

for (const file of files) {
  const builder = UIBuilder.load(file);
  const entities = builder.listEntities();
  let closeCount = 0;
  let titleCount = 0;
  for (const entity of entities) {
    if (entity.name === "CloseButton") {
      builder.patch(entity.path, { display_order: 1000 });
      const iconPath = `${entity.path}/Icon`;
      if (entities.some((candidate) => candidate.path === iconPath)) {
        builder.patch(iconPath, { display_order: 1001 });
      }
      closeCount += 1;
    }
    if (entity.name === "Title" && /\/ScreenRoot\/Window\/Title$/.test(entity.path)) {
      builder.patch(entity.path, { display_order: 900 });
      titleCount += 1;
    }
  }
  builder.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ file, closeCount, titleCount }));
}
