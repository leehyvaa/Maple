"use strict";

// Replaces the product-home member plaza with the expedition league standings panel.
//
// Why this is a focused patch instead of a full build_headquarters_ui.cjs run:
// the tracked ui/HeadquartersUI.ui is the source of truth (canonical_ui_registry.json
// sourceOfTruth = "tracked-ui-plus-idempotent-builders"), and the base builder has
// pre-existing drift against it in the close/settings chrome (88x88 + Icon on disk vs
// the theme lib's 260x88 plate). Running the base builder to land a HOME change would
// therefore regress unrelated chrome. build_headquarters_ui.cjs authors the same league
// layout, so a future canonical run stays consistent; this script is what actually
// applies it today without touching anything else.
const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const HOME = "ScreenRoot/Window/ContentRoot/HOME";
const LEAGUE_ROW_COUNT = 12;

const b = UIBuilder.read("ui/HeadquartersUI.ui");

function text(path, value, options = {}) {
  const size = options.size || 24;
  b.text(path, value, {
    size,
    color: C.ink,
    bestfit: false,
    min_size: options.min_size || Math.min(20, size),
    max_size: options.max_size || size,
    overflow: options.overflow === undefined ? 1 : options.overflow,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: false,
    MinSize: options.min_size || Math.min(20, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 28;
  const imageRuid = options.image_ruid || R.button;
  b.button(path, value, {
    rect_size: [260, 88],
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
    MinSize: 22,
    MaxSize: fontSize,
    Overflow: 1,
  });
}

// The plaza subtree (panel + hint + title + three avatar cards) is removed so the
// twelve standings rows fit inside budgets.uiEntityMax (tools/msw/audit_baseline.json).
if (b.find(`${HOME}/PlazaPanel`)) b.remove(`${HOME}/PlazaPanel`);

b.panel(`${HOME}/LeaguePanel`, {
  pos: [-270, 55],
  rect_size: [1060, 400],
  image_ruid: R.paper,
  color: C.white,
  alpha: 1,
  text: "탐험대 리그 · 리그 정보를 불러오는 중입니다.",
  text_size: 27,
  text_bold: true,
  // R.paper (Base_Info_01) is a dark navy plate. C.ink on it is the unreadable pairing
  // that shipped first; this panel uses cream body text and gold column labels instead.
  text_color: C.cream,
  text_alignment: 0,
});
b.patchComponent(`${HOME}/LeaguePanel`, "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 1 },
});
b.patchComponent(`${HOME}/LeaguePanel`, "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple",
  FontStyle: 1,
  BestFit: false,
  MinSize: 22,
  MaxSize: 27,
  Overflow: 1,
  Padding: { left: 26, right: 26, top: 16, bottom: 0 },
});

// Column order is rank, mark, team, played, points, exploration score. The mark is a real
// sprite, so the row text reserves a blank run where the sprite sits instead of drawing a
// glyph there; ROW_TEXT_MARK_PAD and EMBLEM_X below are the two halves of that one gap and
// have to move together or the columns shear.
const ROW_H = 25;
const ROW_TOP = -88;
const EMBLEM_X = 78;
const EMBLEM_SIZE = 22;
// Authored fallback so the slot is never an invisible entity in the editor; the presenter
// overwrites this per row from the account profile and the season's rival assignment.
const FALLBACK_EMBLEM_RUID = "3522ebd2050842f5920575404e4fa180";

text(
  `${HOME}/LeaguePanel/HeaderText`,
  "순위   마크    탐험대                              경기      승점      탐험 성과",
  {
    anchor: "top-left",
    pos: [26, -58],
    rect_size: [1010, 26],
    size: 19,
    color: C.gold,
    alignment: 0,
  },
);

for (let row = 1; row <= LEAGUE_ROW_COUNT; row += 1) {
  const y = ROW_TOP - (row - 1) * ROW_H;
  text(`${HOME}/LeaguePanel/Row${row}`, "", {
    anchor: "top-left",
    pos: [26, y],
    rect_size: [1010, ROW_H],
    size: 20,
    color: C.cream,
    alignment: 0,
  });
  b.sprite(`${HOME}/LeaguePanel/Row${row}Emblem`, {
    anchor: "top-left",
    // Nudged up 2px so a 22px crest sits centred inside the 25px text row.
    pos: [EMBLEM_X, y - 2],
    rect_size: [EMBLEM_SIZE, EMBLEM_SIZE],
    image_ruid: FALLBACK_EMBLEM_RUID,
    color: C.white,
    alpha: 1,
  });
  b.patchComponent(`${HOME}/LeaguePanel/Row${row}Emblem`, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

button(`${HOME}/LeagueStartButton`, "리그 진행하기", {
  pos: [-460, -195],
  rect_size: [420, 88],
  font_size: 30,
  image_ruid: R.ok,
});
button(`${HOME}/LeagueRechargeButton`, "진행권 충전", {
  pos: [-140, -195],
  rect_size: [200, 88],
  font_size: 24,
  color: C.cream,
});
// The standing entry point back into the identity screen. The first-play gate opens that screen
// once per client session; after that this button is how the promise "changeable at any time" is
// actually reachable. Its caption is a locale key because the presenter never rewrites this label,
// unlike the two buttons above whose text carries live pass counts.
button(`${HOME}/LeagueProfileButton`, "ui.profile.017", {
  pos: [80, -195],
  rect_size: [220, 88],
  font_size: 24,
  color: C.cream,
});
b.patchComponent(`${HOME}/LeagueProfileButton`, "MOD.Core.TextGUIRendererComponent", {
  IsLocalizationKey: true,
});

b.write("ui/HeadquartersUI.ui", {
  lint: true,
  strict: true,
  bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
    props: {
      LeagueSummaryText: `${HOME}/LeaguePanel`,
      LeagueStartButton: `${HOME}/LeagueStartButton`,
      LeagueRechargeButton: `${HOME}/LeagueRechargeButton`,
      LeagueProfileButton: `${HOME}/LeagueProfileButton`,
    },
  },
});

console.log(JSON.stringify({
  output: "ui/HeadquartersUI.ui",
  removed: "HOME/PlazaPanel",
  rows: LEAGUE_ROW_COUNT,
  entities: b.listEntities().length,
}));
