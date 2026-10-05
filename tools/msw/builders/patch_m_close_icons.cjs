"use strict";
// M window close buttons (2026-10-03). These windows scale their Window by ~1.19, and the close buttons were
// left behind:
// - LiveOps: the legacy 88px Icon filled the whole 88 square (no frame showing).
// - Mailbox: a 0.67 scale shrank the touch target to ~70 with a 56px Icon.
// Both now follow the blue-sky close standard: the button is an effective 88 square (UIScale = 1 / ancestor
// scale per axis), the legacy Icon is off, and a 52px icon-close ThemeIcon (about 60%) is centred. Idempotent.
// Usage: node tools/msw/builders/patch_m_close_icons.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const U = "MOD.Core.UITransformComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 };
const TARGETS = [
  ["LiveOpsEventBoardUI", "ScreenRoot/SafeArea/Window/CloseButton"],
  ["MailboxUI", "ScreenRoot/SafeArea/Window/CloseButton"],
];

function ancestorScale(b, ui, rel) {
  // Per axis: the M windows scale x and y differently.
  const product = { x: 1, y: 1 };
  const parts = rel.split("/");
  for (let i = 1; i < parts.length; i++) {
    const t = b.getComponent(`/ui/${ui}/${parts.slice(0, i).join("/")}`, U);
    product.x *= t?.UIScale?.x ?? 1;
    product.y *= t?.UIScale?.y ?? 1;
  }
  return product;
}

function applyMCloseIcon(b, ui, rel) {
  const a = ancestorScale(b, ui, rel);
  const scale = { x: 1 / a.x, y: 1 / a.y, z: 1 };
  b.patchComponent(rel, U, { RectSize: { x: 88, y: 88 }, UIScale: scale, Scale: { ...scale } });
  if (b.find(`${rel}/Icon`)) b.patch(`${rel}/Icon`, { enable: false });
  if (!b.find(`${rel}/ThemeIcon`)) b.sprite(`${rel}/ThemeIcon`, { image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [52, 52], raycast: false });
  b.patch(`${rel}/ThemeIcon`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [52, 52], enable: true });
  b.patchComponent(`${rel}/ThemeIcon`, S, { ImageRUID: { DataId: r["icon-close"] }, Type: 0, Color: white, RaycastTarget: false });
  return b;
}

module.exports = { applyMCloseIcon, TARGETS };

if (require.main === module) {
  for (const [ui, rel] of TARGETS) {
    const file = path.join(root, "ui", ui + ".ui");
    const b = UIBuilder.read(file);
    applyMCloseIcon(b, ui, rel);
    b.write(file, { lint: true, strict: true });
  }
  console.log(JSON.stringify({ output: TARGETS.map(([n]) => "ui/" + n), closeIcons: TARGETS.length }));
}
