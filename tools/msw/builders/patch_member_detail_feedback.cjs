"use strict";
// Member detail playtest feedback (2026-10-02):
// - The ability stars sat at y 334, straddling the header's bottom edge above the portrait card; they now sit
//   inside the card's top margin, above the portrait's head room.
// - The radar scale caption ("눈금 0-20 · 장비·특성 반영") hung below the radar and touched the first stat row;
//   it now closes the "능력치" heading line on the right.
// - The footer actions (승급·교관 배정·은퇴하기·방출하기) move up so the gap above them matches the margin below.
// - Gallery card names are no longer covered by the portrait (see the card block below).
// - The instructor side panel shrinks to the character panel's frame (see the instructor block below).
// Usage: node tools/msw/builders/patch_member_detail_feedback.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionMaintenanceUI" + ".ui");
const W = "ScreenRoot/Window", C = `${W}/CharacterTab`;
const U = "MOD.Core.UITransformComponent", T = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);
const abs = (p) => `/ui/ExpeditionMaintenanceUI/${p}`;

// patch() rebuilds the transform and resets the scale; keep the authored scale.
function move(p, pos, size) {
  const t = b.getComponent(abs(p), U) || {};
  const scale = { ...(t.UIScale || { x: 1, y: 1, z: 1 }) };
  b.patch(p, size ? { pos, rect_size: size } : { pos });
  b.patchComponent(p, U, { UIScale: scale, Scale: { ...scale } });
}

// Portrait card spans y -306..314; the portrait box has ~40 units of head room above the hair.
// Stars sit at 296 with the "현재능력 N / 잠재력 N" line right under them in navy (the light #DCE5F4 copy was
// unreadable on the ice card), and the portrait drops 16 so the hair clears that line. The separate
// "능력 / 잠재력" caption repeated the value line's words and is hidden.
const A = `${C}/AvatarPanel`;
move(`${A}/AbilityRating`, [-628, 296]);
b.patch(`${A}/AbilityRating/Label`, { enable: false });
move(`${A}/AbilityRating/Values`, [0, -30], [360, 22]);
b.patchComponent(`${A}/AbilityRating/Values`, T, { FontColor: { r: 0.29, g: 0.35, b: 0.47, a: 1 }, FontSize: 17 });
move(`${A}/CharacterAvatar`, [-628, 108]);
// Heading row is DetailPanel y 280 = Radar-local 172; right edge matches the radar's 250 half-width.
move(`${C}/DetailPanel/Radar/ScaleLabel`, [60, 172], [380, 30]);
b.patchComponent(`${C}/DetailPanel/Radar/ScaleLabel`, T, { HorizontalAlignment: 4, VerticalAlignment: 512 });
// Panels end at -306 and the window at -450: an 88-high footer centred at -376 leaves 26 above and 30 below.
move(`${W}/MemberChrome/Footer`, [0, -376]);

// Gallery cards (180x224): the avatar renders above the name band regardless of sibling order, and with
// PreserveAvatar=AspectOnly its feet reach below the portrait box, so they covered the top of the name. The
// portrait shrinks 118 -> 100 and rises to 48; name, promotion and stars pack toward the card bottom
// (name -62, promotion -82, stars -98 in card space) so the name starts below the feet.
const cell = `${W}/Gallery/RosterGrid/Template`;
const card = b.find(`${cell}/MotionContent`) ? `${cell}/MotionContent` : cell;
move(`${card}/Avatar`, [0, 48]);
move(`${card}/Avatar/Portrait`, [0, 0], [100, 100]);
move(`${card}/Band/Name`, [0, 6]);
move(`${card}/Band/Promotion`, [0, -14]);
move(`${card}/AbilityRating`, [0, -98]);

// Gallery summary panel: the same faint "능력 / 잠재력" caption and light value line as the detail card.
const Q = `${W}/Gallery/Quick/AbilityRating`;
b.patch(`${Q}/Label`, { enable: false });
b.patchComponent(`${Q}/Values`, T, { FontColor: { r: 0.29, g: 0.35, b: 0.47, a: 1 } });

// Instructor tab: its side panel was 708x900 at y 16, taller than the window body (it rose into the tab row and
// ran past the right edge). It now uses the character Quick panel's frame (544x840 at y -18) with the same
// top-to-bottom rhythm: portrait, name, summary, assigned members, record, assign/unassign.
const I = `${W}/Gallery/Instructors/Detail`;
const quick = b.getComponent(abs(`${W}/Gallery/Quick`), U);
move(I, [quick.anchoredPosition.x, quick.anchoredPosition.y], [quick.RectSize.x, quick.RectSize.y]);
// The large-screen layout widens x positions and widths of these children (~1.265x on PC, the same as the
// Quick panel's 430 -> 544), so horizontal values below are authored before that widening.
move(`${I}/Avatar`, [0, 243], [350, 190]);
move(`${I}/Name`, [0, 110], [372, 48]);
move(`${I}/Summary`, [0, 20], [364, 120]);
for (let i = 1; i <= 6; i++) move(`${I}/Member${i}`, [((i - 1) % 3 - 1) * 120, i <= 3 ? -100 : -172]);
move(`${I}/Record`, [0, -252]);
move(`${I}/Assign`, [-94, -346]);
move(`${I}/Unassign`, [94, -346]);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI" }));
