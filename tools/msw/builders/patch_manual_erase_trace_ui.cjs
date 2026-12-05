"use strict";
// Tactical rework (2026-10-25). Erasing traces left the tactical menu and became a move option:
// - CommandPanel/TacticalTraceBtn is renamed TacticalReconBtn (정찰하기, scout icon); the menu holds ambush and recon.
// - HeaderStatus/EraseTraceToggle: a small "흔적 지우기( )/(v)" button just right of the supply bar that turns
//   trace-erasing moves on and off (client run-scoped, no saved field). It keeps the former tactical button's
//   footprint icon (icon-erase-tracks) on its left. Moves never ask (2026-10-25), so the confirm popup's former
//   AbandonConfirmRoot/Window/AutoCheck "자동( )" check is removed when present.
// The dungeon skin paints the toggle like the tactical buttons (generate_dungeon_ui_skin.cjs BTN_SECONDARY).
// Idempotent. Usage: node tools/msw/builders/patch_manual_erase_trace_ui.cjs
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const PANEL = "ScreenRoot/Window/CommandPanel";
const RECON = `${PANEL}/TacticalReconBtn`;
const CONFIRM = "ScreenRoot/AbandonConfirmRoot/Window";
const AUTO_CHECK = `${CONFIRM}/AutoCheck`;
const HEADER = "ScreenRoot/Window/HeaderStatus";
const TOGGLE = `${HEADER}/EraseTraceToggle`;
const TOGGLE_ICON = `${TOGGLE}/Icon`;
const TOGGLE_SIZE = [264, 56];
const TOGGLE_GAP = 12;
const ICON_SIZE = 40;
const ICON_INSET = 8;

function applyManualEraseTrace(b) {
  if (b.find(`${PANEL}/TacticalTraceBtn`) && !b.find(RECON)) b.rename(`${PANEL}/TacticalTraceBtn`, "TacticalReconBtn");
  if (!b.find(RECON)) throw new Error("TacticalReconBtn missing; run patch_tactical_menu_ui.cjs first");
  if (!r["icon-scout"]) throw new Error("Missing recon icon icon-scout");
  if (!r["icon-erase-tracks"]) throw new Error("Missing erase icon icon-erase-tracks");
  b.patchComponent(RECON, T, { Text: "ui.manual.tactical_recon" });
  b.patchComponent(`${RECON}/Icon`, S, { ImageRUID: { DataId: r["icon-scout"] } });

  const removedAutoCheck = b.find(AUTO_CHECK) != null;
  if (removedAutoCheck) b.remove(AUTO_CHECK);

  // Just right of the supply bar, vertically centred on it.
  const supply = b.getComponent(`${HEADER}/SupplyChip`, U);
  const toggleX = supply.anchoredPosition.x + supply.RectSize.x / 2 + TOGGLE_GAP + TOGGLE_SIZE[0] / 2;
  const skin = b.getComponent(`${PANEL}/TacticalAmbushBtn`, S).ImageRUID.DataId;
  if (!b.find(TOGGLE)) b.button(TOGGLE, "흔적 지우기( )", { rect_size: TOGGLE_SIZE, pos: [toggleX, supply.anchoredPosition.y], font_size: 24 });
  b.patch(TOGGLE, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [toggleX, supply.anchoredPosition.y], rect_size: TOGGLE_SIZE, enable: false });
  b.patchComponent(TOGGLE, S, { ImageRUID: { DataId: skin }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patchComponent(TOGGLE, T, { Text: "흔적 지우기( )", IsLocalizationKey: false, Font: "Maple", FontStyle: 1, FontSize: 24,
    BestFit: true, MinSize: 16, MaxSize: 24, Overflow: 1, HorizontalAlignment: 2, VerticalAlignment: 512,
    Padding: { left: ICON_INSET * 2 + ICON_SIZE, right: 8, top: 0, bottom: 0 }, FontColor: { r: 1, g: 0.972549, b: 0.909804, a: 1 } });
  // Icon sits inside the button's left edge like the tactical buttons' icons (PreserveSprite None keeps it centred).
  const iconX = -TOGGLE_SIZE[0] / 2 + ICON_INSET + ICON_SIZE / 2;
  if (!b.find(TOGGLE_ICON)) b.sprite(TOGGLE_ICON, { image_ruid: r["icon-erase-tracks"], sprite_type: 0, color: "#FFFFFF", rect_size: [ICON_SIZE, ICON_SIZE], pos: [iconX, 0], raycast: false });
  b.patch(TOGGLE_ICON, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [iconX, 0], rect_size: [ICON_SIZE, ICON_SIZE] });
  b.patchComponent(TOGGLE_ICON, S, { ImageRUID: { DataId: r["icon-erase-tracks"] }, Type: 0, RaycastTarget: false, PreserveSprite: 0, Color: { r: 1, g: 1, b: 1, a: 1 } });
  // A transparent 88px-tall hit area keeps the 56px-tall toggle inside the touch contract (audit_ui_qa TOUCH_TARGET).
  const hit = `${TOGGLE}/TouchArea`, hitSize = [TOGGLE_SIZE[0], Math.max(TOGGLE_SIZE[1], 88)];
  if (!b.find(hit)) b.sprite(hit, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: hitSize, image_ruid: r["button-square"],
    sprite_type: 0, color: { r: 1, g: 1, b: 1, a: 0 }, raycast: true });
  else b.patch(hit, { pos: [0, 0], rect_size: hitSize });
  return { toggleX, removedAutoCheck };
}

module.exports = { applyManualEraseTrace };

if (require.main === module) {
  const file = path.join(root, "ui", "ManualExplorationUI" + ".ui");
  const b = UIBuilder.read(file);
  const placed = applyManualEraseTrace(b);
  // strict off: this file already carries one off-canvas lint error (ActivityRoot/Title) at HEAD.
  b.write(file, { lint: true, strict: false });
  console.log(JSON.stringify({ output: "ui/ManualExplorationUI", ...placed,
    recon: b.getId(RECON), toggle: b.getId(TOGGLE) }));
}
