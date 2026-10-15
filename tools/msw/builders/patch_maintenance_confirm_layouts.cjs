// Member-detail confirm popups (2026-10-09 player feedback).
// - ReleaseConfirm: one red release button centred at the bottom, a close X at the top-right, the transfer
//   bonus (and, when the member has bound gear, the equipment sale) as meso rows, then two fixed notes.
//   The auction start price row is gone because the releaser never receives the winning bid.
// - PromotionConfirmPopup: cancel left / yellow promote right, large icon chips for each condition in the
//   middle of the window, and a note that every tier caps the level until the member promotes.
// - InstructorPicker: the instructor card sits between the left/right arrows with its name on top and a
//   page counter; cancel / unassign / assign line up underneath with assign (primary) on the right.
// Run patch_popup_backdrop_film.cjs afterwards so the backdrop frame and dismiss strips follow the size.
// The 56px close X buttons get their 88 touch area from patch_touch_hit_area.cjs (TouchArea children).
// Reapply-safe: creators upsert by path and every geometry value is absolute.
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require(path.join(root, "tools/msw/builders/lib/project_ui_builder.cjs"));
const { SOLID_RUID } = require(path.join(root, "tools/msw/builders/lib/ui_solid_strip_policy.cjs"));
const T = "MOD.Core.UITransformComponent", S = "MOD.Core.SpriteGUIRendererComponent", X = "MOD.Core.TextGUIRendererComponent";

const RUID = {
  danger: "580795061026453ab8799b90fd1acbb4", accent: "c44efbc7036f465f90789982b6c6a61d",
  primary: "9d7402423b994eb9b8bc2112b2ded4f9", neutral: "7f63a8c392644f75bf670122c4e99292",
  closeButton: "eb226e248a0d467a9a2e35b10c78ad23", closeIcon: "80c82c8b7b484fe1bcdecaf0027f1811",
  meso: "af1d69e034b449bfb12a736c42bb9c72", level: "fee69ad62ff846eb8b09aa3ee3b607fa",
  rowPanel: "9ffc2b3369314e468c540876d574c5a2",
};
const NAVY = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const BUTTON_NAVY = { r: 0.12, g: 0.22, b: 0.38, a: 1 };
const WHITE = { r: 1, g: 1, b: 1, a: 1 };
const GOLD = { r: 0.694, g: 0.478, b: 0.094, a: 1 };

const file = path.join(root, "ui", "ExpeditionMaintenanceUI" + "." + "ui");
const b = UIBuilder.read(file);

function text(p, opts) {
  // Plain label in the window's Maple font; text is filled at runtime.
  b.text(p, "", { anchor: opts.anchor || "middle-center", pos: opts.pos, rect_size: opts.size, size: opts.fs,
    color: opts.color || NAVY, alignment: opts.align ?? 4, bestfit: opts.bestfit ?? false, min_size: 12, max_size: opts.fs });
  b.patchComponent(p, X, { Font: "Maple", FontStyle: opts.bold ? 1 : 0, Overflow: opts.overflow ?? 0 });
}
function icon(p, ruid, opts) {
  b.sprite(p, { anchor: opts.anchor, pos: opts.pos, rect_size: opts.size, image_ruid: ruid, color: "#FFFFFF", sprite_type: 0 });
  b.patchComponent(p, S, { PreserveSprite: 0, RaycastTarget: false });
}
function skin(p, ruid, fontColor) {
  b.patchComponent(p, S, { ImageRUID: { DataId: ruid }, Color: WHITE, Type: 1 });
  if (fontColor) b.patchComponent(p, X, { FontColor: fontColor });
}
function order(parent, names) {
  // Sibling order is draw order; every listed child gets an explicit slot so nothing ties.
  names.forEach((name, index) => b.patch(parent + "/" + name, { display_order: index }));
}

// ---- Release ---------------------------------------------------------------------------------------
const R = "ScreenRoot/Window/CharacterTab/ReleaseConfirm";
b.patch(R, { rect_size: [640, 540] });
b.patch(R + "/Title", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -32], rect_size: [480, 48] });
b.patch(R + "/ReleaseQuoteText", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 136], rect_size: [560, 80] });
b.patchComponent(R + "/ReleaseQuoteText", X, { FontSize: 26, MaxSize: 26, BestFit: true, Overflow: 2 });
for (const [row, y] of [["PayoutRow", 48], ["SaleRow", -24]]) {
  const p = R + "/" + row;
  b.sprite(p, { anchor: "middle-center", pos: [0, y], rect_size: [540, 64], image_ruid: RUID.rowPanel, color: "#FFFFFF", sprite_type: 1 });
  b.patchComponent(p, S, { RaycastTarget: false });
  text(p + "/Label", { anchor: "middle-left", pos: [28, 0], size: [260, 40], fs: 24, align: 3 });
  icon(p + "/Icon", RUID.meso, { anchor: "middle-right", pos: [-184, 0], size: [40, 40] });
  text(p + "/Amount", { anchor: "middle-right", pos: [-28, 0], size: [150, 40], fs: 28, bold: true, color: GOLD, align: 3 });
  b.patch(p, { enable: false });
}
text(R + "/NoteText", { pos: [0, -116], size: [576, 96], fs: 20, align: 3, bestfit: true });
b.patch(R + "/ReleaseConfirmButton", { anchor: "bottom-center", pivot: [0.5, 0], pos: [0, 24], rect_size: [280, 80] });
skin(R + "/ReleaseConfirmButton", RUID.danger, WHITE);
// The cancel button becomes the window's close X; its click handler (SupportCancelRelease) is unchanged.
const close = R + "/ReleaseCancelButton";
b.patch(close, { anchor: "top-right", pivot: [0.5, 0.5], pos: [-46, -42], rect_size: [56, 56] });
b.patchComponent(close, S, { ImageRUID: { DataId: RUID.closeButton }, Color: WHITE, Type: 0 });
b.patchComponent(close, X, { FontColor: { ...WHITE, a: 0 } });
icon(close + "/ThemeCloseIcon", RUID.closeIcon, { anchor: "middle-center", pos: [0, 0], size: [33.6, 33.6] });
order(R, ["Backdrop", "PanelFrame", "Title", "ReleaseQuoteText", "PayoutRow", "SaleRow", "NoteText",
  "ReleaseConfirmButton", "ReleaseCancelButton", "DismissOutsideLeft", "DismissOutsideRight", "DismissOutsideTop", "DismissOutsideBottom"]);
// The red button asks once more in a small window ("정말 대원을 방출하시겠습니까?"): the same red release button at
// the bottom and a close X at the top-right. It replaces the quote (2026-10-10): the runtime hides the quote's
// content and keeps only its dim film, so the film stays the popup's own Backdrop. This window's Backdrop is a
// transparent tap surface registered in the dismiss catalog; an outside tap / Escape / the X end the whole flow.
function finalConfirm(owner, frameSource, slot) {
  // Small "really ...?" window that replaces a confirm popup: question, one red action button, a close X.
  const F = owner + "/FinalConfirm";
  b.empty(F, { anchor: "middle-center", pos: [0, 0], rect_size: [520, 300] });
  b.sprite(F + "/Backdrop", { anchor: "middle-center", pos: [0, 0], rect_size: [8000, 8000], image_ruid: "2860136c06ab075439721c027de365af",
    color: { r: 0, g: 0, b: 0, a: 0 }, raycast: true, sprite_type: 1 });
  b.patchComponent(F + "/Backdrop", S, { Color: { r: 0, g: 0, b: 0, a: 0 } });
  if (!b.hasComponent(F + "/Backdrop", "MOD.Core.ButtonComponent")) b.addComponent(F + "/Backdrop", "MOD.Core.ButtonComponent");
  b.patchComponent(F + "/Backdrop", "MOD.Core.ButtonComponent", { Transition: 0 });
  // Explicit size: a stretch child with a zero rect drew nothing at runtime (2026-10-10, "panel turned transparent").
  b.sprite(F + "/Frame", { anchor: "middle-center", pos: [0, 0], rect_size: [520, 300] });
  b.upsertComponent(F + "/Frame", S, { ...structuredClone(b.getComponent(frameSource, S)), RaycastTarget: true });
  text(F + "/Question", { pos: [0, 44], size: [440, 96], fs: 30, bold: true, bestfit: true });
  b.button(F + "/CloseButton", "", { anchor: "top-right", pos: [-44, -42], rect_size: [56, 56], image_ruid: RUID.closeButton, sprite_type: 0 });
  b.patch(F + "/CloseButton", { pivot: [0.5, 0.5] });
  b.patchComponent(F + "/CloseButton", S, { Color: WHITE, Type: 0 });
  icon(F + "/CloseButton/ThemeCloseIcon", RUID.closeIcon, { anchor: "middle-center", pos: [0, 0], size: [33.6, 33.6] });
  b.button(F + "/ReleaseButton", "", { anchor: "bottom-center", pos: [0, 28], rect_size: [260, 80], image_ruid: RUID.danger, sprite_type: 1, font_size: 28 });
  b.patch(F + "/ReleaseButton", { pivot: [0.5, 0] });
  skin(F + "/ReleaseButton", RUID.danger, WHITE);
  b.patchComponent(F + "/ReleaseButton", X, { Font: "Maple", FontStyle: 1, FontColor: WHITE });
  order(F, ["Backdrop", "Frame", "Question", "CloseButton", "ReleaseButton"]);
  b.patch(F, { enable: false, display_order: slot }); // above the popup and its dismiss strips
}
finalConfirm(R, R + "/PanelFrame", 13);

// ---- Promotion -------------------------------------------------------------------------------------
// The condition rows are large chips in the middle of the window (2026-10-09 feedback: the old 22px lines
// ran the label and the amount to opposite edges). ExpeditionMaintenancePresenterLogic.LayoutPromotionRows
// places the visible chips at runtime: level and meso full width, extra materials two per line.
const P = "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup";
b.patch(P, { rect_size: [760, 720] });
b.patch(P + "/Title", { pos: [0, -30] });
b.patchComponent(P + "/Title", X, { FontSize: 34, FontStyle: 1 });
b.patch(P + "/CharacterSummary", { pos: [0, -84], rect_size: [680, 40] });
b.patchComponent(P + "/CharacterSummary", X, { FontSize: 26, BestFit: true, MaxSize: 26, MinSize: 16 });
b.patch(P + "/RequirementTitle", { enable: false });
const rows = ["LevelRow", "CostRow1", "CostRow2", "CostRow3", "CostRow4", "CostRow5", "CostRow6"];
rows.forEach((row, i) => {
  const p = P + "/" + row;
  b.patch(p, { anchor: "top-center", pivot: [0.5, 1], pos: [0, -136 - 72 * i], rect_size: [600, 60] });
  b.sprite(p + "/Bg", { anchor: "stretch", pos: [0, 0], rect_size: [0, 0], image_ruid: RUID.rowPanel, color: "#FFFFFF", sprite_type: 1 });
  b.patchComponent(p + "/Bg", S, { RaycastTarget: false });
  icon(p + "/Icon", row === "LevelRow" ? RUID.level : RUID.meso, { anchor: "middle-left", pos: [22, 0], size: [44, 44] });
  text(p + "/NameText", { anchor: "middle-left", pos: [80, 0], size: [250, 44], fs: 26, bold: true, align: 3, bestfit: true });
  b.patch(p + "/NameText", { pivot: [0, 0.5] });
  text(p + "/AmountText", { anchor: "middle-right", pos: [-24, 0], size: [250, 44], fs: 28, bold: true, align: 5, bestfit: true });
  b.patch(p + "/AmountText", { pivot: [1, 0.5] });
  order(p, ["Bg", "Icon", "NameText", "AmountText"]);
});
text(P + "/CapNoteText", { anchor: "bottom-center", pos: [0, 164], size: [680, 60], fs: 21, align: 4, bestfit: true });
b.patch(P + "/CapNoteText", { pivot: [0.5, 0] });
b.patch(P + "/StatusText", { pos: [0, 122], rect_size: [680, 36] });
b.patch(P + "/CancelButton", { pos: [-140, 24], rect_size: [240, 88] });
b.patch(P + "/ConfirmButton", { pos: [140, 24], rect_size: [240, 88] });
skin(P + "/ConfirmButton", RUID.accent, BUTTON_NAVY);
order(P, ["Backdrop", "PanelFrame", "Title", "CharacterSummary", "RequirementTitle", ...rows, "CapNoteText", "StatusText",
  "CancelButton", "ConfirmButton", "DismissOutsideLeft", "DismissOutsideRight", "DismissOutsideTop", "DismissOutsideBottom"]);

// ---- Equipment sale (warehouse / equipment tab) ------------------------------------------------------
// 2026-10-10 feedback: the sale price shows in the first window, the sale button sits alone in the middle
// with a close X at the top-right, and selling asks once more in the same small window as the release.
// The film is cut around the selected item and the detail panel (Shade tiles, placed at runtime by
// ExpeditionMaintenanceInteractionSupportLogic.LayoutConfirmSpotlight); the full Backdrop is the fallback.
const E = "ScreenRoot/Window/EquipmentTab/ConfirmPopup";
b.patch(E, { rect_size: [640, 420] });
b.patch(E + "/Title", { anchor: "top-center", pivot: [0.5, 1], pos: [0, -30], rect_size: [480, 48] });
b.patchComponent(E + "/Title", X, { FontSize: 32, MaxSize: 32, FontStyle: 1 });
b.patch(E + "/MessageText", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 74], rect_size: [560, 72] });
b.patchComponent(E + "/MessageText", X, { FontSize: 26, MaxSize: 26, BestFit: true, FontStyle: 1 });
{
  const p = E + "/PriceRow";
  b.sprite(p, { anchor: "middle-center", pos: [0, -14], rect_size: [540, 64], image_ruid: RUID.rowPanel, color: "#FFFFFF", sprite_type: 1 });
  b.patchComponent(p, S, { RaycastTarget: false });
  text(p + "/Label", { anchor: "middle-left", pos: [28, 0], size: [240, 40], fs: 24, align: 3 });
  icon(p + "/Icon", RUID.meso, { anchor: "middle-right", pos: [-184, 0], size: [40, 40] });
  text(p + "/Amount", { anchor: "middle-right", pos: [-28, 0], size: [150, 40], fs: 28, bold: true, color: GOLD, align: 3 });
  b.patch(p, { enable: false });
}
b.patch(E + "/ConfirmButton", { anchor: "bottom-center", pivot: [0.5, 0], pos: [0, 28], rect_size: [280, 80] });
skin(E + "/ConfirmButton", RUID.danger, WHITE);
b.patchComponent(E + "/ConfirmButton", X, { FontSize: 28, MaxSize: 28, FontStyle: 1 });
{
  const close = E + "/CancelButton";
  b.patch(close, { anchor: "top-right", pivot: [0.5, 0.5], pos: [-46, -42], rect_size: [56, 56] });
  b.patchComponent(close, S, { ImageRUID: { DataId: RUID.closeButton }, Color: WHITE, Type: 0 });
  b.patchComponent(close, X, { FontColor: { ...WHITE, a: 0 } });
  icon(close + "/ThemeCloseIcon", RUID.closeIcon, { anchor: "middle-center", pos: [0, 0], size: [33.6, 33.6] });
}
// Tiles use the plain solid rectangle: the rounded dim sprite left lit notches where tiles meet at a hole's
// corners (2026-10-10 feedback: "corners stick out").
b.empty(E + "/Shade", { anchor: "middle-center", pos: [0, 0], rect_size: [0, 0] });
for (let i = 1; i <= 12; i++) {
  b.sprite(E + "/Shade/Tile" + i, { anchor: "middle-center", pos: [0, 0], rect_size: [10, 10], image_ruid: SOLID_RUID,
    color: { r: 0, g: 0, b: 0, a: 0.65 }, raycast: false, sprite_type: 0 });
  b.patchComponent(E + "/Shade/Tile" + i, S, { ImageRUID: { DataId: SOLID_RUID }, Type: 0, PreserveSprite: 0 });
  b.patch(E + "/Shade/Tile" + i, { enable: false });
}
order(E, ["Backdrop", "Shade", "PanelFrame", "Title", "MessageText", "PriceRow", "ConfirmButton", "CancelButton",
  "DismissOutsideLeft", "DismissOutsideRight", "DismissOutsideTop", "DismissOutsideBottom"]);
finalConfirm(E, E + "/PanelFrame", 12);

// ---- Instructor picker -----------------------------------------------------------------------------
const I = "ScreenRoot/Window/MemberChrome/InstructorPicker";
// A centred modal like the other confirm windows: the skin moves to PanelFrame so a full-screen Backdrop can
// draw under it, and tapping the backdrop closes the picker (MaintenanceInstructorLayoutLogic wires it).
b.patch(I, { pos: [0, 0] });
const pickerSprite = b.getComponent(I, S);
if (!b.find(I + "/PanelFrame")) {
  b.sprite(I + "/PanelFrame", { anchor: "middle-center", pos: [0, 0], rect_size: [760, 420] });
  b.upsertComponent(I + "/PanelFrame", S, { ...structuredClone(pickerSprite), RaycastTarget: false });
  b.patchComponent(I, S, { Color: { ...pickerSprite.Color, a: 0 } });
}
// Explicit size: the stretch 0x0 frame resolved to nothing at runtime, so the picker's buttons floated
// over the dim with no window behind them (2026-10-15, same fix as FinalConfirm/Frame).
b.patch(I + "/PanelFrame", { anchor: "middle-center", pos: [0, 0], rect_size: [760, 420] });
b.sprite(I + "/Backdrop", { anchor: "middle-center", pos: [0, 0], rect_size: [8000, 8000], image_ruid: "2860136c06ab075439721c027de365af",
  color: { r: 0, g: 0, b: 0, a: 0.65 }, raycast: true, sprite_type: 1 });
if (!b.hasComponent(I + "/Backdrop", "MOD.Core.ButtonComponent")) b.addComponent(I + "/Backdrop", "MOD.Core.ButtonComponent");
b.patchComponent(I + "/Backdrop", "MOD.Core.ButtonComponent", { Transition: 0 });
b.patch(I + "/Title", { pos: [0, 164], rect_size: [700, 52] });
b.patchComponent(I + "/Title", X, { HorizontalAlignment: 2 });
b.sprite(I + "/Card", { anchor: "middle-center", pos: [0, 24], rect_size: [540, 208], image_ruid: RUID.rowPanel, color: "#FFFFFF", sprite_type: 1 });
b.patchComponent(I + "/Card", S, { RaycastTarget: false });
text(I + "/NameText", { pos: [0, 98], size: [500, 40], fs: 28, bold: true, bestfit: true });
b.patch(I + "/Summary", { pos: [0, 14], rect_size: [500, 116] });
b.patchComponent(I + "/Summary", X, { FontSize: 21, MaxSize: 21, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });
text(I + "/PageText", { pos: [0, -60], size: [200, 28], fs: 18, color: { ...NAVY, a: 0.7 } });
for (const [name, x] of [["Previous", -322], ["Next", 322]]) {
  b.patch(I + "/" + name, { pos: [x, 24], rect_size: [88, 88] });
  b.patchComponent(I + "/" + name, X, { FontSize: 48, MaxSize: 48, FontStyle: 1 });
}
const buttons = [["Cancel", -232, RUID.neutral], ["Unassign", 0, RUID.neutral], ["Assign", 232, RUID.primary]];
for (const [name, x, ruid] of buttons) {
  // 88 tall: the shared touch minimum (16_UI_Implementation_Spec, audit_ui_qa TOUCH_TARGET); 84 regressed it.
  b.patch(I + "/" + name, { pos: [x, -150], rect_size: [208, 88] });
  skin(I + "/" + name, ruid, WHITE);
  b.patchComponent(I + "/" + name, X, { FontSize: 28, BestFit: true, MaxSize: 28, Overflow: 0 });
}
order(I, ["Backdrop", "PanelFrame", "Card", "Title", "NameText", "Summary", "PageText", "Previous", "Next", "Cancel", "Unassign", "Assign"]);

b.write(file);
console.log("ok release/promotion/instructor layouts");
