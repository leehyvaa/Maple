"use strict";

// Project write-time policy: a modal backdrop is a translucent film, never a skin.
// Blue-sky / blue-soft passes repainted several dim buttons (DetailDim, FacilityDialog/Dim,
// engraving popup roots, exterior DismissOutside strips) with opaque button/panel artwork,
// so an M window opened over an opaque light surface instead of its translucent dim.
const fs = require("node:fs");
const path = require("node:path");
const blue = require("../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json");

const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const DIM_RUID = "2860136c06ab075439721c027de365af"; // common square Dim sprite
// Full backdrops use the M dim already authored on Mailbox/LiveOps/Objectives/Settings/Support/
// ExpeditionProfile/OperatorCommand (7 of the 15 M windows): warm black at 84%.
const FILM = { r: 0.0901960805, g: 0.07058824, b: 0.0509803928, a: 0.84 };
// Exterior strips keep patch_ui_dismiss_policy.cjs's authored value (black 65%).
const STRIP_FILM = { r: 0, g: 0, b: 0, a: 0.65 };
const skinRuids = new Set(blue.assets.map(asset => asset.ruid));

let registeredCache = null;
function registeredDims() {
  if (registeredCache) return registeredCache;
  const screen = path.join(__dirname, "../../../../RootDesk/MyDesk/Shared/UIShell/Screen");
  const dims = new Set();
  const catalog = fs.readFileSync(path.join(screen, "UIScreenDismissCatalogLogic.mlua"), "utf8");
  for (const match of catalog.matchAll(/\bdim\s*=\s*"([^"]*)"/g)) {
    for (const p of match[1].split("|")) if (p) dims.add(p);
  }
  const layout = fs.readFileSync(path.join(screen, "UIPopupDimLayoutLogic.mlua"), "utf8");
  for (const match of layout.matchAll(/"(\/ui\/[^"]+)"/g)) dims.add(match[1]);
  registeredCache = dims;
  return dims;
}

function isBackdrop(entity) {
  if (registeredDims().has(entity.path)) return true;
  return /(?:Dim|Dimmer)$/.test(entity.name);
}

function inspect(builder) {
  return builder.listEntities().flatMap(entity => {
    if (!isBackdrop(entity)) return [];
    const sprite = builder.getComponent(entity.path, SPRITE);
    if (!sprite || !skinRuids.has(sprite.ImageRUID?.DataId) || (sprite.Color?.a ?? 1) < 0.99) return [];
    const strip = /^DismissOutside(?:Left|Right|Top|Bottom)$/.test(entity.name);
    return [{ path: entity.path, ruid: sprite.ImageRUID.DataId, film: strip ? STRIP_FILM : FILM }];
  });
}

function applyModalFilmPolicy(builder) {
  const changes = inspect(builder);
  for (const item of changes) {
    builder.patchComponent(item.path, SPRITE, {
      ImageRUID: { DataId: DIM_RUID }, Type: 1, FillCenter: true, Color: { ...item.film },
      RaycastTarget: true, PreserveSprite: 0, Outline: false, DropShadow: false,
      LocalScale: { x: 1, y: 1 }, LocalPosition: { x: 0, y: 0 },
    });
  }
  return changes;
}

module.exports = { DIM_RUID, FILM, STRIP_FILM, registeredDims, isBackdrop, inspect, applyModalFilmPolicy };
