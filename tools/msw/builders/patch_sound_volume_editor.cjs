"use strict";
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout: layout } = require("./lib/patch_authored_layout.cjs");
const root = path.resolve(__dirname, "../../..");
const assets = require(path.join(root, "Docs/Assets/HomeBlueSoftVolumeAssets.json"));
const parts = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
const T = "MOD.Core.TextGUIRendererComponent";
const R = "ScreenRoot/DetailPanel/";

function applySoundVolumeEditor(b) {
  const move = (name, pos, size) => layout(b, R + name, { pos, rect_size: size });
  move("Name", [0, 260], [600, 64]);
  move("Details", [0, 168], [600, 112]);
  move("Playback", [0, 82], [600, 48]);
  move("VolumeLabel", [0, 34], [600, 40]);
  move("Volume", [0, -22], [364, 36]);
  move("Play", [-204, -124], [188, 88]);
  move("Stop", [0, -124], [188, 88]);
  for (const [name, label, x, y, w] of [
    ["VolumeDown", "−1", -258, -22, 88], ["VolumeUp", "+1", 258, -22, 88],
    ["VolumeReset", "50%로", 204, -124, 188], ["Save", "음량 저장 (0)", -154, -236, 284],
    ["Connect", "저장 연결", 154, -236, 284],
  ]) {
    b.button(R + name, label, { pos: [x, y], rect_size: [w, 88], font_size: 26,
      image_ruid: parts["button-secondary-safe"], bg_color: "#FFFFFF", color: "#FFFFFF", sprite_type: 1 });
    b.patchComponent(R + name, T, { Font: "Maple", BestFit: true, MinSize: 22, MaxSize: 26 });
    b.patch(R + name, { localize: false });
  }
  b.patchComponent(R + "Volume", "MOD.Core.SliderComponent", { MinValue: 0, MaxValue: 100, Value: 50, UseIntegerValue: true });
  b.patchComponent(R + "VolumeLabel", T, { Text: "개별 음량 50% · 저장값 50%", FontSize: 24 });
  b.patchComponent("ScreenRoot/Subtitle", T, { Text: "사운드별 음량을 듣고 게임 기본값으로 저장하세요." });
  b.patchComponent("ScreenRoot/Footnote", T, { Text: "StartSoundSimulator.cmd 실행 후 저장 연결을 눌러 주세요.", FontSize: 23 });
  layout(b, "ScreenRoot/Footnote", { pos: [0, -476], rect_size: [1490, 76] });
  for (const p of [R + "VolumeLabel", "ScreenRoot/Subtitle", "ScreenRoot/Footnote"]) b.patch(p, { localize: false });
  return b;
}
module.exports = { applySoundVolumeEditor };
if (require.main === module) {
  const file = path.join(root, "ui/SoundShowcaseUI.ui");
  applySoundVolumeEditor(UIBuilder.read(file)).write(file);
}
