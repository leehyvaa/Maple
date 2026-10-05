"use strict";

// Full-screen red-edge vignette for the dungeon low-HP warning. It is the first child of the party HUD
// ScreenRoot, so it shows/hides with the HUD and renders behind the member cards and boss card.
// The sprite is white; LowHealthVignettePresenterLogic tints it from UIPresentationRuleData.
const VIGNETTE_RUID = "cee34171458d430ab7b3da27189d5c78";
const VIGNETTE_PATH = "ScreenRoot/LowHealthVignette";
const VIGNETTE_MLUA = "RootDesk/MyDesk/Shared/Presentation/LowHealthVignettePresenterLogic.mlua";

function applyLowHealthVignette(b) {
  b.sprite(VIGNETTE_PATH, {
    anchor: "stretch",
    pos: [0, 0],
    image_ruid: VIGNETTE_RUID,
    sprite_type: 0,
    color: { r: 0.72, g: 0.02, b: 0.03, a: 0 },
    raycast: false,
    enable: false,
  });
  const root = "/ui/PartyStatusHudUI/ScreenRoot";
  const siblings = b.listEntities()
    .filter((e) => e.path.startsWith(root + "/") && !e.path.slice(root.length + 1).includes("/"))
    .filter((e) => e.path !== `${root}/LowHealthVignette`)
    .map((e) => ({ path: e.path, order: b.find(e.path).jsonString.displayOrder || 0 }))
    .sort((left, right) => left.order - right.order);
  b.patch(VIGNETTE_PATH, { display_order: 0 });
  siblings.forEach((entry, index) => b.patch(entry.path, { display_order: index + 1 }));
  return b;
}

function bindLowHealthVignette(b) {
  b.injectBindings(VIGNETTE_MLUA, { Vignette: VIGNETTE_PATH });
  return b;
}

module.exports = { applyLowHealthVignette, bindLowHealthVignette, VIGNETTE_RUID };
