"use strict";
// Mailbox in the approved Blue Soft Volume look (dispatch/warehouse references):
// navy glossy cards with item previews, a yellow selected tab/card, an ice-blue letter
// panel with a real attachment slot grid, and empty states for list and detail.
// Keeps every bound entity (MailboxUILogic property UUIDs) and only adds decoration.
// Usage: node tools/msw/builders/patch_mailbox_blue_soft_volume.cjs
//   then node tools/msw/builders/generate_localized_ui_bindings.cjs --publish (first run only).
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/MailboxUI.ui");
const W = "ScreenRoot/SafeArea/Window";
const LIST = W + "/ListPanel";
const CARD = LIST + "/ItemTemplate";
const D = W + "/DetailPanel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const white = { r: 1, g: 1, b: 1, a: 1 };
const navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const slate = { r: 0.29, g: 0.35, b: 0.47, a: 1 };
const H = { left: 1, center: 2, right: 4 }, V = { top: 256, middle: 512 };

const b = UIBuilder.read(FILE);

function place(p, pos, size, extra = {}) {
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size, ...extra });
}

function style(p, { size, color = navy, bold = false, h = H.center, v = V.middle, overflow = 1, fit = false, text, pad } = {}) {
  const patch = { Font: "Maple", FontSize: size, FontColor: color, FontStyle: bold ? 1 : 0, HorizontalAlignment: h,
    VerticalAlignment: v, Overflow: overflow, BestFit: fit, MinSize: Math.min(16, size), MaxSize: size,
    OutlineWidth: 0, Underlay: false };
  if (text !== undefined) patch.Text = text;
  if (pad) patch.Padding = pad;
  b.patchComponent(p, T, patch);
}

// Added parts are created once and patched afterwards, so localization flags written by
// generate_localized_ui_bindings.cjs survive a rerun.
function sprite(p, id, pos, size, { type = 0, color = "#FFFFFF", alpha = 1, order } = {}) {
  if (b.find(p)) place(p, pos, size);
  else b.sprite(p, { image_ruid: r[id], sprite_type: type, color, alpha, pos, rect_size: size, raycast: false });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, RaycastTarget: false });
  if (type === 0) b.patchComponent(p, S, { PreserveSprite: 1 });
  if (order != null) b.patch(p, { display_order: order });
}

function label(p, key, pos, size, opts) {
  if (b.find(p)) place(p, pos, size);
  else b.text(p, key, { pos, rect_size: size, size: opts.size });
  style(p, opts);
  b.patchComponent(p, S, { RaycastTarget: false });
  if (opts.order != null) b.patch(p, { display_order: opts.order });
}

function safeButton(p, id, pos, size, fontSize, color) {
  place(p, pos, size);
  b.patchComponent(p, "MOD.Core.UITransformComponent", { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: 1, Color: white });
  style(p, { size: fontSize, color, bold: true, overflow: 1, pad: { left: 16, right: 16, top: 0, bottom: 0 } });
}

// Header row: tabs under the dark title band, claim-all under the list.
safeButton(W + "/GeneralTab", "button-accent-safe", [-556, 272], [284, 72], 26, navy);
safeButton(W + "/MarketTab", "button-secondary-safe", [-254, 272], [284, 72], 26, white);
safeButton(W + "/ClaimAllButton", "button-accent-safe", [-405, -322], [590, 72], 26, navy);

// Mail list.
place(LIST, [-405, -18], [590, 500]);
// Card spacing (0,12) is applied by MailboxUILogic.OnBeginPlay; the validator rejects Vector2 script fields.
b.patchComponent(LIST, "script.RecycleScrollView", { Padding: { x: 17, y: 12, z: 17, w: 12 } });
place(CARD, [0, 0], [556, 112]);
b.patchComponent(CARD, S, { ImageRUID: { DataId: r["button-secondary-safe"] }, Type: 1, Color: white });
style(CARD, { size: 22, color: white });
sprite(CARD + "/MailIcon", "icon-mail", [-226, 4], [66, 66]);
sprite(CARD + "/NewDot", "notification-dot", [-198, 30], [22, 22], { order: 5 });
label(CARD + "/Title", "", [-44, 20], [290, 36], { size: 23, color: white, bold: true, h: H.left });
label(CARD + "/Sub", "", [-44, -20], [290, 30], { size: 18, color: { r: 0.76, g: 0.84, b: 0.98, a: 1 }, h: H.left });
for (let i = 1; i <= 3; i++) {
  const slot = `${CARD}/Preview${i}`;
  sprite(slot, "slot-dark", [126 + (i - 1) * 54, 0], [50, 50]);
  sprite(slot + "/Icon", "icon-chest", [0, 2], [40, 40]);
  label(slot + "/Count", "", [0, -16], [48, 18], { size: 14, color: white, bold: true, h: H.right, overflow: 0 });
  b.patchComponent(slot + "/Count", T, { OutlineWidth: 0.25, OutlineColor: { r: 0.05, g: 0.1, b: 0.2, a: 1 } });
}
sprite(CARD + "/ClaimedTag", "chip-navy", [190, 0], [140, 40]);
label(CARD + "/ClaimedTag/Label", "", [0, 0], [130, 34], { size: 18, color: white, bold: true });

// Empty list state (sibling, so the recycler never treats it as a cell).
if (!b.find(W + "/ListEmpty")) b.empty(W + "/ListEmpty", { pos: [-405, -18], rect_size: [420, 240], enable: false });
sprite(W + "/ListEmpty/Icon", "icon-mail", [0, 40], [104, 104], { alpha: 0.35 });
label(W + "/ListEmpty/Text", "ui.mailbox.010", [0, -56], [400, 40], { size: 22, color: slate });

// Letter panel.
place(D, [300, -24], [780, 632]);
place(D + "/Header", [0, 262], [720, 48]);
style(D + "/Header", { size: 30, color: navy, bold: true, h: H.left });
sprite(D + "/MetaBar", "panel-row", [0, 210], [728, 48], { type: 1, order: 0 });
place(D + "/MetaText", [0, 210], [696, 40], { display_order: 2 });
style(D + "/MetaText", { size: 19, color: { r: 0.23, g: 0.33, b: 0.47, a: 1 }, h: H.left });
place(D + "/DetailText", [0, 72], [720, 200]);
style(D + "/DetailText", { size: 22, color: { r: 0.17, g: 0.24, b: 0.36, a: 1 }, h: H.left, v: V.top, overflow: 2, fit: true });
label(D + "/AttachLabel", "ui.mailbox.021", [0, -52], [720, 34], { size: 22, color: navy, bold: true, h: H.left });
sprite(D + "/AttachWell", "panel-row", [0, -132], [728, 124], { type: 1, order: 0 });
place(D + "/AttachmentGrid", [0, -132], [712, 112], { display_order: 2 });
b.patchComponent(D + "/AttachmentGrid", "MOD.Core.GridViewComponent", { CellSize: { x: 104, y: 104 }, FixedCount: 6, FixedType: 0,
  Spacing: { x: 14, y: 0 }, Padding: { left: 9, right: 0, top: 4, bottom: 0 }, UseScroll: false });
const TPL = D + "/AttachmentItemTemplate";
place(TPL, [0, -132], [104, 104]);
b.patchComponent(TPL, S, { ImageRUID: { DataId: r["slot-empty"] }, Type: 0, Color: white });
// The label only shows when an attachment has no icon; it sits on the light slot, so it is navy.
style(TPL, { size: 18, color: navy });
sprite(TPL + "/Icon", "icon-chest", [0, 6], [76, 76]);
label(TPL + "/Quantity", "", [0, -32], [94, 24], { size: 18, color: white, bold: true, h: H.right, overflow: 0, order: 20 });
b.patchComponent(TPL + "/Quantity", T, { OutlineWidth: 0.25, OutlineColor: { r: 0.05, g: 0.1, b: 0.2, a: 1 } });
label(D + "/AttachmentCaption", "", [0, -212], [720, 28], { size: 18, color: slate });
safeButton(D + "/ReadButton", "button-secondary-safe", [-132, -270], [244, 72], 24, white);
safeButton(D + "/ClaimButton", "button-accent-safe", [132, -270], [244, 72], 24, navy);

// Empty letter state (the hint may wrap to two lines).
if (b.find(D + "/EmptyHint")) place(D + "/EmptyHint", [0, 20], [620, 280]);
else b.empty(D + "/EmptyHint", { pos: [0, 20], rect_size: [620, 280] });
sprite(D + "/EmptyHint/Icon", "icon-mail", [0, 44], [124, 124], { alpha: 0.3 });
label(D + "/EmptyHint/Text", "ui.p2.mail.select", [0, -72], [600, 72], { size: 22, color: slate });

// Status line under the letter.
place(W + "/StatusText", [300, -366], [780, 30]);
style(W + "/StatusText", { size: 18, color: slate });

// Explicit sibling order: backdrops first, badges last.
const order = (parent, names) => names.forEach((n, i) => b.patch(`${parent}/${n}`, { display_order: i }));
order(D, ["AttachWell", "MetaBar", "Header", "MetaText", "DetailText", "AttachLabel", "AttachmentGrid",
  "AttachmentItemTemplate", "AttachmentCaption", "ReadButton", "ClaimButton", "EmptyHint"]);
order(CARD, ["MailIcon", "Title", "Sub", "Preview1", "Preview2", "Preview3", "ClaimedTag", "NewDot"]);
order(TPL, ["Icon", "Quantity"]);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/MailboxUI.ui", entities: b.listEntities().length }));
