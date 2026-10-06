"use strict";
// Scout headquarters as a full-screen L page that mirrors the clinic. Ticket balances are
// icon chips in the shared header (left of the facility-point chip, like the shop's
// currencies); the headquarters level is a badge beside the title with a scout-duration
// chip; potential odds are a proportional colour bar with a fixed five-column legend
// instead of text lines. Three large slot cards and the preference / status / upgrade row
// follow. Geometry is in FacilityManagementUI Window units (1600x840), the same space as
// Clinic. Bound UUIDs (FacilityManagementUILogic / FacilityClinicUILogic) are kept.
// Usage: node tools/msw/builders/patch_scout_fullscreen_blue_soft.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui", "FacilityManagementUI" + ".ui");
const WIN = "ScreenRoot/Window";
const P = `${WIN}/ScoutFocusPanel`;
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 }, slate = { r: 0.28, g: 0.38, b: 0.52, a: 1 }, white = { r: 1, g: 1, b: 1, a: 1 };
const unit = { x: 1, y: 1, z: 1 };
// Potential bands from common to rare.
const BAND_COLORS = ["#8FA3BF", "#5CC48E", "#4C9BE8", "#A879E8", "#F2B33D"];
// Item catalog icons for the two scout tickets (GrowthItemCatalogData scout_ticket / promotion_speed_ticket).
const TICKET_ICON = "097a215b206e470b9c10bfe89cf0e0aa", INSTANT_ICON = "77f6bf5cb7824eca90e471183794947c";

const b = UIBuilder.read(FILE);

function place(p, pos, size, anchor = "middle-center", pivot = [0.5, 0.5]) {
  b.patch(p, { anchor, pivot, pos, rect_size: size });
  b.patchComponent(p, U, { UIScale: unit, Scale: unit });
}
function style(p, size, color, { bold = false, fit = false, align = 2 } = {}) {
  b.patchComponent(p, T, { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: align,
    VerticalAlignment: 512, BestFit: fit, MinSize: Math.min(14, size), MaxSize: size, OutlineWidth: 0, Overflow: 0 });
}
function sprite(p, ruid, pos, size, { type = 0, color = "#FFFFFF", anchor, pivot } = {}) {
  if (!b.find(p)) b.sprite(p, { image_ruid: ruid, sprite_type: type, color, pos, rect_size: size, raycast: false });
  place(p, pos, size, anchor, pivot);
  b.patchComponent(p, S, { ImageRUID: { DataId: ruid }, Type: type, RaycastTarget: false });
}
function text(p, pos, size, fontSize, color, opts = {}) {
  if (!b.find(p)) b.text(p, "", { pos, rect_size: size, size: fontSize });
  place(p, pos, size, opts.anchor, opts.pivot);
  style(p, fontSize, color, opts);
}
function hex(c) { return { r: parseInt(c.slice(1, 3), 16) / 255, g: parseInt(c.slice(3, 5), 16) / 255, b: parseInt(c.slice(5, 7), 16) / 255, a: 1 }; }

// Header ticket chips: created here, styled as the shop's navy capsule with the facility-point chip by
// patch_facility_header_chips.cjs (runtime placement: UILargeScreenLayoutLogic.PlaceFacilityHeaderChips).
for (const [name, x, icon] of [["ScoutInstantChip", -365, INSTANT_ICON], ["ScoutTicketChip", -543, TICKET_ICON]]) {
  const chip = `${WIN}/${name}`;
  sprite(chip, r["chip-navy"], [x, -16], [168, 72], { anchor: "top-right", pivot: [1, 1] });
  sprite(`${chip}/ThemeIcon`, icon, [-50, 0], [40, 40]);
  text(`${chip}/ValueText`, [20, 0], [96, 48], 28, white, { bold: true });
  b.patch(chip, { enable: false });
}
require("./patch_facility_header_chips.cjs").applyFacilityHeaderChips(b);

// The card occupies exactly the clinic's rectangle so both facility pages line up.
place(P, [0, -30], [1480, 660]);
b.patchComponent(P, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white });

// Title with icon, level badge and scout-duration chip.
place(`${P}/Title`, [0, 282], [900, 62]);
style(`${P}/Title`, 36, navy, { bold: true });
sprite(`${P}/Title/ThemeIcon`, r["icon-scout"], [-250, 0], [64, 64]);
sprite(`${P}/Title/LevelBadge`, r["chip-navy"], [262, 0], [112, 48]);
text(`${P}/Title/LevelBadge/Value`, [0, 0], [104, 40], 24, white, { bold: true });
sprite(`${P}/Title/DurationChip`, r["panel-row-ivory"], [404, 0], [150, 48]);
sprite(`${P}/Title/DurationChip/ThemeIcon`, r["icon-calendar"], [-48, 0], [32, 32]);
text(`${P}/Title/DurationChip/Value`, [16, 0], [96, 40], 22, navy, { bold: true });
b.patch(`${P}/WalletText`, { enable: false });
b.patch(`${P}/Info`, { enable: false });

// Potential odds: caption, proportional bar and a fixed five-column legend.
const RATES = `${P}/Rates`;
if (!b.find(RATES)) b.empty(RATES, { pos: [0, 186], rect_size: [1320, 96] });
place(RATES, [0, 186], [1320, 96]);
text(`${RATES}/Caption`, [-590, 18], [130, 36], 24, navy, { bold: true, align: 1, anchor: "middle-center" });
sprite(`${RATES}/Track`, r["bar-track"], [70, 18], [1180, 26]);
const BAR = `${RATES}/Bar`;
if (!b.find(BAR)) b.empty(BAR, { pos: [70, 18], rect_size: [1160, 14] });
place(BAR, [70, 18], [1160, 14]);
BAND_COLORS.forEach((color, i) => {
  const seg = `${BAR}/Seg${i + 1}`;
  sprite(seg, r["solid-rectangle"], [0, 0], [100, 14], { anchor: "middle-left", pivot: [0, 0.5] });
  b.patchComponent(seg, S, { Color: hex(color) });
  const legend = `${RATES}/Legend${i + 1}`;
  // Five equal columns under the bar (bar spans x -515..655).
  const lx = -515 + 234 * (i + 0.5);
  if (!b.find(legend)) b.empty(legend, { pos: [lx, -26], rect_size: [230, 36] });
  place(legend, [lx, -26], [230, 36]);
  // Dot + one rich-text label "60~69  55.0%" (range slate, chance navy), centred in the column.
  sprite(`${legend}/Dot`, r["solid-rectangle"], [-78, 0], [16, 16]);
  b.patchComponent(`${legend}/Dot`, S, { Color: hex(color) });
  text(`${legend}/Range`, [24, 0], [176, 32], 21, slate, { bold: true, align: 1 });
  if (b.find(`${legend}/Percent`)) b.patch(`${legend}/Percent`, { enable: false });
});
place(`${P}/ThemeDivider`, [0, 120], [1320, 2]);
place(`${P}/ThemeDivider/ThemeLeaf`, [640, 6], [32, 32]);

// Three large slot cards.
for (let i = 1; i <= 3; i++) {
  const slot = `${P}/Slot${i}`;
  place(slot, [(i - 2) * 470, -48], [440, 300]);
  place(`${slot}/Title`, [0, 116], [400, 52]);
  style(`${slot}/Title`, 27, white, { bold: true });
  place(`${slot}/ThemeSlotIcon`, [0, 40], [96, 96]);
  place(`${slot}/StatusText`, [0, -36], [400, 64]);
  style(`${slot}/StatusText`, 23, navy, { fit: true });
  // The running slot replaces the send action with one centred instant-completion action.
  place(`${slot}/ActionButton`, [0, -104], [300, 68]);
  style(`${slot}/ActionButton`, 24, white, { bold: true, fit: true });
  place(`${slot}/InstantButton`, [0, -104], [300, 68]);
  style(`${slot}/InstantButton`, 21, white, { bold: true, fit: true });
}

// Bottom row: preference (left), sync status (centre), upgrade at the clinic's position.
place(`${P}/Preference`, [-520, -276], [380, 80]);
style(`${P}/Preference`, 24, white, { bold: true, fit: true });
place(`${P}/MessageText`, [0, -276], [600, 56]);
style(`${P}/MessageText`, 21, slate, { fit: true });
place(`${P}/Upgrade`, [600, -276], [240, 88]);
style(`${P}/Upgrade`, 27, white, { bold: true });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/FacilityManagementUI" }));
