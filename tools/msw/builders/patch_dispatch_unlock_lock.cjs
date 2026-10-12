"use strict";
// Progressive dungeon unlock (2026-10-11): every dungeon row gets a hidden padlock and a short locked label.
// ExpeditionDispatchUILogic.RenderDungeonButton enables them only for rows the server lists as locked.
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const D = "ScreenRoot/Window/Content/DungeonStep";
const X = "MOD.Core.UITransformComponent", T = "MOD.Core.TextGUIRendererComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
// Authored padlock (PresentationAssetData UI.FACILITY_SLOT.LOCKED); runtime re-reads the catalog RUID.
const LOCK_RUID = "dada4d7ab7ad4bf2a1cf17b099ce0150";

function apply(b) {
  for (let i = 1; i <= 5; i++) {
    const p = `${D}/Dungeon${i}Button`, t = b.getComponent(p, X);
    const sx = Math.abs(t.UIScale.x), sy = Math.abs(t.UIScale.y);
    // Effective pixels: 44px padlock 18px from the right edge, label right-aligned 10px left of it.
    const icon = `${p}/LockIcon`;
    if (!b.find(icon)) {
      b.sprite(icon, { anchor: "middle-right", pivot: [1, 0.5], pos: [-18 / sx, 0],
        rect_size: [44 / sx, 44 / sy], image_ruid: LOCK_RUID, raycast: false, enable: false });
    }
    b.patchComponent(icon, S, { PreserveSprite: 0, Type: 0, RaycastTarget: false,
      Color: { r: 1, g: 1, b: 1, a: 1 } });
    const label = `${p}/LockLabel`;
    if (!b.find(label)) {
      b.text(label, "", { anchor: "middle-right", pivot: [1, 0.5], pos: [-(18 + 44 + 10) / sx, 0],
        rect_size: [200 / sx, 72 / sy], size: 25 / sy, min_size: 20 / sy, max_size: 25 / sy,
        bestfit: true, overflow: 1, alignment: 5, color: "#4D525C", enable: false });
    }
    b.patchComponent(label, T, { Font: "Maple", FontStyle: 1, RaycastTarget: false });
  }
  return b;
}

module.exports = { apply };
if (require.main === module) {
  apply(UIBuilder.read("ui/ExpeditionDispatchUI.ui")).write("ui/ExpeditionDispatchUI.ui",
    { lint: true, strict: true });
}
