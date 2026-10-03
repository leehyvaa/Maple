"use strict";
// Mailbox QA (2026-10-03).
// - Touch areas: the tabs, the claim-all button and the detail claim/read buttons are 72 high inside the
//   window's 1.154 y scale, so their effective height was ~83 (audit_ui_qa TOUCH_TARGET). Each takes a
//   transparent TouchArea child (patch_touch_hit_area.cjs pattern): the visible button is unchanged and the
//   hit area reaches 88.
// - Detail body: BestFit could shrink the mail text to 16; the long-text contract floor is 18.
// Idempotent.
// Usage: node tools/msw/builders/patch_mailbox_qa.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { hitAreaSize } = require("./patch_touch_hit_area.cjs");

const FILE = path.join(root, "ui", "MailboxUI" + ".ui");
const W = "ScreenRoot/SafeArea/Window";
const BUTTONS = [`${W}/GeneralTab`, `${W}/MarketTab`, `${W}/ClaimAllButton`, `${W}/DetailPanel/ClaimButton`, `${W}/DetailPanel/ReadButton`];

function applyMailboxQa(b) {
  for (const button of BUTTONS) {
    const [w, h] = hitAreaSize(b, `/ui/MailboxUI/${button}`);
    const area = `${button}/TouchArea`;
    if (!b.find(area)) b.sprite(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h], alpha: 0, raycast: true });
    else b.patch(area, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [w, h] });
  }
  b.patchComponent(`${W}/DetailPanel/DetailText`, "MOD.Core.TextGUIRendererComponent", { MinSize: 18 });
  return b;
}

module.exports = { applyMailboxQa, BUTTONS };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyMailboxQa(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/MailboxUI", touchAreas: BUTTONS.length, detailMinSize: 18 }));
}
