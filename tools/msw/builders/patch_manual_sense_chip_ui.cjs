"use strict";
// Exploration magnifier chip (2026-10-25). A second chip just right of the mobility chip shows the squad's
// danger-skull read accuracy and its sharpest member sense as "67%(23)" (ManualExplorationMapViewPolicyLogic
// headerSenseText). It is a child of MobilityChip so PartyStatusHudUILogic's rail reparent moves both together;
// the dungeon skin binds it as CHIP / TEXT like the mobility chip (generate_dungeon_ui_skin.cjs).
// Icon: official MSW sprite 46e58252d3454a45837cbd9114a70ff8 (28x28 magnifier, resource search 2026-10-25).
// Idempotent. Usage: node tools/msw/builders/patch_manual_sense_chip_ui.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const MOBILITY = "ScreenRoot/Window/HeaderStatus/MobilityChip";
const CHIP = `${MOBILITY}/SenseChip`;
const S = "MOD.Core.SpriteGUIRendererComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const MAGNIFIER_RUID = "46e58252d3454a45837cbd9114a70ff8";

function upsert(b, p, create, transform) {
  if (!b.find(p)) create();
  b.patch(p, transform);
}

function applyManualSenseChip(b) {
  upsert(b, CHIP, () => b.sprite(CHIP, {}), { anchor: "middle-right", pivot: [0, 0.5], pos: [8, 0], rect_size: [158, 48] });
  // Same capsule and tint as the mobility chip until the dungeon skin swaps in CHIP.
  b.patchComponent(CHIP, S, { ImageRUID: { DataId: "2860136c06ab075439721c027de365af" }, Type: 1,
    Color: { r: 0.129411772, g: 0.08627451, b: 0.05882353, a: 0.88 }, RaycastTarget: false });
  const icon = `${CHIP}/Icon`;
  upsert(b, icon, () => b.sprite(icon, {}), { anchor: "middle-left", pivot: [0, 0.5], pos: [8, 0], rect_size: [28, 28] });
  b.patchComponent(icon, S, { ImageRUID: { DataId: MAGNIFIER_RUID }, Type: 0, PreserveSprite: 0,
    Color: { r: 1, g: 1, b: 1, a: 1 }, RaycastTarget: false });
  const value = `${CHIP}/Value`;
  upsert(b, value, () => b.text(value, "", { size: 26, color: "#FFF1C8", alignment: 3 }),
    { anchor: "middle-left", pivot: [0, 0.5], pos: [40, 0], rect_size: [112, 38] });
  b.patchComponent(value, T, { Text: "", IsLocalizationKey: false, Font: "Maple", FontStyle: 1, FontSize: 26,
    BestFit: true, MinSize: 16, MaxSize: 26, HorizontalAlignment: 1, VerticalAlignment: 512,
    FontColor: { r: 1, g: 0.945098042, b: 0.784313738, a: 1 } });
  return b;
}

module.exports = { applyManualSenseChip };

if (require.main === module) {
  const file = path.resolve(__dirname, "../../..", "ui", "ManualExplorationUI" + ".ui");
  const b = UIBuilder.read(file);
  applyManualSenseChip(b);
  b.write(file, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ManualExplorationUI", senseChip: true, id: b.getId(CHIP) }));
}
