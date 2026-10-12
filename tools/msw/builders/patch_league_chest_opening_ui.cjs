"use strict";
// League match reward chest art and opening FX parts (2026-10-11). The closed chest used to be four flat
// boxes (Band/Body/Lid/Lock); each chest card now shows the group D3vBO chest pair (closed/open, one shared
// canvas) and carries the parts LeagueChestOpeningPresenterLogic animates: build-up Glow, turning Rays,
// burst Flash and a gold Sparkle particle. Every FX part is a non-raycast sprite/particle authored at alpha 0,
// so the chest button keeps its click. Creators upsert in place, so a re-run keeps entity UUIDs.
// RUIDs come from PresentationAssetData.csv (UI.LEAGUE_CHEST.*).
// Usage: node tools/msw/builders/patch_league_chest_opening_ui.cjs
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const root = path.resolve(__dirname, "../../..");
const FILE = path.join(root, "ui", "LeagueMatchSettlementUI" + ".ui");
const CATALOG = path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv");
const PANEL = "ScreenRoot/Window/RewardChestPopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent";
// Chest art is 400x368; shown at 236 wide with the revealed item name and amount below it.
const ART_SIZE = [236, 217];
const ART_POS = [0, 44];
const RETIRED_BOX_PARTS = ["Band", "Body", "Lid", "Lock"];
// Back to front inside one chest card.
const ORDER = ["PickedHighlight", "Rays", "Glow", "ClosedIcon", "OpenIcon", "RewardIcon", "Flash", "Sparkle",
  "AmountText", "StateText"];

function catalogRuids() {
  const ruids = {};
  for (const line of fs.readFileSync(CATALOG, "utf8").replace(/^﻿/, "").split(/\r?\n/)) {
    const cells = line.split(",");
    if (cells[0].startsWith("UI.LEAGUE_CHEST.")) ruids[cells[0].slice("UI.LEAGUE_CHEST.".length)] = cells[6];
  }
  for (const key of ["CLOSED", "OPEN", "GLOW", "RAYS"]) {
    if (!/^[a-f0-9]{32}$/.test(ruids[key] || "")) throw new Error("Missing catalog RUID UI.LEAGUE_CHEST." + key);
  }
  return ruids;
}

function patchChestCard(b, card, ruids) {
  for (const part of RETIRED_BOX_PARTS) {
    if (b.find(`${card}/ClosedIcon/${part}`)) b.remove(`${card}/ClosedIcon/${part}`);
  }
  const fx = (name, key, size, color) => b.sprite(`${card}/${name}`, { pos: ART_POS, rect_size: size,
    image_ruid: ruids[key], sprite_type: 0, color: { ...color, a: 0 }, alpha: 0, raycast: false });
  fx("Rays", "RAYS", [380, 380], { r: 1, g: 0.9, b: 0.55 });
  fx("Glow", "GLOW", [330, 330], { r: 1, g: 0.82, b: 0.35 });
  const art = (name, key, enable) => {
    b.sprite(`${card}/${name}`, { pos: ART_POS, rect_size: ART_SIZE, image_ruid: ruids[key], sprite_type: 0,
      color: "#FFFFFF", raycast: false, enable });
    b.patchComponent(`${card}/${name}`, S, { PreserveSprite: 0 });
  };
  art("ClosedIcon", "CLOSED", true);
  art("OpenIcon", "OPEN", false);
  // The won item rises out of the open chest, centred on its light.
  b.patch(`${card}/RewardIcon`, { pos: [0, 78], rect_size: [116, 116] });
  fx("Flash", "GLOW", [300, 300], { r: 1, g: 0.97, b: 0.85 });
  b.basicParticle(`${card}/Sparkle`, { particle_type: 25, color: "#FFE07A", pos: ART_POS, rect_size: [280, 280],
    loop: false, play_on_enable: false, particle_size: 1.25, particle_count: 1.4 });
  b.patchComponent(`${card}/AmountText`, "MOD.Core.TextGUIRendererComponent", { Text: "" });
  b.patch(`${card}/AmountText`, { localize: false });
  b.patch(`${card}/StateText`, { enable: false, localize: false });
  b.patchComponent(`${card}/StateText`, "MOD.Core.TextGUIRendererComponent", { Text: "" });
  ORDER.forEach((name, index) => b.patch(`${card}/${name}`, { display_order: index }));
}

function patchLeagueChestOpening(b) {
  const ruids = catalogRuids();
  b.patchComponent(`${PANEL}/Prompt`, "MOD.Core.TextGUIRendererComponent", { Text: "ui.league.063" });
  b.patch(`${PANEL}/Prompt`, { localize: true });
  b.patchComponent(`${PANEL}/HeaderBackground/Title`, "MOD.Core.TextGUIRendererComponent", { Text: "ui.league.061" });
  for (const slot of [1, 2, 3]) patchChestCard(b, `${PANEL}/Chest${slot}`, ruids);
  return b;
}

module.exports = { patchLeagueChestOpening, ORDER };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  patchLeagueChestOpening(b);
  b.write(FILE, { lint: true, strict: true });
  const card = b.listEntities().filter(e => e.path.includes("/RewardChestPopup/Panel/Chest1/")).map(e => e.name);
  console.log(JSON.stringify({ output: "ui/LeagueMatchSettlementUI", chest1: card }));
}
