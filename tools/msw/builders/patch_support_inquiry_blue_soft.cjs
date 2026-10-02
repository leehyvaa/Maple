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
