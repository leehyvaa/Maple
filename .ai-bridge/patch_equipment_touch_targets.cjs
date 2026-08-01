const { UIBuilder } = require("../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const OUTPUT = "ui/ExpeditionMaintenanceUI.ui";
const b = UIBuilder.read(OUTPUT);
const equipment = "ScreenRoot/Window/EquipmentTab";
const categoryPanel = equipment + "/ItemPanel";
for (const name of ["WeaponItemButton", "ArmorItemButton", "AccessoryItemButton"]) {
  b.patch(categoryPanel + "/" + name, { rect_size: [190, 88], localize: false });
  b.patchComponent(categoryPanel + "/" + name, "MOD.Core.TextGUIRendererComponent", {
    FontSize: 22,
    BestFit: true,
    MinSize: 17,
    MaxSize: 22,
    Overflow: 1,
  });
}
b.patch(categoryPanel, { rect_size: [650, 104] });
for (const name of ["EquipButton", "UnequipButton"]) {
  b.patch(equipment + "/" + name, { rect_size: [190, 88] });
}
b.patch(equipment + "/DismantleButton", { rect_size: [190, 88] });
// Separate the category tabs from the icon grid and keep the detail content
// above its panel background in the MSW UI draw-order stack.
b.patch(categoryPanel, { pos: [-50, 285], rect_size: [650, 104], display_order: 25 });
b.patch(equipment + "/CurrentPanel", { display_order: 10 });
b.patch(equipment + "/CurrentPanel/Title", { display_order: 21 });
b.patch(equipment + "/CurrentPanel/EquipmentText", { display_order: 22 });
b.patch(equipment + "/ItemInfoText", { display_order: 23 });
for (const name of ["EquipButton", "UnequipButton", "DismantleButton"]) {
  b.patch(equipment + "/" + name, { display_order: 24 });
  b.patchComponent(equipment + "/" + name, "MOD.Core.SpriteGUIRendererComponent", {
    OrderInLayer: 110,
    OverrideSorting: true,
  });
  b.patchComponent(equipment + "/" + name, "MOD.Core.TextGUIRendererComponent", {
    OrderInLayer: 111,
    OverrideSorting: true,
  });
}
b.patchComponent(equipment + "/ItemInfoText", "MOD.Core.TextGUIRendererComponent", {
  OrderInLayer: 100,
  OverrideSorting: true,
});
// Keep the squad-member rail above equipment panels when the tab is active.
b.patch("ScreenRoot/Window/CharacterRail", { display_order: 40 });
b.patch("ScreenRoot/Window/CharacterRail/Label", { display_order: 42 });
b.patch("ScreenRoot/Window/CharacterRail/RosterScroll", { display_order: 41 });
b.write(OUTPUT, { lint: true, strict: true, lint_verbose: true });
console.log(JSON.stringify({ output: OUTPUT, entities: b.listEntities().length }));
