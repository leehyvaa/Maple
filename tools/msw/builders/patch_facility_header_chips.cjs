"use strict";
// Clinic/scout header currencies (2026-10-05). The facility-point chip was a dark slab and the two ticket
// chips light cards with navy digits, both stretched by the L window's non-uniform scale, so the scout
// header read differently from the shop and home currencies. All three are now the shop's navy capsule
// (chip-navy, simple sprite) with a 52 icon on the left and white bold digits. Runtime placement and
// widths live in UILargeScreenLayoutLogic.PlaceFacilityHeaderChips: right-to-left from SystemMenuReserve,
// 168 wide (the clinic's facility-point chip is 288 and keeps its label). The authored geometry below is
// the scout layout in FacilityManagementUI Window units (1600x840), already clear of that reserve.
// Idempotent. Usage: node tools/msw/builders/patch_facility_header_chips.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const W = "ScreenRoot/Window";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const CHIP_NAVY = "9f4c4c2e795a4e4b9d003730bf8748ce";
const white = { r: 1, g: 1, b: 1, a: 1 }, unit = { x: 1, y: 1, z: 1 };

function place(b, p, pos, size, anchor = "middle-center", pivot = [0.5, 0.5]) {
  b.patch(p, { anchor, pivot, pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}

function applyFacilityHeaderChips(b) {
  for (const [name, x] of [["FacilityPointChip", -187], ["ScoutInstantChip", -365], ["ScoutTicketChip", -543]]) {
    const chip = `${W}/${name}`;
    place(b, chip, [x, -16], [168, 72], "top-right", [1, 1]);
    b.patchComponent(chip, S, { ImageRUID: { DataId: CHIP_NAVY }, Type: 0, Color: white });
    // Item icons carry transparent padding, so the icon box is 52 inside the 72-high capsule.
    place(b, `${chip}/ThemeIcon`, [-46, 0], [52, 52]);
    b.patchComponent(`${chip}/ThemeIcon`, S, { PreserveAspect: true });
    place(b, `${chip}/ValueText`, [28, 0], [80, 48]);
    b.patchComponent(`${chip}/ValueText`, T, { Font: "Maple", FontSize: 28, FontColor: white, FontStyle: 1,
      HorizontalAlignment: 2, VerticalAlignment: 512, BestFit: true, MinSize: 18, MaxSize: 28, OutlineWidth: 0, Overflow: 0 });
    if (b.find(`${chip}/HoverArea`)) place(b, `${chip}/HoverArea`, [0, 0], [168, 72]);
  }
  const label = `${W}/FacilityPointChip/Label`;
  place(b, label, [-18, 0], [108, 40]);
  b.patchComponent(label, T, { FontSize: 20, MaxSize: 20, MinSize: 14, BestFit: true, FontStyle: 0,
    FontColor: { r: 0.86, g: 0.92, b: 0.98, a: 1 }, HorizontalAlignment: 2, VerticalAlignment: 512 });
  b.patch(label, { enable: false });
  return b;
}

module.exports = { applyFacilityHeaderChips };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "FacilityManagementUI" + ".ui");
  const b = UIBuilder.read(file);
  applyFacilityHeaderChips(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/FacilityManagementUI", headerChips: true }));
}
