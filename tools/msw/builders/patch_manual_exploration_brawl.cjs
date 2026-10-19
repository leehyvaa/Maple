"use strict";
// Map brawl clouds (2026-10-13). Adds GraphHost/BrawlLayer above the rival markers of the manual map:
//   BrawlLayer/BrawlPrefab  hidden template that ManualExplorationBrawlPresenterLogic clones per brawl site
//                           (a node where other squads fight or someone fights a disclosed boss). Four sandy
//                           dust puffs scuffle over the node; Flash is the white sword-clash X popping above.
// Sibling order = render order: Fog, Light, Edge, Node, (Landmark,) Rival, Brawl, PartyMarker, Footprint.
// Idempotent: creators upsert. Usage: node tools/msw/builders/patch_manual_exploration_brawl.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ManualExplorationUI" + ".ui");
const HOST = "ScreenRoot/Window/MapPanel/GraphClip/GraphHost";
const LAYER = `${HOST}/BrawlLayer`;
const PREFAB = `${LAYER}/BrawlPrefab`;
// Group D3vBO, Assets/UI/MapBrawl (dust: Codex image_gen + prepare_dust.py; flash: generate_clash.py).
const ART = {
  wide: "8597f9972f174ce3a609085504788d86",
  puff: "1faefbcc13194e85a8bbaa991f0372c3",
  tall: "39b66167796c4535966fb2ce4738c27a",
  clash: "016a52e362f843deacbdc376c1e48dd7",
};
const DUST = { r: 1, g: 1, b: 1, a: 0.92 };
const FLASH = { r: 1, g: 1, b: 0.96, a: 1 };
const VIEW = [1384, 744];
// Rest poses relative to the node centre (node prefab 92x88); the presenter shoves them around these.
const PUFFS = [
  ["DustBack", ART.wide, [0, 6], [132, 58]],
  ["DustLeft", ART.tall, [-40, -8], [58, 58]],
  ["DustRight", ART.puff, [40, -12], [62, 34]],
  ["DustFront", ART.puff, [2, -22], [56, 31]],
];

const b = UIBuilder.read(FILE);
const transformOf = (p) => JSON.stringify(b.getComponent(p, "MOD.Core.UITransformComponent"));
// LandmarkLayer (patch_manual_map_landmarks_ui.cjs) sits between the nodes and the rivals when it exists.
const hasLandmarks = b.listEntities().some((e) => e.path.endsWith("/GraphHost/LandmarkLayer"));
const ORDER = ["FogLayer", "LightLayer", "EdgeLayer", "NodeLayer", ...(hasLandmarks ? ["LandmarkLayer"] : []), "RivalLayer",
  "BrawlLayer", "PartyMarker", "FootprintLayer"];
const before = Object.fromEntries(ORDER.filter((n) => n !== "BrawlLayer")
  .map((n) => [n, transformOf(`${HOST}/${n}`)]));

b.empty(LAYER, { anchor: "middle-center", pos: [0, 0], rect_size: VIEW });
b.empty(PREFAB, { anchor: "middle-center", pos: [0, 0], rect_size: [160, 120], enable: false });
for (const [name, ruid, pos, size] of PUFFS) {
  b.sprite(`${PREFAB}/${name}`, { pos, rect_size: size, image_ruid: ruid, color: DUST, sprite_type: 0, raycast: false });
}
b.sprite(`${PREFAB}/Flash`, { pos: [0, 32], rect_size: [46, 46], image_ruid: ART.clash, color: FLASH, sprite_type: 0,
  raycast: false });

ORDER.forEach((name, index) => b.patch(`${HOST}/${name}`, { display_order: index }));

for (const [name, json] of Object.entries(before)) {
  if (transformOf(`${HOST}/${name}`) !== json) throw new Error(`transform of ${name} changed by the order patch`);
}
b.write(FILE);
const order = b.listEntities().filter((e) => e.path.split("/").length === 9 && e.path.includes("/GraphHost/"));
console.log("brawl layer ready:", order.map((e) => e.name).join(","));
