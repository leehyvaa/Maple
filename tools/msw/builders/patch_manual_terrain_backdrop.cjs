"use strict";

const { readCsv } = require("./dataset_generation_support.cjs");
const CLIP = "ScreenRoot/Window/MapPanel/GraphClip";
const ROOT = `${CLIP}/TerrainLayer`;

function patchTerrainBackdrop(builder) {
  const entry = readCsv("RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv").rows
    .find(row => row.assetKey === "DUNGEON.DUN_LOW_FOREST.MAP_REPEAT_BACKDROP");
  if (!entry) throw new Error("Missing selected forest repeat backdrop");
  const rect = builder.getComponent(CLIP, "MOD.Core.UITransformComponent").RectSize;
  const size = Math.max(rect.x, rect.y);
  builder.empty(ROOT, { anchor: "middle-center", pos: [0, 0], pivot: [0.5, 0.5],
    rect_size: [rect.x, rect.y], enable: false, display_order: 0 });
  builder.patch(ROOT, { display_order: 0 });
  builder.patch(`${CLIP}/GraphHost`, { display_order: 1 });
  for (let index = 0; index < 9; index++) {
    builder.sprite(`${ROOT}/Tile${index + 1}`, {
      anchor: "middle-center", pivot: [0.5, 0.5],
      // The inactive authored tiles start in the viewport. ApplyTerrainCamera places
      // them into the clipped repeat grid before the first visible frame.
      pos: [0, 0],
      rect_size: [size, size], image_ruid: entry.ruid, sprite_type: 0,
      color: "#FFFFFF", alpha: 1, raycast: false, enable: true, display_order: index,
    });
  }
  builder.patchComponent("ScreenRoot/Window/MapPanel/ThemeBackdrop",
    "MOD.Core.SpriteGUIRendererComponent", { Type: 0 });
  return builder;
}

if (require.main === module) {
  const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const builder = UIBuilder.read("ui/ManualExplorationUI.ui");
  patchTerrainBackdrop(builder).write("ui/ManualExplorationUI.ui");
  console.log(JSON.stringify({ terrainTiles: 9, viewport: CLIP }));
}

module.exports = { patchTerrainBackdrop };
