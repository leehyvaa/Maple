"use strict";
// Map bottom row aligned with the supply gauge (2026-10-19 feedback). 야영하기 + gap + 전술행동 span exactly the
// supply bar (SupplyChip/Track), and the bar sits right under them with the same left and right ends. The gauge's
// icon stays left of the bar, so the whole row starts just right of the escape card that moved under the portrait
// rail (patch_manual_map_landmarks_ui.cjs; run that first). The cooldown captions and the camp icon keep their
// places relative to their buttons, and the tactical row stays centred over 전술행동. Derived from the file each run,
// so it is idempotent; run it after the tactical-menu and landmark patches.
// Usage: node tools/msw/builders/patch_manual_action_row_align.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui", "ManualExplorationUI" + "." + "ui");
const U = "MOD.Core.UITransformComponent";
const W = "ScreenRoot/Window";
const COMMAND = `${W}/CommandPanel`;
const CHIP = `${W}/HeaderStatus/SupplyChip`;
// Gap between the escape card's right edge and the gauge icon.
const ICON_GAP = 12;

const b = UIBuilder.read(FILE);
const t = (p) => b.getComponent(p, U);
function moveKeepingScale(p, options) {
  // patch() rebuilds the transform and resets Scale/UIScale; carry them over.
  const before = t(p);
  const scale = before.Scale ? { ...before.Scale } : null;
  const uiScale = before.UIScale ? { ...before.UIScale } : null;
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], ...options });
  const after = t(p);
  if (scale) after.Scale = scale;
  if (uiScale) after.UIScale = uiScale;
}
for (const p of [COMMAND, `${W}/HeaderStatus`]) {
  const layer = t(p);
  if (layer.anchoredPosition.x !== 0 || layer.RectSize.x !== 1920) throw new Error(`${p} is not the centred window layer`);
}

// Gauge: the chip's left edge is the icon's; the bar (Track) is offset inside the chip.
const chip = t(CHIP), icon = t(`${CHIP}/Icon`), track = t(`${CHIP}/Track`);
const escape = t(`${COMMAND}/EscapeButton`);
const escapeRight = escape.anchoredPosition.x + escape.RectSize.x / 2;
const iconLeftInChip = icon.anchoredPosition.x - icon.RectSize.x / 2 + chip.RectSize.x / 2;
if (iconLeftInChip !== 0) throw new Error("SupplyChip/Icon no longer starts at the chip's left edge");
const chipLeft = escapeRight + ICON_GAP;
const chipX = chipLeft + chip.RectSize.x / 2;
const barLeft = chipX + track.anchoredPosition.x - track.RectSize.x / 2;
const barWidth = track.RectSize.x;
moveKeepingScale(CHIP, { pos: [chipX, chip.anchoredPosition.y], rect_size: [chip.RectSize.x, chip.RectSize.y] });

// Buttons: same gap as authored, two equal widths filling the bar.
const a1 = t(`${COMMAND}/Action1Button`), a2 = t(`${COMMAND}/Action2Button`);
const gap = (a2.anchoredPosition.x - a2.RectSize.x / 2) - (a1.anchoredPosition.x + a1.RectSize.x / 2);
const width = (barWidth - gap) / 2;
const a1x = barLeft + width / 2, a2x = barLeft + width + gap + width / 2;
const moves = [
  // [path, old centre x, new centre x]
  [`${COMMAND}/Action1CooldownText`, a1.anchoredPosition.x, a1x],
  [`${COMMAND}/Action2CooldownText`, a2.anchoredPosition.x, a2x],
  // The tactical row (patch_tactical_menu_ui.cjs, 보급하기 from patch_manual_map_landmarks_ui.cjs) is centred on 전술행동.
  ...["TacticalSupplyBtn", "TacticalAmbushBtn", "TacticalTraceBtn"].map((name) => [`${COMMAND}/${name}`, a2.anchoredPosition.x, a2x]),
];
const campIcon = t(`${COMMAND}/Action1Button/CampIcon`);
// The camp icon keeps its distance from the button's left edge.
const campLeftInset = campIcon.anchoredPosition.x + a1.RectSize.x / 2;
for (const [p, from, to] of moves) {
  const c = t(p);
  moveKeepingScale(p, { pos: [c.anchoredPosition.x + (to - from), c.anchoredPosition.y], rect_size: [c.RectSize.x, c.RectSize.y] });
}
moveKeepingScale(`${COMMAND}/Action1Button`, { pos: [a1x, a1.anchoredPosition.y], rect_size: [width, a1.RectSize.y] });
moveKeepingScale(`${COMMAND}/Action2Button`, { pos: [a2x, a2.anchoredPosition.y], rect_size: [width, a2.RectSize.y] });
moveKeepingScale(`${COMMAND}/Action1Button/CampIcon`,
  { pos: [campLeftInset - width / 2, campIcon.anchoredPosition.y], rect_size: [campIcon.RectSize.x, campIcon.RectSize.y] });

// ActivityRoot/Title already fails L013 at HEAD (top-anchored inside a stretched root); lint still runs.
b.write(FILE, { lint: true, strict: false });
console.log(JSON.stringify({ chipX, barLeft, barRight: barLeft + barWidth, gap, width, a1x, a2x,
  rowLeft: a1x - width / 2, rowRight: a2x + width / 2 }));
