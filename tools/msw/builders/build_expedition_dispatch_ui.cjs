const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C, applyCloseChrome } = require("./lib/dungeon_explorers_theme.cjs");

const b = UIBuilder.read("ui/ExpeditionDispatchUI.ui");
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 4,
  GroupType: 1,
});

function text(path, value, options = {}) {
  const size = options.size || 26;
  b.text(path, value, {
    size,
    color: C.ink,
    bestfit: true,
    min_size: Math.min(24, size),
    max_size: size,
    overflow: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.bestfit !== false,
    MinSize: options.min_size || Math.min(24, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 27;
  const imageRuid = options.image_ruid || R.button;
  const textColor = options.color || (imageRuid === R.ok ? C.ink : C.cream);
  b.button(path, value, {
    rect_size: [280, 88],
    font_size: fontSize,
    image_ruid: imageRuid,
    bg_color: C.white,
    color: textColor,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: 24,
    MaxSize: fontSize,
    Overflow: 1,
  });
}

function panel(path, options = {}) {
  b.panel(path, {
    image_ruid: R.inner,
    color: C.white,
    alpha: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

function closeButton(path) {
  applyCloseChrome(b, path);
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#000000",
  alpha: 0.38,
  raycast: true,
});
b.patch("ScreenRoot/Dim", { display_order: 0 });
panel("ScreenRoot/Window", {
  pos: [0, -90],
  rect_size: [1640, 900],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

text("ScreenRoot/Window/Title", "던전 탐험하기", {
  anchor: "top-left",
  pos: [160, -48],
  rect_size: [720, 70],
  size: 42,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
text("ScreenRoot/Window/StepText", "1 / 3  소대 현황", {
  anchor: "top-right",
  pos: [-292, -52],
  rect_size: [420, 56],
  size: 27,
  bold: true,
  color: C.success,
});
b.patch("ScreenRoot/Window/StepText", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");

panel("ScreenRoot/Window/Content", {
  pos: [0, -25],
  rect_size: [1460, 650],
  image_ruid: R.inner,
  raycast: true,
});
b.patch("ScreenRoot/Window/Content", { display_order: 20 });
text("ScreenRoot/Window/Content/DetailText", "소대 현황을 불러오는 중입니다.", {
  anchor: "bottom-center",
  pos: [0, 22],
  rect_size: [1260, 54],
  size: 24,
  color: C.cream,
  overflow: 1,
});
b.patch("ScreenRoot/Window/Content/DetailText", { display_order: 800 });
text("ScreenRoot/Window/StatusText", "서버 연결 중", {
  anchor: "bottom-left",
  pos: [400, 45],
  rect_size: [640, 44],
  size: 24,
  color: C.cream,
  alignment: 3,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 900 });
button("ScreenRoot/Window/BackButton", "이전 단계", {
  anchor: "bottom-left",
  pos: [120, 45],
  rect_size: [240, 88],
  pivot: [0, 0],
  enable: false,
});
b.patch("ScreenRoot/Window/BackButton", { display_order: 900 });
button("ScreenRoot/Window/ConfirmMembersButton", "CONFIRM PARTY", {
  anchor: "bottom-right",
  pos: [-120, 45],
  rect_size: [240, 88],
  pivot: [1, 0],
  font_size: 24,
  image_ruid: R.ok,
  enable: false,
});
b.patch("ScreenRoot/Window/ConfirmMembersButton", { display_order: 900 });
b.patchComponent(
  "ScreenRoot/Window/ConfirmMembersButton",
  "MOD.Core.TextGUIRendererComponent",
  { BestFit: true, MinSize: 18, MaxSize: 24 },
);

b.empty("ScreenRoot/Window/Content/SquadStep", { anchor: "stretch" });
text("ScreenRoot/Window/Content/SquadStep/Guide", "출격할 소대를 선택하세요", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [1120, 56],
  size: 32,
  bold: true,
  color: C.cream,
});
for (const [index, y] of [[1, 165], [2, 10], [3, -145]]) {
  button(
    `ScreenRoot/Window/Content/SquadStep/Squad${index}Button`,
    `${index}소대  ·  출격 안 함`,
    {
      pos: [-240, y],
      rect_size: [860, 142],
      font_size: 28,
      image_ruid: index === 1 ? R.ok : R.button,
    },
  );
  const memberGroupPath = `ScreenRoot/Window/Content/SquadStep/Squad${index}Button/MemberGroup`;
  if (b.find(memberGroupPath)) {
    b.patch(memberGroupPath, { pos: [-208, -12], rect_size: [444, 96] });
  }
  const infoPath = `ScreenRoot/Window/Content/SquadStep/Squad${index}Button/InfoPanel`;
  if (b.find(infoPath)) {
    b.patch(infoPath, { pos: [175, 0], rect_size: [290, 116] });
    b.patch(`${infoPath}/StatusText`, { pos: [16, -18], rect_size: [258, 32] });
    b.patch(`${infoPath}/SummaryText`, { pos: [16, -53], rect_size: [155, 28] });
    b.patch(`${infoPath}/PowerText`, { pos: [-16, -53], rect_size: [100, 28] });
  }
  button(
    `ScreenRoot/Window/Content/SquadStep/ManualEmergencyExit${index}Button`,
    "긴급 탈출",
    {
      pos: [310, y],
      rect_size: [220, 110],
      font_size: 25,
      image_ruid: R.danger,
      enable: false,
    },
  );
  button(
    `ScreenRoot/Window/Content/SquadStep/Formation${index}Button`,
    "캐릭터 편성",
    {
      pos: [575, y],
      rect_size: [250, 118],
      font_size: 27,
      image_ruid: R.button,
    },
  );
}

b.empty("ScreenRoot/ManualEmergencyConfirmRoot", { anchor: "stretch", enable: false, display_order: 2100 });
b.panel("ScreenRoot/ManualEmergencyConfirmRoot/Dim", {
  anchor: "stretch", image_ruid: R.dim, color: "#000000", alpha: 0.58, raycast: true,
});
panel("ScreenRoot/ManualEmergencyConfirmRoot/Window", {
  rect_size: [760, 440], image_ruid: R.modal, raycast: true,
});
text("ScreenRoot/ManualEmergencyConfirmRoot/Window/Title", "원정 포기", {
  anchor: "top-center", pos: [0, -42], pivot: [0.5, 1], rect_size: [660, 66],
  size: 36, bold: true, color: C.ink,
});
text("ScreenRoot/ManualEmergencyConfirmRoot/Window/Body", "", {
  pos: [0, 25], rect_size: [650, 170], size: 25, bold: true, color: C.ink, overflow: 1,
});
button("ScreenRoot/ManualEmergencyConfirmRoot/Window/YesButton", "예", {
  pos: [-150, -145], rect_size: [250, 88], font_size: 27, image_ruid: R.danger,
});
button("ScreenRoot/ManualEmergencyConfirmRoot/Window/NoButton", "아니오", {
  pos: [150, -145], rect_size: [250, 88], font_size: 27, image_ruid: R.button,
});

b.empty("ScreenRoot/Window/Content/DungeonStep", {
  anchor: "stretch",
  enable: false,
});
text("ScreenRoot/Window/Content/DungeonStep/Guide", "등급과 던전을 선택하세요", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [1120, 56],
  size: 32,
  bold: true,
  color: C.cream,
});
for (const [id, label, y] of [
  ["LowerButton", "하급", 150],
  ["IntermediateButton", "중급", 45],
  ["UpperButton", "상급", -60],
  ["HighestButton", "최상급", -165],
]) {
  button(`ScreenRoot/Window/Content/DungeonStep/${id}`, label, {
    pos: [-520, y],
    rect_size: [260, 88],
    font_size: 28,
    image_ruid: id === "LowerButton" ? R.ok : R.button,
  });
}
for (const [index, y] of [[1, 100], [2, -25], [3, -150]]) {
  button(
    `ScreenRoot/Window/Content/DungeonStep/Dungeon${index}Button`,
    `던전 ${index}`,
    {
      pos: [150, y],
      rect_size: [900, 112],
      font_size: 29,
      image_ruid: index === 1 ? R.ok : R.button,
    },
  );
}

// Official RecycleScrollView roster step. One physical card template replaces the
// former 30 authored MemberButton nodes; lifecycle code binds logical rows on demand.
b.empty("ScreenRoot/Window/Content/MembersStep", { anchor: "stretch", enable: false });
text("ScreenRoot/Window/Content/MembersStep/SelectionText", "0 / 3", {
  anchor: "top-left", pos: [70, -28], rect_size: [760, 48], size: 27, bold: true,
  color: C.cream,
});
panel("ScreenRoot/Window/Content/MembersStep/MemberScroll", {
  pos: [-250, -5], rect_size: [850, 500], image_ruid: R.inner, raycast: true,
});
b.button("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate", "", {
  rect_size: [190, 150], image_ruid: R.characterSlot, bg_color: C.white, enable: false,
});
b.patchComponent("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate",
  "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 1 } });
b.avatar("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/Avatar", {
  anchor: "top-center", pos: [0, -5], rect_size: [110, 105], pivot: [0.5, 1],
  preserve_avatar: 1, raycast: false,
});
// UIBuilder.avatar creates only UITransform + AvatarGUIRenderer. Runtime
// appearance Apply() mutates 17 costume slots, so roster/detail avatars need
// CostumeManagerComponent (same contract as ExpeditionMaintenanceUI).
function addEmptyCostumeManager(path) {
  b.addComponent(path, "MOD.Core.CostumeManagerComponent", {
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
addEmptyCostumeManager("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/Avatar");
text("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/NameLevelText", "", {
  anchor: "bottom-center", pos: [0, 22], rect_size: [178, 34], size: 24, bold: true,
  color: C.cream,
});
text("ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/StateBadge", "", {
  anchor: "top-right", pos: [-8, -8], rect_size: [72, 26], size: 14, color: C.success,
});
for (let index = 1; index <= 5; index += 1) {
  b.sprite(`ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/Star${index}`, {
    anchor: "bottom-center", pos: [-48 + (index - 1) * 24, 6], rect_size: [20, 20],
    image_ruid: R.select, color: C.white, alpha: 1, raycast: false,
  });
}
b.upsertComponent("/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/MemberScroll",
  "script.RecycleScrollView", {
    ScrollingType: 1, CrossAxisItemCount: 4, ChildAlignmentType: 0, ScrollSensitivity: 1,
  });
panel("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel", {
  pos: [495, 0], rect_size: [420, 500], image_ruid: R.panel, raycast: true,
});
b.avatar("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/DetailAvatar", {
  anchor: "top-center", pos: [0, -18], rect_size: [170, 155], pivot: [0.5, 1],
  preserve_avatar: 1, raycast: false, enable: false,
});
addEmptyCostumeManager("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/DetailAvatar");
text("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/NameLevelText", "", {
  anchor: "top-center", pos: [0, -176], rect_size: [380, 40], size: 24, bold: true,
});
text("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/StatusText", "", {
  anchor: "top-center", pos: [0, -220], rect_size: [380, 34], size: 19,
});
text("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/StatsText", "", {
  anchor: "top-center", pos: [0, -264], rect_size: [380, 84], size: 18, overflow: 2,
});
text("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/EquipmentText", "", {
  anchor: "top-center", pos: [0, -350], rect_size: [380, 36], size: 24, overflow: 2,
});
button("ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/EquipmentChangeButton",
  "CHANGE EQUIPMENT", {
    anchor: "bottom-center", pos: [0, 22], rect_size: [320, 88], font_size: 24,
  });
b.patchComponent(
  "ScreenRoot/Window/Content/MembersStep/SelectedDetailPanel/EquipmentChangeButton",
  "MOD.Core.TextGUIRendererComponent",
  { BestFit: true, MinSize: 18, MaxSize: 24 },
);
// ConfirmMembersButton lives on Window (bottom-right) so it can replace the old
// BackButton chrome slot; remove any leftover MembersStep copy from older layouts.
if (b.find("ScreenRoot/Window/Content/MembersStep/ConfirmMembersButton")) {
  b.remove("ScreenRoot/Window/Content/MembersStep/ConfirmMembersButton");
}

b.empty("ScreenRoot/Window/Content/ModeStep", {
  anchor: "stretch",
  enable: false,
});
text("ScreenRoot/Window/Content/ModeStep/Guide", "탐험 방식을 선택하세요", {
  anchor: "top-center",
  pos: [0, -36],
  rect_size: [1120, 58],
  size: 34,
  bold: true,
  color: C.cream,
});
text(
  "ScreenRoot/Window/Content/ModeStep/Hint",
  "수동 탐험은 계정당 한 소대만 진행할 수 있습니다.",
  {
    anchor: "top-center",
    pos: [0, -100],
    rect_size: [1120, 46],
    size: 24,
    color: C.cream,
  },
);
b.empty("ScreenRoot/Window/Content/ModeStep/ManualSlot", {
  pos: [-310, 5],
  rect_size: [540, 240],
});
panel("ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualUnavailableCard", {
  pos: [0, 0],
  rect_size: [540, 240],
  image_ruid: R.button,
});
text("ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualUnavailableCard/Text", "수동 탐험 이용 중\n다른 소대는 자동 탐험만 가능합니다", {
  rect_size: [470, 150],
  size: 29,
  bold: true,
  color: C.cream,
  overflow: 2,
});
button(
  "ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualButton",
  "수동 탐험\n행동마다 멈추고 직접 지휘",
  {
    pos: [0, 0],
    rect_size: [540, 240],
    font_size: 30,
    image_ruid: R.ok,
  },
);
button(
  "ScreenRoot/Window/Content/ModeStep/AutoButton",
  "자동 탐험\n남은 시간과 결과를 소대별로 확인",
  {
    pos: [310, 5],
    rect_size: [540, 240],
    font_size: 30,
    image_ruid: R.ok,
  },
);

b.write("ui/ExpeditionDispatchUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      DungeonStep: "ScreenRoot/Window/Content/DungeonStep",
      SquadStep: "ScreenRoot/Window/Content/SquadStep",
      ModeStep: "ScreenRoot/Window/Content/ModeStep",
      CloseButton: "ScreenRoot/Window/CloseButton",
      BackButton: "ScreenRoot/Window/BackButton",
      LowerButton: "ScreenRoot/Window/Content/DungeonStep/LowerButton",
      IntermediateButton: "ScreenRoot/Window/Content/DungeonStep/IntermediateButton",
      UpperButton: "ScreenRoot/Window/Content/DungeonStep/UpperButton",
      HighestButton: "ScreenRoot/Window/Content/DungeonStep/HighestButton",
      Dungeon1Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon1Button",
      Dungeon2Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon2Button",
      Dungeon3Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon3Button",
      Squad1Button: "ScreenRoot/Window/Content/SquadStep/Squad1Button",
      Squad2Button: "ScreenRoot/Window/Content/SquadStep/Squad2Button",
      Squad3Button: "ScreenRoot/Window/Content/SquadStep/Squad3Button",
      Formation1Button: "ScreenRoot/Window/Content/SquadStep/Formation1Button",
      Formation2Button: "ScreenRoot/Window/Content/SquadStep/Formation2Button",
      Formation3Button: "ScreenRoot/Window/Content/SquadStep/Formation3Button",
      ManualEmergencyExit1Button: "ScreenRoot/Window/Content/SquadStep/ManualEmergencyExit1Button",
      ManualEmergencyExit2Button: "ScreenRoot/Window/Content/SquadStep/ManualEmergencyExit2Button",
      ManualEmergencyExit3Button: "ScreenRoot/Window/Content/SquadStep/ManualEmergencyExit3Button",
      ManualEmergencyConfirmRoot: "ScreenRoot/ManualEmergencyConfirmRoot",
      ManualEmergencyConfirmTitle: "ScreenRoot/ManualEmergencyConfirmRoot/Window/Title",
      ManualEmergencyConfirmBody: "ScreenRoot/ManualEmergencyConfirmRoot/Window/Body",
      ManualEmergencyConfirmYesButton: "ScreenRoot/ManualEmergencyConfirmRoot/Window/YesButton",
      ManualEmergencyConfirmNoButton: "ScreenRoot/ManualEmergencyConfirmRoot/Window/NoButton",
      ManualButton: "ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualButton",
      AutoButton: "ScreenRoot/Window/Content/ModeStep/AutoButton",
      StepText: "ScreenRoot/Window/StepText",
      DetailText: "ScreenRoot/Window/Content/DetailText",
      StatusText: "ScreenRoot/Window/StatusText",
    },
  },
});

console.log(
  JSON.stringify({
    output: "ui/ExpeditionDispatchUI.ui",
    entities: b.listEntities().length,
  }),
);
