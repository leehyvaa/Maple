"use strict";
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");

function patchAltarUi() {
  const file = path.join(root, "ui/ManualExplorationUI.ui");
  const b = UIBuilder.read(file);
  const panel = "ScreenRoot/EventRoot/Window/AltarPanel";
  b.empty(panel, { pos: [0, -42], rect_size: [1140, 650], enable: false }).patch(panel, { display_order: 9 });
  b.sprite(`${panel}/Illustration`, { pos: [-298, 125], rect_size: [500, 333], image_ruid: "10b22be15d184e51a5b6a0b96c082a0e", sprite_type: 0, color: "#FFFFFF", alpha: 1 });
  b.text(`${panel}/Body`, "", { pos: [290, 125], rect_size: [470, 300], size: 29, color: "#DED6CA", alignment: 3, bestfit: true, min_size: 24, max_size: 29 });
  for (const [name, y] of [["Flower", -100], ["Crystals", -197], ["Skip", -294]]) {
    b.button(`${panel}/${name}`, "", { pos: [0, y], rect_size: [1100, 90], font_size: 28, bg_color: "#49395C" });
    b.patchComponent(`${panel}/${name}`, "MOD.Core.ButtonComponent", { Transition: 0 });
  }
  const node = "ScreenRoot/Window/MapPanel/GraphClip/GraphHost/NodeLayer/NodePrefab";
  b.basicParticle(`${node}/AltarFlash`, { particle_type: 38, color: "#E9DDFF", loop: false, play_on_enable: false, rect_size: [180, 180], particle_size: 1.2 });
  if (!b.find(`${node}/BossMarker`)) {
    b.empty(`${node}/BossMarker`, { pos: [0, 70], rect_size: [96, 112], enable: false });
    b.sprite(`${node}/BossMarker/Portrait`, { pos: [0, 0], rect_size: [84, 84], image_ruid: "b00dffdce57c45fcbabf552a0d93d141", sprite_type: 0, color: "#FFFFFF", alpha: 1 });
    b.panel(`${node}/BossMarker/HpBar`, { pos: [0, 55], rect_size: [92, 20], color: "#15131C", alpha: 1 });
    b.sprite(`${node}/BossMarker/HpBar/HpFill`, { anchor: "middle-left", pos: [0, 0], rect_size: [92, 20], image_ruid: "9bb8e4d004fb46bb9c1b528b3c1ebf9f", color: "#BC78E6", alpha: 1 });
    b.text(`${node}/BossMarker/HpBar/HpText`, "", { rect_size: [92, 20], size: 18, color: "#FFFFFF" });
  }
  b.patch(`${node}/BossMarker/Portrait`, { enable: false });
  b.patchComponent(`${node}/BossMarker/Portrait`, "MOD.Core.SpriteGUIRendererComponent", { ImageRUID: { DataId: "" } });
  require("./patch_boss_node_combat_badge.cjs").addBossCombatBadge(b);
  b.write(file, { bind: { mlua: path.join(root, "RootDesk/MyDesk/Exploration/Presentation/HiddenBossAltarPresenterLogic.mlua"), props: {
    AltarRoot: panel, AltarBody: `${panel}/Body`, FlowerButton: `${panel}/Flower`, CrystalButton: `${panel}/Crystals`, SkipButton: `${panel}/Skip`,
  } } });
}
if (require.main === module) patchAltarUi();
module.exports = { patchAltarUi };
