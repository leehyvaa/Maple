"use strict";
// Remaining SimpleFantasy surfaces on hub screens (2026-10-03), found by scanning every .ui for light,
// non-volume sprites that no runtime theme replaces:
//   ExpeditionDispatchUI ManualEmergencyConfirmRoot: Core_Panel/Panel_01 window, Btn_W190 cancel and red confirm.
//   HeadquartersUI Window/CrystalTooltip: Core_Panel/Panel_01 card with a flat blue solid accent line; ShopUI's
//   copy of the same tooltip already used panel-window and the divider part, so HOME now matches it.
// Geometry, texts and bindings are unchanged. Idempotent.
// Usage: node tools/msw/builders/patch_hub_legacy_popups_blue_sky.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { orderedChildren } = require("./lib/ui_display_order.cjs");

const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const skin = (b, p, art, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: r[art] }, Type: type, Color: white });
const ink = (b, p, color) => b.patchComponent(p, T, { FontColor: color, OutlineWidth: 0 });

function applyDispatchEmergencyConfirm(b) {
  const W = "ScreenRoot/ManualEmergencyConfirmRoot/Window";
  skin(b, W, "panel-window");
  for (const n of ["Title", "Body"]) ink(b, `${W}/${n}`, navy);
  // Yes abandons or claims the stale manual run, so it keeps the danger colour.
  skin(b, `${W}/YesButton`, "button-danger-safe");
  ink(b, `${W}/YesButton`, white);
  skin(b, `${W}/NoButton`, "button-secondary-safe");
  ink(b, `${W}/NoButton`, white);
  // The confirm was authored between Dim and the full-screen Window, so opening it drew nothing over the
  // dispatch screen and the emergency exit could never be confirmed. It now draws last.
  const kids = orderedChildren(b, "/ui/ExpeditionDispatchUI/ScreenRoot").filter(n => n !== "ManualEmergencyConfirmRoot");
  [...kids, "ManualEmergencyConfirmRoot"].forEach((n, i) => b.patch(`ScreenRoot/${n}`, { display_order: i }));
  return b;
}

function applyHomeCrystalTooltip(b) {
  const W = "ScreenRoot/Window/CrystalTooltip";
  skin(b, W, "panel-window");
  skin(b, `${W}/Accent`, "divider", 0);
  for (const n of ["Body", "Hint"]) ink(b, `${W}/${n}`, navy);
  return b;
}

module.exports = { applyDispatchEmergencyConfirm, applyHomeCrystalTooltip };

if (require.main === module) {
  for (const [name, apply] of [["ExpeditionDispatchUI", applyDispatchEmergencyConfirm], ["HeadquartersUI", applyHomeCrystalTooltip]]) {
    const file = path.join(root, "ui", name + ".ui");
    const b = UIBuilder.read(file);
    apply(b);
    b.write(file, { lint: true, strict: true });
  }
  console.log(JSON.stringify({ output: ["ui/ExpeditionDispatchUI", "ui/HeadquartersUI"], hubLegacyPopups: true }));
}
