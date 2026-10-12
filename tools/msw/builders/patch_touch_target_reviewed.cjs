"use strict";

// Reviewed touch-target geometry for fixed-anchor buttons.
// Every entry was checked against HEAD: no new sibling overlap, the entity is not
// re-sized/re-positioned at runtime, it is not a recycle/grid template, and it is
// not an icon-only button whose sprite would stretch. Only UITransform geometry
// fields are written; scale, rotation, platform flags, components and UUIDs stay.
//
// Historically excluded clusters below are now owned by patch_remaining_ui_qa.cjs:
// - GrowthTab Primary/Secondary/PolicyPanel stat grids: 88-tall cells overlap the
//   section headings and footer buttons inside the available band.
// - Gallery/Quick panels, Instructors Detail Members/Assign/Unassign: no vertical room.
// - ContextHelpPanel CloseButton: full-panel stretch backdrop, not a small control.
// - TabBar tab buttons, GrowthTab/CustomSaveButton, OperationsAdmin Editor/Toggle:
//   runtime layout logic rewrites their size/position.
// - HeadquartersUI HUD icon buttons: the button sprite is the icon; needs a separate
//   icon + hit-area structure. OperationsAdmin Grid/ItemTemplate: recycle template.
// - Changes that created new overlaps with sibling text/controls.

const path = require("path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { touchAreaSize, effectiveRectSize } = require("../audit_ui_qa.cjs");

const TRANSFORM = "MOD.Core.UITransformComponent";

// [relativePath, width, height, anchoredX, anchoredY]; anchors are fixed and unchanged.
const TARGETS = {
  ExpeditionDispatchUI: [
    ["ScreenRoot/Window/Content/Footer/AutoExploreToggle", 270, 88],
    ["ScreenRoot/Window/Content/Footer/ConfirmMembersButton", 260, 88],
    ["ScreenRoot/Window/Content/Footer/HistoryButton", 240, 88],
    ["ScreenRoot/Window/Content/MembersStep/SquadAnalysis/Equipment", 390, 88],
  ],
  AutoExplorationUI: [
    ["ScreenRoot/Window/ContextHelpPanel/Card/DismissButton", 160, 88],
  ],
  FacilityManagementUI: [
    ["ScreenRoot/Window/ContextHelpPanel/Card/DismissButton", 160, 88],
  ],
  OperationsAdminUI: [
    // The pre-workspace Tab1-6 strip was removed on 2026-10-10 (sidebar navigation replaced it).
    ["ScreenRoot/SafeArea/Window/Content/Editor/TemplatePicker", 678, 88],
    ["ScreenRoot/SafeArea/Window/New", 302, 88],
    // CategoryBar items are 64-tall tabs with a TouchArea, owned by patch_operations_admin_category_band.cjs.
    ["ScreenRoot/SafeArea/Window/PageHost/ResultPage/CancelPending", 348, 88],
  ],
  ExpeditionMaintenanceUI: [
    ...["Balanced", "Offense", "Survival", "Exploration", "Farming"].map((n) =>
      [`ScreenRoot/Window/GrowthTab/PolicyPanel/PresetPanel/${n}PolicyButton`, 184, 88]),
    ["ScreenRoot/Window/CharacterTab/AvatarPanel/SkillLoadoutButton", 286, 88],
    ["ScreenRoot/Window/EquipmentTab/DismantleButton", 525, 220],
    ["ScreenRoot/Window/EquipmentTab/EngravingButton", 525, 220],
    ...[["WEAPON", 565], ["ARMOR", 565], ["ACCESSORY", 565], ["CONSUMABLE", 565], ["MATERIAL", 550], ["SKILL_STONE", 550]]
      .map(([n, w]) => [`ScreenRoot/Window/WarehouseTabs/${n}`, w, 220]),
    ["ScreenRoot/Window/Gallery/Footer/Previous", 88, 88],
    ["ScreenRoot/Window/Gallery/Footer/Next", 88, 88],
    ["ScreenRoot/Window/MemberChrome/Header/Previous", 88, 88],
    ["ScreenRoot/Window/MemberChrome/Header/Next", 88, 88],
    ...[0, 1, 2].map((i) => [`ScreenRoot/Window/MemberChrome/Header/Tab${i}`, 180, 88]),
    ["ScreenRoot/Window/MemberChrome/Header/Close", 88, 88],
    ...["Promote", "Instructor", "Retire", "Release"].map((n) => [`ScreenRoot/Window/MemberChrome/Footer/${n}`, 320, 88]),
    ["ScreenRoot/Window/MemberChrome/Record/Activity/Active", 160, 88],
    ["ScreenRoot/Window/MemberChrome/Record/Activity/Retired", 160, 88],
    // The centred instructor modal (patch_maintenance_confirm_layouts.cjs, 2026-10-09) owns placement:
    // arrows beside the card, Cancel/Unassign/Assign in one row. This pass only keeps the 88 minimum, so the
    // retired toolbar positions are no longer written (they would stack the arrows on the button row).
    ["ScreenRoot/Window/MemberChrome/InstructorPicker/Previous", 88, 88],
    ["ScreenRoot/Window/MemberChrome/InstructorPicker/Next", 88, 88],
    ["ScreenRoot/Window/MemberChrome/InstructorPicker/Assign", null, 88],
    ["ScreenRoot/Window/MemberChrome/InstructorPicker/Unassign", null, 88],
    ["ScreenRoot/ItemDialogs/Picker/Window/EquipmentDetail/Previous", 88, 88],
    ["ScreenRoot/ItemDialogs/Picker/Window/EquipmentDetail/Next", 88, 88],
    ...[0, 1, 2].map((i) => [`ScreenRoot/ItemDialogs/Picker/Window/EquipmentDetail/Type${i}`, 176, 88]),
  ],
};

function applyGeometry(builder, target, width, height, x, y) {
  const t = builder.getComponent(target, TRANSFORM);
  if (!t) throw new Error(`missing transform: ${target}`);
  if (t.AnchorsMin.x !== t.AnchorsMax.x || t.AnchorsMin.y !== t.AnchorsMax.y) {
    throw new Error(`stretch anchor not supported: ${target}`);
  }
  const w = width == null ? t.RectSize.x : width;
  const h = height == null ? t.RectSize.y : height;
  // This pass owns minimum input size, not a later producer's visual layout.
  // Count both the control and a validated transparent child in physical pixels.
  const hit = touchAreaSize(builder, { path: target });
  const input = effectiveRectSize(builder, { path: target });
  if (hit) for (let axis = 0; axis < 2; axis++) input[axis] = Math.max(input[axis], hit[axis]);
  const size = {
    x: input[0] >= 88 ? t.RectSize.x : Math.max(t.RectSize.x, w),
    y: input[1] >= 88 ? t.RectSize.y : Math.max(t.RectSize.y, h),
  };
  const pos = { x: x == null ? t.anchoredPosition.x : x, y: y == null ? t.anchoredPosition.y : y };
  const px = t.Pivot.x, py = t.Pivot.y;
  builder.patchComponent(target, TRANSFORM, {
    RectSize: size,
    anchoredPosition: pos,
    OffsetMin: { x: pos.x - size.x * px, y: pos.y - size.y * py },
    OffsetMax: { x: pos.x + size.x * (1 - px), y: pos.y + size.y * (1 - py) },
  });
}

function apply(uiDir = path.join(__dirname, "..", "..", "..", "ui"), only = null) {
  const written = [];
  for (const [ui, list] of Object.entries(TARGETS)) {
    if (only && !only.includes(ui)) continue;
    const file = path.join(uiDir, `${ui}.ui`);
    const builder = UIBuilder.load(file);
    for (const [rel, w, h, x, y] of list) applyGeometry(builder, `/ui/${ui}/${rel}`, w, h, x, y);
    builder.write(file);
    written.push(ui);
  }
  return written;
}

module.exports = { TARGETS, applyGeometry, apply };

if (require.main === module) {
  console.log("written:", apply().join(", "));
}
