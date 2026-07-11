const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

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

const b = new UIBuilder("M2ManagementUI", 6, true);
function text(path, value, options) {
  b.text(path, value, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { Font: "Maple" });
}
function button(path, value, options = {}) {
  b.button(path, value, { rect_size: [240, 92], font_size: 27, image_ruid: R.button, bg_color: "#FFFFFF", ...options });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { Font: "Maple", FontStyle: 1 });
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
  button(`${root}/GuardianButton`, "리온 · 가디언", { pos: [-500, 95], rect_size: [260, 96] });
  button(`${root}/ScoutButton`, "로빈 · 스카우트", { pos: [-500, -20], rect_size: [260, 96] });
  button(`${root}/MageButton`, "루미 · 메이지", { pos: [-500, -135], rect_size: [260, 96] });
}

button("OpenButton", "대원 관리", { anchor: "bottom-left", pos: [190, 130], rect_size: [300, 96], image_ruid: R.ok });
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#1C1710", alpha: 0.62, raycast: true });
b.sprite("ScreenRoot/Window", { rect_size: [1360, 790], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "원정대 관리", { anchor: "top-center", pos: [0, -62], rect_size: [700, 70], size: 44, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
button("ScreenRoot/Window/CloseButton", "", { anchor: "top-right", pos: [-65, -58], rect_size: [92, 92], image_ruid: R.close });

b.sprite("ScreenRoot/Window/TabBar", { anchor: "top-center", pos: [0, -150], rect_size: [1050, 90], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
button("ScreenRoot/Window/TabBar/CharacterTabButton", "캐릭터", { pos: [-330, 0], rect_size: [280, 88] });
button("ScreenRoot/Window/TabBar/EquipmentTabButton", "장비", { pos: [0, 0], rect_size: [280, 88] });
button("ScreenRoot/Window/TabBar/GrowthTabButton", "성장방침", { pos: [330, 0], rect_size: [280, 88] });

b.empty("ScreenRoot/Window/CharacterTab", { pos: [0, -100], rect_size: [1280, 500] });
b.sprite("ScreenRoot/Window/CharacterTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/CharacterTab/AvatarPanel", { pos: [-120, 0], rect_size: [400, 460], color: "#FFF7DD", alpha: 1 });
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/GuardianAvatar", LOOK.guardian, [0, -200]);
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/ScoutAvatar", LOOK.scout, [0, -200]);
avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/MageAvatar", LOOK.mage, [0, -200]);
b.panel("ScreenRoot/Window/CharacterTab/DetailPanel", { pos: [340, 0], rect_size: [540, 460], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText", "캐릭터", { anchor: "top-center", pos: [0, -70], rect_size: [500, 60], size: 35, bold: true, color: "#55351B" });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText", "능력치", { pos: [0, 20], rect_size: [480, 160], size: 27, color: "#4B3A28" });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText", "상태", { anchor: "bottom-center", pos: [0, 40], rect_size: [500, 90], size: 25, color: "#725335" });

b.empty("ScreenRoot/Window/EquipmentTab", { pos: [0, -100], rect_size: [1280, 500], enable: false });
b.sprite("ScreenRoot/Window/EquipmentTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/EquipmentTab/CurrentPanel", { pos: [-90, 45], rect_size: [440, 390], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/Title", "현재 장비", { anchor: "top-center", pos: [0, -55], rect_size: [380, 55], size: 32, bold: true, color: "#55351B" });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/EquipmentText", "무기\n방어구\n장신구", { pos: [0, -35], rect_size: [390, 215], size: 27, color: "#4B3A28" });
b.panel("ScreenRoot/Window/EquipmentTab/ItemPanel", { pos: [390, 45], rect_size: [470, 390], color: "#FFF7DD", alpha: 1 });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/WeaponItemButton", "초심자의 검  STR +3", { anchor: "top-center", pos: [0, -55], rect_size: [400, 88] });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/ArmorItemButton", "초심자의 갑옷  VIT +3", { pos: [0, 0], rect_size: [400, 88] });
button("ScreenRoot/Window/EquipmentTab/ItemPanel/AccessoryItemButton", "초심자의 부적  감각/행운", { anchor: "bottom-center", pos: [0, 60], rect_size: [400, 88] });
text("ScreenRoot/Window/EquipmentTab/ItemInfoText", "아이템 정보", { pos: [140, -70], rect_size: [620, 70], size: 24, color: "#5B432D" });
button("ScreenRoot/Window/EquipmentTab/EquipButton", "장착", { anchor: "bottom-center", pos: [220, 20], rect_size: [250, 92], image_ruid: R.ok });
button("ScreenRoot/Window/EquipmentTab/UnequipButton", "선택 슬롯 해제", { anchor: "bottom-center", pos: [-80, 20], rect_size: [290, 92] });

b.empty("ScreenRoot/Window/GrowthTab", { pos: [0, -100], rect_size: [1280, 500], enable: false });
b.sprite("ScreenRoot/Window/GrowthTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD" });
b.panel("ScreenRoot/Window/GrowthTab/PolicyPanel", { pos: [130, 0], rect_size: [850, 460], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/Title", "성장방침 편집", { anchor: "top-center", pos: [0, -42], rect_size: [700, 50], size: 34, bold: true, color: "#55351B" });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/GrowthText", "현재 방침", { anchor: "top-center", pos: [0, -100], rect_size: [760, 48], size: 22, color: "#4B3A28" });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/StrPolicyButton", "STR · 주력", { pos: [-270, 38], rect_size: [220, 88], font_size: 22 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/AgiPolicyButton", "AGI · 보조", { pos: [0, 38], rect_size: [220, 88], font_size: 22 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/IntPolicyButton", "INT · 기타", { pos: [270, 38], rect_size: [220, 88], font_size: 22 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/VitPolicyButton", "VIT · 주력", { pos: [-270, -62], rect_size: [220, 88], font_size: 22 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/SensePolicyButton", "SENSE · 보조", { pos: [0, -62], rect_size: [220, 88], font_size: 22 });
button("ScreenRoot/Window/GrowthTab/PolicyPanel/LuckPolicyButton", "LUCK · 기타", { pos: [270, -62], rect_size: [220, 88], font_size: 22 });
text("ScreenRoot/Window/GrowthTab/PolicyPanel/ProbabilityText", "두 번째 상승 확률", { pos: [0, -125], rect_size: [770, 32], size: 20, color: "#725335" });
button("ScreenRoot/Window/GrowthTab/GrowthPolicyButton", "프리셋 전환 / 성장 확정", { anchor: "bottom-center", pos: [-70, 42], rect_size: [350, 88], font_size: 21 });
button("ScreenRoot/Window/GrowthTab/CustomSaveButton", "커스텀 저장", { anchor: "bottom-center", pos: [300, 42], rect_size: [260, 88], font_size: 23, image_ruid: R.ok });

characterButtons("ScreenRoot/Window");
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", { anchor: "bottom-center", pos: [0, 32], rect_size: [900, 48], size: 24, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });

b.write("ui/M2ManagementUI.ui", {
  lint: true, strict: true, lint_verbose: true,
  bind: { mlua: "RootDesk/MyDesk/M2ManagementUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot", CharacterTab: "ScreenRoot/Window/CharacterTab",
    EquipmentTab: "ScreenRoot/Window/EquipmentTab", GrowthTab: "ScreenRoot/Window/GrowthTab",
    GuardianAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/GuardianAvatar",
    ScoutAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/ScoutAvatar",
    MageAvatar: "ScreenRoot/Window/CharacterTab/AvatarPanel/MageAvatar",
    OpenButton: "OpenButton", CloseButton: "ScreenRoot/Window/CloseButton",
    CharacterTabButton: "ScreenRoot/Window/TabBar/CharacterTabButton",
    EquipmentTabButton: "ScreenRoot/Window/TabBar/EquipmentTabButton",
    GrowthTabButton: "ScreenRoot/Window/TabBar/GrowthTabButton",
    GuardianButton: "ScreenRoot/Window/GuardianButton", ScoutButton: "ScreenRoot/Window/ScoutButton", MageButton: "ScreenRoot/Window/MageButton",
    WeaponItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/WeaponItemButton",
    ArmorItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/ArmorItemButton",
    AccessoryItemButton: "ScreenRoot/Window/EquipmentTab/ItemPanel/AccessoryItemButton",
    EquipButton: "ScreenRoot/Window/EquipmentTab/EquipButton", UnequipButton: "ScreenRoot/Window/EquipmentTab/UnequipButton",
    GrowthPolicyButton: "ScreenRoot/Window/GrowthTab/GrowthPolicyButton", CustomSaveButton: "ScreenRoot/Window/GrowthTab/CustomSaveButton",
    StrPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/StrPolicyButton",
    AgiPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/AgiPolicyButton",
    IntPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/IntPolicyButton",
    VitPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/VitPolicyButton",
    SensePolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/SensePolicyButton",
    LuckPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/LuckPolicyButton",
    CharacterNameText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText",
    CharacterStatsText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText",
    CharacterStatusText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText",
    EquipmentText: "ScreenRoot/Window/EquipmentTab/CurrentPanel/EquipmentText",
    ItemInfoText: "ScreenRoot/Window/EquipmentTab/ItemInfoText",
    GrowthText: "ScreenRoot/Window/GrowthTab/PolicyPanel/GrowthText",
    ProbabilityText: "ScreenRoot/Window/GrowthTab/PolicyPanel/ProbabilityText",
    StatusText: "ScreenRoot/Window/StatusText",
  }},
});

console.log(JSON.stringify({ output: "ui/M2ManagementUI.ui", entities: b.listEntities().length }));
