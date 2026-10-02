const fs = require("node:fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const OUTPUT = "ui/ExpeditionMaintenanceUI.ui";
// Re-open the generated UI when it already exists so repeated builder runs keep
// every bound entity UUID stable.  The fallback is only for a clean checkout.
const b = fs.existsSync(OUTPUT)
  ? UIBuilder.read(OUTPUT)
  : new UIBuilder("ExpeditionMaintenanceUI", 6, true);
for (const legacyPath of [
  "ScreenRoot/Window/CharacterRail/GuardianButton",
  "ScreenRoot/Window/CharacterRail/ScoutButton",
  "ScreenRoot/Window/CharacterRail/MageButton",
  "ScreenRoot/Window/CharacterTab/AvatarPanel/GuardianAvatar",
  "ScreenRoot/Window/CharacterTab/AvatarPanel/ScoutAvatar",
  "ScreenRoot/Window/CharacterTab/AvatarPanel/MageAvatar",
]) {
  const absolutePath = `/ui/ExpeditionMaintenanceUI/${legacyPath}`;
  if (b.find(absolutePath)) b.remove(absolutePath);
}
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
function closeButton(path) {
  button(path, "", {
    anchor: "top-right", pos: [-64, -52], rect_size: [88, 88], image_ruid: R.close,
    alpha: 0, font_size: 24,
  });
  b.patch(path, { display_order: 1000 });
  b.sprite(`${path}/Icon`, {
    pos: [0, 0], rect_size: [48, 48], image_ruid: R.close,
    color: "#FFFFFF", alpha: 1, raycast: false,
  });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

if (b.find("OpenButton")) b.remove("OpenButton");
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#1C1710", alpha: 0.62, raycast: true });
b.sprite("ScreenRoot/Window", { pos: [0, -90], rect_size: [1670, 900], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true });
text("ScreenRoot/Window/Title", "원정대 관리", { anchor: "top-center", pos: [0, -32], rect_size: [720, 64], size: 44, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 3 });
closeButton("ScreenRoot/Window/CloseButton");

b.sprite("ScreenRoot/Window/TabBar", { anchor: "top-center", pos: [0, -126], rect_size: [1320, 88], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
button("ScreenRoot/Window/TabBar/CharacterTabButton", "캐릭터", { pos: [-480, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/EquipmentTabButton", "장비", { pos: [-240, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/GrowthTabButton", "성장방침", { pos: [0, 0], rect_size: [230, 88], font_size: 26 });
button("ScreenRoot/Window/TabBar/GrowthItemsTabButton", "창고", { pos: [240, 0], rect_size: [230, 88], font_size: 24 });
button("ScreenRoot/Window/TabBar/SpecialTabButton", "편성", { pos: [480, 0], rect_size: [230, 88], font_size: 26 });

// Six equal-width management tabs. Instructor sits directly beside Character.
button("ScreenRoot/Window/TabBar/InstructorTabButton", "교관", {
  pos: [-315, 0], rect_size: [200, 88], font_size: 26,
});
for (const [name, x] of [
  ["Character", -525], ["Instructor", -315], ["Equipment", -105],
  ["Growth", 105], ["GrowthItems", 315], ["Special", 525],
]) {
  b.patch(`ScreenRoot/Window/TabBar/${name}TabButton`, {
    pos: [x, 0], rect_size: [200, 88],
  });
}

b.empty("ScreenRoot/Window/CharacterTab", { pos: [0, -90], rect_size: [1460, 560] });
b.sprite("ScreenRoot/Window/CharacterTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false });
b.panel("ScreenRoot/Window/CharacterTab/AvatarPanel", { pos: [-120, 0], rect_size: [450, 520], color: "#FFF7DD", alpha: 1 });
button("ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterRecordButton", "대원 기록", {
  anchor: "top-center",
  pivot: [0.5, 0.5],
  pos: [0, -52],
  rect_size: [280, 88],
  font_size: 24,
  display_order: 50,
  enable: false,
});
b.avatar("ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterAvatar", {
  pos: [0, -250], rect_size: [310, 380], pivot: [0.5, 0], preserve_avatar: 1,
  raycast: false, enable: false,
});
// UIBuilder.avatar creates only UITransform + AvatarGUIRenderer. The runtime
// appearance presenter writes the selected character's 17 costume slots, so
// this preview entity must also own a CostumeManagerComponent.
b.addComponent("ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterAvatar",
  "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent",
    DefaultEquipUserId: "",
    UseCustomEquipOnly: true,
    CustomBodyEquip: "",
    CustomHairEquip: "",
    CustomFaceEquip: "",
    CustomCapEquip: "",
    CustomCapeEquip: "",
    CustomCoatEquip: "",
    CustomLongcoatEquip: "",
    CustomPantsEquip: "",
    CustomGloveEquip: "",
    CustomShoesEquip: "",
    CustomOneHandedWeaponEquip: "",
    CustomTwoHandedWeaponEquip: "",
    CustomSubWeaponEquip: "",
    CustomFaceAccessoryEquip: "",
    CustomEyeAccessoryEquip: "",
    CustomEarAccessoryEquip: "",
    CustomEarEquip: "",
    Enable: true,
  });
b.panel("ScreenRoot/Window/CharacterTab/DetailPanel", { pos: [405, 0], rect_size: [570, 520], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText", "캐릭터", { anchor: "top-center", pos: [0, -54], rect_size: [520, 64], size: 36, bold: true, color: "#55351B", bestfit: true, min_size: 28, max_size: 36, overflow: 1 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText/PromotionText", "승급 0", {
  anchor: "top-right", pos: [0, 0], rect_size: [110, 28], size: 20, bold: true,
  color: "#725335", alignment: 2, bestfit: true, min_size: 16, max_size: 20, overflow: 1,
});
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText", "능력치", { pos: [0, 25], rect_size: [520, 190], size: 28, color: "#4B3A28", alignment: 3, bestfit: true, min_size: 24, max_size: 28, overflow: 2 });
text("ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText", "상태", { anchor: "bottom-center", pos: [0, 34], rect_size: [520, 104], size: 26, color: "#725335", bestfit: true, min_size: 22, max_size: 26, overflow: 2, enable: false });
button("ScreenRoot/Window/CharacterTab/DetailPanel/PromotionButton", "승급하기", {
  pos: [-115, -118], rect_size: [210, 88], image_ruid: R.ok, font_size: 25,
});
button("ScreenRoot/Window/CharacterTab/DetailPanel/InstructorAssignButton", "교관 배정", {
  pos: [115, -118], rect_size: [210, 88], font_size: 25,
});
button("ScreenRoot/Window/CharacterTab/DetailPanel/RetireButton", "은퇴하기", {
  pos: [-115, -210], rect_size: [210, 88], font_size: 25,
});
button("ScreenRoot/Window/CharacterTab/DetailPanel/ReleaseButton", "방출하기", {
  pos: [115, -210], rect_size: [210, 88], font_size: 25,
});
// Opens the skill mastery popup. It sits inside SkillBoxContainer so it travels with the skill
// block, and its label is the literal "+" glyph rather than locale copy.
button("ScreenRoot/Window/CharacterTab/DetailPanel/SkillBoxContainer/MasteryOpenButton", "+", {
  anchor: "middle-center", pos: [220, 82], rect_size: [88, 88], font_size: 34,
  bg_color: { r: 0.18, g: 0.42, b: 0.34, a: 1.0 },
});

b.sprite("ScreenRoot/Window/CharacterTab/ReleaseConfirm", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [600, 360],
  image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true, enable: false, display_order: 1100,
});
text("ScreenRoot/Window/CharacterTab/ReleaseConfirm/Title", "대원 방출", {
  anchor: "top-center", pos: [0, -32], rect_size: [500, 48], size: 32, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2,
});
text("ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseQuoteText", "이 대원을 방출하시겠습니까?", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 10], rect_size: [520, 120], size: 24, color: "#55351B", alignment: 4, bestfit: true, min_size: 20, max_size: 24, overflow: 2,
});
button("ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseConfirmButton", "방출하기", {
  anchor: "bottom-center", pos: [-120, 20], rect_size: [200, 88], image_ruid: R.ok, font_size: 26,
});
button("ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseCancelButton", "취소", {
  anchor: "bottom-center", pos: [120, 20], rect_size: [200, 88], font_size: 26,
});

b.sprite("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [700, 620],
  image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true, enable: false, display_order: 1200,
});
text("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/Title", "대원 승급", {
  anchor: "top-center", pos: [0, -32], rect_size: [560, 48], size: 32, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2,
});
text("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CharacterSummary", "1차 승급 → 2차 승급", {
  anchor: "top-center", pos: [0, -82], rect_size: [600, 40], size: 24, bold: true, color: "#55351B", alignment: 4,
});
text("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/RequirementTitle", "승급 조건 및 필요 재료", {
  anchor: "top-center", pos: [0, -128], rect_size: [600, 36], size: 22, bold: true, color: "#725335", alignment: 3,
});

const levelRowPath = "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/LevelRow";
b.empty(levelRowPath, { anchor: "top-center", pos: [0, -168], rect_size: [600, 36], enable: false });
text(`${levelRowPath}/NameText`, "요구 레벨", { anchor: "middle-left", pivot: [0, 0.5], pos: [20, 0], rect_size: [300, 32], size: 21, color: "#4B3A28", alignment: 3 });
text(`${levelRowPath}/AmountText`, "0 / 0", { anchor: "middle-right", pivot: [1, 0.5], pos: [-20, 0], rect_size: [260, 32], size: 21, bold: true, color: "#4B3A28", alignment: 5 });

for (let i = 1; i <= 6; i++) {
  const rowY = -206 - (i - 1) * 38;
  const rowPath = `ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow${i}`;
  b.empty(rowPath, { anchor: "top-center", pos: [0, rowY], rect_size: [600, 36], enable: false });
  text(`${rowPath}/NameText`, `항목 ${i}`, { anchor: "middle-left", pivot: [0, 0.5], pos: [20, 0], rect_size: [300, 32], size: 21, color: "#4B3A28", alignment: 3 });
  text(`${rowPath}/AmountText`, `0 / 0`, { anchor: "middle-right", pivot: [1, 0.5], pos: [-20, 0], rect_size: [260, 32], size: 21, bold: true, color: "#4B3A28", alignment: 5 });
}
text("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/StatusText", "", {
  anchor: "bottom-center", pos: [0, 112], rect_size: [600, 36], size: 20, color: "#C0392B", alignment: 4, enable: false,
});
button("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/ConfirmButton", "승급하기", {
  anchor: "bottom-center", pos: [-130, 20], rect_size: [220, 88], image_ruid: R.ok, font_size: 26,
});
button("ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CancelButton", "취소", {
  anchor: "bottom-center", pos: [130, 20], rect_size: [220, 88], font_size: 26,
});

b.empty("ScreenRoot/Window/InstructorTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/InstructorTab/Content", {
  anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false,
});
b.panel("ScreenRoot/Window/InstructorTab/SummaryPanel", {
  pos: [-120, 0], rect_size: [450, 520], color: "#FFF7DD", alpha: 1,
});
text("ScreenRoot/Window/InstructorTab/SummaryPanel/Title", "교관 상세", {
  anchor: "top-center", pos: [0, -44], rect_size: [390, 48], size: 31,
  bold: true, color: "#55351B",
});
text("ScreenRoot/Window/InstructorTab/SummaryPanel/NameText", "교관을 선택하세요.", {
  anchor: "top-center", pos: [0, -110], rect_size: [390, 58], size: 32,
  bold: true, color: "#55351B", bestfit: true, min_size: 24, max_size: 32, overflow: 1,
});
text("ScreenRoot/Window/InstructorTab/SummaryPanel/SummaryText", "", {
  anchor: "top-center", pos: [0, -190], rect_size: [390, 190], size: 25,
  color: "#4B3A28", alignment: 3, bestfit: true, min_size: 21, max_size: 25, overflow: 2,
});
text("ScreenRoot/Window/InstructorTab/SummaryPanel/AssignmentText", "미배정", {
  anchor: "bottom-center", pos: [0, 55], rect_size: [390, 70], size: 25,
  bold: true, color: "#725335", bestfit: true, min_size: 21, max_size: 25, overflow: 2,
});

b.panel("ScreenRoot/Window/InstructorTab/DetailPanel", {
  pos: [405, 0], rect_size: [570, 520], color: "#FFF7DD", alpha: 1,
});
text("ScreenRoot/Window/InstructorTab/DetailPanel/Title", "전승 정보", {
  anchor: "top-center", pos: [0, -44], rect_size: [500, 48], size: 31,
  bold: true, color: "#55351B",
});
text("ScreenRoot/Window/InstructorTab/DetailPanel/LegacyText", "", {
  anchor: "top-center", pos: [0, -110], rect_size: [500, 230], size: 25,
  color: "#4B3A28", alignment: 3, bestfit: true, min_size: 21, max_size: 25, overflow: 2,
});
button("ScreenRoot/Window/InstructorTab/DetailPanel/AssignButton", "선택 대원에게 배정", {
  anchor: "bottom-center", pos: [-135, 34], rect_size: [240, 88], image_ruid: R.ok, font_size: 23,
});
button("ScreenRoot/Window/InstructorTab/DetailPanel/UnassignButton", "배정 해제", {
  anchor: "bottom-center", pos: [135, 34], rect_size: [220, 88], font_size: 24,
});

b.empty("ScreenRoot/Window/EquipmentTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/EquipmentTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false });
b.panel("ScreenRoot/Window/EquipmentTab/CurrentPanel", { pos: [480, 20], rect_size: [470, 410], color: "#FFF7DD", alpha: 1 });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/Title", "선택 장비", { anchor: "top-center", pos: [0, -42], rect_size: [410, 58], size: 32, bold: true, color: "#55351B", bestfit: true, min_size: 25, max_size: 32, overflow: 1 });
text("ScreenRoot/Window/EquipmentTab/CurrentPanel/EquipmentText", "무기\n방어구\n장신구", { pos: [0, 25], rect_size: [410, 110], size: 25, color: "#4B3A28", alignment: 3, bestfit: true, min_size: 21, max_size: 25, overflow: 2 });
// Category controls belong to the package grid's header, not to a competing
// sibling panel. This guarantees that the header cannot render over them.
if (b.find("ScreenRoot/Window/EquipmentTab/ItemPanel")) {
  b.remove("ScreenRoot/Window/EquipmentTab/ItemPanel");
}
b.empty("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar", { pos: [0, 226], rect_size: [620, 88] });
button("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/WeaponItemButton", "무기", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-205, 0], rect_size: [180, 88], font_size: 24 });
button("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/ArmorItemButton", "방어구", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [180, 88], font_size: 24 });
button("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/AccessoryItemButton", "장신구", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [205, 0], rect_size: [180, 88], font_size: 24 });
for (const redundantPath of [
  "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/Title",
]) {
  if (b.find(redundantPath)) b.remove(redundantPath);
}
// These remain direct children to preserve generated bindings, but their screen
// rectangles are fully contained by CurrentPanel and form one visual detail card.
text("ScreenRoot/Window/EquipmentTab/ItemInfoText", "아이템 정보", { pos: [480, -20], rect_size: [410, 220], size: 24, color: "#5B432D", alignment: 3, bestfit: true, min_size: 20, max_size: 24, overflow: 2 });
text("ScreenRoot/Window/EquipmentTab/DamageReductionText", "피해 감소 계산", { pos: [480, -145], rect_size: [410, 52], size: 24, color: "#55351B", alignment: 3, bestfit: true, min_size: 20, max_size: 24, overflow: 2 });
button("ScreenRoot/Window/EquipmentTab/EquipButton", "장착", { anchor: "bottom-center", pos: [390, 18], rect_size: [280, 92], image_ruid: R.ok, font_size: 27 });
button("ScreenRoot/Window/EquipmentTab/UnequipButton", "슬롯 해제", { anchor: "bottom-center", pos: [0, 18], rect_size: [310, 92], font_size: 27 });
button("ScreenRoot/Window/EquipmentTab/DismantleButton", "장비 판매", { anchor: "bottom-center", pos: [-390, 18], rect_size: [310, 92], font_size: 27 });
button("ScreenRoot/Window/EquipmentTab/EngravingButton", "마법각인", { anchor: "bottom-center", pos: [-600, 18], rect_size: [210, 92], font_size: 27 });

b.empty("ScreenRoot/Window/GrowthTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/GrowthTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false });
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

b.empty("ScreenRoot/Window/GrowthItemsTab", { pos: [90, -50], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/GrowthItemsTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false });

const storageTitle = "ScreenRoot/Window/GrowthItemsTab/Title";
if (b.find(storageTitle)) b.remove(storageTitle);

b.panel("ScreenRoot/Window/GrowthItemsTab/StorageGridPanel", {
  pos: [-35, -40],
  rect_size: [820, 420],
  color: "#FFF7DD",
  alpha: 1,
  raycast: false,
});
b.patch("ScreenRoot/Window/GrowthItemsTab/StorageGridPanel", { display_order: 50 });

// Ensure StorageGridPanel entity is positioned before GrowthItemScroll in b.entities array so it renders behind the grid
const panelIdx = b.entities.findIndex(e => e.path === "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/StorageGridPanel");
const scrollIdx = b.entities.findIndex(e => e.path === "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll");
if (panelIdx > -1 && scrollIdx > -1 && panelIdx > scrollIdx) {
  const [panelEntity] = b.entities.splice(panelIdx, 1);
  b.entities.splice(scrollIdx, 0, panelEntity);
}

b.empty("ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar", {
  pos: [-35, 215],
  rect_size: [820, 80],
});
b.patch("ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar", { display_order: 600 });
button("ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/ConsumableButton", "소모품", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [-240, 0], rect_size: [220, 88], font_size: 24 });
button("ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/MaterialButton", "재료", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [0, 0], rect_size: [220, 88], font_size: 24 });
button("ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/SkillStoneButton", "스킬석", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [240, 0], rect_size: [220, 88], font_size: 24 });
for (const buttonName of ["ConsumableButton", "MaterialButton", "SkillStoneButton"]) {
  b.patch(`ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/${buttonName}`, { display_order: 610 });
}
text("ScreenRoot/Window/GrowthItemsTab/StorageEmptyText", "보유 중인 아이템이 없습니다.", {
  anchor: "middle-center", pivot: [0.5, 0.5], pos: [-35, 0], rect_size: [700, 60],
  size: 26, color: "#8E7356", alignment: 4, bestfit: true, min_size: 22, max_size: 26, overflow: 1, enable: false,
});
// Inventory/status copy used to paint over the item icons. Fragments belong in
// the grid, and potential/injury already live on the roster and detail card.
text("ScreenRoot/Window/GrowthItemsTab/GrowthItemsInventoryText", "보유 현황", {
  anchor: "top-center", pos: [0, -88], rect_size: [1280, 48], size: 24, color: "#5B432D",
  bestfit: true, min_size: 21, max_size: 24, overflow: 1, enable: false,
});
// Consumable actions go through the selected tile and the detail-card Use button,
// the same path as injury remedies. The old category shortcut row is gone.
text("ScreenRoot/Window/GrowthItemsTab/GrowthItemsDetailText", "서버 검증 안내", {
  pos: [-30, -90], rect_size: [700, 70], size: 24, color: "#725335",
  bestfit: true, min_size: 21, max_size: 24, overflow: 2, enable: false,
});
if (b.find("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll")) {
  // Window x of the grid left edge lands under the Equipment tab (~-355).
  // Five square cells + tight spacing fit the viewport so only vertical scroll remains.
  b.patch("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll", {
    pos: [-35, -40], rect_size: [800, 400], display_order: 100,
  });
  b.patchComponent("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll", "MOD.Core.GridViewComponent", {
    CellSize: { x: 140, y: 140 },
    FixedCount: 5,
    FixedType: 0,
    Padding: { left: 8, right: 8, top: 8, bottom: 8 },
    Spacing: { x: 8, y: 8 },
    ScrollBarThickness: 16,
    ScrollBarVisible: 1,
    UseScroll: true,
  });
}
if (b.find("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1")) {
  b.patch("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1", {
    rect_size: [140, 140], display_order: 110,
  });
}
if (b.find("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/Icon")) {
  b.patch("ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll/GrowthItemSlot1/Icon", {
    pos: [0, 2], rect_size: [116, 116], display_order: 120,
  });
}
if (b.find("ScreenRoot/Window/GrowthItemsTab/GrowthItemTooltip")) {
  b.patch("ScreenRoot/Window/GrowthItemsTab/GrowthItemTooltip", {
    pos: [555, 0], rect_size: [325, 500],
  });
}

// Three 3-member exploration presets. Widget ids stay RAID/A/B so bindings remain stable.
b.empty("ScreenRoot/Window/SpecialTab", { pos: [0, -90], rect_size: [1460, 560], enable: false });
b.sprite("ScreenRoot/Window/SpecialTab/Content", { anchor: "stretch", image_ruid: R.paper, color: "#FFF7DD", enable: false });
text("ScreenRoot/Window/SpecialTab/Guide", "탐험하기에서 빠르게 고를 3인 편성 프리셋입니다. 레이드와 챔피언십 사전 편성이 아닙니다.", {
  anchor: "top-center", pos: [0, -24], rect_size: [1320, 46], size: 25,
  color: "#5B432D", bestfit: true, min_size: 22, max_size: 25, overflow: 1,
});

function specialFormationPanel(key, titleValue, description, x) {
  const root = `ScreenRoot/Window/SpecialTab/${key}Panel`;
  b.sprite(root, { pos: [x, -20], rect_size: [420, 470], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
  text(`${root}/Title`, titleValue, { anchor: "top-center", pos: [0, -30], rect_size: [380, 50], size: 30, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
  text(`${root}/FormationText`, description, { anchor: "top-center", pos: [0, -82], rect_size: [380, 42], size: 24, color: "#FFF1C8", bestfit: true, min_size: 24, max_size: 24, overflow: 1 });
  text(`${root}/Slot1Label`, "1번", { pos: [-102, 117], rect_size: [185, 32], size: 24, color: "#FFF1C8", bestfit: true, min_size: 20, max_size: 24 });
  text(`${root}/Slot2Label`, "2번", { pos: [102, 117], rect_size: [185, 32], size: 24, color: "#FFF1C8", bestfit: true, min_size: 20, max_size: 24 });
  text(`${root}/Slot3Label`, "3번", { pos: [0, 4], rect_size: [185, 32], size: 24, color: "#FFF1C8", bestfit: true, min_size: 20, max_size: 24 });
  button(`${root}/Slot1Button`, "대원 선택", { pos: [-102, 55], rect_size: [185, 96], font_size: 24 });
  button(`${root}/Slot2Button`, "대원 선택", { pos: [102, 55], rect_size: [185, 96], font_size: 24 });
  button(`${root}/Slot3Button`, "대원 선택", { pos: [0, -58], rect_size: [185, 96], font_size: 24 });
  // Slot 4 is legacy: these panels are 3-member presets. The label carried no binding and was
  // only kept disabled, so it is dropped outright to stay inside the shared uiEntityMax cap.
  // The button is still bound as a property on ExpeditionMaintenanceUILogic, so it stays disabled.
  if (b.find(`${root}/Slot4Label`)) b.remove(`${root}/Slot4Label`);
  if (b.find(`${root}/Slot4Button`)) b.patch(`${root}/Slot4Button`, { enable: false });
  button(`${root}/SaveButton`, "3인 편성 저장", { anchor: "bottom-center", pos: [0, 18], rect_size: [260, 92], font_size: 25, image_ruid: R.ok });
}
specialFormationPanel("Raid", "편성 프리셋 1", "탐험 빠른 선택 · 3인", -470);
specialFormationPanel("ChampionsA", "편성 프리셋 2", "탐험 빠른 선택 · 3인", 0);
specialFormationPanel("ChampionsB", "편성 프리셋 3", "탐험 빠른 선택 · 3인", 470);

// Persistent character rail shared by all three tabs.
b.sprite("ScreenRoot/Window/CharacterRail", { pos: [-610, -50], rect_size: [420, 440], image_ruid: R.inner, color: "#FFFFFF", alpha: 1 });
text("ScreenRoot/Window/CharacterRail/Label", "대원 선택", { anchor: "top-center", pos: [0, -24], rect_size: [370, 42], size: 29, bold: true, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2 });
b.empty("ScreenRoot/Window/CharacterRail/RosterScroll", {
  pos: [0, -28], rect_size: [400, 350], display_order: 20,
});
button("ScreenRoot/Window/CharacterRail/RosterScroll/ItemTemplate", "", {
  pos: [0, 0], rect_size: [380, 88], image_ruid: R.characterSlot,
  enable: false, display_order: 21,
});
// Injury status lives in a tight top-right mark so the centered name/level stay put.
b.panel("ScreenRoot/Window/CharacterRail/RosterScroll/ItemTemplate/InjuryMark", {
  anchor: "top-right", pivot: [1, 1], pos: [-6, -6], rect_size: [46, 22],
  image_ruid: R.inner, color: C.gold, alpha: 1, raycast: false, enable: false,
});
text("ScreenRoot/Window/CharacterRail/RosterScroll/ItemTemplate/InjuryMark/Label", "경상", {
  anchor: "stretch", pos: [0, 0], size: 16, bold: true, color: "#5A3219",
  bestfit: true, min_size: 14, max_size: 16, overflow: 1,
});
b.patchComponent(
  "ScreenRoot/Window/CharacterRail/RosterScroll/ItemTemplate/InjuryMark/Label",
  "MOD.Core.TextGUIRendererComponent",
  { Padding: { left: 4, right: 4, top: 1, bottom: 1 } },
);
b.patchComponent(
  "ScreenRoot/Window/CharacterRail/RosterScroll/ItemTemplate/InjuryMark/Label",
  "MOD.Core.SpriteGUIRendererComponent",
  { RaycastTarget: false },
);
b.upsertComponent("/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterRail/RosterScroll",
  "script.RecycleScrollView", {
    ScrollingType: 1, CrossAxisItemCount: 1, ChildAlignmentType: 0, ScrollSensitivity: 1,
  });
b.patch("ScreenRoot/Window/CharacterRail/Label", { display_order: 21 });
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", { anchor: "bottom-center", pos: [0, 22], rect_size: [1100, 44], size: 24, color: "#FFF1C8", outline: true, outline_color: "#4A2E18", outline_width: 2, bestfit: true, min_size: 21, max_size: 24, overflow: 1 });

// Explicit header layering prevents later-created content from covering the
// title or the lower half of the close icon.
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
b.patch("ScreenRoot/Window/TabBar", { display_order: 800 });
b.patch("ScreenRoot/Window/StatusText", { display_order: 850 });
b.patch("ScreenRoot/Window/CloseButton", { display_order: 1000 });
for (const tab of ["Character", "Instructor", "Equipment", "Growth", "GrowthItems", "Special"]) {
  // Upserting an existing sprite preserves its entity-level Enable flag.
  // Force these redundant package backgrounds off so they cannot cover content.
  b.patch(`ScreenRoot/Window/${tab}Tab/Content`, { enable: false });
}
// Final equipment workspace: category filters, centered package grid, actions,
// and an independent right-side selected-equipment detail card.
b.patch("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel", {
  pos: [-70, 0], rect_size: [620, 540], display_order: 300,
});
b.patch("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid", {
  pos: [0, -45], rect_size: [620, 450],
});
b.patch("ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar", {
  pos: [0, 226], rect_size: [620, 88], display_order: 600,
});
// The category group is created after the virtualized grid and is drawn on the
// package panel's blue header.
for (const buttonName of ["WeaponItemButton", "ArmorItemButton", "AccessoryItemButton"]) {
  b.patch(`ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/${buttonName}`, { display_order: 610 });
}
// The selected-equipment workspace moves as one unit so the roster rail never
// overlaps the grid while the detail actions remain aligned beneath the card.
for (const [buttonName, x] of [["EngravingButton", 120], ["DismantleButton", 360], ["UnequipButton", 600], ["EquipButton", 600]]) {
  b.patch(`ScreenRoot/Window/EquipmentTab/${buttonName}`, {
    anchor: "bottom-center", pos: [x, 0], rect_size: [210, 88], display_order: 700,
  });
}
b.patchComponent(
  "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/EquippedBadge",
  "MOD.Core.SpriteGUIRendererComponent",
  {
    ImageRUID: { DataId: R.dim },
    Color: { r: 0.117647059, g: 0.545098039, b: 0.196078431, a: 1 },
    Type: 1,
    FillCenter: true,
  },
);
b.patchComponent(
  "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/EquippedBadge/Label",
  "MOD.Core.TextGUIRendererComponent",
  { Text: "E" },
);
const redundantInjuryShortcut = "ScreenRoot/Window/GrowthItemsTab/InjuryRemedyButton";
if (b.find(redundantInjuryShortcut)) b.remove(redundantInjuryShortcut);
for (const shortcut of [
  "ScreenRoot/Window/GrowthItemsTab/SkillStoneButton",
  "ScreenRoot/Window/GrowthItemsTab/FragmentExchangeButton",
  "ScreenRoot/Window/GrowthItemsTab/EngravingButton",
  "ScreenRoot/Window/GrowthItemsTab/AwakeningButton",
]) {
  if (b.find(shortcut)) b.remove(shortcut);
}
if (b.find("OpenButton")) b.remove("OpenButton");

// Screen transitions cross-fade this root, including every child renderer.
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
  GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
});

function moveEquipmentVisual(b, from, to) {
  const source = b.find(from).path;
  const subtree = b.listEntities().filter(e => e.path === source || e.path.startsWith(source + "/"))
    .sort((a, z) => a.depth - z.depth)
    .map(e => ({ suffix: e.path.slice(source.length), data: structuredClone(b.find(e.path).jsonString) }));
  b.remove(from);
  for (const { suffix, data } of subtree) {
    const target = to + suffix;
    b.empty(target, { enable: data.enable });
    for (const component of data["@components"]) b.upsertComponent(target, component["@type"], component);
    b.patch(target, { visible: data.visible, localize: data.localize, display_order: data.displayOrder });
  }
}

// Keep GridView's cell transform stationary; animate its visual children only.
const equipmentCell = "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1";
const equipmentContent = equipmentCell + "/MotionContent";
if (!b.find(equipmentContent)) {
  const size = b.getComponent(equipmentCell, "MOD.Core.UITransformComponent").RectSize;
  b.empty(equipmentContent, { rect_size: [size.x, size.y], pos: [0, 0] });
  for (const type of ["MOD.Core.SpriteGUIRendererComponent", "MOD.Core.TextGUIRendererComponent"]) {
    const component = b.getComponent(equipmentCell, type);
    if (component) b.addComponent(equipmentContent, type, structuredClone(component));
  }
  b.patchComponent(equipmentContent, "MOD.Core.SpriteGUIRendererComponent", { RaycastTarget: false });
  b.addComponent(equipmentContent, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent", Enable: true, GroupAlpha: 1,
    Interactable: true, BlocksRaycasts: true,
  });
}
for (const child of ["Icon", "OwnerLabel", "EquippedBadge"]) {
  if (b.find(equipmentCell + "/" + child)) {
    moveEquipmentVisual(b, equipmentCell + "/" + child, equipmentContent + "/" + child);
  }
}
b.patchComponent(equipmentCell, "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 0 } });
b.patchComponent(equipmentCell, "MOD.Core.TextGUIRendererComponent", { Text: "" });
b.patchComponent(equipmentCell, "MOD.Core.ButtonComponent", { Transition: 0 });

// Four larger cards fit inside the panel, including padding and the scrollbar.
const equipmentGridPath = "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid";
b.patch(equipmentGridPath, { rect_size: [600, 438], pos: [0, -39] });
b.patchComponent(equipmentGridPath, "MOD.Core.GridViewComponent", {
  CellSize: { x: 136, y: 136 }, FixedCount: 4,
  Spacing: { x: 6, y: 12 }, Padding: { left: 12, right: 12, top: 8, bottom: 12 },
  ScrollBarThickness: 12,
});
b.patch(equipmentCell, { rect_size: [136, 136] });
b.patch(equipmentContent, { rect_size: [136, 136], pos: [0, 0] });
b.patch(equipmentContent + "/Icon", { rect_size: [96, 96], pos: [0, 7] });
b.patch(equipmentContent + "/OwnerLabel", { rect_size: [120, 18], pos: [0, -55] });
b.patch(equipmentContent + "/EquippedBadge", { rect_size: [32, 24], pos: [-6, -6] });
b.patch(equipmentContent + "/EquippedBadge/Label", { rect_size: [32, 24], pos: [0, 0] });

require("./lib/equipment_optimization_ui.cjs").applyEquipmentOptimizationUi(b);
require('./patch_skill_stone_icons.cjs').applySkillStoneIcons(b);
b.write(OUTPUT, {
  lint: true, strict: true, lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua", props: {
    ScreenRoot: "ScreenRoot", CharacterTab: "ScreenRoot/Window/CharacterTab",
    InstructorTab: "ScreenRoot/Window/InstructorTab",
    EquipmentTab: "ScreenRoot/Window/EquipmentTab", GrowthTab: "ScreenRoot/Window/GrowthTab",
    GrowthItemsTab: "ScreenRoot/Window/GrowthItemsTab",
    SpecialTab: "ScreenRoot/Window/SpecialTab", CharacterRail: "ScreenRoot/Window/CharacterRail",
    CloseButton: "ScreenRoot/Window/CloseButton",
    CharacterTabButton: "ScreenRoot/Window/TabBar/CharacterTabButton",
    InstructorTabButton: "ScreenRoot/Window/TabBar/InstructorTabButton",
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
    WeaponItemButton: "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/WeaponItemButton",
    ArmorItemButton: "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/ArmorItemButton",
    AccessoryItemButton: "ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/CategoryBar/AccessoryItemButton",
    EquipButton: "ScreenRoot/Window/EquipmentTab/EquipButton", UnequipButton: "ScreenRoot/Window/EquipmentTab/UnequipButton",
    DismantleButton: "ScreenRoot/Window/EquipmentTab/DismantleButton",
    EngravingButton: "ScreenRoot/Window/EquipmentTab/EngravingButton",
    GrowthPolicyButton: "ScreenRoot/Window/GrowthTab/GrowthPolicyButton", CustomSaveButton: "ScreenRoot/Window/GrowthTab/CustomSaveButton",
    InheritanceBoosterButton: "ScreenRoot/Window/GrowthTab/InheritanceBoosterButton",
    StrPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/StrPolicyButton",
    AgiPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/AgiPolicyButton",
    IntPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/IntPolicyButton",
    VitPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/VitPolicyButton",
    SensePolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/SensePolicyButton",
    LuckPolicyButton: "ScreenRoot/Window/GrowthTab/PolicyPanel/LuckPolicyButton",
    CharacterRecordButton: "ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterRecordButton",
    PromotionButton: "ScreenRoot/Window/CharacterTab/DetailPanel/PromotionButton",
    InstructorAssignButton: "ScreenRoot/Window/CharacterTab/DetailPanel/InstructorAssignButton",
    RetireButton: "ScreenRoot/Window/CharacterTab/DetailPanel/RetireButton",
    ReleaseButton: "ScreenRoot/Window/CharacterTab/DetailPanel/ReleaseButton",
    MasteryOpenButton: "ScreenRoot/Window/CharacterTab/DetailPanel/SkillBoxContainer/MasteryOpenButton",
    CharacterNameText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText",
    CharacterPromotionText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterNameText/PromotionText",
    CharacterStatsText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatsText",
    CharacterStatusText: "ScreenRoot/Window/CharacterTab/DetailPanel/CharacterStatusText",
    RosterLabelText: "ScreenRoot/Window/CharacterRail/Label",
    InstructorNameText: "ScreenRoot/Window/InstructorTab/SummaryPanel/NameText",
    InstructorSummaryText: "ScreenRoot/Window/InstructorTab/SummaryPanel/SummaryText",
    InstructorAssignmentText: "ScreenRoot/Window/InstructorTab/SummaryPanel/AssignmentText",
    InstructorLegacyText: "ScreenRoot/Window/InstructorTab/DetailPanel/LegacyText",
    SelectedInstructorAssignButton: "ScreenRoot/Window/InstructorTab/DetailPanel/AssignButton",
    SelectedInstructorUnassignButton: "ScreenRoot/Window/InstructorTab/DetailPanel/UnassignButton",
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
    ReleaseConfirm: "ScreenRoot/Window/CharacterTab/ReleaseConfirm",
    ReleaseTitleText: "ScreenRoot/Window/CharacterTab/ReleaseConfirm/Title",
    ReleaseQuoteText: "ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseQuoteText",
    ReleaseConfirmButton: "ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseConfirmButton",
    ReleaseCancelButton: "ScreenRoot/Window/CharacterTab/ReleaseConfirm/ReleaseCancelButton",
    StorageConsumableButton: "ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/ConsumableButton",
    StorageMaterialButton: "ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/MaterialButton",
    StorageSkillStoneButton: "ScreenRoot/Window/GrowthItemsTab/StorageCategoryBar/SkillStoneButton",
    StorageEmptyText: "ScreenRoot/Window/GrowthItemsTab/StorageEmptyText",
    PromotionConfirmPopup: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup",
    PromotionPopupTitleText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/Title",
    PromotionCharacterSummaryText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CharacterSummary",
    PromotionRequirementTitleText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/RequirementTitle",
    PromotionLevelRow: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/LevelRow",
    PromotionLevelNameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/LevelRow/NameText",
    PromotionLevelAmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/LevelRow/AmountText",
    PromotionCostRow1: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow1",
    PromotionCostRow1NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow1/NameText",
    PromotionCostRow1AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow1/AmountText",
    PromotionCostRow2: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow2",
    PromotionCostRow2NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow2/NameText",
    PromotionCostRow2AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow2/AmountText",
    PromotionCostRow3: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow3",
    PromotionCostRow3NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow3/NameText",
    PromotionCostRow3AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow3/AmountText",
    PromotionCostRow4: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow4",
    PromotionCostRow4NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow4/NameText",
    PromotionCostRow4AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow4/AmountText",
    PromotionCostRow5: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow5",
    PromotionCostRow5NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow5/NameText",
    PromotionCostRow5AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow5/AmountText",
    PromotionCostRow6: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow6",
    PromotionCostRow6NameText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow6/NameText",
    PromotionCostRow6AmountText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CostRow6/AmountText",
    PromotionStatusText: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/StatusText",
    PromotionConfirmButton: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/ConfirmButton",
    PromotionCancelButton: "ScreenRoot/Window/CharacterTab/PromotionConfirmPopup/CancelButton",
    StatusText: "ScreenRoot/Window/StatusText",
  }},
});

console.log(JSON.stringify({ output: "ui/ExpeditionMaintenanceUI.ui", entities: b.listEntities().length }));
