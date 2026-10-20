"use strict";
// Dungeon clocks off the top-right header (2026-10-13 feedback):
// - The dungeon closure clock (HeaderStatus/ClosureChip: dark chip, clock icon, remaining ticks) moves to the
//   top center of the map, on the help "?" button's row. Hovering (or tapping) it shows a one-line tooltip
//   "던전 폐쇄까지 남은 시간" (ManualExplorationUILogic.WireClosureTip).
// - The escape-port countdown leaves the header for the map's escape button (bottom-right then; bottom-left under
//   the portrait rail since 2026-10-19, patch_manual_map_landmarks_ui.cjs): EscapeButton/PortStatus
//   shows "탈출 포트" over the clock icon + remaining ticks, or "개방" once the ports open
//   (ManualExplorationMapPresenterLogic.ApplyPortStatus). The old PortStatusBadge stays off.
// - The top-right status panel keeps only the incident line and is 30% shorter (bottom edge up); the bag panel
//   below grows upward by the same 66 px and keeps its bottom aligned with the journal.
// Apply after the map's other layout patches; idempotent (creators upsert, entity ids are kept).
// Usage: node tools/msw/builders/patch_manual_port_clock_layout.cjs
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui", "ManualExplorationUI" + "." + "ui");
const W = "ScreenRoot/Window";
const T = "MOD.Core.TextGUIRendererComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const UT = "MOD.Core.UITransformComponent";
const CLOCK = JSON.parse(fs.readFileSync(path.join(root, "Assets/UI/Exploration/dungeon-clock.json"), "utf8"));
if (CLOCK.owner?.groupCode !== "D3vBO") throw new Error("Dungeon clock requires group D3vBO");
const TIP_PANEL = "2860136c06ab075439721c027de365af";   // same dark sliced card as the low-food tooltip

// Map frame center x and the help button row (RuleCodexButton at -648,464).
const MAP_CENTER_X = -228, HELP_ROW_Y = 464;
// Status panel: 220 -> 154 tall with the top edge kept at 516; the bag's top follows 16 px below it.
const STATUS = { top: 516, height: 154 };
const BAG = { bottom: -516, gap: 16 };

function moveKeepingScale(b, p, options) {
  // patch() rebuilds the transform and resets Scale/UIScale; carry them over.
  const before = b.getComponent(p, UT);
  const scale = before && before.Scale ? { ...before.Scale } : null;
  const uiScale = before && before.UIScale ? { ...before.UIScale } : null;
  b.patch(p, options);
  const after = b.getComponent(p, UT);
  if (after && scale) after.Scale = scale;
  if (after && uiScale) after.UIScale = uiScale;
}

function label(b, p, opts) {
  b.text(p, "", { anchor: "middle-center", pivot: [0.5, 0.5], size: 30, bold: true, color: "#FFFFFF", alignment: 4,
    bestfit: true, min_size: 16, max_size: opts.size || 30, overflow: 1, raycast: false, ...opts });
  b.patchComponent(p, T, { IsLocalizationKey: false, AllowAutomaticTranslation: false });
}

function apply(b) {
  // 1) Closure clock at the top center of the map + hover tooltip below it.
  const chip = `${W}/HeaderStatus/ClosureChip`;
  moveKeepingScale(b, chip, { pos: [MAP_CENTER_X, HELP_ROW_Y] });
  const chipSize = b.getComponent(chip, UT).RectSize;
  // 2026-10-16: the remaining ticks sit centred in the chip (just right of centre, clear of the clock icon)
  // instead of hugging its right edge; the red -N spent-time number floats to the right of them.
  moveKeepingScale(b, `${chip}/Value`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [12, 0], rect_size: [96, 38] });
  b.patchComponent(`${chip}/Value`, T, { HorizontalAlignment: 2, VerticalAlignment: 512 });
  b.touchReceive(`${chip}/HoverArea`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [chipSize.x, chipSize.y] });
  b.sprite(`${chip}/Tip`, { anchor: "bottom-center", pivot: [0.5, 1], pos: [0, -8], rect_size: [340, 48],
    image_ruid: TIP_PANEL, sprite_type: 1, color: { r: 0.11, g: 0.08, b: 0.06, a: 0.95 }, raycast: false, enable: false });
  label(b, `${chip}/Tip/Label`, { rect_size: [320, 40], size: 22, bold: false, color: { r: 1, g: 0.957, b: 0.839, a: 1 } });

  // 2) The header port badge is retired; its binding (HeaderPortText) stays valid but hidden.
  b.patch(`${W}/HeaderStatus/PortStatusBadge`, { enable: false });

  // 3) Escape button card: "탈출 포트" over [clock icon][ticks] or a centered "개방".
  const status = `${W}/CommandPanel/EscapeButton/PortStatus`;
  b.empty(status, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [328, 144], enable: false });
  label(b, `${status}/Title`, { pos: [0, 28], rect_size: [296, 50], size: 28 });
  b.sprite(`${status}/Icon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-30, -26], rect_size: [36, 36],
    image_ruid: CLOCK.ruid, sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false });
  b.patchComponent(`${status}/Icon`, S, { PreserveSprite: 1 });
  label(b, `${status}/Value`, { pivot: [0, 0.5], pos: [-6, -26], rect_size: [150, 48], size: 32, alignment: 3 });
  label(b, `${status}/State`, { pos: [0, -26], rect_size: [296, 48], size: 32, enable: false });

  // 4) Status panel 30% shorter from the bottom; the incident line stays where it was.
  moveKeepingScale(b, `${W}/CommandPanel/StatusGroup`,
    { pos: [720, STATUS.top - STATUS.height / 2], rect_size: [432, STATUS.height] });

  // 5) Bag grows upward into the freed space, bottom edge unchanged.
  const bagTop = STATUS.top - STATUS.height - BAG.gap;
  const bagHeight = bagTop - BAG.bottom;
  moveKeepingScale(b, `${W}/InventoryRoot`, { pos: [720, (bagTop + BAG.bottom) / 2], rect_size: [432, bagHeight] });
  moveKeepingScale(b, `${W}/InventoryRoot/LossEffects`, { rect_size: [432, bagHeight] });
  return b;
}

module.exports = { apply };
if (require.main === module) {
  const b = apply(UIBuilder.read(FILE));
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ManualExplorationUI", entities: b.listEntities().length }));
}
