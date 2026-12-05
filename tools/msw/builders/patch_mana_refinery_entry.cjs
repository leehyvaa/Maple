"use strict";
// Product-home entry for the mana refinery (2026-10-26). The 이적시장 tile is retired as an entry and keeps its
// entity name (TransferMarketButton) so the authored UUID bindings stay valid; only its label and icon change.
// Run after any older home theme patch that rewrites this tile's icon.
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
process.chdir(root);
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const T = "MOD.Core.TextGUIRendererComponent", S = "MOD.Core.SpriteGUIRendererComponent";
const FILE = "ui/HeadquartersUI.ui";
const TILE = "ScreenRoot/Window/ContentRoot/HOME/TransferMarketButton";

function growthIcon(itemId) {
  const rows = fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/GrowthItemCatalogData.csv", "utf8").replace(/^﻿/, "").split(/\r?\n/);
  const header = rows[0].split(",");
  const row = rows.find((line) => line.split(",")[header.indexOf("itemId")] === itemId);
  if (!row) throw new Error("GrowthItemCatalogData row missing: " + itemId);
  return row.split(",")[header.indexOf("iconImageRuid")];
}

const b = UIBuilder.read(FILE);
if (!b.find(TILE)) throw new Error("TransferMarketButton missing");
b.patchComponent(TILE, T, { Text: "ui.facility.refinery.title", IsLocalizationKey: true });
b.patchComponent(TILE + "/ThemeIcon", S, { ImageRUID: { DataId: growthIcon("mana_resonator_high") }, PreserveSprite: 0 });
b.write(FILE);
console.log(JSON.stringify({ output: FILE, tile: b.getId(TILE) }));
