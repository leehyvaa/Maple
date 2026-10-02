"use strict";
// Support inquiry (SupportInquiryUI): the message and incident-time inputs drew their text flush with the
// box edge (the first line touched the top border), so both get an inner text padding; the send button
// becomes the primary CTA instead of a secondary button, and the inbox detail scroll drops its grey bars.
// Usage: node tools/msw/builders/patch_support_inquiry_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "SupportInquiryUI" + ".ui");
const F = "ScreenRoot/Window/Form";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const b = UIBuilder.read(FILE);
b.patchComponent(`${F}/Body`, T, { Padding: { left: 24, right: 24, top: 18, bottom: 18 } });
// Playtest: the form started 13 units under the header and a full 600-character message ran past the box.
// Rows are re-spaced down the window (status line stays at -448 at runtime) and the body shrinks its font
// from 27 to 18 as it fills, which fits 600 characters inside the padded box without a scroll view.
for (const [p, x, y] of [["CategoryLabel", -635, 288], ["Category", -345, 288], ["BodyLabel", -610, 222], ["PrivacyHint", 130, 222],
  ["Body", 0, 40], ["Guide", 0, -85], ["IncidentLabel", -570, -160], ["IncidentTime", 150, -160], ["IncidentGuide", 0, -222],
  ["Notice", -180, -262], ["Details", 550, -262], ["Attach", -210, -260], ["Submit", 0, -362], ["CategoryMenu/List", -345, 64]]) {
  b.patch(`${F}/${p}`, { pos: [x, y] });
}
b.patch(`${F}/Body`, { rect_size: [1420, 300] });
b.patchComponent(`${F}/Body`, T, { BestFit: true, MaxSize: 27, MinSize: 18 });
b.patchComponent(`${F}/IncidentTime`, T, { Padding: { left: 20, right: 20, top: 0, bottom: 0 } });
b.patchComponent(`${F}/Submit`, S, { ImageRUID: { DataId: r["button-primary-safe"] }, Type: 1, Color: { r: 1, g: 1, b: 1, a: 1 } });
b.patchComponent(`${F}/Submit`, T, { FontColor: { r: 1, g: 1, b: 1, a: 1 }, OutlineWidth: 0 });
// Inbox detail: the 950-wide text overflowed the 939-unit padded viewport and raised a grey horizontal bar;
// it now fits beside a thin vertical bar styled like the warehouse stat scroll.
const D = "ScreenRoot/Window/Inbox/Details";
b.patchComponent(D, "MOD.Core.ScrollLayoutGroupComponent", {
  ScrollBarVisible: 1, ScrollBarThickness: 8,
  ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 }, ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.6, a: 0.35 },
});
const text = b.getComponent(`/ui/SupportInquiryUI/${D}/Text`, "MOD.Core.UITransformComponent");
b.patch(`${D}/Text`, { rect_size: [925, text.RectSize.y] });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SupportInquiryUI" }));
