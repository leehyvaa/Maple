"use strict";

// Stage 2: League Standings Full Transition & Rank Shift Animation Screen.
// Displays all 12 teams in their previous ranking slots, counts up their victory points and performance scores,
// then smoothly slides each team row to its new ranking position.
const {
  UIBuilder,
} = require("./lib/project_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const b = new UIBuilder("LeagueStandingsTransitionUI");
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 15,
  GroupType: 1,
});

function text(path, value, options = {}) {
  const size = options.size || 24;
  b.text(path, value, {
    size,
    color: options.color || C.ink,
    bestfit: false,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: options.font_style || 0,
    BestFit: options.bestfit || false,
    MinSize: options.min_size || Math.min(16, size),
    MaxSize: size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function panel(path, options = {}) {
  b.panel(path, {
    image_ruid: options.image_ruid || R.inner,
    color: C.white,
    alpha: 1,
    ...options,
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
    color: imageRuid === R.ok || imageRuid === R.primary ? C.ink : C.cream,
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
b.patch("ScreenRoot", { display_order: 25 });

b.panel("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#000000",
  alpha: 0.6,
  raycast: true,
});
b.patch("ScreenRoot/Dim", { display_order: 0 });

// Modal Window
b.panel("ScreenRoot/Window", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, 0],
  rect_size: [1720, 940],
  image_ruid: R.modal,
});
b.patch("ScreenRoot/Window", { display_order: 1 });

// Header
text("ScreenRoot/Window/HeaderText", "전체 순위 변동", {
  anchor: "top-center",
  pivot: [0.5, 0.5],
  pos: [0, -32],
  rect_size: [480, 44],
  size: 34,
  font_style: 1,
  color: C.ink,
});

text("ScreenRoot/Window/TierSeasonText", "브론즈 리그 · 시즌 1 결산", {
  anchor: "top-center",
  pivot: [0.5, 0.5],
  pos: [0, -70],
  rect_size: [480, 32],
  size: 20,
  color: C.muted,
});

// Standings Card Container (pos Y = 16, height = 710)
panel("ScreenRoot/Window/StandingsPanel", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, 16],
  rect_size: [1620, 710],
  image_ruid: R.paper,
});

// Column Headers (relative to center of StandingsPanel, height = 710, top is at +355)
const HEADER_Y = 325;
text("ScreenRoot/Window/StandingsPanel/HeaderRank", "순위", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [-740, HEADER_Y],
  rect_size: [80, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/StandingsPanel/HeaderTeam", "원정대", {
  anchor: "middle-left",
  pivot: [0, 0.5],
  pos: [210, HEADER_Y],
  rect_size: [280, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/StandingsPanel/HeaderGroup", "경기 구분", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [-80, HEADER_Y],
  rect_size: [110, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/StandingsPanel/HeaderPoints", "승점", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [200, HEADER_Y],
  rect_size: [120, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/StandingsPanel/HeaderPerformance", "탐험 점수", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [500, HEADER_Y],
  rect_size: [140, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/StandingsPanel/HeaderDelta", "순위 변동", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [720, HEADER_Y],
  rect_size: [100, 32],
  size: 18,
  font_style: 1,
  color: C.muted,
});

// 12 Standings Rows
// In StandingsPanel (center at Y=0, top at +355), rows start at Y = +280 down to Y = -292 (spacing = 52)
const ROW_START_Y = 280;
const ROW_SPACING = 52;

for (let i = 1; i <= 12; i++) {
  const rowId = i < 10 ? `Row0${i}` : `Row${i}`;
  const rowPath = `ScreenRoot/Window/StandingsPanel/${rowId}`;
  const posY = ROW_START_Y - (i - 1) * ROW_SPACING;

  panel(rowPath, {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [0, posY],
    rect_size: [1580, 48],
    image_ruid: R.inner,
  });

  // Zone indicator: a solid strip inside the rounded row. A 6px Sliced frame squeezed its
  // 28px borders into a grey bar outside the row, so the strip is Simple and the stay zone hides it.
  sprite(`${rowPath}/ZoneIndicator`, {
    anchor: "middle-left",
    pivot: [0, 0.5],
    pos: [12, 0],
    rect_size: [8, 30],
    image_ruid: "ccf4747dc29848fbb8fe21e2fc32e965",
    sprite_type: 0,
    alpha: 0,
  });

  // Player Highlight Border
  panel(`${rowPath}/PlayerHighlight`, {
    anchor: "stretch",
    image_ruid: R.characterSelected,
    alpha: 1,
    enable: false,
  });

  // Rank Text
  text(`${rowPath}/RankText`, `${i}위`, {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [50, 0],
    rect_size: [90, 34],
    size: 22,
    font_style: 1,
    color: i === 1 ? C.gold : (i <= 3 ? C.ink : C.muted),
  });

  // Emblem
  sprite(`${rowPath}/Emblem`, {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [120, 0],
    rect_size: [38, 38],
    image_ruid: R.select,
  });

  // Team Name
  text(`${rowPath}/TeamNameText`, `원정대 ${i}`, {
    anchor: "middle-left",
    pivot: [0, 0.5],
    pos: [155, 0],
    rect_size: [300, 34],
    size: 20,
    font_style: 1,
    color: C.ink,
  });

  // Match Group Badge (내 경기 / 다른 경기)
  panel(`${rowPath}/MatchGroupBadge`, {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [-80, 0],
    rect_size: [100, 32],
    image_ruid: R.inner,
    color: C.cardNormal,
  });

  text(`${rowPath}/MatchGroupBadge/Text`, "내 경기", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [0, 0],
    rect_size: [90, 24],
    size: 16,
    color: C.muted,
  });

  // Points Text
  text(`${rowPath}/PointsText`, "0P", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [200, 0],
    rect_size: [90, 34],
    size: 22,
    font_style: 1,
    color: C.ink,
  });

  // Points Gain Badge (+10P)
  text(`${rowPath}/PointsGainText`, "+0P", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [290, 0],
    rect_size: [70, 30],
    size: 18,
    font_style: 1,
    color: C.success,
    enable: false,
  });

  // Performance Score Text
  text(`${rowPath}/PerformanceText`, "0", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [500, 0],
    rect_size: [120, 34],
    size: 20,
    color: C.ink,
  });

  // Performance Gain Text (+1200)
  text(`${rowPath}/PerformanceGainText`, "+0", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [610, 0],
    rect_size: [80, 30],
    size: 16,
    font_style: 1,
    color: C.success,
    enable: false,
  });

  // Delta Badge (▲2 / ▼1 / -)
  panel(`${rowPath}/DeltaBadge`, {
    anchor: "middle-right",
    pivot: [0.5, 0.5],
    pos: [-70, 0],
    rect_size: [80, 32],
    image_ruid: R.inner,
    color: "#F0F0F0",
  });

  text(`${rowPath}/DeltaBadge/DeltaText`, "-", {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [0, 0],
    rect_size: [70, 28],
    size: 18,
    font_style: 1,
    color: C.muted,
  });
}

// Bottom Action Button (건너뛰기 / 확인, 88px height)
button("ScreenRoot/Window/ActionButton", "건너뛰기", {
  anchor: "bottom-center",
  pivot: [0.5, 0.5],
  pos: [0, 44],
  rect_size: [280, 88],
  font_size: 22,
  image_ruid: R.ok,
});

// Bottom Status / Subtitle Text
text("ScreenRoot/Window/StatusText", "점수 정산 및 순위 변동 중...", {
  anchor: "bottom-center",
  pivot: [0.5, 0.5],
  pos: [0, 110],
  rect_size: [400, 34],
  size: 18,
  color: C.muted,
});

// Screen transitions cross-fade this root, including every child renderer; the table fades on the playoff swap.
for (const faded of ["ScreenRoot", "ScreenRoot/Window/StandingsPanel"]) {
  b.upsertComponent(faded, "MOD.Core.CanvasGroupComponent", {
    "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
    GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
  });
}

b.write("ui/LeagueStandingsTransitionUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: false,
});

console.log(JSON.stringify({
  output: "ui/LeagueStandingsTransitionUI.ui",
  entities: b.listEntities().length,
}));
