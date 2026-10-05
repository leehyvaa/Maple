"use strict";
// Shared item-acquired overlay (2026-10-03). A semi-transparent navy film, a white flash, a light band,
// a rotating burst and a blue-sky title ribbon frame one centred row of item cards that pop in together.
// Art: the eight `reward-*` parts in Docs/Assets/HomeBlueSoftVolumeAssets.json (group D3vBO).
// RewardAcquireOverlayLogic owns all motion; this file only authors the resting layout. Idempotent.
// Usage: node tools/msw/builders/build_reward_acquire_ui.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "RewardAcquireUI" + ".ui");
const MLUA = path.join(root, "RootDesk/MyDesk/Shared/UIShell/Motion/RewardAcquireOverlayLogic.mlua");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const SQUARE = "2860136c06ab075439721c027de365af";
const navy = "#173D67";

// Above every screen (MotionOverlayGroup 30, HelpOverlay 44); the logic re-sorts siblings at open so
// PopupGroup/ToastGroup still sit on top of the celebration.
// Re-runs upsert the existing tree so entity UUIDs (and the injected bindings) stay stable.
const b = require("node:fs").existsSync(FILE) ? UIBuilder.read(FILE) : new UIBuilder("RewardAcquireUI", 45, true);

function canvas(p) {
  b.upsertComponent(p, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent", GroupAlpha: 1, Interactable: true, BlocksRaycasts: true, Enable: true,
  });
}
function art(p, id, options) {
  b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", raycast: false, ...options });
}
function label(p, value, options) {
  b.text(p, value, { color: "#FFFFFF", bold: true, outline: true, outline_color: navy, outline_width: 3, ...options });
  b.patchComponent(p, T, { Font: "Maple", BestFit: true, MinSize: options.min || 18, MaxSize: options.size, Overflow: 1 });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
canvas("ScreenRoot");
// Tap target for skip/close; the alpha animates from 0 to 0.76 at open.
b.button("ScreenRoot/Dim", "", { rect_size: [7680, 4320], bg_color: { r: 0.03, g: 0.06, b: 0.15, a: 0 }, image_ruid: SQUARE, sprite_type: 1 });
b.patchComponent("ScreenRoot/Dim", "MOD.Core.ButtonComponent", { Transition: 0 });
b.sprite("ScreenRoot/ScreenFlash", { rect_size: [7680, 4320], image_ruid: SQUARE, sprite_type: 1, color: { r: 1, g: 1, b: 1, a: 0 }, raycast: false });

b.empty("ScreenRoot/Stage", { rect_size: [1920, 1080] });
art("ScreenRoot/Stage/Burst", "reward-burst", { pos: [0, 110], rect_size: [1100, 1100], alpha: 0 });
art("ScreenRoot/Stage/Band", "reward-glow-band", { pos: [0, -14], rect_size: [2300, 420], alpha: 0 });
art("ScreenRoot/Stage/Flash", "reward-flash", { pos: [0, 40], rect_size: [700, 700], alpha: 0 });
b.basicParticle("ScreenRoot/Stage/Particle", {
  particle_type: 25, color: "#FFE9A8", pos: [0, 0], rect_size: [400, 400], loop: false, play_on_enable: false,
  particle_size: 1.3, particle_count: 1.2,
});

b.empty("ScreenRoot/Stage/Items", { pos: [0, -24], rect_size: [1800, 640] });
b.empty("ScreenRoot/Stage/Items/Template", { rect_size: [220, 300], enable: false });
canvas("ScreenRoot/Stage/Items/Template");
const card = "ScreenRoot/Stage/Items/Template";
art(card + "/Glow", "reward-card-glow", { pos: [0, 36], rect_size: [252, 252], alpha: 0 });
b.empty(card + "/Body", { pos: [0, 36], rect_size: [176, 176] });
b.sprite(card + "/Body/Card", { image_ruid: r["reward-card"], sprite_type: 1, color: "#FFFFFF", rect_size: [176, 176], raycast: false });
b.sprite(card + "/Body/Icon", { image_ruid: r["icon-chest"], sprite_type: 0, color: "#FFFFFF", pos: [0, 6], rect_size: [118, 118], raycast: false });
b.patchComponent(card + "/Body/Icon", S, { PreserveSprite: 0 });
// Rect mask inset so the sheen never leaves the rounded card face.
b.mask(card + "/Body/ShineMask", { rect_size: [140, 140], softness: [8, 8] });
art(card + "/Body/ShineMask/Shine", "reward-shine", { pos: [-150, 0], rect_size: [64, 200], alpha: 0 });
label(card + "/Body/Count", "x1", { pos: [0, -60], rect_size: [156, 44], size: 30, min: 20, alignment: 5 });
art(card + "/Sparkle", "reward-sparkle", { pos: [80, 116], rect_size: [60, 60], alpha: 0 });
b.empty(card + "/Info", { pos: [0, -106], rect_size: [230, 64] });
canvas(card + "/Info");
label(card + "/Info/Name", "", { rect_size: [230, 64], size: 26, min: 18, alignment: 4 });

art("ScreenRoot/Stage/Ribbon", "reward-ribbon", { pos: [0, 300], rect_size: [768, 176] });
canvas("ScreenRoot/Stage/Ribbon");
label("ScreenRoot/Stage/Ribbon/Title", "보상 획득", { pos: [0, 4], rect_size: [520, 84], size: 50, min: 34, alignment: 4 });
// Text alpha would leave the outline behind, so the hint fades through its own group.
b.empty("ScreenRoot/Stage/HintGroup", { pos: [0, -440], rect_size: [900, 52] });
canvas("ScreenRoot/Stage/HintGroup");
label("ScreenRoot/Stage/HintGroup/Hint", "화면을 터치하면 닫힙니다", { rect_size: [900, 52], size: 28, min: 22, alignment: 4 });

b.write(FILE, {
  lint: true, strict: true,
  bind: {
    mlua: MLUA,
    props: {
      ScreenRoot: "ScreenRoot", Dim: "ScreenRoot/Dim", ScreenFlash: "ScreenRoot/ScreenFlash", Stage: "ScreenRoot/Stage",
      Burst: "ScreenRoot/Stage/Burst", Band: "ScreenRoot/Stage/Band", Flash: "ScreenRoot/Stage/Flash",
      Ribbon: "ScreenRoot/Stage/Ribbon", TitleText: "ScreenRoot/Stage/Ribbon/Title", Items: "ScreenRoot/Stage/Items",
      Template: "ScreenRoot/Stage/Items/Template", HintText: "ScreenRoot/Stage/HintGroup/Hint", Particle: "ScreenRoot/Stage/Particle",
    },
  },
});
console.log(JSON.stringify({ output: "ui/RewardAcquireUI", entities: b.listEntities().length }));
