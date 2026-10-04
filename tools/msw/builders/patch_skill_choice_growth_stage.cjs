"use strict";
// Level-up result / skill choice (SkillChoiceUI growth layout): the avatar stands on an arched
// blue-sky stage with a gold frame, the member name sits on a ribbon under it and the level reel
// is a navy badge on top of the frame instead of floating in the window header.
// SkillChoiceUI is a shared group: rerun
//   node tools/msw/builders/complete_non_dungeon_blue_sky.cjs --shared-only
// afterwards so HubThemeCatalogLogic carries the geometry. Bound UUIDs are kept.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));

const FILE = path.join(root, "ui/SkillChoiceUI.ui");
const P = "ScreenRoot/Window/GrowthPortrait";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
// Stage geometry in GrowthPortrait space (360x560 centred at window -440,-25).
const STAGE_Y = 30;
const LEVEL_BADGE_Y = 236;

const b = UIBuilder.read(FILE);

function place(p, pos, size) {
  b.patch(p, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size });
}

function sprite(p, id, pos, size, order) {
  if (b.find(p)) place(p, pos, size);
  else b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: "#FFFFFF", pos, rect_size: size, raycast: false });
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Type: 0, RaycastTarget: false, PreserveSprite: 0,
    Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patch(p, { display_order: order });
}

// Back to front: sky, gold arch, avatar (feet over the arch sill), ribbon, name, level badge.
sprite(`${P}/StageSky`, "recruit-portrait-backdrop", [0, STAGE_Y - 4], [300, 372], 0);
sprite(`${P}/StageFrame`, "recruit-portrait-frame", [0, STAGE_Y], [340, 400], 1);
b.patch(`${P}/Avatar`, { pos: [0, STAGE_Y - 178], display_order: 2 });
sprite(`${P}/NameRibbon`, "reward-ribbon", [0, -214], [360, 82], 3);
place(`${P}/Name`, [0, -208], [250, 44]);
b.patch(`${P}/Name`, { display_order: 4 });
b.patchComponent(`${P}/Name`, T, { Font: "Maple", FontSize: 26, FontStyle: 1, FontColor: { r: 1, g: 1, b: 1, a: 1 },
  HorizontalAlignment: 2, VerticalAlignment: 512, BestFit: true, MinSize: 18, MaxSize: 26, OutlineWidth: 0 });
// The badge belongs to the portrait so it hides with it; the masked level reel (window child) overlays it.
sprite(`${P}/LevelBadge`, "chip-navy", [0, LEVEL_BADGE_Y], [196, 72], 5);

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/SkillChoiceUI.ui", entities: b.listEntities().length }));
