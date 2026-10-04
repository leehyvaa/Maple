"use strict";
// Alliance headquarters / social hall layout (2026-10-03). ALLIANCE and ALLIANCE_SOCIAL kept the stretch offsets
// 694/349 that CHAMPIONS had before patch_champions_layout.cjs, i.e. a 100x100 box in the middle of the content
// area. Their top-anchored title and status text therefore landed behind the button grid in the old cream ink,
// invisible on the light panel, and the top of the screen stayed empty. Both roots now fill the content area,
// draw the same 952-tall section panel as the run history and championship, hide the title (the hub header
// already names the screen) and use navy text:
//   ALLIANCE: status text -> alliance ID input (placed by HeadquartersAlliancePresenterLogic.EnsureAllianceInput
//   at (0, 140)) -> 4x2 action grid + war row -> social hall button.
//   ALLIANCE_SOCIAL: status text -> chat and identity panels, grown to use the extra height.
// Horizontal values are authored before the large-screen widening, like the other hub sections. Idempotent.
// Usage: node tools/msw/builders/patch_alliance_layout.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");
const { orderedChildren } = require("./lib/ui_display_order.cjs");

const FILE = path.join(root, "ui", "HeadquartersUI" + ".ui");
const C = "ScreenRoot/Window/ContentRoot";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const r = Object.fromEntries(require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json")).assets.map(a => [a.id, a.ruid]));
const white = { r: 1, g: 1, b: 1, a: 1 }, navy = { r: 0.12, g: 0.2, b: 0.35, a: 1 };
const unit = { x: 1, y: 1, z: 1 };

function applyAllianceLayout(b) {
  const content = b.getComponent(`/ui/HeadquartersUI/${C}`, U);
  const place = (p, pos, size, anchor = "middle-center") => {
    b.patch(p, { anchor, pivot: [0.5, 0.5], pos, rect_size: size });
    b.patchComponent(p, U, { UIScale: unit, Scale: unit });
  };
  const section = (name) => {
    const P = `${C}/${name}`;
    // The engine rebuilds stretch offsets from RectSize on load, so RectSize must equal the content size.
    b.patchComponent(P, U, { OffsetMin: { x: 0, y: 0 }, OffsetMax: { x: 0, y: 0 },
      RectSize: { x: content.RectSize.x, y: content.RectSize.y } });
    if (!b.find(`${P}/ThemePanel`)) b.sprite(`${P}/ThemePanel`, { image_ruid: r["panel-content"], sprite_type: 1, color: "#FFFFFF", pos: [0, -61], rect_size: [1488, 952], raycast: false });
    place(`${P}/ThemePanel`, [0, -61], [1488, 952]);
    b.patchComponent(`${P}/ThemePanel`, S, { ImageRUID: { DataId: r["panel-content"] }, Type: 1, Color: white, RaycastTarget: false });
    b.patch(`${P}/Title`, { enable: false });
    b.patchComponent(`${P}/Body`, T, { FontColor: navy, FontSize: 24, BestFit: true, MinSize: 16, MaxSize: 24, OutlineWidth: 0 });
    // Panel first so every control stays above it; the rest keep their authored order.
    const kids = orderedChildren(b, `/ui/HeadquartersUI/${P}`).filter(n => n !== "ThemePanel");
    ["ThemePanel", ...kids].forEach((n, i) => b.patch(`${P}/${n}`, { display_order: i }));
    return P;
  };

  const A = section("ALLIANCE");
  place(`${A}/Body`, [0, -110], [1400, 150], "top-center");
  const grid = [["AllianceRefreshButton", "CreateAllianceButton", "JoinAllianceButton", "LeaveAllianceButton"],
    ["AttendAllianceButton", "MissionAllianceButton", "DonateAllianceButton", "ShopAllianceButton"]];
  grid.forEach((row, ri) => row.forEach((n, ci) => place(`${A}/${n}`, [-390 + ci * 260, -ri * 120], [230, 88])));
  place(`${A}/WarDispatchButton`, [-130, -240], [230, 88]);
  place(`${A}/WarClaimButton`, [130, -240], [230, 88]);
  place(`${A}/SocialOpenButton`, [0, -380], [460, 88]);

  const H = section("ALLIANCE_SOCIAL");
  place(`${H}/Body`, [0, -100], [1400, 150], "top-center");
  // 760-wide panels at +-405 reached 785 of the 744 half-width and ran off both screen edges once widened;
  // they now match the championship panels (700 at +-370) and the identity buttons narrow to fit inside.
  for (const [n, x] of [["ChatPanel", -370], ["IdentityPanel", 370]]) place(`${H}/${n}`, [x, -110], [700, 560]);
  for (const [n, x, y] of [["IdentityEmblemButton", -165, -98], ["IdentityHallButton", 165, -98],
    ["IdentityTrophyButton", -165, -205], ["IdentityMonumentButton", 165, -205]]) {
    place(`${H}/IdentityPanel/${n}`, [x, y], [300, 88]);
  }
  for (const p of ["IdentityPanel/IdentityText", "IdentityPanel/NoticeText", "ChatPanel/ChatFeedText", "ChatPanel/Title"]) {
    layout(b, `${H}/${p}`, { rect_size: [620, b.getComponent(`${H}/${p}`, U).RectSize.y] });
  }
  return b;
}

module.exports = { applyAllianceLayout };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyAllianceLayout(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/HeadquartersUI", alliance: true }));
}
