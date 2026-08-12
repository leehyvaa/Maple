const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");
const UI_PATH = "ui/FacilityManagementUI.ui";
const b = UIBuilder.read(UI_PATH);
function text(p, v, o = {}) {
  b.text(p, v, o);
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: o.best_fit ?? false,
    MinSize: o.min_size ?? Math.min(o.size ?? 24, 24),
    MaxSize: o.max_size ?? o.size ?? 24,
    Overflow: o.overflow ?? 2,
  });
}
function button(p, v, o = {}) {
  b.button(p, v, {
    rect_size: [220, 88],
    font_size: 26,
    image_ruid: R.button,
    bg_color: "#FFFFFF",
    alpha: 1,
    color:
      o.color ??
      ((o.image_ruid ?? R.button) === R.ok ? "#653122" : "#FFF1C8"),
    ...o,
  });
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: o.min_size ?? 22,
    MaxSize: o.font_size ?? 26,
    Overflow: 2,
    Padding: { left: 14, right: 14, top: 8, bottom: 8 },
  });
}
function closeButton(p) {
  button(p, "", {
    anchor: "top-right",
    pos: [-58, -54],
    rect_size: [88, 88],
    image_ruid: R.close,
    alpha: 0,
  });
  b.sprite(`${p}/Icon`, {
    rect_size: [48, 48],
    image_ruid: R.close,
    color: "#FFFFFF",
    alpha: 1,
    raycast: false,
  });
  b.patch(p, { display_order: 1000 });
  b.patch(`${p}/Icon`, { display_order: 1001 });
}
function removeIfPresent(path) {
  if (b.find(path)) b.remove(path);
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#17120D",
  alpha: 0.82,
  raycast: true,
});
b.sprite("ScreenRoot/Window", {
  pos: [0, -60],
  rect_size: [1600, 840],
  image_ruid: R.panel,
  color: "#FFFFFF",
  alpha: 1,
  raycast: true,
});
text("ScreenRoot/Window/Title", "원정대 성장 · 시설 관리", {
  anchor: "top-center",
  pos: [0, -48],
  rect_size: [980, 62],
  size: 42,
  bold: true,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 3,
});
closeButton("ScreenRoot/Window/CloseButton");
button("ScreenRoot/Window/BackButton", "돌아가기", {
  anchor: "bottom-left",
  pivot: [0, 0],
  pos: [28, 22],
  rect_size: [220, 88],
  image_ruid: R.ok,
  font_size: 26,
  min_size: 22,
});
b.patch("ScreenRoot/Window/BackButton", { display_order: 920 });
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
b.panel("ScreenRoot/Window/FacilityPanel", {
  pos: [-405, -10],
  rect_size: [690, 720],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/FacilityPanel", { display_order: 20 });
text("ScreenRoot/Window/FacilityPanel/Header", "시설과 보유 재화", {
  anchor: "top-center",
  pos: [0, -38],
  rect_size: [560, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/FacilityPanel/FacilityText", "불러오는 중...", {
  anchor: "top-center",
  pos: [0, -96],
  rect_size: [590, 220],
  size: 26,
  color: "#4B3A28",
  alignment: 0,
  best_fit: true,
  min_size: 24,
});
button(
  "ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton",
  "스카우트 본부 강화",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [0, 270],
    rect_size: [540, 88],
  },
);
button("ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton", "치료소 강화", {
  anchor: "bottom-center",
  pivot: [0.5, 0],
  pos: [0, 180],
  rect_size: [540, 88],
});
button(
  "ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton",
  "선호 방침 변경",
  {
    anchor: "bottom-center",
    pivot: [0.5, 0],
    pos: [0, 90],
    rect_size: [540, 88],
  },
);
button("ScreenRoot/Window/FacilityPanel/PromotionSpeedButton", "승급 6시간 단축", {
  anchor: "bottom-center",
  pivot: [0.5, 0],
  pos: [0, 0],
  rect_size: [540, 88],
});
b.panel("ScreenRoot/Window/JobPanel", {
  pos: [370, -10],
  rect_size: [800, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/JobPanel", { display_order: 20 });
text("ScreenRoot/Window/JobPanel/Header", "작업 · 교관", {
  anchor: "top-center",
  pos: [0, -38],
  rect_size: [460, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/JobPanel/SelectedText", "대상: 불러오는 중...", {
  anchor: "top-center",
  pos: [0, -86],
  rect_size: [560, 52],
  size: 25,
  bold: true,
  color: "#5E3417",
  best_fit: true,
  min_size: 23,
});
text("ScreenRoot/Window/JobPanel/JobText", "진행 중인 작업이 없습니다.", {
  anchor: "top-center",
  pos: [0, -140],
  rect_size: [660, 60],
  size: 24,
  color: "#4B3A28",
  best_fit: true,
  min_size: 22,
});
// Maintenance/consumable duplicates removed: heal, train, promote, retire,
// release, assign, and the disabled scout shortcut.
for (const path of [
  "ScreenRoot/Window/JobPanel/HealJobButton",
  "ScreenRoot/Window/JobPanel/TrainJobButton",
  "ScreenRoot/Window/JobPanel/PromoteJobButton",
  "ScreenRoot/Window/JobPanel/RetireButton",
  "ScreenRoot/Window/JobPanel/ReleaseButton",
  "ScreenRoot/Window/JobPanel/AssignButton",
  "ScreenRoot/Window/JobPanel/ScoutJobButton",
  "ScreenRoot/Window/ReleaseConfirm",
]) {
  removeIfPresent(path);
}
button("ScreenRoot/Window/JobPanel/SelectCharacterButton", "다음 캐릭터", {
  pos: [-190, 40],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/UnassignButton", "교관 해제", {
  pos: [190, 40],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/ClaimButton", "완료 수령", {
  pos: [-190, -55],
  rect_size: [330, 88],
  image_ruid: R.ok,
});
button("ScreenRoot/Window/JobPanel/CancelButton", "작업 취소", {
  pos: [190, -55],
  rect_size: [330, 88],
});
button("ScreenRoot/Window/JobPanel/RefreshButton", "갱신", {
  anchor: "top-right",
  pivot: [1, 1],
  pos: [-18, -18],
  rect_size: [88, 88],
  font_size: 24,
  min_size: 20,
});

// Explicit Scout focus surface (path-aware upsert). Keeps OPEN_SCOUT / Open("SCOUT")
// recruit flow reproducible across builder regenerations.
const SCOUT_SLOT_IMAGE = "c24adedc9faa457daf4e4aae7cd663bb";
b.panel("ScreenRoot/Window/ScoutFocusPanel", {
  pos: [0, -53],
  rect_size: [1350, 736],
  image_ruid: R.panel,
  color: "#FFFFFF",
  alpha: 1,
  raycast: true,
  enable: false,
});
b.patch("ScreenRoot/Window/ScoutFocusPanel", { display_order: 40, enable: false });
// Keep UITransform enabled — SetOpenMode toggles Entity.Enable only.
// Disabling UITransform leaves an empty Window shell (Back/Close only).
b.setComponentEnabled("ScreenRoot/Window/ScoutFocusPanel", "MOD.Core.UITransformComponent", true);
text("ScreenRoot/Window/ScoutFocusPanel/Title", "스카우트 본부 · 대원 탐색", {
  pos: [0, 310],
  rect_size: [790, 60],
  size: 34,
  bold: true,
  color: "#55351B",
});
text("ScreenRoot/Window/ScoutFocusPanel/WalletText", "스카우트권 0 · 즉시완료권 0", {
  pos: [0, 258],
  rect_size: [880, 42],
  size: 24,
  color: "#4B3A28",
});
[
  [1, -430],
  [2, 0],
  [3, 430],
].forEach(([slotIndex, x]) => {
  const slot = `ScreenRoot/Window/ScoutFocusPanel/Slot${slotIndex}`;
  b.panel(slot, {
    pos: [x, 0],
    rect_size: [386, 480],
    image_ruid: SCOUT_SLOT_IMAGE,
    color: "#FFFFFF",
    alpha: 1,
    raycast: true,
  });
  text(`${slot}/Title`, `스카우트 슬롯 ${slotIndex}`, {
    pos: [0, 190],
    rect_size: [324, 52],
    size: 28,
    bold: true,
    color: "#55351B",
  });
  // Preserve historical Slot1 StatusText width drift (do not "normalize").
  const statusWidth = slotIndex === 1 ? 175 : 324;
  const statusHeight = slotIndex === 1 ? 40 : 190;
  text(`${slot}/StatusText`, "슬롯 정보를 불러오는 중...", {
    pos: [0, 55],
    rect_size: [statusWidth, statusHeight],
    size: 22,
    color: "#4B3A28",
    best_fit: true,
    min_size: 18,
  });
  button(`${slot}/ActionButton`, "스카우트 보내기", {
    pos: [0, -95],
    rect_size: [298, 88],
    font_size: 24,
    min_size: 20,
  });
  button(`${slot}/InstantButton`, "즉시완료권 사용", {
    pos: [0, -190],
    rect_size: [298, 88],
    font_size: 24,
    min_size: 20,
  });
});

b.panel("ScreenRoot/Window/ScoutRevealOverlay", {
  pos: [0, -20],
  rect_size: [1350, 820],
  image_ruid: R.panel,
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
  enable: false,
});
b.patch("ScreenRoot/Window/ScoutRevealOverlay", { display_order: 60, enable: false });
b.setComponentEnabled("ScreenRoot/Window/ScoutRevealOverlay", "MOD.Core.UITransformComponent", true);
b.sprite("ScreenRoot/Window/ScoutRevealOverlay/Glow", {
  pos: [0, 0],
  rect_size: [1480, 740],
  image_ruid: R.inner,
  color: "#FFF8E8",
  alpha: 0.35,
  raycast: false,
});
b.patch("ScreenRoot/Window/ScoutRevealOverlay/Glow", { display_order: 1 });
text("ScreenRoot/Window/ScoutRevealOverlay/Title", "새로운 대원 영입!", {
  pos: [0, 330],
  rect_size: [1000, 70],
  size: 40,
  bold: true,
  color: "#55351B",
  outline: true,
  outline_color: "#FFF8E8",
  outline_width: 2,
});
b.patch("ScreenRoot/Window/ScoutRevealOverlay/Title", { display_order: 10 });
b.avatar("ScreenRoot/Window/ScoutRevealOverlay/Avatar", {
  pos: [-330, -270],
  pivot: [0.5, 0],
  rect_size: [430, 610],
  preserve_avatar: 1,
  raycast: false,
  enable: false,
});
// Apply() requires CostumeManagerComponent; UIBuilder.avatar alone is not enough.
if (!b.hasComponent("ScreenRoot/Window/ScoutRevealOverlay/Avatar", "MOD.Core.CostumeManagerComponent")) {
  b.addComponent("ScreenRoot/Window/ScoutRevealOverlay/Avatar", "MOD.Core.CostumeManagerComponent", {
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
}
b.setComponentEnabled("ScreenRoot/Window/ScoutRevealOverlay/Avatar", "MOD.Core.UITransformComponent", true);
b.patch("ScreenRoot/Window/ScoutRevealOverlay/Avatar", { display_order: 20, enable: false });
text("ScreenRoot/Window/ScoutRevealOverlay/StatsText", "새 대원 정보를 공개합니다.", {
  pos: [310, 0],
  rect_size: [650, 570],
  size: 26,
  color: "#4B3A28",
  alignment: 0,
  best_fit: true,
  min_size: 22,
});
b.patch("ScreenRoot/Window/ScoutRevealOverlay/StatsText", { display_order: 10 });
button("ScreenRoot/Window/ScoutRevealOverlay/DismissButton", "탐험대에 합류", {
  pos: [310, -320],
  rect_size: [430, 88],
  image_ruid: R.ok,
  font_size: 26,
  min_size: 22,
});
b.patch("ScreenRoot/Window/ScoutRevealOverlay/DismissButton", { display_order: 30 });

text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", {
  anchor: "bottom-center",
  pos: [0, 18],
  rect_size: [980, 48],
  size: 25,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 2,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 910 });
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Facility/UI/FacilityManagementUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      CloseButton: "ScreenRoot/Window/CloseButton",
      BackButton: "ScreenRoot/Window/BackButton",
      ScoutUpgradeButton: "ScreenRoot/Window/FacilityPanel/ScoutUpgradeButton",
      ClinicUpgradeButton: "ScreenRoot/Window/FacilityPanel/ClinicUpgradeButton",
      AcademyUpgradeButton: "ScreenRoot/Window/FacilityPanel/AcademyUpgradeButton",
      PromotionSpeedButton: "ScreenRoot/Window/FacilityPanel/PromotionSpeedButton",
      SelectCharacterButton: "ScreenRoot/Window/JobPanel/SelectCharacterButton",
      ClaimButton: "ScreenRoot/Window/JobPanel/ClaimButton",
      CancelButton: "ScreenRoot/Window/JobPanel/CancelButton",
      UnassignButton: "ScreenRoot/Window/JobPanel/UnassignButton",
      RefreshButton: "ScreenRoot/Window/JobPanel/RefreshButton",
      FacilityText: "ScreenRoot/Window/FacilityPanel/FacilityText",
      SelectedText: "ScreenRoot/Window/JobPanel/SelectedText",
      JobText: "ScreenRoot/Window/JobPanel/JobText",
      StatusText: "ScreenRoot/Window/StatusText",
    },
  },
});
console.log(
  JSON.stringify({
    output: "ui/FacilityManagementUI.ui",
    entities: b.listEntities().length,
  }),
);
