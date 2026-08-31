"use strict";

// Expedition league match entry screen: pick three members for the round on the left,
// scout every rival team's season-fixed roster on the right.
//
// The left column draws the same portrait cards the dispatch formation screen uses — an
// AvatarGUIRenderer standing on a shelf with name / meta / state stacked underneath — instead of
// the name-only text rows it used before. Only card slot 1 of each repeated group is authored
// here; LeagueEntryUILogic clones it at runtime so this file stays one card wide.
const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

// One tall row instead of a two-row grid of thumbnails. The window cannot grow upward — past
// y=360 it slides under the PC chat button and friends/menu chrome (ui_lint L012) — so the roster
// budget buys avatar height rather than a second row. The list is sorted available-then-power, so
// page 1 already carries the five strongest fieldable members.
const CANDIDATE_COLUMNS = 5;
const CANDIDATE_ROWS = 1;
const CANDIDATE_PAGE_SIZE = CANDIDATE_COLUMNS * CANDIDATE_ROWS;
const CARD_SIZE = [180, 300];
const CARD_ORIGIN = [24, -226];
const CARD_STRIDE = [188, 0];
const SLOT_SIZE = [300, 100];
const SLOT_ORIGIN = [24, -62];
const SLOT_STRIDE = 316;
const CONTENT = "ScreenRoot/Window/ContentRoot";
const MY_PANEL = `${CONTENT}/MyPanel`;
const RIVAL_PANEL = `${CONTENT}/RivalPanel`;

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
  rect_size: [1760, 880],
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

panel(CONTENT, { pos: [0, -50], rect_size: [1660, 740], image_ruid: R.inner, raycast: true });
b.patch(CONTENT, { display_order: 20 });

text(`${CONTENT}/InfoText`, "리그 정보를 불러오는 중입니다.", {
  anchor: "top-center",
  pos: [0, -26],
  rect_size: [1580, 38],
  size: 24,
  color: C.cream,
});

// Left column: roster picking with portrait cards.
panel(MY_PANEL, { pos: [-330, 30], rect_size: [980, 536], image_ruid: R.paper });
text(`${MY_PANEL}/Title`, "출전 대원 3명 선택", {
  anchor: "top-left",
  pos: [24, -18],
  rect_size: [500, 40],
  size: 26,
  bold: true,
  alignment: 3,
});
text(`${MY_PANEL}/PowerText`, "편성 전투력 0", {
  anchor: "top-right",
  pos: [-24, -18],
  rect_size: [340, 40],
  size: 22,
  color: C.muted,
  alignment: 5,
});

// Selected roster: three portrait slots. Only Slot1 is authored; the logic clones 2 and 3.
const slotPath = `${MY_PANEL}/Slot1`;
button(slotPath, "", {
  anchor: "top-left",
  pos: SLOT_ORIGIN,
  rect_size: SLOT_SIZE,
  font_size: 20,
  image_ruid: R.characterSlot,
});
avatar(`${slotPath}/Avatar`, {
  anchor: "middle-left",
  pos: [12, -2],
  rect_size: [70, 84],
});
text(`${slotPath}/EmptySymbol`, "＋", {
  anchor: "middle-left",
  pos: [12, 0],
  rect_size: [70, 66],
  size: 38,
  bold: true,
  color: C.disabled,
});
text(`${slotPath}/SlotNumber`, "1", {
  anchor: "top-right",
  pos: [-10, -8],
  rect_size: [32, 24],
  size: 17,
  color: C.muted,
});
text(`${slotPath}/Name`, "빈 슬롯", {
  anchor: "top-left",
  pos: [92, -10],
  rect_size: [160, 30],
  size: 22,
  bold: true,
  color: C.cream,
  alignment: 3,
});
text(`${slotPath}/Meta`, "", {
  anchor: "top-left",
  pos: [92, -40],
  rect_size: [160, 26],
  size: 17,
  color: C.white,
  alignment: 3,
});
text(`${slotPath}/Action`, "", {
  anchor: "top-left",
  pos: [92, -66],
  rect_size: [160, 24],
  size: 16,
  color: C.success,
  alignment: 3,
});

text(`${MY_PANEL}/CandidateTitle`, "대원 목록 1/1", {
  anchor: "top-left",
  pos: [24, -172],
  rect_size: [400, 32],
  size: 20,
  color: C.muted,
  alignment: 3,
});
button(`${MY_PANEL}/PrevPageButton`, "◀", {
  anchor: "top-right",
  pos: [-160, -170],
  rect_size: [130, 46],
  font_size: 22,
});
button(`${MY_PANEL}/NextPageButton`, "▶", {
  anchor: "top-right",
  pos: [-24, -170],
  rect_size: [130, 46],
  font_size: 22,
});

// Candidate card slot 1. LeagueEntryUILogic clones it into the 5x2 grid at runtime, so the
// grid geometry lives in both places: CARD_STRIDE here mirrors the clone offsets there.
const cardPath = `${MY_PANEL}/Cand1`;
button(cardPath, "", {
  anchor: "top-left",
  pos: CARD_ORIGIN,
  rect_size: CARD_SIZE,
  font_size: 20,
  image_ruid: R.characterSlot,
});
avatar(`${cardPath}/Avatar`, {
  anchor: "top-center",
  pos: [0, -8],
  rect_size: [150, 196],
});
sprite(`${cardPath}/Platform`, {
  anchor: "top-center",
  pos: [0, -192],
  rect_size: [162, 26],
  image_ruid: R.progressBack,
  alpha: 0.85,
});
text(`${cardPath}/Name`, "", {
  anchor: "top-center",
  pos: [0, -212],
  rect_size: [168, 34],
  size: 23,
  bold: true,
  color: C.cream,
});
text(`${cardPath}/Meta`, "", {
  anchor: "top-center",
  pos: [0, -246],
  rect_size: [168, 26],
  size: 18,
  color: C.white,
});
text(`${cardPath}/State`, "", {
  anchor: "top-center",
  pos: [0, -272],
  rect_size: [168, 24],
  size: 17,
  color: C.success,
});

// Right column: rival scouting.
panel(RIVAL_PANEL, { pos: [500, 30], rect_size: [640, 536], image_ruid: R.paper });
text(`${RIVAL_PANEL}/Title`, "다른 탐험대 출전 선수", {
  anchor: "top-left",
  pos: [20, -20],
  rect_size: [340, 40],
  size: 25,
  bold: true,
  alignment: 3,
});
button(`${RIVAL_PANEL}/PrevTeamButton`, "◀", {
  anchor: "top-right",
  pos: [-150, -20],
  rect_size: [120, 46],
  font_size: 22,
});
button(`${RIVAL_PANEL}/NextTeamButton`, "▶", {
  anchor: "top-right",
  pos: [-24, -20],
  rect_size: [120, 46],
  font_size: 22,
});
text(`${RIVAL_PANEL}/TeamNameText`, "상대 팀 정보를 불러오는 중입니다.", {
  anchor: "top-left",
  pos: [20, -78],
  rect_size: [600, 38],
  size: 22,
  bold: true,
  alignment: 3,
});
for (let member = 1; member <= 3; member += 1) {
  text(`${RIVAL_PANEL}/Member${member}`, "", {
    anchor: "top-left",
    pos: [20, -122 - (member - 1) * 50],
    rect_size: [600, 46],
    size: 21,
    alignment: 3,
  });
}
text(`${RIVAL_PANEL}/TeamListText`, "", {
  anchor: "top-left",
  pos: [20, -278],
  rect_size: [600, 240],
  size: 19,
  color: C.muted,
  alignment: 0,
  overflow: 2,
});

button(`${CONTENT}/StartButton`, "이 편성으로 출전", {
  pos: [-470, -300],
  rect_size: [420, 88],
  font_size: 28,
  image_ruid: R.ok,
});
// Auto-progress toggle sits directly beside the dispatch button: checked watches the auto
// simulation, unchecked drives the run node by node. LeagueEntryUILogic owns the [V]/[  ] marker.
button(`${CONTENT}/AutoProgressButton`, "[  ] 자동진행", {
  pos: [-100, -300],
  rect_size: [320, 88],
  font_size: 24,
  image_ruid: R.secondary,
});
button(`${CONTENT}/ClearButton`, "선택 초기화", {
  pos: [220, -300],
  rect_size: [220, 88],
  font_size: 24,
});

b.write("ui/LeagueEntryUI.ui", {
  lint: true,
  strict: true,
  bind: {
    mlua: "RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      HeaderText: "ScreenRoot/Window/HeaderText",
      StateText: "ScreenRoot/Window/StateText",
      BackButton: "ScreenRoot/Window/BackButton",
      InfoText: `${CONTENT}/InfoText`,
      PowerText: `${MY_PANEL}/PowerText`,
      CandidateTitleText: `${MY_PANEL}/CandidateTitle`,
      PrevPageButton: `${MY_PANEL}/PrevPageButton`,
      NextPageButton: `${MY_PANEL}/NextPageButton`,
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
  candidatePageSize: CANDIDATE_PAGE_SIZE,
  candidateGrid: [CANDIDATE_COLUMNS, CANDIDATE_ROWS],
  cardSize: CARD_SIZE,
  cardOrigin: CARD_ORIGIN,
  cardStride: CARD_STRIDE,
  slotOrigin: SLOT_ORIGIN,
  slotStride: SLOT_STRIDE,
  entities: b.listEntities().length,
}));
