"use strict";
// Auto exploration (AutoExplorationUI) moves from the flat legacy skin to the volume blue-sky parts
// used by the home, maintenance and shop screens: glossy window with a dark-blue header bar, square
// close/help buttons with icons, ice-blue content panels, light rows behind each option group, navy
// glossy option buttons (the selected strategy turns yellow at runtime) and primary CTA buttons.
// Usage: node tools/msw/builders/patch_auto_exploration_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "AutoExplorationUI" + ".ui");
const W = "ScreenRoot/Window";
const U = "MOD.Core.UITransformComponent", S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const b = UIBuilder.read(FILE);
const has = (p) => !!b.find(p);

function skin(p, id, type = 1) { b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, Color: white }); }
function label(p, color, extra = {}) { b.patchComponent(p, T, { FontColor: color, OutlineWidth: 0, ...extra }); }
// patch() rebuilds the transform and resets the scale; copy the live scale first and restore it.
function place(p, pos, size) {
  const t = b.getComponent(`/ui/AutoExplorationUI/${p}`, U) || {};
  const scale = { ...(t.UIScale || { x: 1, y: 1, z: 1 }) };
  const patch = { pos };
  if (size) patch.rect_size = size;
  b.patch(p, patch);
  b.patchComponent(p, U, { UIScale: scale, Scale: { ...scale } });
}
function icon(p, id, size) {
  if (!has(p)) b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: size, raycast: false });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: 0, Color: white });
}

// Window: glossy frame plus the dark-blue header strip that carries the title.
skin(W, "panel-window");
const header = `${W}/BlueSkyHeader`;
if (!has(header)) b.sprite(header, { image_ruid: r["header-window-soft-blue"], sprite_type: 1, color: "#FFFFFF", anchor: "top-center", pivot: [0.5, 1], pos: [0, 0], rect_size: [1320, 72], raycast: false });
b.patch(header, { display_order: 0 });
b.listEntities()
  .filter(e => e.path.startsWith(`/ui/AutoExplorationUI/${W}/`) && !e.path.slice(`/ui/AutoExplorationUI/${W}/`.length).includes("/") && e.name !== "BlueSkyHeader")
  .map(e => ({ e, order: b.find(e.path).jsonString.displayOrder }))
  .sort((x, y) => x.order - y.order)
  .forEach(({ e }, i) => b.patch(`${W}/${e.name}`, { display_order: 1 + i }));
b.patch(`${W}/Title`, { anchor: "top-center", pivot: [0.5, 0.5], pos: [0, -36], rect_size: [760, 60] });
label(`${W}/Title`, white, { FontSize: 40, MaxSize: 40, MinSize: 24, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });

// Square close/help buttons with icons centred on the header corners. They stay at full 88 scale (a 0.75
// scale shrank the touch area to 66 and failed audit_ui_qa), so they overhang the 72px strip by 8 each side.
for (const [name, id, x] of [["CloseButton", "icon-close", -48], ["ContextHelpButton", "icon-help", 48]]) {
  const p = `${W}/${name}`;
  skin(p, "button-square", 0);
  b.setComponentEnabled(p, T, false);
  b.patch(p, { pos: [x, -36], rect_size: [88, 88] });
  b.patchComponent(p, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  if (has(`${p}/Icon`)) b.patch(`${p}/Icon`, { enable: false });
  icon(`${p}/ThemeIcon`, id, [52, 52]);
  b.patch(`${p}/ThemeIcon`, { rect_size: [52, 52] });
}

// Content panels share one ice-blue card below the header.
for (const name of ["DispatchPanel", "WaitingPanel", "ReplayPanel", "CompletePanel"]) {
  skin(`${W}/${name}`, "panel-content");
  place(`${W}/${name}`, [0, -38], [1240, 720]);
}
skin(`${W}/ContextHelpPanel/Card`, "panel-window");
for (const p of ["HelpTitle", "HelpBody"]) label(`${W}/ContextHelpPanel/Card/${p}`, navy);

// Option groups sit on light rows; option buttons are navy glossy, CTAs are primary.
const D = `${W}/DispatchPanel`;
// The rows are now opaque, so they move to the back of the panel instead of drawing over the buttons.
// display_order only sets the value, so the remaining children are renumbered after the rows.
const rows = ["PrimaryGroup", "BehaviorGroup", "TokenGroup"];
rows.forEach((g, i) => {
  skin(`${D}/${g}`, "panel-row");
  b.patch(`${D}/${g}`, { display_order: i });
});
b.listEntities()
  .filter(e => e.path.startsWith(`/ui/AutoExplorationUI/${D}/`) && !e.path.slice(`/ui/AutoExplorationUI/${D}/`.length).includes("/") && !rows.includes(e.name))
  .map(e => ({ e, order: b.find(e.path).jsonString.displayOrder }))
  .sort((x, y) => x.order - y.order)
  .forEach(({ e }, i) => b.patch(`${D}/${e.name}`, { display_order: rows.length + i }));
const secondary = [
  `${D}/MonsterHuntButton`, `${D}/BalanceButton`, `${D}/TreasureButton`, `${D}/BossButton`, `${D}/PartyHuntButton`,
  `${D}/FarmToggleButton`, `${D}/HuntTokenButton`, `${D}/AvoidTokenButton`, `${D}/CooperateTokenButton`,
  `${W}/WaitingPanel/CancelButton`, `${W}/WaitingPanel/RefreshButton`, `${W}/ReplayPanel/ReplayNextButton`,
  `${W}/ReplayPanel/ReplaySpeed1Button`, `${W}/ReplayPanel/ReplaySpeed2Button`, `${W}/ReplayPanel/ReplaySpeed4Button`];
for (const p of secondary) { skin(p, "button-secondary-safe"); label(p, white); }
// Each option row gets a small caption on its top-left corner; rows move apart to make room.
const rowLayout = { PrimaryGroup: 140, MonsterHuntButton: 140, BalanceButton: 140, TreasureButton: 140, BossButton: 140, PartyHuntButton: 140,
  BehaviorGroup: -20, FarmToggleButton: -20, TokenGroup: -20, HuntTokenButton: -20, AvoidTokenButton: -20, CooperateTokenButton: -20 };
for (const [name, y] of Object.entries(rowLayout)) {
  const t = b.getComponent(`/ui/AutoExplorationUI/${D}/${name}`, U);
  place(`${D}/${name}`, [t.anchoredPosition.x, y]);
}
for (const [name, key, x, y] of [["PrimaryCaption", "ui.auto.group.primary", -540, 216], ["BehaviorCaption", "ui.auto.group.behavior", -535, 56],
  ["TokenCaption", "ui.auto.group.token", -225, 56]]) {
  const p = `${D}/${name}`;
  // 24pt: the audit_ui_qa readability floor (22 read too small on mobile).
  if (!has(p)) b.text(p, key, { pos: [x + 150, y], rect_size: [300, 32], size: 24 });
  b.patch(p, { pos: [x + 150, y], rect_size: [300, 32] });
  b.patchComponent(p, T, { Text: key, IsLocalizationKey: true, AllowAutomaticTranslation: true, Font: "Maple", FontSize: 24, FontStyle: 1,
    FontColor: navy, OutlineWidth: 0, HorizontalAlignment: 1, VerticalAlignment: 512, BestFit: false });
}
place(`${D}/DirectiveText`, [0, -126]);

for (const p of [`${D}/DispatchButton`, `${W}/WaitingPanel/ClaimButton`, `${W}/ReplayPanel/ReplaySkipButton`, `${W}/CompletePanel/ReturnButton`]) {
  skin(p, "button-primary-safe");
  label(p, white);
}
for (const p of [`${D}/Guide`, `${D}/Overview`, `${D}/DirectiveText`, `${W}/WaitingPanel/WaitingText`, `${W}/WaitingPanel/Hint`,
  `${W}/WaitingPanel/CancelHint`, `${W}/ReplayPanel/ReplayText`, `${W}/CompletePanel/CompleteText`]) label(p, navy);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/AutoExplorationUI" }));
