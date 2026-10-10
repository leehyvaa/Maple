"use strict";

// Touch hit-area cleanup that leaves every rendered pixel unchanged.
//
// Pattern: the button entity keeps its size, sprite, text, ColorTint transition,
// UUID and handlers. A direct child named "TouchArea" is added: a fully transparent
// (alpha 0) sprite with RaycastTarget=true, no input component of its own, fixed
// middle-center anchor, sized so the effective touch area reaches 88 px. A raycast
// hit on the child resolves upward to the parent ButtonComponent, so the click and
// the parent's press tint behave as before while the tappable area grows.
//
// Only targets whose enlarged hit area overlaps no other interactive sibling are
// listed (checked against authored and HEAD layout; see the plan §17.17.7). Targets
// whose runtime layout code rewrites the button (PlaceChrome, RenderGrowthControls)
// are fine here because the child keeps its own fixed size.

const path = require("path");
// This pass only adds hit areas; unrelated appearance policies have other owners.
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const TRANSFORM = "MOD.Core.UITransformComponent";
const MIN_TOUCH = 88;

// [relativePath, offsetX, offsetY] — offset is in the button's local units.
const HIT_AREAS = {
  HeadquartersUI: [
    ["ScreenRoot/Window/EnergyPurchaseButton", 0, 0],
    ["ScreenRoot/Window/ExpeditionHeader/ProfileButton", 0, 0],
  ],
  ExpeditionMaintenanceUI: [
    ["ScreenRoot/Window/TabBar/CharacterTabButton", 0, 0],
    ["ScreenRoot/Window/TabBar/InstructorTabButton", 0, 0],
    ["ScreenRoot/Window/MemberChrome/Record/Personality/Rename", 0, 0],
    // These three grow downward only: their top edge stays at the button's top so
    // the area does not reach SpecialTab/RaidPanel slots or Gallery/Quick/Appearance.
    ["ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterRecordButton", 0, -12],
    ["ScreenRoot/Window/Gallery/Instructors/Detail/Assign", 0, 0],
    ["ScreenRoot/Window/Gallery/Instructors/Detail/Unassign", 0, 0],
    // Compact 56px close X of the release/sale confirm windows and their "really?" FinalConfirm windows
    // (patch_maintenance_confirm_layouts.cjs). Shifted 2 down so the 88 area ends at the window's top edge.
    ["ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseCancelButton", 0, -2],
    ["ScreenRoot/Window/CharacterTab/ReleaseConfirm/FinalConfirm/CloseButton", 0, -2],
    ["ScreenRoot/Window/EquipmentTab/ConfirmPopup/CancelButton", 0, -2],
    ["ScreenRoot/Window/EquipmentTab/ConfirmPopup/FinalConfirm/CloseButton", 0, -2],
  ],
  OperationsAdminUI: [
    ["ScreenRoot/SafeArea/Window/PageHost/ActionPage/TemplatePicker", 0, 0],
    ["ScreenRoot/SafeArea/Window/PageHost/ActionPage/ReadRestriction", 0, 0],
    // Shifted 3 px down so the area stops below AccountsButton's bottom edge.
    ["ScreenRoot/SafeArea/Window/Intro", 0, -3],
    ["ScreenRoot/SafeArea/Window/Tutorial", 0, -3],
    ["ScreenRoot/SafeArea/Window/Invasion", 0, -3],
  ],
};

// EnergyIcon (HeadquartersUI) is intentionally NOT touched: it is a `uibutton`
// model instance whose ButtonComponent is inert (RaycastTarget=false, no handler,
// no binding). Removing only the component would leave the instance inconsistent
// with its model origin; converting the origin needs a field-preserving path.
const REMOVE_BUTTON = {};

function scaleOf(builder, entityPath) {
  // Product of UIScale from the entity up to (and including) the UI root, per axis.
  const rootPath = entityPath.split("/").slice(0, 3).join("/");
  const scale = [1, 1];
  for (let p = entityPath; ; p = p.slice(0, p.lastIndexOf("/"))) {
    const t = builder.getComponent(p, TRANSFORM);
    scale[0] *= Math.abs(t?.UIScale?.x ?? 1);
    scale[1] *= Math.abs(t?.UIScale?.y ?? 1);
    if (p === rootPath) break;
  }
  return scale;
}

function hitAreaSize(builder, buttonPath) {
  const t = builder.getComponent(buttonPath, TRANSFORM);
  if (!t) throw new Error(`missing transform: ${buttonPath}`);
  if (t.AnchorsMin.x !== t.AnchorsMax.x || t.AnchorsMin.y !== t.AnchorsMax.y) {
    throw new Error(`stretch-anchored button not supported: ${buttonPath}`);
  }
  // The child sits inside the button, so its effective scale is the button's chain.
  const [sx, sy] = scaleOf(builder, buttonPath);
  return [Math.max(t.RectSize.x, MIN_TOUCH / sx), Math.max(t.RectSize.y, MIN_TOUCH / sy)];
}

function apply(uiDir = path.join(__dirname, "..", "..", "..", "ui"), only = null) {
  const written = [];
  const names = new Set([...Object.keys(HIT_AREAS), ...Object.keys(REMOVE_BUTTON)]);
  for (const ui of names) {
    if (only && !only.includes(ui)) continue;
    const file = path.join(uiDir, `${ui}.ui`);
    const builder = UIBuilder.load(file);
    for (const [rel, ox, oy] of HIT_AREAS[ui] || []) {
      const buttonPath = `/ui/${ui}/${rel}`;
      if (!builder.hasComponent(buttonPath, "MOD.Core.ButtonComponent")) {
        throw new Error(`not a button: ${buttonPath}`);
      }
      const [w, h] = hitAreaSize(builder, buttonPath);
      builder.sprite(`${rel}/TouchArea`, {
        anchor: "middle-center", pivot: [0.5, 0.5], pos: [ox, oy], rect_size: [w, h],
        alpha: 0, raycast: true,
      });
    }
    for (const rel of REMOVE_BUTTON[ui] || []) {
      const target = `/ui/${ui}/${rel}`;
      if (builder.hasComponent(target, "MOD.Core.ButtonComponent")) {
        builder.removeComponent(target, "MOD.Core.ButtonComponent");
      }
    }
    builder.write(file);
    written.push(ui);
  }
  return written;
}

module.exports = { HIT_AREAS, REMOVE_BUTTON, MIN_TOUCH, hitAreaSize, apply };

if (require.main === module) {
  console.log("written:", apply().join(", "));
}
