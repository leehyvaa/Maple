"use strict";

// Expedition league match entry screen: pick three members from the same brown four-column
// roster grid and character-detail panel used by expedition dispatch, then scout the season-fixed
// rival roster without leaving the screen.
const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const CANDIDATE_COLUMNS = 4;
const CONTENT = "ScreenRoot/Window/ContentRoot";
const MY_PANEL = `${CONTENT}/MyPanel`;
const RIVAL_PANEL = `${CONTENT}/RivalPanel`;
const ROSTER_SCROLL = `${MY_PANEL}/MemberScroll`;
const DETAIL_PANEL = `${MY_PANEL}/SelectedDetailPanel`;

const b = new UIBuilder("LeagueEntryUI");
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 14,
  GroupType: 1,
});

function text(path, value, options = {}) {
  const size = options.size || 24;
  b.text(path, value, {
    size,
    color: C.ink,
    bestfit: false,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: false,
    MinSize: options.min_size || Math.min(18, size),
    MaxSize: size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function panel(path, options = {}) {
  b.panel(path, { image_ruid: R.inner, color: C.white, alpha: 1, ...options });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

function sprite(path, options = {}) {
  b.sprite(path, { color: C.white, alpha: 1, sprite_type: 1, raycast: false, ...options });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 24;
  const imageRuid = options.image_ruid || R.button;
  b.button(path, value, {
    rect_size: [240, 72],
    font_size: fontSize,
    image_ruid: imageRuid,
    bg_color: C.white,
    color: imageRuid === R.ok ? C.ink : C.cream,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: 18,
    MaxSize: fontSize,
    Overflow: 1,
  });
}

// AvatarGUIRenderer + an all-empty custom costume set. AvatarAppearanceUILogic:Apply fills every
// Custom*Equip slot once the server-owned appearance RUIDs have finished preloading, so leaving
// them blank here is the intended "nothing rendered yet" state rather than a missing binding.
function avatar(path, options = {}) {
  b.avatar(path, {
    preserve_avatar: 1,
    raycast: false,
    enable: false,
    ...options,
  });
  b.upsertComponent(path, "MOD.Core.CostumeManagerComponent", {
    "@type": "MOD.Core.CostumeManagerComponent",
    DefaultEquipUserId: "",
    UseCustomEquipOnly: true,
    CustomBodyEquip: "",
    CustomCapEquip: "",
    CustomCapeEquip: "",
    CustomCoatEquip: "",
    CustomEyeAccessoryEquip: "",
    CustomFaceAccessoryEquip: "",
    CustomFaceEquip: "",
    CustomGloveEquip: "",
    CustomHairEquip: "",
    CustomLongcoatEquip: "",
    CustomOneHandedWeaponEquip: "",
    CustomPantsEquip: "",
    CustomShoesEquip: "",
    CustomSubWeaponEquip: "",
    CustomTwoHandedWeaponEquip: "",
    Enable: true,
  });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.patch("ScreenRoot", { display_order: 22 });
b.panel("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#000000",
  alpha: 0.24,
  raycast: true,
});
b.patch("ScreenRoot/Dim", { display_order: 0 });
// Portrait cards need more height than the old text rows, but the window top must stay at or
// below y=360 so the header and close button clear the PC reserved chrome (chat button top-left,
// friends / menu top-right). 880 tall at y=-80 is the tallest window that still respects both.
panel("ScreenRoot/Window", {
  pos: [0, -80],
  rect_size: [1840, 880],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

text("ScreenRoot/Window/HeaderText", "리그 출전 편성", {
  anchor: "top-left",
  pivot: [0, 1],
  pos: [40, -46],
  rect_size: [620, 68],
  size: 40,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
  alignment: 3,
});
b.patch("ScreenRoot/Window/HeaderText", { display_order: 900 });
text("ScreenRoot/Window/StateText", "리그 정보를 불러오는 중입니다.", {
  anchor: "top-right",
  pos: [-440, -48],
  rect_size: [500, 56],
  size: 24,
  bold: true,
  color: C.success,
  alignment: 5,
});
b.patch("ScreenRoot/Window/StateText", { display_order: 900 });
button("ScreenRoot/Window/BackButton", "돌아가기", {
  anchor: "top-right",
  pivot: [0.5, 0.5],
  pos: [-146, -52],
  rect_size: [260, 88],
  font_size: 26,
  image_ruid: R.secondary,
});
b.patch("ScreenRoot/Window/BackButton", { display_order: 950 });

panel(CONTENT, { pos: [0, -50], rect_size: [1740, 740], image_ruid: R.inner, raycast: true });
b.patch(CONTENT, { display_order: 20 });

text(`${CONTENT}/InfoText`, "리그 정보를 불러오는 중입니다.", {
  anchor: "top-center",
  pos: [0, -26],
  rect_size: [1660, 38],
  size: 24,
  color: C.cream,
});

// Left: the dispatch roster picker itself — a four-column recycler and the same brown detail card.
panel(MY_PANEL, { pos: [-260, 30], rect_size: [1200, 536], image_ruid: R.paper });
text(`${MY_PANEL}/Title`, "출전 대원 3명 선택", {
  anchor: "top-left",
  pos: [24, -18],
  rect_size: [400, 40],
  size: 26,
  bold: true,
  alignment: 3,
});
text(`${MY_PANEL}/PowerText`, "편성 전투력 0", {
  anchor: "top-right",
  pos: [-382, -18],
  rect_size: [340, 40],
  size: 22,
  color: C.muted,
  alignment: 5,
});

text(`${MY_PANEL}/SelectionText`, "선택 0 / 3", {
  anchor: "top-left",
  pos: [24, -54],
  rect_size: [760, 32],
  size: 20,
  color: C.muted,
  alignment: 3,
});

panel(ROSTER_SCROLL, {
  pos: [-180, -42], rect_size: [800, 442], image_ruid: R.inner, raycast: true,
});
const cardPath = `${ROSTER_SCROLL}/ItemTemplate`;
button(cardPath, "", {
  rect_size: [185, 140], font_size: 20, image_ruid: R.characterSlot, enable: false,
});
avatar(`${cardPath}/Avatar`, {
  anchor: "top-center",
  pos: [0, -4],
  rect_size: [108, 100],
});
text(`${cardPath}/NameLevelText`, "", {
  anchor: "bottom-center",
  pos: [0, 20],
  rect_size: [174, 32],
  size: 22,
  bold: true,
  color: C.cream,
});
text(`${cardPath}/StateBadge`, "", {
  anchor: "top-right",
  pos: [-8, -7],
  rect_size: [76, 24],
  size: 14,
  color: C.success,
});
for (let index = 1; index <= 5; index += 1) {
  sprite(`${cardPath}/Star${index}`, {
    anchor: "bottom-center",
    pos: [-48 + (index - 1) * 24, 5],
    rect_size: [20, 20],
    image_ruid: R.select,
  });
}
b.upsertComponent(`/ui/LeagueEntryUI/${ROSTER_SCROLL}`, "script.RecycleScrollView", {
  ScrollingType: 1,
  CrossAxisItemCount: CANDIDATE_COLUMNS,
  ChildAlignmentType: 0,
  ScrollSensitivity: 1,
});

panel(DETAIL_PANEL, {
  pos: [402, -42], rect_size: [350, 442], image_ruid: R.panel, raycast: true,
});
avatar(`${DETAIL_PANEL}/DetailAvatar`, {
  anchor: "top-center", pos: [0, -12], rect_size: [145, 132], enable: false,
});
text(`${DETAIL_PANEL}/NameLevelText`, "대원을 선택하세요", {
  anchor: "top-center", pos: [0, -148], rect_size: [322, 36], size: 22, bold: true,
});
text(`${DETAIL_PANEL}/StatusText`, "", {
  anchor: "top-center", pos: [0, -188], rect_size: [322, 32], size: 17,
});
text(`${DETAIL_PANEL}/StatsText`, "", {
  anchor: "top-center", pos: [0, -224], rect_size: [322, 54], size: 17, overflow: 2,
});
text(`${DETAIL_PANEL}/EquipmentText`, "", {
  anchor: "top-center", pos: [0, -282], rect_size: [322, 52], size: 18, overflow: 2,
});
button(`${DETAIL_PANEL}/EquipmentChangeButton`, "장비 교체", {
  anchor: "bottom-center", pos: [0, 14], rect_size: [286, 88], font_size: 22,
});

// Right column: rival scouting.
panel(RIVAL_PANEL, { pos: [660, 30], rect_size: [400, 536], image_ruid: R.paper });
text(`${RIVAL_PANEL}/Title`, "다른 탐험대 출전 선수", {
  anchor: "top-left",
  pos: [20, -20],
  rect_size: [160, 40],
  size: 25,
  bold: true,
  alignment: 3,
});
button(`${RIVAL_PANEL}/PrevTeamButton`, "◀", {
  anchor: "top-right",
  pos: [-112, -12],
  rect_size: [88, 88],
  font_size: 22,
});
button(`${RIVAL_PANEL}/NextTeamButton`, "▶", {
  anchor: "top-right",
  pos: [-20, -12],
  rect_size: [88, 88],
  font_size: 22,
});
text(`${RIVAL_PANEL}/TeamNameText`, "상대 팀 정보를 불러오는 중입니다.", {
  anchor: "top-left",
  pos: [20, -118],
  rect_size: [360, 38],
  size: 20,
  bold: true,
  alignment: 3,
});
for (let member = 1; member <= 3; member += 1) {
  text(`${RIVAL_PANEL}/Member${member}`, "", {
    anchor: "top-left",
    pos: [20, -166 - (member - 1) * 48],
    rect_size: [360, 46],
    size: 19,
    alignment: 3,
  });
}
text(`${RIVAL_PANEL}/TeamListText`, "", {
  anchor: "top-left",
  pos: [20, -326],
  rect_size: [360, 190],
  size: 17,
  color: C.muted,
  alignment: 0,
  overflow: 2,
});

button(`${CONTENT}/StartButton`, "이 편성으로 출전", {
  pos: [-620, -300],
  rect_size: [390, 88],
  font_size: 28,
  image_ruid: R.ok,
});
// Auto-progress toggle sits directly beside the dispatch button: checked watches the auto
// simulation, unchecked drives the run node by node. LeagueEntryUILogic owns the [V]/[  ] marker.
button(`${CONTENT}/AutoProgressButton`, "[  ] 자동진행", {
  pos: [-260, -300],
  rect_size: [300, 88],
  font_size: 24,
  image_ruid: R.secondary,
});
button(`${CONTENT}/ClearButton`, "선택 초기화", {
  pos: [18, -300],
  rect_size: [220, 88],
  font_size: 24,
});

// Screen transitions cross-fade this root, including every child renderer.
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
  GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
});

b.write("ui/LeagueEntryUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      HeaderText: "ScreenRoot/Window/HeaderText",
      StateText: "ScreenRoot/Window/StateText",
      BackButton: "ScreenRoot/Window/BackButton",
      InfoText: `${CONTENT}/InfoText`,
      PowerText: `${MY_PANEL}/PowerText`,
      SelectionText: `${MY_PANEL}/SelectionText`,
      DetailAvatar: `${DETAIL_PANEL}/DetailAvatar`,
      DetailNameText: `${DETAIL_PANEL}/NameLevelText`,
      DetailStatusText: `${DETAIL_PANEL}/StatusText`,
      DetailStatsText: `${DETAIL_PANEL}/StatsText`,
      DetailEquipmentText: `${DETAIL_PANEL}/EquipmentText`,
      EquipmentChangeButton: `${DETAIL_PANEL}/EquipmentChangeButton`,
      PrevTeamButton: `${RIVAL_PANEL}/PrevTeamButton`,
      NextTeamButton: `${RIVAL_PANEL}/NextTeamButton`,
      TeamNameText: `${RIVAL_PANEL}/TeamNameText`,
      Member1Text: `${RIVAL_PANEL}/Member1`,
      Member2Text: `${RIVAL_PANEL}/Member2`,
      Member3Text: `${RIVAL_PANEL}/Member3`,
      TeamListText: `${RIVAL_PANEL}/TeamListText`,
      StartButton: `${CONTENT}/StartButton`,
      AutoProgressButton: `${CONTENT}/AutoProgressButton`,
      ClearButton: `${CONTENT}/ClearButton`,
    },
  },
});

console.log(JSON.stringify({
  output: "ui/LeagueEntryUI.ui",
  rosterMode: "RECYCLE",
  candidateColumns: CANDIDATE_COLUMNS,
  entities: b.listEntities().length,
}));
