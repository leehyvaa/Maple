"use strict";

// Expedition league match entry screen: pick three members for the round on the left,
// scout every rival team's season-fixed roster on the right.
const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const CANDIDATE_PAGE_SIZE = 8;
const CONTENT = "ScreenRoot/Window/ContentRoot";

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
panel("ScreenRoot/Window", {
  pos: [0, -140],
  rect_size: [1720, 800],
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

panel(CONTENT, { pos: [0, -35], rect_size: [1600, 680], image_ruid: R.inner, raycast: true });
b.patch(CONTENT, { display_order: 20 });

text(`${CONTENT}/InfoText`, "리그 정보를 불러오는 중입니다.", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [1520, 40],
  size: 24,
  color: C.cream,
});

// Left column: roster picking.
panel(`${CONTENT}/MyPanel`, { pos: [-390, 0], rect_size: [780, 520], image_ruid: R.paper });
text(`${CONTENT}/MyPanel/Title`, "출전 대원 3명 선택", {
  anchor: "top-left",
  pos: [24, -22],
  rect_size: [420, 40],
  size: 26,
  bold: true,
  alignment: 3,
});
text(`${CONTENT}/MyPanel/PowerText`, "편성 전투력 0", {
  anchor: "top-right",
  pos: [-24, -22],
  rect_size: [300, 40],
  size: 22,
  color: C.muted,
  alignment: 5,
});
for (let slot = 1; slot <= 3; slot += 1) {
  button(`${CONTENT}/MyPanel/Slot${slot}`, "빈 슬롯", {
    anchor: "top-left",
    pos: [24 + (slot - 1) * 250, -78],
    rect_size: [240, 88],
    font_size: 22,
    image_ruid: R.ok,
  });
}
text(`${CONTENT}/MyPanel/CandidateTitle`, "대원 목록 1/1", {
  anchor: "top-left",
  pos: [24, -182],
  rect_size: [380, 34],
  size: 20,
  color: C.muted,
  alignment: 3,
});
button(`${CONTENT}/MyPanel/PrevPageButton`, "◀", {
  anchor: "top-right",
  pos: [-190, -180],
  rect_size: [150, 50],
  font_size: 22,
});
button(`${CONTENT}/MyPanel/NextPageButton`, "▶", {
  anchor: "top-right",
  pos: [-24, -180],
  rect_size: [150, 50],
  font_size: 22,
});
for (let card = 1; card <= CANDIDATE_PAGE_SIZE; card += 1) {
  const column = (card - 1) % 2;
  const row = Math.floor((card - 1) / 2);
  button(`${CONTENT}/MyPanel/Cand${card}`, "-", {
    anchor: "top-left",
    pos: [24 + column * 380, -232 - row * 68],
    rect_size: [370, 60],
    font_size: 20,
  });
}

// Right column: rival scouting.
panel(`${CONTENT}/RivalPanel`, { pos: [390, 0], rect_size: [780, 520], image_ruid: R.paper });
text(`${CONTENT}/RivalPanel/Title`, "다른 탐험대 출전 선수", {
  anchor: "top-left",
  pos: [24, -22],
  rect_size: [420, 40],
  size: 26,
  bold: true,
  alignment: 3,
});
button(`${CONTENT}/RivalPanel/PrevTeamButton`, "◀", {
  anchor: "top-right",
  pos: [-190, -24],
  rect_size: [150, 50],
  font_size: 22,
});
button(`${CONTENT}/RivalPanel/NextTeamButton`, "▶", {
  anchor: "top-right",
  pos: [-24, -24],
  rect_size: [150, 50],
  font_size: 22,
});
text(`${CONTENT}/RivalPanel/TeamNameText`, "상대 팀 정보를 불러오는 중입니다.", {
  anchor: "top-left",
  pos: [24, -84],
  rect_size: [730, 40],
  size: 23,
  bold: true,
  alignment: 3,
});
for (let member = 1; member <= 3; member += 1) {
  text(`${CONTENT}/RivalPanel/Member${member}`, "", {
    anchor: "top-left",
    pos: [24, -132 - (member - 1) * 52],
    rect_size: [730, 48],
    size: 21,
    alignment: 3,
  });
}
text(`${CONTENT}/RivalPanel/TeamListText`, "", {
  anchor: "top-left",
  pos: [24, -300],
  rect_size: [730, 200],
  size: 19,
  color: C.muted,
  alignment: 0,
  overflow: 2,
});

button(`${CONTENT}/StartButton`, "이 편성으로 출전", {
  pos: [-390, -292],
  rect_size: [420, 80],
  font_size: 28,
  image_ruid: R.ok,
});
button(`${CONTENT}/ClearButton`, "선택 초기화", {
  pos: [-60, -292],
  rect_size: [220, 80],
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
      PowerText: `${CONTENT}/MyPanel/PowerText`,
      CandidateTitleText: `${CONTENT}/MyPanel/CandidateTitle`,
      Slot1Button: `${CONTENT}/MyPanel/Slot1`,
      Slot2Button: `${CONTENT}/MyPanel/Slot2`,
      Slot3Button: `${CONTENT}/MyPanel/Slot3`,
      PrevPageButton: `${CONTENT}/MyPanel/PrevPageButton`,
      NextPageButton: `${CONTENT}/MyPanel/NextPageButton`,
      PrevTeamButton: `${CONTENT}/RivalPanel/PrevTeamButton`,
      NextTeamButton: `${CONTENT}/RivalPanel/NextTeamButton`,
      TeamNameText: `${CONTENT}/RivalPanel/TeamNameText`,
      Member1Text: `${CONTENT}/RivalPanel/Member1`,
      Member2Text: `${CONTENT}/RivalPanel/Member2`,
      Member3Text: `${CONTENT}/RivalPanel/Member3`,
      TeamListText: `${CONTENT}/RivalPanel/TeamListText`,
      StartButton: `${CONTENT}/StartButton`,
      ClearButton: `${CONTENT}/ClearButton`,
    },
  },
});

console.log(JSON.stringify({
  output: "ui/LeagueEntryUI.ui",
  candidateSlots: CANDIDATE_PAGE_SIZE,
  entities: b.listEntities().length,
}));
