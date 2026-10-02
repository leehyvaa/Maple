"use strict";
// Mailbox (MailboxUI) columns share one band: the list panel (below the source tabs) and the detail
// panel end on the same bottom edge, and a footer row underneath holds "claim all" on the left and
// the status line on the right, so hiding "claim all" never leaves a hole beside a taller panel.
// Detail children are re-spaced proportionally to the shorter card (idempotent: only from 632).
// Usage: node tools/msw/builders/patch_mailbox_layout_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "MailboxUI" + ".ui");
const W = "ScreenRoot/SafeArea/Window";
const U = "MOD.Core.UITransformComponent", T = "MOD.Core.TextGUIRendererComponent";
const b = UIBuilder.read(FILE);
const abs = (p) => `/ui/MailboxUI/${p}`;

// patch() rebuilds the transform and resets the scale; copy the live scale first and restore it.
function move(p, pos, size) {
  const t = b.getComponent(abs(p), U) || {};
  const scale = { ...(t.UIScale || { x: 1, y: 1, z: 1 }) };
  const patch = { pos };
  if (size) patch.rect_size = size;
  b.patch(p, patch);
  b.patchComponent(p, U, { UIScale: scale, Scale: { ...scale } });
}
const tf = (p) => b.getComponent(abs(p), U);

// Shared band: tabs top 304, panels bottom -270, footer row centred at -322.
const D = `${W}/DetailPanel`;
const authored = tf(D).RectSize.y === 632;
const k = 574 / 632;
if (authored) {
  for (const e of b.listEntities()) {
    const rel = e.path.split("/").slice(3).join("/");
    if (!rel.startsWith(`${D}/`) || rel.split("/").length !== D.split("/").length + 1) continue;
    const t = tf(rel);
    move(rel, [t.anchoredPosition.x, Math.round(t.anchoredPosition.y * k)]);
  }
  // The body text loses height so it clears the attachment label below it.
  move(`${D}/DetailText`, [0, 65], [720, 180]);
}
move(D, [300, 17], [780, 574]);
move(`${W}/ListPanel`, [-405, -25], [590, 490]);
move(`${W}/ListEmpty`, [-405, -25]);
move(`${W}/ClaimAllButton`, [-405, -322], [590, 72]);
move(`${W}/StatusText`, [300, -322], [780, 40]);
// Right-aligned so the status line closes the detail column instead of floating mid-footer.
b.patchComponent(`${W}/StatusText`, T, { HorizontalAlignment: 4, VerticalAlignment: 512 });

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/MailboxUI", rescaledDetail: authored }));
