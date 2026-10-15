"use strict";
// Recipe 7 (settings rows) + Recipe 1 (shared combat HUD); preserve existing source-list bindings.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { stackBadge } = require("./lib/skill_icon_ui.cjs");
const { readCsv } = require("./dataset_generation_support.cjs");

function configureMonsterAnimationControl(b, buttonRuid) {
  const preset = "ScreenRoot/Art/Preset";
  const fields = ["x", "y", "scaleX", "scaleY", "rotation", "playRate"];
  for (const [i, field] of fields.entries()) {
    const row = preset + "/" + field;
    if (field === "playRate") {
      b.empty(row, { rect_size: [448, 72] });
      b.text(row + "/Label", "애니메이션\n기준 배속", { pos: [-164, 0], rect_size: [112, 68], size: 20, color: "#FFFFFF" });
      b.textInput(row + "/Value", { pos: [-32, 0], rect_size: [124, 72], font_size: 24, placeholder: "1.0", color: "#FFFFFF", bg_color: "#102840" });
      for (const [name, label, x] of [["Down", "−", 82], ["Up", "+", 176]]) {
        b.button(row + "/" + name, label, { pos: [x, 0], rect_size: [88, 72], font_size: 21,
          image_ruid: buttonRuid, bg_color: "#FFFFFF", color: "#FFFFFF", sprite_type: 0 });
      }
    }
    b.patch(row, { pos: [0, 219 - i * 76], rect_size: [448, 72] });
    b.patch(row + "/Label", { rect_size: [112, 68] });
    b.patch(row + "/Value", { rect_size: [124, 72] });
    b.patch(row + "/Down", { rect_size: [88, 72] });
    b.patch(row + "/Up", { rect_size: [88, 72] });
  }
}

function buildArtSimulator(projectRoot = path.resolve(__dirname, "../../..")) {
const root = path.resolve(projectRoot);
const file = path.join(root, "ui/SkillShowcaseUI.ui");
const b = UIBuilder.read(file);
const p = "ScreenRoot";
const asset = key => readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv")).rows.find(r => r.assetKey === key).ruid;
const button = (name, label, pos, size = [200, 88]) => b.button(name, label, { pos, rect_size: size, font_size: 21,
  image_ruid: asset("UI.BLUE_BUTTON_SAFE.SECONDARY"), bg_color: "#FFFFFF", color: "#FFFFFF", sprite_type: 0 });
const text = (name, label, pos, size, font = 21) => b.text(name, label, { pos, rect_size: size, size: font, color: "#FFFFFF" });

b.patch(p + "/Title", { pos: [-425, 478], rect_size: [1000, 60] });
b.patchComponent(p + "/Title", "MOD.Core.TextGUIRendererComponent", { Text: "스킬 시연 · 아트 시뮬레이터", FontSize:34, HorizontalAlignment:1 });
b.patch(p + "/Subtitle", { pos: [-645, 425], rect_size: [575, 38] });
b.patch(p + "/Close", { pos: [560, 480], rect_size: [260, 88] });
b.patch(p + "/ListBackground", { pos: [-716, -30], rect_size: [432, 824] });
b.patch(p + "/Family", { pos: [-716, 300], rect_size: [420, 52] });
b.patch(p + "/Search", { pos: [-716, 238], rect_size: [420, 52] });
for (let i = 0; i < 5; i++) b.patch(p + "/Tier" + i, { pos: [-887 + i * 86, 360], rect_size: [82, 48] });
for (let i = 1; i <= 10; i++) {
  b.patch(p + "/Row" + i, { pos: [-716, 174 - (i - 1) * 56], rect_size: [420, 50] });
  b.patchComponent(p + "/Row" + i, "MOD.Core.TextGUIRendererComponent", { FontSize: 19 });
}
b.patch(p + "/PreviousPage", { pos: [-888, -413], rect_size: [76, 50] });
b.patch(p + "/NextPage", { pos: [-544, -413], rect_size: [76, 50] });
b.patch(p + "/PageLabel", { pos: [-716, -413], rect_size: [256, 46] });
b.patch(p + "/Stage", { pos: [0, 36], rect_size: [920, 500] });
b.patch(p + "/Stage/Background", { rect_size: [920, 500] });
b.patch(p + "/Stage/AllyLabel", { enable: false });
b.patch(p + "/Stage/EnemyLabel", { enable: false });
b.patch(p + "/Stage/FeedbackHint", { rect_size: [880, 28], pos: [0, 6] });
b.patchComponent(p + "/Stage/FeedbackHint", "MOD.Core.TextGUIRendererComponent", { Text: "몬스터를 클릭하거나 드래그하여 배치 · 캐릭터는 중앙 고정", FontSize: 18 });
b.patch(p + "/SkillIcon", { pos: [-410, 395], rect_size: [78, 78] });
b.patch(p + "/SkillName", { pos: [25, 414], rect_size: [760, 50] });
b.patch(p + "/Status", { pos: [25, 370], rect_size: [760, 35] });
b.patch(p + "/Clip", { pos: [-105, 315], rect_size: [710, 40] });
b.patch(p + "/ResetPlacement", { pos: [350, 315], rect_size: [180, 40] });
b.patch(p + "/Playback", { pos: [0, -252], rect_size: [910, 38] });
b.patch(p + "/Details", { pos: [0, -346], rect_size: [910, 136] });
for (const [i, name] of ["Previous", "Play", "Next", "Stop", "Repeat", "Cycle"].entries()) b.patch(p + "/" + name, { pos: [-380 + i * 152, -463], rect_size: [146, 72] });
b.patch(p + "/Footnote", { pos: [0, -525], rect_size: [1820, 26] });
// The target uses real monster animation clips and the same fitted bottom pivot as dungeon actors.
for (const type of ["MOD.Core.AvatarGUIRendererComponent", "MOD.Core.CostumeManagerComponent"]) if (b.hasComponent(p + "/Stage/Target", type)) b.removeComponent(p + "/Stage/Target", type);
const slime = readCsv(path.join(root, "RootDesk/MyDesk/Data/Catalogs/MonsterVisualData.csv")).rows[0];
b.upsertComponent(p + "/Stage/Target", "MOD.Core.SpriteGUIRendererComponent", {
  Enable: true, ImageRUID: { DataId: slime.standRuid }, Color: { r: 1, g: 1, b: 1, a: 1 },
  PreserveSprite: 0, AnimClipPlayType: 0, PlayRate: 1, RaycastTarget: false, Type: 0,
  LocalPosition: { x: 0, y: 0 }, LocalScale: { x: 1, y: 1 }, FlipX: false,
});
b.patch(p + "/Stage/Target", { rect_size: [88, 74], pivot: [.5, 0] });
for (const side of ["Caster", "Target"]) {
  if (b.find(p + "/Stage/" + side + "/PreviewStatus")) b.patch(p + "/Stage/" + side + "/PreviewStatus", { enable: false });
  for (const name of ["Charge", "Hit"]) {
    const effect = p + "/Stage/" + side + "/" + name;
    if (!b.find(effect)) b.sprite(effect, { rect_size: [160, 160], image_ruid: asset("COMBAT.BASIC_MELEE.HIT"), color: "#FFFFFF", sprite_type: 0, enable: false });
    b.patch(effect, { rect_size: name === "Charge" ? [160, 148] : [160, 140] });
  }
  const hud = p + "/Stage/" + side + "HP";
  text(hud, "1000/1000", [0, -88], [116, 22], 18);
  b.patchComponent(hud, "MOD.Core.TextGUIRendererComponent", { FontColor: {r:.08,g:.16,b:.25,a:1} });
  text(p + "/Stage/" + side + "Cue", "", [0, 100], [240, 48], 20);
  b.patch(p + "/Stage/" + side + "Cue", {enable:false});
  const pixel = (name, pos, size) => {
    b.empty(name, { pos, rect_size: size });
    b.upsertComponent(name, "MOD.Core.PixelGUIRendererComponent", { Enable: true, RaycastTarget: false });
  };
  pixel(hud + "/HPBar", [0, -16], [108, 10]);
  pixel(hud + "/HPBar/Fill", [-52, 0], [104, 6]);
  b.patch(hud + "/HPBar/Fill", { pivot: [0, .5] });
  const strip = hud + "/InspectionStrip";
  b.empty(strip, { pivot: [.5, 0], rect_size: [188, 36] });
  for (let i = 1; i <= 5; i++) {
    const slot = strip + "/Slot" + i;
    b.panel(slot, { anchor: "top-left", pivot: [0, 1], pos: [(i - 1) * 38, 0], rect_size: [36, 36], color: "#267FB2", raycast: false, enable: false });
    b.sprite(slot + "/Icon", { rect_size: [32, 32], image_ruid: asset("STATUS.DEFAULT.ICON"), sprite_type: 0, color: "#FFFFFF", raycast: false });
    stackBadge(b, slot, 36);
  }
}
b.sprite(p + "/Stage/ImpactTemplate", { rect_size: [160, 160], image_ruid: asset("COMBAT.BASIC_MELEE.HIT"), color: "#FFFFFF", sprite_type: 0, enable: false });

b.panel(p + "/Art", { pos: [710, -45], rect_size: [456, 900], color: "#133457" });
button(p + "/Art/SceneTab", "장면 설정", [-112, 401], [220, 88]);
button(p + "/Art/PresetTab", "아트 보정", [112, 401], [220, 88]);
b.empty(p + "/Art/Scene", { rect_size: [448, 712], pos: [0, 6] });
b.empty(p + "/Art/Preset", { rect_size: [448, 712], pos: [0, 6], enable: false });
const scene = p + "/Art/Scene";
for (const [i, name, label] of [[0,"Weapon","장착 무기"],[1,"Monster","등장 몬스터"]]) {
  const y = 303 - i * 102;
  button(scene + "/" + name + "Prev", "<", [-176, y], [88, 88]);
  button(scene + "/" + name, label, [0, y], [258, 88]);
  button(scene + "/" + name + "Next", ">", [176, y], [88, 88]);
}
text(scene + "/SpeedLabel", "공격/초", [-160, 105], [108, 60]);
b.textInput(scene + "/Speed", { pos: [-28, 105], rect_size: [122, 88], font_size: 24, placeholder: "1.0", color: "#FFFFFF", bg_color: "#102840" });
button(scene + "/SpeedDown", "−", [82, 105], [88, 88]);
button(scene + "/SpeedUp", "+", [176, 105], [88, 88]);
button(scene + "/Mode", "몬스터: 정지", [0, 10], [432, 88]);
button(scene + "/Basic", "재생: 선택 스킬", [0, -86], [432, 88]);
button(scene + "/Add", "몬스터 추가", [-112, -181], [216, 88]);
button(scene + "/Remove", "선택 몬스터 삭제", [112, -181], [216, 88]);
button(scene + "/Samples", "상태 샘플: 켬", [0, -277], [432, 88]);
const preset = p + "/Art/Preset";
button(preset + "/Previous", "<", [-176, 303], [88, 88]);
button(preset + "/Name", "몬스터 크기 / 위치", [0, 303], [258, 88]);
button(preset + "/Next", ">", [176, 303], [88, 88]);
for (const [i, field, label] of [[0,"x","가로 위치"],[1,"y","세로 위치"],[2,"scaleX","가로 배율"],[3,"scaleY","세로 배율"],[4,"rotation","회전 (°)"]]) {
  const row = preset + "/" + field;
  b.empty(row, { pos: [0, 209 - i * 92], rect_size: [448, 88] });
  text(row + "/Label", label, [-164, 0], [112, 84], 20);
  b.textInput(row + "/Value", { pos: [-32, 0], rect_size: [124, 88], font_size: 24, placeholder: field.startsWith("scale") ? "1" : "0", color: "#FFFFFF", bg_color: "#102840" });
  button(row + "/Down", "−", [82, 0], [88, 88]);
  button(row + "/Up", "+", [176, 0], [88, 88]);
}
button(preset + "/Reset", "이 보정 초기화", [-112, -269], [216, 88]);
button(preset + "/Revert", "마지막 저장 복원", [112, -269], [216, 88]);
configureMonsterAnimationControl(b, asset("UI.BLUE_BUTTON_SAFE.SECONDARY"));
button(p + "/Art/Save", "프로젝트에 저장", [-112, -366], [216, 88]);
button(p + "/Art/Connect", "저장 연결", [112, -366], [216, 88]);
text(p + "/Art/SaveStatus", "저장 도구 연결 중", [0, -428], [436, 38], 17);
// A searchable picker avoids stepping through hundreds of monsters or weapons one at a time.
b.sprite(p + "/ArtPicker", { anchor: "stretch", rect_size: [1920,1080], color: "#071728", alpha: .8, raycast: true, enable: false });
b.panel(p + "/ArtPicker/Window", { rect_size: [1060, 1010], color: "#133457" });
const picker = p + "/ArtPicker/Window";
text(picker + "/Title", "선택", [-170, 450], [650, 58], 30);
button(picker + "/Close", "닫기", [400, 450], [200, 88]);
b.textInput(picker + "/Search", { pos: [0, 346], rect_size: [1000, 88], font_size: 25, placeholder: "이름 또는 ID 검색", bg_color: "#102840", color: "#FFFFFF" });
for (let i=1;i<=7;i++) button(picker + "/Row" + i, "", [0, 248-(i-1)*94], [1000,88]);
button(picker + "/Previous", "이전", [-376,-428], [240,88]);
text(picker + "/Page", "1 / 1", [0,-428], [480,80]);
button(picker + "/Next", "다음", [376,-428], [240,88]);
// Assign every sibling deterministically so newly added panels cannot cover existing controls.
const entities = b.listEntities().sort((a, z) => {
  const priority = e => e.name === "ListBackground" || e.name === "Background" ? -2 : e.name === "Stage" ? -1 : 0;
  return priority(a) - priority(z);
});
const order = new Map();
for (const e of entities) {
  if (!e.depth) continue;
  const parent = e.path.slice(0, e.path.lastIndexOf("/"));
  const index = order.get(parent) || 0;
  b.patch(e.path, { display_order: index }); order.set(parent, index + 1);
}
b.write(file, { lint: true, strict: true });
console.log("Art simulator controls and shared combat HUD authored.");
}

module.exports = { buildArtSimulator, configureMonsterAnimationControl };
if (require.main === module) buildArtSimulator();
