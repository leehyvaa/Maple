"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { readCsv } = require("./dataset_generation_support.cjs");
const ACTIVITY = "ScreenRoot/ActivityRoot/Forest";
const EVENT = "ScreenRoot/EventRoot/Window/Forest";
// Reference-image compositions, authored on a 1920x1080 stage.
// Reference-family cliffs plus flat stone caps over one continuous rock body.
// The foreground baseline remains -310 so existing ore/actor placement stays valid.
const SCENES = {
  FOREST: { color: "#CBEFD7", layers: [["BACK", 0, 0, 1920, 1440]],
    floor: [1920, 710.4], compositeFloor: true },
  LAVA: { color: "#EB7811", layers: [["HAZE", 0, 0, 2200, 1792.59],
    ["BACK", -740, 90, 723.68, 1000], ["DECO", 80, 90, 671.05, 1000], ["BACK", 870, 90, 723.68, 1000],
    ["CEILING", -720, 410, 540, 300], ["CEILING", -240, 410, 540, 300, true],
    ["CEILING", 240, 410, 540, 300], ["CEILING", 720, 410, 540, 300, true]],
    floor: [480, 426.67], floorColumns: 5, floorPitch: 440, floorOffset: 25, mirrorFloor: true },
  CANYON: { color: "#D6E8EC", layers: [["BACK", 0, 300, 1920, 1886],
    ["DECO", -650, 130, 980, 986.71], ["CLIFF", 850, 158, 792, 936],
    ["ROPE", 545, 195, 60, 275.29], ["SKULL", 785, 133, 120, 142.86]],
    floor: [392, 306.56], floorColumns: 11, floorPitch: 210,
    floorTrim: 90, surface: [220,85.85], surfaceTrim:20, surfaceColumns:12, surfacePitch:180, mirrorFloor: true },
  SNOW_FOREST: { color: "#35565F", layers: [["BACK", 0, 490, 2613, 1080], ["BACK", 0, -20, 2613, 1080],
    ["DECO", -805, 80, 440, 751], ["DECO", 770, 100, 440, 751],
    ["LEDGE", -775, 120, 780, 594.29], ["LEDGE", 775, 120, 780, 594.29, true],
    ["BRIDGE", 0, 210, 1100, 204.13]], floor: [540, 229.09], floorPitch: 510, mirrorFloor: true },
  RUINS: { color: "#F2EBDC", layers: [
    ["DECO", 0, -38.5, 1000, 543.05], ["FACADE", -90, -83.49, 610, 453.01],
    ["TOWER", -110, 310, 245, 367.5], ["CORNICE", -110, 285, 285, 61.38],
    ["CROWN", -110, 485, 305, 65.69],
    ["CLIFF", -835, 180, 660, 592.88], ["CLIFF", 885, 215, 660, 592.88, true],
    ["STEPS", -805, -52.23, 900, 515.53], ["SUPPORT", -850, -54, 136, 512],
    ["LEDGE", 730, -115, 540, 561.6], ["BACK", 660, -104.12, 600, 411.76]],
    floor: [392, 306.56], floorColumns: 11, floorPitch: 210,
    floorTrim: 90, surface:[220,85.85], surfaceTrim:20, surfaceColumns:12, surfacePitch:180, mirrorFloor:true },
};

function floorTiles(scene) {
  if (scene.compositeFloor) return [{x:0,y:0,flip:false}];
  const columns = scene.floorColumns || 4, pitch = scene.floorPitch || 530;
  return Array.from({length:columns * (scene.floorRows || 1)}, (_, i) => {
    const row=Math.floor(i/columns), col=i%columns;
    return {x:(col-(columns-1)/2)*pitch+(scene.staggerFloor ? (row%2 ? pitch/4 : -pitch/4) : 0),
      y:(scene.floorOffset || 0)-row*(scene.floorStep || scene.floor[1]),
      flip:!!scene.mirrorFloor && (col+row)%2===1};
  });
}
function surfaceTiles(scene) {
  return scene.surface ? floorTiles({...scene,floorColumns:scene.surfaceColumns,floorPitch:scene.surfacePitch}) : [];
}

function addLandscapeStages(b, hosts) {
  const assets = new Map(readCsv("RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv").rows.map(r => [r.assetKey, r.ruid]));
  for (const [host, width, height, position] of hosts) {
    b.mask(host, { anchor: "middle-center", pos: position, pivot: [0.5, 0.5], rect_size: [width, height],
      alpha: 0, enable: true });
    b.patch(host, { display_order: host === ACTIVITY ? 0 : 3 });
    const sx = width / 1920, sy = height / 1080, scale = Math.max(sx, sy);
    if (b.find(`${host}/SNOW_HARBOR`)) b.remove(`${host}/SNOW_HARBOR`);
    for (const [key, scene] of Object.entries(SCENES)) {
      const root = `${host}/${key}`;
      // Drop obsolete decorative layers when a layout changes, preserving the scene/ground IDs.
      const layerNames = new Set(scene.layers.map(([slot], index) => `${slot}_${index}`));
      for (const entry of b.listEntities().filter(e => e.path.includes(`/${root}/`))) {
        const suffix = entry.path.split(`${root}/`)[1];
        if (suffix && !suffix.includes("/") && suffix !== "Ground" && !layerNames.has(suffix)) b.remove(entry.path);
      }
      b.panel(root, { pos: [0, 0], pivot: [0.5, 0.5], rect_size: [width, height],
        color: scene.color, alpha: 1, raycast: false, enable: key === "FOREST" });
      const sprite = (name, slot, x, y, w, h, order, pivot = [0.5, 0.5], flip = false) => {
        const ruid = assets.get(`UI.SCENE_${key}.${slot}`);
        if (!ruid) throw new Error(`Missing scene asset ${key}.${slot}`);
        const trim = key === "LAVA" && ["FLOOR", "CEILING"].includes(slot) ? w * .04
          : key === "SNOW_FOREST" && slot === "FLOOR" ? 12
          : slot === "FLOOR" ? scene.floorTrim || 0 : slot === "SURFACE" ? scene.surfaceTrim || 0 : 0;
        const path = `${root}/${name}`;
        if (trim) {
          // Clip only straight side borders; keep the silhouette and the source aspect intact.
          b.mask(path, {pos:[x*scale,y*sy],rect_size:[(w-2*trim)*scale,h*scale],
            pivot, anchor:"middle-center",alpha:0,enable:true});
          b.patch(path, {display_order:order});
          b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {RaycastTarget:false});
          b.sprite(`${path}/Artwork`, {pos:[0,0],rect_size:[w*scale,h*scale],pivot:[.5,.5],
            anchor:"middle-center",image_ruid:ruid,sprite_type:0,color:"#FFFFFF",alpha:1,raycast:false});
          b.patchComponent(`${path}/Artwork`, "MOD.Core.SpriteGUIRendererComponent",
            {FlipX:flip,PreserveSprite:0,LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1}});
          if (key === "LAVA" && slot === "FLOOR")
            b.patchComponent(`${path}/Artwork`, "MOD.Core.SpriteGUIRendererComponent", {Color:{r:.72,g:.43,b:.27,a:1}});
          return;
        }
        if (b.find(`${path}/Artwork`)) b.remove(`${path}/Artwork`);
        // In the taller event crop, position and size use the same cover scale.
        // FOREST retains its accepted authored composition exactly.
        b.sprite(`${root}/${name}`, { pos: [x * (key === "FOREST" ? sx : scale), y * sy], rect_size: [w * scale, h * scale],
          pivot, anchor: "middle-center", image_ruid: ruid, sprite_type: 0, color: "#FFFFFF", alpha: 1,
          raycast: false, display_order: order });
        b.patch(`${root}/${name}`, {display_order: order});
        if (key !== "FOREST") b.patchComponent(`${root}/${name}`, "MOD.Core.SpriteGUIRendererComponent",
          {FlipX:flip, PreserveSprite:0, LocalPosition:{x:0,y:0}, LocalScale:{x:1,y:1}});
      };
      scene.layers.forEach(([slot, x, y, w, h, flip], index) => sprite(`${slot}_${index}`, slot, x, y, w, h, index, [0.5,0.5], flip));
      if (b.find(`${root}/Ground`)) {
        const floorNames = new Set(floorTiles(scene).map((_, i) => `FLOOR_${i}`));
        surfaceTiles(scene).forEach((_,i)=>floorNames.add(`SURFACE_${i}`));
        for (const entry of b.listEntities().filter(e => e.path.includes(`/${root}/Ground/`))) {
          const suffix = entry.path.split(`${root}/Ground/`)[1];
          if (suffix && !suffix.includes("/") && !floorNames.has(suffix) && b.find(entry.path)) b.remove(entry.path);
        }
      }
      if (b.hasComponent(`${root}/Ground`, "MOD.Core.MaskComponent")) b.removeComponent(`${root}/Ground`, "MOD.Core.MaskComponent");
      if (b.hasComponent(`${root}/Ground`, "MOD.Core.SpriteGUIRendererComponent")) b.removeComponent(`${root}/Ground`, "MOD.Core.SpriteGUIRendererComponent");
      b.empty(`${root}/Ground`, { pos: [0, -310 * sy], pivot: [0.5, 0.5], rect_size: [width, 1], display_order: 30 });
      b.patch(`${root}/Ground`, { display_order: 30 });
      if (scene.compositeFloor) {
        // Original magician/2 artwork includes the two raised leafy ledges.
        // Its main walking surface is about 198 px below the native image top.
        sprite("Ground/FLOOR_0", "FLOOR", 0, 0, scene.floor[0], scene.floor[1], 0, [0.5, 1]);
        b.patch(`${root}/Ground/FLOOR_0`, { pos: [0, 198 * 2.4 * scale] });
        continue;
      }
      // Adjacent clipped faces share the same edge by mirroring; caps cover the body joins.
      floorTiles(scene).forEach(({x,y,flip}, i) => sprite(`Ground/FLOOR_${i}`, "FLOOR", x, y,
        scene.floor[0], scene.floor[1], i, [0.5,1], flip));
      surfaceTiles(scene).forEach(({x,flip},i)=>sprite(`Ground/SURFACE_${i}`,"SURFACE",x,4,
        scene.surface[0],scene.surface[1],20+i,[.5,1],flip));
    }
  }
  return b;
}

function patchSealedChestArtwork(b) {
  // The league reward chest (closed, 400x368 canvas) is shared by all five dungeon themes (2026-10-21).
  const root = "ScreenRoot/ActivityRoot/SealedChest";
  const chest = require("node:fs").readFileSync(require("node:path").join(__dirname, "../../../Assets/UI/LeagueChest/manifest.json"), "utf8");
  const closed = JSON.parse(chest).assets.find((a) => a.id === "league-chest-closed");
  if (!/^[a-f0-9]{32}$/.test(closed?.ruid || "")) throw new Error("Missing league chest RUID");
  for (const name of ["Body", "Lid", "Band", "Lock"]) {
    if (b.find(root + "/" + name)) b.remove(root + "/" + name);
  }
  b.sprite(root + "/Artwork", {anchor:"bottom-center",pos:[0,0],pivot:[0.5,0],
    rect_size:[240,220.8],image_ruid:closed.ruid,
    sprite_type:0,color:"#FFFFFF",alpha:1,raycast:false,display_order:1});
  b.patchComponent(root + "/Artwork", "MOD.Core.SpriteGUIRendererComponent",
    {PreserveSprite:1,LocalPosition:{x:0,y:0},LocalScale:{x:1,y:1}});
  return b;
}

function patchManualActivityLandscapes(b) {
  patchSealedChestArtwork(b);
  addLandscapeStages(b, [[ACTIVITY, 1920, 1080, [0, 0]], [EVENT, 742, 495, [-276, -75]]]);
  // Fill the framed stage with event artwork while retaining the theme landscape as its backing.
  b.patch("ScreenRoot/EventRoot/Window/Illustration", { pos: [-276, -75], rect_size: [742, 495], display_order: 4 });
  b.patch("ScreenRoot/EventRoot/Window/StageFrame", { display_order: 5 });
  b.patchComponent("ScreenRoot/ActivityRoot/Shade", "MOD.Core.SpriteGUIRendererComponent",
    { Color: { r: 0, g: 0, b: 0, a: 0.12 } });
  // Ore is an illustration, not a 9-slice panel. Keep this on full layout regeneration too.
  for (const name of ['Ore1','Ore2','Ore3']) b.patchComponent('ScreenRoot/ActivityRoot/'+name,
    'MOD.Core.SpriteGUIRendererComponent', {Type:0});
  require('./patch_exploration_minigames_ui.cjs').patchMiningBackdrop(b);
  return b;
}

if (require.main === module) patchManualActivityLandscapes(UIBuilder.read("ui/ManualExplorationUI.ui"))
  .write("ui/ManualExplorationUI.ui");
module.exports = { patchSealedChestArtwork, patchManualActivityLandscapes, addLandscapeStages, floorTiles, surfaceTiles, SCENES, ACTIVITY, EVENT };
