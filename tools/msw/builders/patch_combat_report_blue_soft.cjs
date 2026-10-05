"use strict";
// Combat report (CombatReportUI) moves to the volume blue-sky parts: a dark-blue header strip with
// the centred white title and a square close button, the member list on an ice-blue content card
// (instead of the legacy cream fill) with its 1080-wide rows centred, blue bar tracks, and the
// advice button pulled back inside the window's bottom edge.
// Usage: node tools/msw/builders/patch_combat_report_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "CombatReportUI" + ".ui");
const W = "ScreenRoot/SafeArea/Window";
const U = "MOD.Core.UITransformComponent", S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const b = UIBuilder.read(FILE);
const has = (p) => !!b.find(p);
const skin = (p, id, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: type, Color: white });

// Header strip behind the title; the remaining window children keep their order above it.
const header = `${W}/BlueSkyHeader`;
if (!has(header)) b.sprite(header, { image_ruid: r["header-window-soft-blue"], sprite_type: 1, color: "#FFFFFF", anchor: "top-center", pivot: [0.5, 1], pos: [0, 0], rect_size: [1360, 72], raycast: false });
b.patch(header, { display_order: 0 });
b.listEntities()
  .filter(e => e.path.startsWith(`/ui/CombatReportUI/${W}/`) && !e.path.slice(`/ui/CombatReportUI/${W}/`.length).includes("/") && e.name !== "BlueSkyHeader")
  .map(e => ({ e, order: b.find(e.path).jsonString.displayOrder }))
  .sort((x, y) => x.order - y.order)
  .forEach(({ e }, i) => b.patch(`${W}/${e.name}`, { display_order: 1 + i }));
b.patch(`${W}/Title`, { anchor: "top-center", pivot: [0.5, 0.5], pos: [0, -36], rect_size: [760, 60] });
b.patchComponent(`${W}/Title`, T, { FontColor: white, OutlineWidth: 0, FontSize: 40, MaxSize: 40, MinSize: 24, BestFit: true, HorizontalAlignment: 2, VerticalAlignment: 512 });

// Square close button: 88px touch area drawn at 0.75 inside the 72-unit strip.
const close = `${W}/CloseButton`;
skin(close, "button-square", 0);
b.patch(close, { pos: [-48, -36], rect_size: [88, 88] });
b.patchComponent(close, U, { UIScale: { x: 0.75, y: 0.75, z: 1 }, Scale: { x: 0.75, y: 0.75, z: 1 } });
if (has(`${close}/Icon`)) b.patch(`${close}/Icon`, { enable: false });
if (!has(`${close}/ThemeIcon`)) b.sprite(`${close}/ThemeIcon`, { image_ruid: r["icon-close"], sprite_type: 0, color: "#FFFFFF", pos: [0, 0], rect_size: [56, 56], raycast: false });

// Summary lines under the strip, then the list card, then the advice button above the bottom edge.
b.patch(`${W}/SummaryText`, { pos: [0, -110] });
b.patch(`${W}/BossText`, { pos: [0, -156] });
const list = `${W}/MemberList`;
skin(list, "panel-content");
b.patch(list, { pos: [0, -32], rect_size: [1240, 496] });
b.patchComponent(list, "script.RecycleScrollView", { Padding: { x: 80, y: 14, z: 80, w: 14 } });
b.patch(`${W}/AdviceButton`, { pos: [0, 60] });

// Bar tracks use the blue gauge track; the coloured fills are unchanged.
for (const bar of ["DamageBar", "TakenBar", "SupportBar"]) {
  const p = `${list}/ItemTemplate/${bar}`;
  skin(p, "bar-track");
}
for (const t of ["DamageLabel", "TakenLabel", "SupportLabel", "DamageValue", "TakenValue", "SupportValue", "Name"]) {
  b.patchComponent(`${list}/ItemTemplate/${t}`, T, { FontColor: navy, OutlineWidth: 0 });
}

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/CombatReportUI" }));
