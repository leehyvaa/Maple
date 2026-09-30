"use strict";

// Shared by equipment UI generators so regeneration preserves the optimization affordances.
function addBadge(ui, parent, pos = [20, 20]) {
  const root = `${parent}/OptimizationBadge`;
  if (!ui.find(parent) || ui.find(root)) return;
  ui.empty(root, { anchor: "bottom-left", pivot: [.5, .5], pos, rect_size: [28, 28], enable: false });
  ui.patch(root, { display_order: 90 });
  ui.polygon(`${root}/Border`, { points: [[0, -15], [15, 0], [0, 15], [-15, 0]], color: "#52390F", rect_size: [30, 30] });
  ui.polygon(`${root}/Gold`, { points: [[0, -12], [12, 0], [0, 12], [-12, 0]], color: "#F1C75B", rect_size: [24, 24] });
  ui.line(`${root}/Seal`, {
    points: [[-4, -4], [-4, 4], [4, 4], [4, -4], [0, 0]].map(pos => ({ pos, color: "#674619", width: 2 })),
    is_flexible: false, rect_size: [16, 16]
  });
}

function applyEquipmentOptimizationUi(ui) {
  for (const entity of ui.listEntities().filter(e => e.name === "EquippedBadge")) {
    addBadge(ui, entity.path.slice(0, entity.path.lastIndexOf("/")));
  }
  for (const slot of ["WEAPON", "ARMOR", "ACCESSORY"]) {
    addBadge(ui, `ScreenRoot/Window/CharacterTab/AvatarPanel/Equipment${slot}`, [32, 44]);
  }
  addBadge(ui, "ScreenRoot/Window/EquipmentTab/CurrentPanel/ItemIcon", [8, 8]);
  const detail = "ScreenRoot/ItemDialogs/Picker/Window/EquipmentDetail";
  if (ui.find(detail) && !ui.find(`${detail}/Optimize`)) {
    ui.patch(`${detail}/Engrave`, { pos: [112, -292], rect_size: [160, 88] });
    ui.patch(`${detail}/Dismantle`, { pos: [472, -292], rect_size: [160, 88] });
    ui.button(`${detail}/Optimize`, "최적화", {
      pos: [292, -292], rect_size: [160, 88], font_size: 26, color: "#52390F", bg_color: "#F1C75B"
    });
    ui.patchComponent(`${detail}/Optimize`, "MOD.Core.TextGUIRendererComponent", { Font: "Maple", IsRichText: false });
    ui.patchComponent(`${detail}/Info`, "MOD.Core.TextGUIRendererComponent", {
      FontSize: 22, BestFit: true, MinSize: 18, MaxSize: 22, IsRichText: false
    });
  }
  return ui;
}

module.exports = { applyEquipmentOptimizationUi };
