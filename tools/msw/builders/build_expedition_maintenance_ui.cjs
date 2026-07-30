const fs = require("node:fs");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  inner: "360816ef52c648b788f50821e360e732",
  paper: "c24adedc9faa457daf4e4aae7cd663bb",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};
const BODY = "3cf4cb29ae344577b9eed37e531688a4";
const LOOK = {
  guardian: { body: BODY, hair: "0cc2f40189c541e386db182b4cb81350", face: "081392f20552422eabfa0b1f932e329c", coat: "ccdf63054b0c4497a41cec2f9dcf6fe8", pants: "c7d62b453c3a429cbfb7214b6d93cf15", shoes: "8a67bb2ad02044f09b014e21b2949283", one: "a40025ecab024ecfbb61bdc3490ace7d" },
  scout: { body: BODY, hair: "56a38384231746d3b2c06e4cbba7756c", face: "8dc3e76d51d449b28a4953a2162aac74", coat: "7c32c34f75bd4272b1fe4645c1cf5292", pants: "60cd69af40d34427b25023b6b283fb57", shoes: "d17c62c7a81b43abaad097f53da9091d", two: "b38cb173f5554259aeafaeb9f7afd948" },
  mage: { body: BODY, hair: "90bddaded5c049d5a531ce388c3613ca", face: "b19ecdf523b74f3ba79887e2899dbe22", longcoat: "e571cf6d0fe34b14a3626e1dfcc340c1", shoes: "8d90bfb6fcb44494b7053bb313911f21", two: "6f25cf0054ad48bfa700fc5aa7648968" },
};

const OUTPUT = "ui/ExpeditionMaintenanceUI.ui";
// Re-open the generated UI when it already exists so repeated builder runs keep
// every bound entity UUID stable.  The fallback is only for a clean checkout.
const b = fs.existsSync(OUTPUT)
  ? UIBuilder.read(OUTPUT)
  : new UIBuilder("ExpeditionMaintenanceUI", 6, true);
const legacyChampionsPanel = "ScreenRoot/Window/SpecialTab/ChampionsPanel";
if (b.find(legacyChampionsPanel)) b.remove(legacyChampionsPanel);
function text(path, value, options) {
  b.text(path, value, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { Font: "Maple" });
}
function button(path, value, options = {}) {
  const fontSize = options.font_size || 27;
  const imageRuid = options.image_ruid || R.button;
  const textColor = options.color || (imageRuid === R.ok ? "#5A3219" : "#FFF1C8");
  b.button(path, value, {
    rect_size: [240, 92], font_size: fontSize, image_ruid: imageRuid,
    bg_color: "#FFFFFF", color: textColor, ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 22,
    MaxSize: fontSize, Overflow: 1,
  });
}
function avatar(path, look, pos) {
  b.avatar(path, { pos, rect_size: [310, 410], pivot: [0.5, 0], preserve_avatar: 1, raycast: false });
  b.addComponent(path, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent", DefaultEquipUserId: "", UseCustomEquipOnly: true,
    CustomBodyEquip: look.body, CustomHairEquip: look.hair, CustomFaceEquip: look.face,
    CustomCoatEquip: look.coat || "", CustomPantsEquip: look.pants || "",
    CustomLongcoatEquip: look.longcoat || "", CustomShoesEquip: look.shoes,
    CustomOneHandedWeaponEquip: look.one || "", CustomTwoHandedWeaponEquip: look.two || "", Enable: true,
  });
}
function characterButtons(root) {
  button(`${root}/GuardianButton`, "리온 · 가디언", { pos: [0, 80], rect_size: [270, 96] });
  button(`${root}/ScoutButton`, "로빈 · 스카우트", { pos: [0, -35], rect_size: [270, 96] });
  button(`${root}/MageButton`, "루미 · 메이지", { pos: [0, -150], rect_size: [270, 96] });
}

button("OpenButton", "대원 관리", { anchor: "bottom-left", pos: [190, 130], rect_size: [300, 96], image_ruid: R.ok, enable: false });
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#1C1710", alpha: 0.62, raycast: true });
b.sprite("ScreenRoot/Window", { pos: [0, -90], rect_size: [1540, 900], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "원정대 관리", { anchor: "top-center", pos: [0, -48], rect_size: [720, 64], size: 44, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
// Keep a generous mobile hit target while rendering the source X at its native
// visual scale.  The transparent parent remains the bound ButtonComponent.
button("ScreenRoot/Window/CloseButton", "", {
  anchor: "top-right", pos: [-90, -48], rect_size: [92, 92],
  image_ruid: R.inner, bg_color: { r: 1, g: 1, b: 1, a: 0 },
});
b.sprite("ScreenRoot/Window/CloseButton/Icon", {
  rect_size: [48, 48], image_ruid: R.close, color: "#FFFFFF", alpha: 1,
  raycast: false,
});

b.sprite("ScreenRoot/Window/TabBar", { anchor: "top-center", pos: [0, -126], rect_size: [1320, 88], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
button("ScreenRoot/Window/TabBar/CharacterTabButton", "캐릭터", { pos: [-480, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/EquipmentTabButton", "장비", { pos: [-240, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/GrowthTabButton", "성장방침", { pos: [0, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/GrowthItemsTabButton", "성장 소모품", { pos: [240, 0], rect_size: [230, 88], font_size: 24 });
button("ScreenRoot/Window/TabBar/SpecialTabButton", "특수 편성", { pos: [480, 0], rect_size: [230, 88], font_size: 26 });

b.empty("ScreenRoot/Window/CharacterTab", { pos: [0, -90], rect_size: [1460, 560] });
b.sprite("ScreenRoot/Window/CharacterTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/CharacterTab/AvatarPanel", { pos: [-120, 0], rect_size: [450, 520], color: "#FFF7DD", alpha: 1 });
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/GuardianAvatar", LOOK.guardian, [0, -230]);
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/ScoutAvatar", LOOK.scout, [0, -230]);
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/MageAvatar", LOOK.mage, [0, -230]);
b.panel("ScreenRoot/Window/CharacterTab/DetailPanel", { pos: [405, 0], rect_size: [570, 520], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText", "캐릭터", { anchor: "top-center", pos: [0, -54], rect_size: [520, 64], size: 36, bold: true, color: "#55351B", bestfit: true, min_size: 28, max_size: 36, overflow: 1 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText", "능력치", { pos: [0, 25], rect_size: [520, 190], size: 28, color: "#4B3A28", alignment: 3, bestfit: true, min_size: 24, max_size: 28, overflow: 2 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText", "상태", { anchor: "bottom-center", pos: [0, 34], rect_size: [520, 104], size: 26, color: "#725335", bestfit: true, min_size: 22, max_size: 26, overflow: 2 });

b.empty("ScreenRoot/Window/EquipmentTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/EquipmentTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/EquipmentTab/CurrentPanel", { pos: [-130, 65], rect_size: [430, 330], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/Title", "현재 장비", { anchor: "top-center", pos: [0, -38], rect_size: [380, 50], size: 32, bold: true, color: "#55351B" });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/EquipmentText", "무기\n방어구\n장신구", { pos: [0, -45], rect_size: [380, 210], size: 27, color: "#4B3A28", alignment: 3, bestfit: true, min_size: 23, max_size: 27, overflow: 2 });
b.panel("ScreenRoot/Window/EquipmentTab/ItemPanel", { pos: [405, 65], rect_size: [560, 330], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/EquipmentTab/ItemPanel/Title", "보유 장비", { anchor: "top-center", pos: [0, -32], rect_size: [500, 46], size: 30, bold: true, color: "#55351B" });
text("ScreenRoot/Window/EquipmentTab/ItemPanel/WeaponSlotLabel", "무기", { pos: [-180, 78], rect_size: [160, 32], size: 24, color: "#55351B", bestfit: true, min_size: 20, max_size: 24 });
text("ScreenRoot/Window/EquipmentTab/ItemPanel/ArmorSlotLabel", "방어구", { pos: [0, 78], rect_size: [160, 32], size: 24, color: "#55351B", bestfit: true, min_size: 20, max_size: 24 });
text("ScreenRoot/Window/EquipmentTab/ItemPanel/AccessorySlotLabel", "장신구", { pos: [180, 78], rect_size: [160, 32], size: 24, color: "#55351B", bestfit: true, min_size: 20, max_size: 24 });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/WeaponItemButton", "보유 없음", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-180, -20], rect_size: [160, 160], font_size: 24 });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/ArmorItemButton", "보유 없음", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, -20], rect_size: [160, 160], font_size: 24 });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/AccessoryItemButton", "보유 없음", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [180, -20], rect_size: [160, 160], font_size: 24 });
text("ScreenRoot/Window/EquipmentTab/ItemInfoText", "아이템 정보", { pos: [295, -128], rect_size: [700, 70], size: 24, color: "#5B432D", alignment: 3, bestfit: true, min_size: 22, max_size: 24, overflow: 2 });
text("ScreenRoot/Window/EquipmentTab/DamageReductionText", "피해 감소 계산", { pos: [-410, -105], rect_size: [500, 112], size: 24, color: "#55351B", alignment: 3, bestfit: true, min_size: 21, max_size: 24, overflow: 2 });
button("ScreenRoot/Window/EquipmentTab/EquipButton", "장착", { anchor: "bottom-center", pos: [390, 18], rect_size: [280, 92], image_ruid: R.ok, font_size: 27 });
button("ScreenRoot/Window/EquipmentTab/UnequipButton", "슬롯 해제", { anchor: "bottom-center", pos: [0, 18], rect_size: [310, 92], font_size: 27 });
button("ScreenRoot/Window/EquipmentTab/DismantleButton", "장비 분해", { anchor: "bottom-center", pos: [-390, 18], rect_size: [310, 92], font_size: 27 });

b.empty("ScreenRoot/Window/GrowthTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/GrowthTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/GrowthTab/PolicyPanel", { pos: [160, 35], rect_size: [1050, 390], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/Title", "성장방침 편집", { anchor: "top-center", pos: [0, -24], rect_size: [900, 48], size: 34, bold: true, color: "#55351B" });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/GrowthText", "현재 방침", { anchor: "top-center", pos: [0, -70], rect_size: [940, 56], size: 25, color: "#4B3A28", alignment: 3, bestfit: true, min_size: 22, max_size: 25, overflow: 2 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/StrPolicyButton", "STR · 주력", { pos: [-320, 18], rect_size: [250, 88], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/AgiPolicyButton", "AGI · 보조", { pos: [0, 18], rect_size: [250, 88], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/IntPolicyButton", "INT · 기타", { pos: [320, 18], rect_size: [250, 88], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/VitPolicyButton", "VIT · 주력", { pos: [-320, -78], rect_size: [250, 88], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/SensePolicyButton", "SENSE · 보조", { pos: [0, -78], rect_size: [250, 88], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/LuckPolicyButton", "LUCK · 기타", { pos: [320, -78], rect_size: [250, 88], font_size: 26 });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/ProbabilityText", "두 번째 상승 확률", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, -158], rect_size: [960, 48], size: 24, color: "#725335", bestfit: true, min_size: 20, max_size: 24, overflow: 2 });
button("ScreenRoot/Window/GrowthTab/GrowthPolicyButton", "성장 방식 변경", { anchor: "bottom-center", pos: [-60, 18], rect_size: [390, 92], font_size: 26 });
button("ScreenRoot/Window/GrowthTab/CustomSaveButton", "커스텀 저장", { anchor: "bottom-center", pos: [330, 18], rect_size: [290, 92], font_size: 27, image_ruid: R.ok });
button("ScreenRoot/Window/GrowthTab/InheritanceBoosterButton", "전승 보조제", { anchor: "bottom-center", pos: [-450, 18], rect_size: [300, 92], font_size: 24 });

b.empty("ScreenRoot/Window/GrowthItemsTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/GrowthItemsTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
text("ScreenRoot/Window/GrowthItemsTab/Title", "성장 소모품", { anchor: "top-center", pos: [0, -34], rect_size: [900, 52], size: 34, bold: true, color: "#55351B" });
text("ScreenRoot/Window/GrowthItemsTab/GrowthItemsInventoryText", "보유 현황", { anchor: "top-center", pos: [0, -88], rect_size: [1280, 48], size: 24, color: "#5B432D", bestfit: true, min_size: 21, max_size: 24, overflow: 1 });
button("ScreenRoot/Window/GrowthItemsTab/SkillStoneButton", "스킬석 사용", { pos: [-500, 35], rect_size: [250, 110], font_size: 24, image_ruid: R.ok });
button("ScreenRoot/Window/GrowthItemsTab/FragmentExchangeButton", "파편 교환", { pos: [-250, 35], rect_size: [250, 110], font_size: 24 });
button("ScreenRoot/Window/GrowthItemsTab/EngravingButton", "마법 각인", { pos: [0, 35], rect_size: [250, 110], font_size: 24 });
button("ScreenRoot/Window/GrowthItemsTab/AwakeningButton", "각성석 사용", { pos: [250, 35], rect_size: [250, 110], font_size: 24 });
button("ScreenRoot/Window/GrowthItemsTab/InjuryRemedyButton", "부상 치료", { pos: [500, 35], rect_size: [250, 110], font_size: 24 });
text("ScreenRoot/Window/GrowthItemsTab/GrowthItemsDetailText", "서버 검증 안내", { pos: [0, -120], rect_size: [1260, 110], size: 24, color: "#725335", bestfit: true, min_size: 21, max_size: 24, overflow: 2 });

// RAID and the two championship teams keep independent four-character records. Each slot cycles
// through the complete owned roster at runtime, so this layout supports roster
// expansion without minting one button per character.
b.empty("ScreenRoot/Window/SpecialTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/SpecialTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
text("ScreenRoot/Window/SpecialTab/Guide", "레이드는 1개, 챔피언십은 A/B 두 팀을 저장합니다. A와 B는 서로 다른 일반 소대에서 4명씩 선택하세요.", {
  anchor: "top-center", pos: [0, -24], rect_size: [1320, 46], size: 25,
  color: "#5B432D", bestfit: true, min_size: 22, max_size: 25, overflow: 1,
});

function specialFormationPanel(key, titleValue, description, x) {
  const root = `ScreenRoot/Window/SpecialTab/${key}Panel`;
  b.sprite(root, { pos: [x, -20], rect_size: [420, 470], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
  text(`${root}/Title`, titleValue, { anchor: "top-center", pos: [0, -30], rect_size: [380, 50], size: 30, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
  text(`${root}/FormationText`, description, { anchor: "top-center", pos: [0, -82], rect_size: [380, 42], size: 24, color: "#FFF1C8", bestfit: true, min_size: 24, max_size: 24, overflow: 1 });
  text(`${root}/Slot1Label`, "1번", { pos: [-102, 117], rect_size: [185, 28], size: 22, color: "#FFF1C8", bestfit: true, min_size: 18, max_size: 22 });
  text(`${root}/Slot2Label`, "2번", { pos: [102, 117], rect_size: [185, 28], size: 22, color: "#FFF1C8", bestfit: true, min_size: 18, max_size: 22 });
  text(`${root}/Slot3Label`, "3번", { pos: [-102, 4], rect_size: [185, 28], size: 22, color: "#FFF1C8", bestfit: true, min_size: 18, max_size: 22 });
  text(`${root}/Slot4Label`, "4번", { pos: [102, 4], rect_size: [185, 28], size: 22, color: "#FFF1C8", bestfit: true, min_size: 18, max_size: 22 });
  button(`${root}/Slot1Button`, "대원 선택", { pos: [-102, 55], rect_size: [185, 96], font_size: 24 });
  button(`${root}/Slot2Button`, "대원 선택", { pos: [102, 55], rect_size: [185, 96], font_size: 24 });
  button(`${root}/Slot3Button`, "대원 선택", { pos: [-102, -58], rect_size: [185, 96], font_size: 24 });
  button(`${root}/Slot4Button`, "대원 선택", { pos: [102, -58], rect_size: [185, 96], font_size: 24 });
  button(`${root}/SaveButton`, "4인 편성 저장", { anchor: "bottom-center", pos: [0, 18], rect_size: [260, 92], font_size: 25, image_ruid: R.ok });
}
specialFormationPanel("Raid", "레이드", "연맹전 전용 · 4인", -470);
specialFormationPanel("ChampionsA", "챔피언십 A", "첫 번째 출전팀 · 4인", 0);
specialFormationPanel("ChampionsB", "챔피언십 B", "두 번째 출전팀 · 4인", 470);

// Persistent character rail shared by all three tabs.
b.sprite("ScreenRoot/Window/CharacterRail", { pos: [-610, -50], rect_size: [320, 440], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
text("ScreenRoot/Window/CharacterRail/Label", "대원 선택", { anchor: "top-center", pos: [0, -24], rect_size: [270, 42], size: 29, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
// Reparent legacy window-level selectors into the rail so the panel can never
// cover them regardless of sibling render order retained by UIBuilder.read().
for (const key of ["Guardian", "Scout", "Mage"]) {
  const legacyPath = `ScreenRoot/Window/${key}Button`;
  if (b.find(legacyPath)) b.remove(legacyPath);
}
characterButtons("ScreenRoot/Window/CharacterRail");
b.patch("ScreenRoot/Window/CharacterRail/Label", { display_order: 21 });
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", { anchor: "bottom-center", pos: [0, 22], rect_size: [1100, 44], size: 24, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2, bestfit: true, min_size: 21, max_size: 24, overflow: 1 });

// Explicit header layering prevents later-created content from covering the
// title or the lower half of the close icon.
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
b.patch("ScreenRoot/Window/TabBar", { display_order: 800 });
b.patch("ScreenRoot/Window/StatusText", { display_order: 850 });
b.patch("ScreenRoot/Window/CloseButton", { display_order: 1000 });
b.patch("ScreenRoot/Window/CloseButton/Icon", { display_order: 1001 });

b.write(OUTPUT, {
  lint: true, strict: true, lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot", CharacterTab: "ScreenRoot/Window/CharacterTab",
    EquipmentTab: "ScreenRoot/Window/EquipmentTab", GrowthTab: "ScreenRoot/Window/GrowthTab",
    GrowthItemsTab: "ScreenRoot/Window/GrowthItemsTab",
    SpecialTab: "ScreenRoot/Window/SpecialTab", CharacterRail: "ScreenRoot/Window/CharacterRail",
    GuardianAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/GuardianAvatar",
    ScoutAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/ScoutAvatar",
    MageAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/MageAvatar",
    OpenButton: "OpenButton", CloseButton: "ScreenRoot/Window/CloseButton",
    CharacterTabButton: "ScreenRoot/Window/TabBar/CharacterTabButton",
    EquipmentTabButton: "ScreenRoot/Window/TabBar/EquipmentTabButton",
    GrowthTabButton: "ScreenRoot/Window/TabBar/GrowthTabButton",
    GrowthItemsTabButton: "ScreenRoot/Window/TabBar/GrowthItemsTabButton",
    SpecialTabButton: "ScreenRoot/Window/TabBar/SpecialTabButton",
    RaidSlot1Button: "ScreenRoot/Window/SpecialTab/RaidPanel/Slot1Button",
    RaidSlot2Button: "ScreenRoot/Window/SpecialTab/RaidPanel/Slot2Button",
    RaidSlot3Button: "ScreenRoot/Window/SpecialTab/RaidPanel/Slot3Button",
    RaidSlot4Button: "ScreenRoot/Window/SpecialTab/RaidPanel/Slot4Button",
    ChampionsASlot1Button: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/Slot1Button",
    ChampionsASlot2Button: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/Slot2Button",
    ChampionsASlot3Button: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/Slot3Button",
    ChampionsASlot4Button: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/Slot4Button",
    ChampionsBSlot1Button: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/Slot1Button",
    ChampionsBSlot2Button: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/Slot2Button",
    ChampionsBSlot3Button: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/Slot3Button",
    ChampionsBSlot4Button: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/Slot4Button",
    RaidSaveButton: "ScreenRoot/Window/SpecialTab/RaidPanel/SaveButton",
    ChampionsASaveButton: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/SaveButton",
    ChampionsBSaveButton: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/SaveButton",
    GuardianButton: "ScreenRoot/Window/CharacterRail/GuardianButton", ScoutButton: "ScreenRoot/Window/CharacterRail/ScoutButton", MageButton: "ScreenRoot/Window/CharacterRail/MageButton",
    WeaponItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/WeaponItemButton",
    ArmorItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/ArmorItemButton",
    AccessoryItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/AccessoryItemButton",
    EquipButton: "ScreenRoot/Window/EquipmentTab/EquipButton", UnequipButton: "ScreenRoot/Window/EquipmentTab/UnequipButton",
    DismantleButton: "ScreenRoot/Window/EquipmentTab/DismantleButton",
    GrowthPolicyButton: "ScreenRoot/Window/GrowthTab/GrowthPolicyButton", CustomSaveButton: "ScreenRoot/Window/GrowthTab/CustomSaveButton",
    InheritanceBoosterButton: "ScreenRoot/Window/GrowthTab/InheritanceBoosterButton",
    StrPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/StrPolicyButton",
    AgiPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/AgiPolicyButton",
    IntPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/IntPolicyButton",
    VitPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/VitPolicyButton",
    SensePolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/SensePolicyButton",
    LuckPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/LuckPolicyButton",
    SkillStoneButton: "ScreenRoot/Window/GrowthItemsTab/SkillStoneButton",
    FragmentExchangeButton: "ScreenRoot/Window/GrowthItemsTab/FragmentExchangeButton",
    EngravingButton: "ScreenRoot/Window/GrowthItemsTab/EngravingButton",
    AwakeningButton: "ScreenRoot/Window/GrowthItemsTab/AwakeningButton",
    InjuryRemedyButton: "ScreenRoot/Window/GrowthItemsTab/InjuryRemedyButton",
    CharacterNameText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText",
    CharacterStatsText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText",
    CharacterStatusText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText",
    EquipmentText: "ScreenRoot/Window/EquipmentTab/CurrentPanel/EquipmentText",
    ItemInfoText: "ScreenRoot/Window/EquipmentTab/ItemInfoText",
    DamageReductionText: "ScreenRoot/Window/EquipmentTab/DamageReductionText",
    GrowthText: "ScreenRoot/Window/GrowthTab/PolicyPanel/GrowthText",
    ProbabilityText: "ScreenRoot/Window/GrowthTab/PolicyPanel/ProbabilityText",
    GrowthItemsInventoryText: "ScreenRoot/Window/GrowthItemsTab/GrowthItemsInventoryText",
    GrowthItemsDetailText: "ScreenRoot/Window/GrowthItemsTab/GrowthItemsDetailText",
    RaidFormationText: "ScreenRoot/Window/SpecialTab/RaidPanel/FormationText",
    ChampionsAFormationText: "ScreenRoot/Window/SpecialTab/ChampionsAPanel/FormationText",
    ChampionsBFormationText: "ScreenRoot/Window/SpecialTab/ChampionsBPanel/FormationText",
    StatusText: "ScreenRoot/Window/StatusText",
  }},
});

console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI.ui", entities: b.listEntities().length }));
