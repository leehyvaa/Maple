"use strict";
// Full-screen popup roots that were authored as a dark translucent backdrop (#080D16/#090D16 ~93%)
// and later repainted by the blue-sky pass with opaque panel-content artwork (2026-10-03 UI tour):
// the dialog then opened on a full-screen white sheet that hid the screen behind it. Their names do
// not end in Dim/Dimmer and they are not in the dismiss catalog, so lib/ui_modal_film_policy.cjs
// does not see them; this script restores the shared M-window film on exactly these roots.
// Idempotent. Pass --check to report without writing.
// Usage: node tools/msw/builders/patch_popup_root_films.cjs [--check]
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { DIM_RUID, FILM } = require("./lib/ui_modal_film_policy.cjs");

const root = path.resolve(__dirname, "../../..");
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const TARGETS = {
  MagicEngravingUI: ["ScreenRoot/InheritanceDialog"],
  ShopUI: ["ScreenRoot/StarterWeaponDialog"],
  // The screen root itself was painted with opaque panel-content under a 23% Dimmer, so the
  // window sat on a grey sheet; the root becomes see-through and the Dimmer carries the film.
  MutationDifficultyEditUI: ["ScreenRoot/Dimmer"],
};
const CLEAR_ROOTS = { MutationDifficultyEditUI: ["ScreenRoot"] };
const check = process.argv.includes("--check");

let pending = 0;
for (const [name, paths] of Object.entries(TARGETS)) {
  const file = path.join(root, "ui", name + ".ui");
  const log = console.log; console.log = () => {};
  const b = UIBuilder.read(file);
  console.log = log;
  let changed = 0;
  for (const p of paths) {
    const sprite = b.getComponent(`/ui/${name}/${p}`, SPRITE);
    if (sprite.ImageRUID?.DataId === DIM_RUID && Math.abs((sprite.Color?.a ?? 1) - FILM.a) < 0.01) continue;
    console.log(`${check ? "OPAQUE" : "FILM"} /ui/${name}/${p}`);
    b.patchComponent(`/ui/${name}/${p}`, SPRITE, {
      ImageRUID: { DataId: DIM_RUID }, Type: 1, FillCenter: true, Color: { ...FILM }, RaycastTarget: true,
    });
    changed++;
  }
  for (const p of CLEAR_ROOTS[name] || []) {
    const sprite = b.getComponent(`/ui/${name}/${p}`, SPRITE);
    if ((sprite.Color?.a ?? 1) === 0) continue;
    console.log(`${check ? "OPAQUE" : "CLEAR"} /ui/${name}/${p}`);
    b.patchComponent(`/ui/${name}/${p}`, SPRITE, { Color: { ...sprite.Color, a: 0 } });
    changed++;
  }
  pending += changed;
  if (!check && changed > 0) {
    console.log = () => {};
    b.write(file, { lint: true, strict: true });
    console.log = log;
  }
}
console.log(`popup root films: ${pending} ${check ? "opaque root(s) found" : "restored"}`);
if (check && pending > 0) process.exitCode = 1;
