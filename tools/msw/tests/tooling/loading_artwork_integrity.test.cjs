"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { test } = require("node:test");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { readCsv } = require("../../builders/dataset_generation_support.cjs");

const root = path.resolve(__dirname, "../../../..");

function read(file) {
  return fs.readFileSync(path.join(root, file));
}

function pngSize(file) {
  const buffer = read(file);
  assert.equal(buffer.subarray(0, 8).toString("hex"), "89504e470d0a1a0a", `${file} must be a PNG`);
  return [buffer.readUInt32BE(16), buffer.readUInt32BE(20)];
}

function sha256(file) {
  return crypto.createHash("sha256").update(read(file)).digest("hex");
}

test("loading artwork manifest, catalogs, source files and generated UI references stay aligned", () => {
  const manifest = JSON.parse(read("Assets/Loading/manifest.json").toString("utf8"));
  const screens = readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs/LoadingScreenData.csv"));
  const byTheme = new Map(screens.rows.map((row) => [row.themeId, row]));

  assert.equal(manifest.themes.length, 5);
  assert.equal(byTheme.size, manifest.themes.length);
  for (const theme of manifest.themes) {
    const row = byTheme.get(theme.themeId);
    assert.ok(row, `LoadingScreenData is missing ${theme.themeId}`);
    assert.equal(row.ruid, theme.ruid, `${theme.themeId} catalog RUID must match the artwork manifest`);
    assert.equal(row.phoneRuid, theme.variants.phone.ruid);
    assert.equal(row.tabletRuid, theme.variants.tablet.ruid);
    assert.deepEqual(pngSize(`Assets/Loading/${theme.file}`), [theme.width, theme.height]);
    assert.equal(
      sha256(`Assets/Loading/${theme.file}`),
      sha256(theme.sourceFile),
      `${theme.themeId} checked-in loading image must match its source asset`,
    );
  }

  const forestRuid = manifest.themes.find((theme) => theme.themeId === "FOREST").variants.phone.ruid;
  const ui = UIBuilder.load(path.join(root, "ui/IllustratedLoadingUI.ui"));
  const artwork = ui.getComponent("/ui/IllustratedLoadingUI/LoadingRoot/Artwork", "MOD.Core.SpriteGUIRendererComponent");
  const bar = ui.getComponent("/ui/IllustratedLoadingUI/LoadingRoot/Bar", "MOD.Core.SpriteGUIRendererComponent");
  const barTrack = ui.getComponent("/ui/IllustratedLoadingUI/LoadingRoot/BarTrack", "MOD.Core.SpriteGUIRendererComponent");
  const builder = read("tools/msw/builders/build_illustrated_loading_ui.cjs").toString("utf8");
  const logic = read("RootDesk/MyDesk/Shared/UIShell/Screen/IllustratedLoadingLogic.mlua").toString("utf8");

  assert.equal(artwork?.ImageRUID?.DataId, forestRuid, "generated loading UI artwork must use the manifest forest fallback RUID");
  assert.equal(bar?.ImageRUID?.DataId, manifest.bar.ruid, "generated loading UI bar must use the manifest loading-bar RUID");
  assert.equal(barTrack?.ImageRUID?.DataId, manifest.bar.ruid, "generated loading UI bar track must use the manifest loading-bar RUID");
  assert.ok(builder.includes(forestRuid), "loading UI builder must use the manifest forest fallback RUID");
  assert.ok(builder.includes(manifest.bar.ruid), "UI builder must use the manifest loading-bar RUID");
  const assets = readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv"));
  const chrome = assets.rows.filter(row => row.assetKey === "UI.LOADING.CHROME");
  assert.equal(chrome.length, 1, "loading chrome must have one authoritative asset binding");
  assert.equal(chrome[0].ruid, manifest.bar.ruid, "runtime catalog must resolve the manifest loading-bar RUID");
  assert.match(logic, /_ResourceService:PreloadAsync\(\{\s*artworkRuid,\s*_PresentationAssetCatalogLogic:GetRuid\("UI\.LOADING\.CHROME"\)\s*\}/,
    "runtime preload must use the manifest asset through its owning catalog");
});
