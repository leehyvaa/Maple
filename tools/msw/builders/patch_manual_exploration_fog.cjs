"use strict";
// Map-node darkness (2026-10-13). Adds two layers under the node/edge layers of the manual map:
//   GraphHost/FogLayer   scrolls with the graph; ManualExplorationFogPresenterLogic clones its Cell
//                        template into a marching-square grid of dark tiles (art kept on Shapes/*).
//   GraphHost/LightLayer stays on the party: a clear circle (Hole) inside four shadow bands, plus a
//                        warm Glow. Both start disabled; the presenter enables them once a run renders.
// The node prefab gains a CanvasGroup so remembered nodes can fade (MAP_FOG_NODE_DIM_ALPHA).
// Sibling order = render order: Fog, Light, Edge, Node, Rival, (Brawl), PartyMarker, Footprint.
// Idempotent: creators upsert. Usage: node tools/msw/builders/patch_manual_exploration_fog.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ManualExplorationUI" + ".ui");
const HOST = "ScreenRoot/Window/MapPanel/GraphClip/GraphHost";
const FOG = `${HOST}/FogLayer`;
const LIGHT = `${HOST}/LightLayer`;
// Group D3vBO, Assets/UI/MapFog (generate_fog.py). White art, tinted at runtime from ManualStyleColorData.
const ART = {
  Solid: "2218594ea57d449ab22d3b9047984e88",
  One: "179c9fa58d65402980eff80609809f48",
  Edge: "266eff1eaa804f6a9d8cc6c177ce9349",
  Diag: "962dc7d6067a4e28a18e155b2395452e",
  Three: "4440a343025e42c69c2c7b7134248a4e",
  Hole: "599d97b7d0d44da7bd002f1b3119af10",
  Glow: "17ec6254213046aabd01caefab2c4b1a",
};
const DARK = { r: 0.02, g: 0.02, b: 0.035, a: 0.97 };
const SHADOW = { r: 0.01, g: 0.01, b: 0.025, a: 0.66 };
const TORCH = { r: 1, g: 0.82, b: 0.5, a: 0.1 };
const VIEW = [1384, 744];

const b = UIBuilder.read(FILE);
const transformOf = (p) => JSON.stringify(b.getComponent(p, "MOD.Core.UITransformComponent"));
const before = Object.fromEntries(["EdgeLayer", "NodeLayer", "RivalLayer", "PartyMarker", "FootprintLayer"]
  .map((n) => [n, transformOf(`${HOST}/${n}`)]));

b.empty(FOG, { anchor: "middle-center", pos: [0, 0], rect_size: VIEW });
b.sprite(`${FOG}/Cell`, { pos: [0, 0], rect_size: [72, 72], image_ruid: ART.Solid, color: DARK, sprite_type: 0,
  raycast: false, enable: false });
b.empty(`${FOG}/Shapes`, { anchor: "middle-center", pos: [0, 0], rect_size: [72, 72], enable: false });
for (const name of ["Solid", "One", "Edge", "Diag", "Three"]) {
  b.sprite(`${FOG}/Shapes/${name}`, { pos: [0, 0], rect_size: [72, 72], image_ruid: ART[name], color: DARK,
    sprite_type: 0, raycast: false });
}

b.empty(LIGHT, { anchor: "middle-center", pos: [0, 0], rect_size: VIEW, enable: false });
const R = 250, FAR = 20000;
b.sprite(`${LIGHT}/Glow`, { pos: [0, 0], rect_size: [2 * R, 2 * R], image_ruid: ART.Glow, color: TORCH, sprite_type: 0, raycast: false });
b.sprite(`${LIGHT}/Hole`, { pos: [0, 0], rect_size: [2 * R, 2 * R], image_ruid: ART.Hole, color: SHADOW, sprite_type: 0, raycast: false });
b.sprite(`${LIGHT}/Left`, { pos: [-(R + FAR) / 2, 0], rect_size: [FAR - R, 2 * FAR], image_ruid: ART.Solid, color: SHADOW, sprite_type: 0, raycast: false });
b.sprite(`${LIGHT}/Right`, { pos: [(R + FAR) / 2, 0], rect_size: [FAR - R, 2 * FAR], image_ruid: ART.Solid, color: SHADOW, sprite_type: 0, raycast: false });
b.sprite(`${LIGHT}/Top`, { pos: [0, (R + FAR) / 2], rect_size: [2 * R, FAR - R], image_ruid: ART.Solid, color: SHADOW, sprite_type: 0, raycast: false });
b.sprite(`${LIGHT}/Bottom`, { pos: [0, -(R + FAR) / 2], rect_size: [2 * R, FAR - R], image_ruid: ART.Solid, color: SHADOW, sprite_type: 0, raycast: false });

// LandmarkLayer (patch_manual_map_landmarks_ui.cjs) and BrawlLayer (patch_manual_exploration_brawl.cjs) keep
// their slots around the rivals when they exist.
const hasLayer = (name) => b.listEntities().some((e) => e.path.endsWith(`/GraphHost/${name}`));
["FogLayer", "LightLayer", "EdgeLayer", "NodeLayer", ...(hasLayer("LandmarkLayer") ? ["LandmarkLayer"] : []), "RivalLayer",
  ...(hasLayer("BrawlLayer") ? ["BrawlLayer"] : []), "PartyMarker", "FootprintLayer"]
  .forEach((name, index) => b.patch(`${HOST}/${name}`, { display_order: index }));

const PREFAB = `${HOST}/NodeLayer/NodePrefab`;
if (!b.hasComponent(PREFAB, "MOD.Core.CanvasGroupComponent")) {
  b.addComponent(PREFAB, "MOD.Core.CanvasGroupComponent",
    { "@type": "MOD.Core.CanvasGroupComponent", Enable: true, GroupAlpha: 1, BlocksRaycasts: true, Interactable: true });
}

for (const [name, json] of Object.entries(before)) {
  if (transformOf(`${HOST}/${name}`) !== json) throw new Error(`transform of ${name} changed by the order patch`);
}
b.write(FILE);
const order = b.listEntities().filter((e) => e.path.split("/").length === 9 && e.path.includes("/GraphHost/"));
console.log("fog layers ready:", order.map((e) => e.name).join(","));
