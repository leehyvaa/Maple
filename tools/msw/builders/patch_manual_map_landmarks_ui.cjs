"use strict";
// Map landmarks on the manual map (2026-10-19). Adds to ManualExplorationUI:
//   NodePrefab/RestMark           oasis palm on the node's top-right corner while this squad can still supply there.
//   GraphHost/LandmarkLayer       scrolls with the nodes; MarkerPrefab is cloned per landmark by
//                                 ManualExplorationLandmarkPresenterLogic (one visual child enabled per kind).
//   GraphClip/LandmarkEdgeLayer   fixed to the viewport; IndicatorPrefab sits on the border toward a toggled landmark
//                                 that is off screen, with an arrow turned toward it.
//   MapPanel/LandmarkToggles      small top-right panel: boss / chest / altar icons, each with a checkbox.
//   CommandPanel/TacticalSupplyBtn 보급하기 in the tactical row, left of 매복 (shown only while supply is offered).
//   CommandPanel/EscapeButton     moved from the bottom-right to the bottom-left, under the portrait rail.
// Sibling order = render order: Fog, Light, Edge, Node, Landmark, Rival, Brawl, PartyMarker, Footprint.
// Idempotent: creators upsert. Usage: node tools/msw/builders/patch_manual_map_landmarks_ui.cjs
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ManualExplorationUI" + ".ui");
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent", U = "MOD.Core.UITransformComponent";
const PANEL = "ScreenRoot/Window/MapPanel";
const CLIP = `${PANEL}/GraphClip`;
const HOST = `${CLIP}/GraphHost`;
const NODE = `${HOST}/NodeLayer/NodePrefab`;
const LAYER = `${HOST}/LandmarkLayer`;
const MARKER = `${LAYER}/MarkerPrefab`;
const EDGE = `${CLIP}/LandmarkEdgeLayer`;
const INDICATOR = `${EDGE}/IndicatorPrefab`;
const TOGGLES = `${PANEL}/LandmarkToggles`;
const COMMAND = "ScreenRoot/Window/CommandPanel";
const SUPPLY = `${COMMAND}/TacticalSupplyBtn`;
const VIEW = [1384, 744];
const WHITE = { r: 1, g: 1, b: 1, a: 1 };

// Group D3vBO, Assets/UI/MapLandmarks/manifest.json; the chest reuses the league reward chest.
const manifest = JSON.parse(fs.readFileSync(path.join(root, "Assets/UI/MapLandmarks/manifest.json"), "utf8"));
const ART = Object.fromEntries(Object.entries(manifest.assets).map(([key, value]) => [key, value.ruid]));
const blue = JSON.parse(fs.readFileSync(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"), "utf8"));
const PANEL_DARK = blue.assets.find((a) => a.id === "panel-dark").ruid;
for (const [key, ruid] of Object.entries({ ...ART, PANEL_DARK })) {
  if (!/^[a-f0-9]{32}$/.test(ruid || "")) throw new Error(`Missing RUID ${key}`);
}

// Marker visuals: [child name, RUID, size, offset from the node centre]. Toggled kinds sit on the node's top-left
// corner so a found node keeps its label; the portal floats above the node like the random-node mark.
const VISUALS = [
  ["BOSS", ART.boss, 44, [-34, 30]],
  ["TREASURE", ART.treasure, 44, [-34, 30]],
  ["ALTAR", ART.altar, 44, [-34, 30]],
  ["PORT_OPEN", ART.portal_open, 54, [0, 58]],
  ["PORT_CLOSED", ART.portal_closed, 54, [0, 58]],
];
const EDGE_ICON = 40;
const ARROW = 30;
const REST_MARK = { pos: [36, 30], size: 38 };
// Toggle panel: three cells, icon left and checkbox right, flush with the map frame's top-right corner.
const TOGGLE = { size: [300, 60], inset: 18, cell: [92, 48], pitch: 96, icon: 38, box: 28, iconX: -20, boxX: 24 };
const TOGGLE_KINDS = [["Boss", ART.boss], ["Treasure", ART.treasure], ["Altar", ART.altar]];

const b = UIBuilder.read(FILE);
const WINDOW = "/ui/ManualExplorationUI/";
// Siblings sorted by their current displayOrder (the sibling sort key); `name` is moved to sit right after `after`.
function placeChild(parent, name, after) {
  const names = b.entities.map((e) => b._entityJson(e))
    .filter((j) => j.path.slice(0, j.path.lastIndexOf("/")) === WINDOW + parent && j.name !== name)
    .sort((x, y) => x.displayOrder - y.displayOrder).map((j) => j.name);
  const at = after === null ? names.length : names.indexOf(after) + 1;
  if (after !== null && at === 0) throw new Error(`${parent}/${after} missing`);
  names.splice(at, 0, name);
  names.forEach((child, index) => b.patch(`${parent}/${child}`, { display_order: index }));
  return names;
}
const transformOf = (p) => JSON.stringify(b.getComponent(p, U));
const ORDER = ["FogLayer", "LightLayer", "EdgeLayer", "NodeLayer", "LandmarkLayer", "RivalLayer", "BrawlLayer",
  "PartyMarker", "FootprintLayer"];
const before = Object.fromEntries(ORDER.filter((n) => n !== "LandmarkLayer")
  .map((n) => [n, transformOf(`${HOST}/${n}`)]));

// Rest mark: after Visual/Visited/Ready/Current, before Label, so the frame states never cover it.
const restMark = `${NODE}/RestMark`;
b.sprite(restMark, { pos: REST_MARK.pos, rect_size: [REST_MARK.size, REST_MARK.size], image_ruid: ART.oasis, sprite_type: 0,
  color: WHITE, raycast: false, enable: false });
b.patchComponent(restMark, S, { PreserveSprite: 0, RaycastTarget: false });
const nodeOrder = placeChild(NODE, "RestMark", "Current");

// Landmark layer and marker template.
b.empty(LAYER, { anchor: "middle-center", pos: [0, 0], rect_size: VIEW });
b.empty(MARKER, { anchor: "middle-center", pos: [0, 0], rect_size: [92, 88], enable: false });
for (const [name, ruid, size, pos] of VISUALS) {
  b.sprite(`${MARKER}/${name}`, { pos, rect_size: [size, size], image_ruid: ruid, sprite_type: 0, color: WHITE, raycast: false,
    enable: false });
  b.patchComponent(`${MARKER}/${name}`, S, { PreserveSprite: 0, RaycastTarget: false });
}
ORDER.forEach((name, index) => b.patch(`${HOST}/${name}`, { display_order: index }));
for (const [name, json] of Object.entries(before)) {
  if (transformOf(`${HOST}/${name}`) !== json) throw new Error(`transform of ${name} changed by the order patch`);
}

// Edge indicators: a viewport-fixed layer above the scrolling host, still inside the clip.
b.empty(EDGE, { anchor: "middle-center", pos: [0, 0], rect_size: VIEW });
b.empty(INDICATOR, { anchor: "middle-center", pos: [0, 0], rect_size: [72, 72], enable: false });
for (const [name, ruid] of VISUALS.filter(([n]) => !n.startsWith("PORT")).map(([n, r]) => [n, r])) {
  b.sprite(`${INDICATOR}/${name}`, { pos: [0, 0], rect_size: [EDGE_ICON, EDGE_ICON], image_ruid: ruid, sprite_type: 0,
    color: WHITE, raycast: false, enable: false });
  b.patchComponent(`${INDICATOR}/${name}`, S, { PreserveSprite: 0, RaycastTarget: false });
}
b.sprite(`${INDICATOR}/Arrow`, { pos: [34, 0], rect_size: [ARROW, ARROW], image_ruid: ART.arrow, sprite_type: 0, color: WHITE,
  raycast: false });
b.patchComponent(`${INDICATOR}/Arrow`, S, { PreserveSprite: 0, RaycastTarget: false });
const clipOrder = placeChild(CLIP, "LandmarkEdgeLayer", "GraphHost");

// Toggle panel, top-right inside the map frame and above the clip.
const panelSize = b.getComponent(PANEL, U).RectSize;
const togglePos = [panelSize.x / 2 - TOGGLE.inset - TOGGLE.size[0] / 2, panelSize.y / 2 - TOGGLE.inset - TOGGLE.size[1] / 2];
b.sprite(TOGGLES, { pos: togglePos, rect_size: TOGGLE.size, image_ruid: PANEL_DARK, sprite_type: 1, color: WHITE, raycast: true });
b.patch(TOGGLES, { anchor: "middle-center", pivot: [0.5, 0.5], pos: togglePos, rect_size: TOGGLE.size });
TOGGLE_KINDS.forEach(([name, ruid], index) => {
  const cell = `${TOGGLES}/${name}`;
  const pos = [(index - 1) * TOGGLE.pitch, 0];
  if (!b.find(cell)) b.button(cell, "", { rect_size: TOGGLE.cell, pos, image_ruid: PANEL_DARK, bg_color: "#000000", alpha: 0 });
  b.patch(cell, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: TOGGLE.cell });
  b.patchComponent(cell, S, { Color: { r: 0, g: 0, b: 0, a: 0 }, RaycastTarget: true });
  b.patchComponent(cell, T, { Text: "" });
  b.sprite(`${cell}/Icon`, { pos: [TOGGLE.iconX, 0], rect_size: [TOGGLE.icon, TOGGLE.icon], image_ruid: ruid, sprite_type: 0,
    color: WHITE, raycast: false });
  b.sprite(`${cell}/Box`, { pos: [TOGGLE.boxX, 0], rect_size: [TOGGLE.box, TOGGLE.box], image_ruid: ART.check_off, sprite_type: 0,
    color: WHITE, raycast: false });
  b.sprite(`${cell}/Box/Check`, { pos: [0, 0], rect_size: [TOGGLE.box, TOGGLE.box], image_ruid: ART.check_on, sprite_type: 0,
    color: WHITE, raycast: false, enable: false });
  for (const part of ["Icon", "Box", "Box/Check"]) b.patchComponent(`${cell}/${part}`, S, { PreserveSprite: 0, RaycastTarget: false });
});
// Above the clip and the frame, so the panel reads as an overlay on the map.
const panelOrder = placeChild(PANEL, "LandmarkToggles", null);

// 보급하기: same skin and size as the authored tactical row, one pitch left of 매복.
const ambush = `${COMMAND}/TacticalAmbushBtn`;
const ambushT = b.getComponent(ambush, U);
const trace = b.getComponent(`${COMMAND}/TacticalTraceBtn`, U);
const pitch = trace.anchoredPosition.x - ambushT.anchoredPosition.x;
const supplyPos = [ambushT.anchoredPosition.x - pitch, ambushT.anchoredPosition.y];
const size = [ambushT.RectSize.x, ambushT.RectSize.y];
const ambushSprite = b.getComponent(ambush, S);
const ambushText = b.getComponent(ambush, T);
const ambushIcon = b.getComponent(`${ambush}/Icon`, U);
if (!b.find(SUPPLY)) b.button(SUPPLY, "ui.manual.tactical_supply", { rect_size: size, pos: supplyPos, font_size: ambushText.FontSize,
  image_ruid: ambushSprite.ImageRUID.DataId, bg_color: "#FFFFFF", alpha: 1, color: "#FFF8E8" });
b.patch(SUPPLY, { anchor: "middle-center", pivot: [0.5, 0.5], pos: supplyPos, rect_size: size, enable: false });
b.patchComponent(SUPPLY, S, { ImageRUID: { DataId: ambushSprite.ImageRUID.DataId }, Type: ambushSprite.Type, Color: ambushSprite.Color });
b.patchComponent(SUPPLY, T, { Font: ambushText.Font, FontSize: ambushText.FontSize, FontStyle: ambushText.FontStyle,
  BestFit: ambushText.BestFit, MinSize: ambushText.MinSize, MaxSize: ambushText.MaxSize, Overflow: ambushText.Overflow,
  HorizontalAlignment: ambushText.HorizontalAlignment, VerticalAlignment: ambushText.VerticalAlignment,
  Padding: ambushText.Padding, FontColor: ambushText.FontColor });
b.sprite(`${SUPPLY}/Icon`, { pos: [ambushIcon.anchoredPosition.x, 0], rect_size: [ambushIcon.RectSize.x, ambushIcon.RectSize.y],
  image_ruid: ART.oasis, sprite_type: 0, color: WHITE, raycast: false });
b.patchComponent(`${SUPPLY}/Icon`, S, { PreserveSprite: 0, RaycastTarget: false });
// Drawn with the tactical row, above the action buttons and captions.
placeChild(COMMAND, "TacticalSupplyBtn", "TacticalTraceBtn");

// Escape card at the map's bottom-left under the portrait rail (2026-10-19); the bottom-right stays open for edge
// indicators. Authored for 1920x1080 from the rail's map layout (PartyStatusHudUILogic.ApplyExplorationLayout:
// top-left anchor and pivot, x=44 y=-128, 344x488); ManualExplorationUILogic.PlaceEscapeUnderPartyRail re-aligns it
// to the measured rail on other screen sizes.
const RAIL = { x: 44, y: -128, h: 488 }, ESCAPE_GAP = 24;
const escape = `${COMMAND}/EscapeButton`;
const escapeT = b.getComponent(escape, U);
const escapeScale = escapeT.Scale ? { ...escapeT.Scale } : null, escapeUIScale = escapeT.UIScale ? { ...escapeT.UIScale } : null;
const escapeSize = [escapeT.RectSize.x, escapeT.RectSize.y];
const escapePos = [-960 + RAIL.x + escapeSize[0] / 2, 540 + RAIL.y - RAIL.h - ESCAPE_GAP - escapeSize[1] / 2];
b.patch(escape, { anchor: "middle-center", pivot: [0.5, 0.5], pos: escapePos, rect_size: escapeSize });
// patch() rebuilds the transform and resets Scale/UIScale; carry them over.
const escapeAfter = b.getComponent(escape, U);
if (escapeScale) escapeAfter.Scale = escapeScale;
if (escapeUIScale) escapeAfter.UIScale = escapeUIScale;

// ActivityRoot/Title already fails L013 at HEAD (top-anchored inside a stretched root); lint still runs.
b.write(FILE, { lint: true, strict: false });
console.log(JSON.stringify({ restMark: REST_MARK, togglePos, supplyPos, escapePos, hostOrder: ORDER, clipOrder,
  panelOrder, nodeOrder }));
