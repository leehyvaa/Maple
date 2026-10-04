"use strict";
// Adds the entities the in-dungeon skin needs that the base exploration layout lacks.
// Sprites/colors themselves are swapped at runtime by DungeonUISkinLogic (per dungeon theme);
// the authored values here are the FOREST defaults so the screen looks right before the first apply.
//   node tools/msw/builders/patch_dungeon_ui_skin.cjs
const path = require("node:path");
const fs = require("node:fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";

function skinRuid(key) {
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "Assets/UI/DungeonSkin/manifest.json"), "utf8"));
  const asset = manifest.assets.find((a) => a.key === key);
  if (!asset || !/^[a-f0-9]{32}$/.test(asset.ruid || "")) throw new Error(`Dungeon skin asset is not registered: ${key}`);
  return asset.ruid;
}

function patchDungeonUiSkin() {
  const file = path.join(root, "ui/ManualExplorationUI.ui");
  const b = UIBuilder.read(file);
  const map = "ScreenRoot/Window/MapPanel";
  const mapRect = b.getComponent(map, "MOD.Core.UITransformComponent").RectSize;
  // The frame overlaps the map edge by 8px on each side; its 57px border leaves a transparent window.
  const overlap = 8;
  b.sprite(`${map}/SkinFrame`, {
    anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0],
    rect_size: [mapRect.x + overlap * 2, mapRect.y + overlap * 2],
    image_ruid: skinRuid("UI.DUNGEON_SKIN.FOREST.WINDOW"), sprite_type: 1, color: "#FFFFFF", alpha: 1, raycast: false,
  });
  b.patchComponent(`${map}/SkinFrame`, SPRITE, { RaycastTarget: false });
  b.write(file);
  console.log(`SkinFrame ${mapRect.x + overlap * 2}x${mapRect.y + overlap * 2} on ${map}`);
}

patchDungeonUiSkin();
