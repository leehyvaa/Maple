"use strict";

// Stage 1: League Match Round Settlement Screen (6-team match outcome).
// Displays the placements, exploration scores, and victory points earned by all 6 teams in the match,
// along with a detailed score breakdown for the player's expedition squad.
const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const b = new UIBuilder("LeagueMatchSettlementUI");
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
    MinSize: options.min_size || Math.min(18, size),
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
text("ScreenRoot/Window/HeaderText", "리그전 탐험 결과", {
  anchor: "top-center",
  pivot: [0.5, 0.5],
  pos: [0, -36],
  rect_size: [480, 44],
  size: 34,
  font_style: 1,
  color: C.ink,
});

text("ScreenRoot/Window/TierRoundText", "브론즈 리그 · 1라운드 결산", {
  anchor: "top-center",
  pivot: [0.5, 0.5],
  pos: [0, -74],
  rect_size: [480, 32],
  size: 20,
  color: C.muted,
});

// Left Panel: 6-Team Match Placements (pos: [-290, 20], size: [1060, 680])
panel("ScreenRoot/Window/MatchPanel", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [-290, 20],
  rect_size: [1060, 680],
  image_ruid: R.paper,
});

// Column Headers (inside MatchPanel, relative to center Y = 0, height = 680, header at Y = +295)
text("ScreenRoot/Window/MatchPanel/HeaderRank", "순위", {
  anchor: "middle-left",
  pivot: [0.5, 0.5],
  pos: [70, 295],
  rect_size: [100, 32],
  size: 20,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/MatchPanel/HeaderTeam", "탐험대", {
  anchor: "middle-left",
  pivot: [0.5, 0.5],
  pos: [320, 295],
  rect_size: [300, 32],
  size: 20,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/MatchPanel/HeaderScore", "탐험 점수", {
  anchor: "middle-left",
  pivot: [0.5, 0.5],
  pos: [700, 295],
  rect_size: [140, 32],
  size: 20,
  font_style: 1,
  color: C.muted,
});

text("ScreenRoot/Window/MatchPanel/HeaderPoints", "획득 승점", {
  anchor: "middle-left",
  pivot: [0.5, 0.5],
  pos: [920, 295],
  rect_size: [120, 32],
  size: 20,
  font_style: 1,
  color: C.muted,
});

// 6 Match Rows: posY = +220, +132, +44, -44, -132, -220
const ROW_START_Y = 220;
const ROW_SPACING = 88;

for (let i = 1; i <= 6; i++) {
  const rowId = `Row0${i}`;
  const rowPath = `ScreenRoot/Window/MatchPanel/${rowId}`;
  const posY = ROW_START_Y - (i - 1) * ROW_SPACING;

  panel(rowPath, {
    anchor: "middle-center",
    pivot: [0.5, 0.5],
    pos: [0, posY],
    rect_size: [1000, 76],
    image_ruid: R.inner,
  });

  // Player highlight border
  panel(`${rowPath}/PlayerHighlight`, {
    anchor: "stretch",
    image_ruid: R.characterSelected,
    alpha: 1,
    enable: false,
  });

  // Rank badge / text
  text(`${rowPath}/RankText`, `${i}위`, {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [70, 0],
    rect_size: [100, 40],
    size: 26,
    font_style: 1,
    color: i === 1 ? C.gold : (i <= 3 ? C.ink : C.muted),
  });

  // Emblem
  sprite(`${rowPath}/Emblem`, {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [160, 0],
    rect_size: [56, 56],
    image_ruid: R.select,
  });

  // Team Name
  text(`${rowPath}/TeamNameText`, `원정대 0${i}`, {
    anchor: "middle-left",
    pivot: [0, 0.5],
    pos: [200, 0],
    rect_size: [300, 40],
    size: 24,
    font_style: 1,
    color: C.ink,
  });

  // Score
  text(`${rowPath}/ScoreText`, "0", {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [700, 0],
    rect_size: [140, 40],
    size: 24,
    color: C.ink,
  });

  // Gained Points
  text(`${rowPath}/GainedPointsText`, "+0P", {
    anchor: "middle-left",
    pivot: [0.5, 0.5],
    pos: [920, 0],
    rect_size: [120, 40],
    size: 26,
    font_style: 1,
    color: C.success,
  });
}

// Right Panel: Player Summary & Score Breakdown (pos: [540, 20], size: [520, 680])
panel("ScreenRoot/Window/PlayerSummary", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [540, 20],
  rect_size: [520, 680],
  image_ruid: R.paper,
});

text("ScreenRoot/Window/PlayerSummary/SummaryTitle", "내 탐험대 성적", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, 295],
  rect_size: [300, 36],
  size: 24,
  font_style: 1,
  color: C.ink,
});

// Large Placement Badge
panel("ScreenRoot/Window/PlayerSummary/PlacementCard", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, 225],
  rect_size: [460, 80],
  image_ruid: R.inner,
});

text("ScreenRoot/Window/PlayerSummary/PlacementCard/PlacementValueText", "1위", {
  anchor: "middle-left",
  pivot: [0.5, 0.5],
  pos: [110, 0],
  rect_size: [120, 44],
  size: 36,
  font_style: 1,
  color: C.gold,
});

text("ScreenRoot/Window/PlayerSummary/PlacementCard/PointsValueText", "승점 +10P", {
  anchor: "middle-right",
  pivot: [0.5, 0.5],
  pos: [-130, 0],
  rect_size: [180, 40],
  size: 28,
  font_style: 1,
  color: C.success,
});

// Score Breakdown Section (center at pos: [0, -65], size: [460, 420])
panel("ScreenRoot/Window/PlayerSummary/BreakdownPanel", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, -65],
  rect_size: [460, 420],
  image_ruid: R.inner,
});

text("ScreenRoot/Window/PlayerSummary/BreakdownPanel/Title", "점수 산출 상세", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, 175],
  rect_size: [300, 32],
  size: 20,
  font_style: 1,
  color: C.muted,
});

const breakdownRows = [
  { id: "Base", label: "기본 점수", y: 130 },
  { id: "Resource", label: "자원 점수", y: 86 },
  { id: "Token", label: "토큰 점수", y: 42 },
  { id: "RivalDefeat", label: "경쟁 탐험대 격파", y: -2 },
  { id: "BossBonus", label: "보스 격파 보너스", y: -46 },
];

for (const row of breakdownRows) {
  text(`ScreenRoot/Window/PlayerSummary/BreakdownPanel/${row.id}Label`, row.label, {
    anchor: "middle-left",
    pivot: [0, 0.5],
    pos: [30, row.y],
    rect_size: [250, 32],
    size: 20,
    color: C.ink,
  });

  text(`ScreenRoot/Window/PlayerSummary/BreakdownPanel/${row.id}Value`, "0", {
    anchor: "middle-right",
    pivot: [1, 0.5],
    pos: [-30, row.y],
    rect_size: [110, 32],
    size: 22,
    font_style: 1,
    color: C.ink,
  });
}

// Total Score Row (Divider + Highlight)
panel("ScreenRoot/Window/PlayerSummary/BreakdownPanel/Divider", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, -90],
  rect_size: [400, 2],
  image_ruid: R.inner,
  color: C.muted,
  alpha: 0.4,
});

text("ScreenRoot/Window/PlayerSummary/BreakdownPanel/TotalLabel", "총 탐험 점수", {
  anchor: "middle-left",
  pivot: [0, 0.5],
  pos: [30, -140],
  rect_size: [250, 34],
  size: 22,
  font_style: 1,
  color: C.ink,
});

text("ScreenRoot/Window/PlayerSummary/BreakdownPanel/TotalValue", "0", {
  anchor: "middle-right",
  pivot: [1, 0.5],
  pos: [-30, -140],
  rect_size: [110, 34],
  size: 26,
  font_style: 1,
  color: C.gold,
});

// Next Button (pos: [0, -415] inside Window, 88px height touch target)
button("ScreenRoot/Window/NextButton", "다음 (전체 순위 확인)", {
  anchor: "middle-center",
  pivot: [0.5, 0.5],
  pos: [0, -415],
  rect_size: [360, 88],
  font_size: 24,
  image_ruid: R.primary,
});

// Screen transitions cross-fade this root, including every child renderer.
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
  GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
});

b.write("ui/LeagueMatchSettlementUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: false,
});

console.log(JSON.stringify({
  output: "ui/LeagueMatchSettlementUI.ui",
  entities: b.listEntities().length,
}));
