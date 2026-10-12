"use strict";

// Dungeon event result feedback cues (holy light / gold / purple skull) in the shared MotionOverlayGroup.
// The overlay root renders above every screen and has BlocksRaycasts=false; every piece here is a
// non-raycast sprite or particle, so the event window buttons underneath keep their input.
// Additive only: re-running re-applies just the EventOutcomeFx subtree. Images come from
// PresentationAssetData.csv (UI.EVENT_FEEDBACK.*), the same rows the presenter re-binds at runtime.
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui/MotionOverlayGroup.ui");
const MLUA = path.join(root, "RootDesk/MyDesk/Exploration/Presentation/EventOutcomeFeedbackPresenterLogic.mlua");
const CATALOG = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv");
const FX = "EventOutcomeFx";
// Centre of the event window artwork in screen space: Window (0,-64) + art frame (-276,-75).
const ART_CENTER = [-276, -139];

function catalogRuids() {
  const ruids = {};
  for (const line of fs.readFileSync(CATALOG, "utf8").replace(/^﻿/, "").split(/\r?\n/)) {
    const cells = line.split(",");
    if (cells[0].startsWith("UI.EVENT_FEEDBACK.")) ruids[cells[0]] = cells[6];
  }
  for (const key of ["HOLY_GLOW", "HOLY_RAYS", "GOLD_GLOW", "GOLD_STAR", "SKULL_HAZE", "SKULL"]) {
    if (!/^[a-f0-9]{32}$/.test(ruids["UI.EVENT_FEEDBACK." + key] || "")) throw new Error("Missing catalog RUID UI.EVENT_FEEDBACK." + key);
  }
  return ruids;
}

function patchEventOutcomeFxUi() {
  const ruids = catalogRuids();
  const b = UIBuilder.read(FILE);
  // Creators upsert in place, so a re-run keeps the entity UUIDs the presenter is bound to.
  b.empty(FX, { anchor: "middle-center", pos: ART_CENTER, rect_size: [820, 534], enable: false });
  const piece = (name, key, rect, color, pos = [0, 0]) => b.sprite(`${FX}/${name}`, {
    pos, rect_size: rect, image_ruid: ruids["UI.EVENT_FEEDBACK." + key], sprite_type: 0,
    color: { ...color, a: 0 }, alpha: 0, raycast: false, enable: false,
  });
  // Back to front: glows, rays and star, particles, then the curse haze and skull on top.
  piece("HolyGlow", "HOLY_GLOW", [1000, 760], { r: 1, g: 0.96, b: 0.82 });
  piece("GoldGlow", "GOLD_GLOW", [820, 620], { r: 1, g: 0.78, b: 0.22 });
  piece("HolyRays", "HOLY_RAYS", [800, 800], { r: 1, g: 0.92, b: 0.62 });
  b.basicParticle(`${FX}/HolyParticle`, { particle_type: 35, color: "#FFF4CC", rect_size: [700, 460],
    loop: false, play_on_enable: false, particle_size: 1.3, particle_count: 1.5, enable: false });
  piece("GoldStar", "GOLD_STAR", [300, 300], { r: 1, g: 0.9, b: 0.45 });
  b.basicParticle(`${FX}/GoldParticle`, { particle_type: 25, color: "#FFD24A", rect_size: [600, 420],
    loop: false, play_on_enable: false, particle_size: 1.2, particle_count: 1.4, enable: false });
  piece("SkullHaze", "SKULL_HAZE", [900, 680], { r: 0.48, g: 0.17, b: 0.84 });
  piece("Skull", "SKULL", [250, 270], { r: 1, g: 1, b: 1 }, [0, 20]);
  b.write(FILE, { bind: { mlua: MLUA, props: {
    FxRoot: FX, HolyGlow: `${FX}/HolyGlow`, HolyRays: `${FX}/HolyRays`, HolyParticle: `${FX}/HolyParticle`,
    GoldGlow: `${FX}/GoldGlow`, GoldStar: `${FX}/GoldStar`, GoldParticle: `${FX}/GoldParticle`,
    SkullHaze: `${FX}/SkullHaze`, Skull: `${FX}/Skull`,
  } } });
  return b;
}

if (require.main === module) {
  const b = patchEventOutcomeFxUi();
  process.stdout.write(JSON.stringify({ entities: b.listEntities().length,
    fx: b.listEntities().filter(e => e.path.includes("/" + FX)).map(e => e.path.split("/").pop()) }) + "\n");
}
module.exports = { patchEventOutcomeFxUi, ART_CENTER };
