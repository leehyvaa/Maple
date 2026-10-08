"use strict";
// Reusable gallery-only patch; preserves the separate member-detail and instructor layouts.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const U = "MOD.Core.UITransformComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const G = "ScreenRoot/Window/Gallery";

function applyMaintenanceGalleryBackground(b) {
  // Well owns the list background for both tabs, including every empty filter result.
  // Retain the instructor empty button's transparent raycast surface and its scout action.
  for (const name of ["Empty", "Instructors/Empty"]) {
    b.patchComponent(G + "/" + name, "MOD.Core.SpriteGUIRendererComponent", {
      Color: { r: 1, g: 1, b: 1, a: 0 }, Outline: false, DropShadow: false,
    });
  }
  b.patchComponent(G + "/Instructors/Empty", "MOD.Core.ButtonComponent", { Transition: 0 });
  return b;
}

function applyMaintenanceGalleryProfile(b) {
  applyMaintenanceGalleryBackground(b);
  const card = G + "/RosterGrid/Template";
  // Keep the viewport top at y=108 and extend its mask down to the name band's top (y=-31).
  // Lower the 130px portrait another 6px (about 5%), aligning its feet with the band's top.
  b.patch(card + "/Avatar", { pos: [0, 38.5], rect_size: [158, 139] });
  b.patch(card + "/Avatar/Portrait", { pos: [0, -4.5] });
  b.patchComponent(card + "/Avatar/Portrait", U, {
    UIScale: { x: 1.3, y: 1.3, z: 1 }, Scale: { x: 1.3, y: 1.3, z: 1 },
  });
  b.patch(card + "/Band/Name", { pos: [0, 6], rect_size: [156, 34] });
  b.patchComponent(card + "/Band/Name", T, {
    FontSize: 23.8, BestFit: true, MinSize: 18.7, MaxSize: 23.8,
  });
  b.patch(card + "/Level", {
    anchor: "top-left", pivot: [0, 1], pos: [10, -6], rect_size: [82, 30],
  });
  b.patchComponent(card + "/Level", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
  b.patch(card + "/AbilityRating", { pos: [0, -93] });
  b.patchComponent(card + "/AbilityRating", U, {
    UIScale: { x: 1.3, y: 1.3, z: 1 }, Scale: { x: 1.3, y: 1.3, z: 1 },
  });

  const quick = G + "/Quick";
  b.patch(quick + "/Avatar", { pos: [0, 253], rect_size: [350, 190] });
  b.patchComponent(quick + "/Avatar", U, {
    UIScale: { x: 1.3, y: 1.3, z: 1 }, Scale: { x: 1.3, y: 1.3, z: 1 },
  });
  b.patch(quick + "/AbilityRating", { pos: [0, 106] });
  b.patch(quick + "/Name", { pos: [0, 40], rect_size: [382, 48] });
  b.patchComponent(quick + "/Name", T, { BestFit: true, MinSize: 22, MaxSize: 36 });
  b.patch(quick + "/Info", {
    anchor: "top-left", pivot: [0, 1], pos: [24, -24], rect_size: [120, 36],
  });
  b.patchComponent(quick + "/Info", T, { HorizontalAlignment: 1, VerticalAlignment: 512 });
  for (const leaf of ["Personality", "Appearance", "Stats"]) b.patch(quick + "/" + leaf, { enable: false });
  for (const leaf of ["Personality", "Appearance"]) b.setComponentEnabled(quick + "/" + leaf, "MOD.Core.ButtonComponent", false);
  // Keep the compact scale explicit after positioning; this authored rect is 2.5x its displayed size.
  b.patch(quick + "/Detail", { pos: [0, -359], rect_size: [925, 170] });
  b.patchComponent(quick + "/Detail", U, {
    UIScale: { x: 0.4, y: 0.4, z: 1 }, Scale: { x: 0.4, y: 0.4, z: 1 },
  });
  b.patchComponent(quick + "/Detail", T, { FontSize: 65, BestFit: false });
  b.patch(quick + "/Detail/TouchArea", { pos: [0, 0], rect_size: [925, 220] });

  // Copy through the builder's read/component APIs so the existing radar renderer remains reusable.
  const source = "ScreenRoot/Window/CharacterTab/DetailPanel/Radar";
  const sourcePath = b.find(source).path;
  const radar = quick + "/Radar";
  const entities = b.listEntities().filter(e => e.path === sourcePath || e.path.startsWith(sourcePath + "/"))
    .sort((a, c) => a.path.split("/").length - c.path.split("/").length);
  for (const entity of entities) {
    const target = radar + entity.path.slice(sourcePath.length);
    if (b.find(target)) continue;
    const original = b.find(entity.path).jsonString;
    b.empty(target, { enable: original.enable, visible: original.visible, display_order: original.displayOrder });
    for (const component of original["@components"]) {
      b.upsertComponent(target, component["@type"], structuredClone(component));
    }
  }
  b.patch(radar, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, -150], rect_size: [410, 320], enable: true });
  b.patchComponent(radar, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  const axes = [[0, 132], [-153, 62], [-153, -62], [0, -132], [153, -62], [153, 62]];
  axes.forEach((pos, index) => {
    const label = radar + "/Axis" + (index + 1);
    b.patch(label, { pos, rect_size: [104, 30] });
    b.patchComponent(label, T, { FontSize: 22, BestFit: true, MinSize: 18, MaxSize: 22, IsLocalizationKey: false, Text: "" });
  });
  b.patch(radar + "/ScaleLabel", { pos: [0, -158], rect_size: [390, 20] });
  b.patchComponent(radar + "/ScaleLabel", T, { FontSize: 16, BestFit: true, MinSize: 14, MaxSize: 16, IsLocalizationKey: false, Text: "" });
  return b;
}

if (require.main === module) {
  const file = path.resolve(__dirname, "../../../ui/ExpeditionMaintenanceUI.ui");
  applyMaintenanceGalleryProfile(UIBuilder.read(file)).write(file);
}
module.exports = { applyMaintenanceGalleryProfile, applyMaintenanceGalleryBackground };
