"use strict";

// Builds ExpeditionProfileUI.ui — the first-play gate where the account names its expedition
// and picks its mark, and the same screen the player reopens later to change either one.
//
// Layout intent: name row on top, a 22-slot mark grid below it (the whole catalog is shown so a
// locked event crest is visible as something to aim for), and the confirm row at the bottom. The
// grid is authored as static slots rather than a runtime clone because this file starts empty and
// has the whole uiEntityMax budget to itself, unlike HeadquartersUI.ui.
const {
  UIBuilder,
} = require("./lib/project_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const ROOT = "ScreenRoot";
const WINDOW = `${ROOT}/Window`;
const GRID = `${WINDOW}/EmblemGrid`;

// Mirrors LeagueEmblemData.csv ROW count, not its enabled count. The catalog currently publishes 13
// of 22 rows (nine crests failed visual review), and the runtime disables the leftover slots. The
// extra slots are deliberate headroom: a disabled row can come back once its art is re-harvested
// from a different animation frame, and that should not require rebuilding this screen.
const SLOT_COUNT = 22;
const COLUMNS = 8;
const SLOT = 92;
const SLOT_GAP = 8;
const FALLBACK_EMBLEM_RUID = "3522ebd2050842f5920575404e4fa180";

const fs = require("node:fs");
const b = fs.existsSync("ui/ExpeditionProfileUI.ui")
  ? UIBuilder.read("ui/ExpeditionProfileUI.ui") : new UIBuilder("ExpeditionProfileUI");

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

// Static labels carry their locale key as the Text value with IsLocalizationKey on, so the engine
// resolves them per language instead of freezing Korean into the .ui. Every key here also has a row
// in LocalizedUIBindingData.csv, which audit_localization enforces.
function localizedText(path, localeKey, options = {}) {
  text(path, localeKey, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { IsLocalizationKey: true });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 28;
  const imageRuid = options.image_ruid || R.button;
  b.button(path, value, {
    rect_size: [260, 88],
    font_size: fontSize,
    image_ruid: imageRuid,
    bg_color: C.white,
    color: C.cream,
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

function localizedButton(path, localeKey, options = {}) {
  button(path, localeKey, options);
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", { IsLocalizationKey: true });
}

// Inner grouping uses empty()/panel(); group() is reserved for the .ui root UIGroup itself.
b.empty(ROOT, { anchor: "stretch", enable: false });

b.panel(WINDOW, {
  anchor: "center",
  pos: [0, 0],
  rect_size: [1000, 880],
  image_ruid: R.panel,
  color: C.white,
  alpha: 1,
});
b.patchComponent(WINDOW, "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 1 },
});

localizedText(`${WINDOW}/Title`, "ui.profile.001", {
  anchor: "top-center",
  pos: [0, -44],
  rect_size: [900, 40],
  size: 32,
  color: C.cream,
  bold: true,
  alignment: 1,
});

// First-setup guidance sits below the status line and above the confirm button.
// Visible only after the server identifies an account awaiting its first setup.
localizedText(`${WINDOW}/Notice`, "ui.profile.002", {
  anchor: "bottom-center",
  pivot: [0.5, 0],
  pos: [0, 136],
  rect_size: [900, 30],
  size: 20,
  color: C.muted,
  alignment: 4,
});

localizedText(`${WINDOW}/NameLabel`, "ui.profile.011", {
  anchor: "top-left",
  pos: [56, -180],
  rect_size: [200, 32],
  size: 24,
  alignment: 0,
});

b.textInput(`${WINDOW}/NameInput`, {
  anchor: "top-left",
  pos: [56, -220],
  rect_size: [520, 64],
  placeholder: "원정대 이름을 입력하세요",
  font_size: 26,
});
b.patchComponent(`${WINDOW}/NameInput`, "MOD.Core.TextGUIRendererComponent", {
  FontColor: { r: 0.16, g: 0.20, b: 0.28, a: 1 },
});
b.patchComponent(`${WINDOW}/NameInput`, "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 1 },
});
b.patchComponent(`${WINDOW}/NameInput`, "MOD.Core.TextGUIRendererInputComponent", {
  PlaceHolderColor: { r: 0.32, g: 0.37, b: 0.44, a: 1 },
});

localizedText(`${WINDOW}/NameHint`, "ui.profile.012", {
  anchor: "top-left",
  pos: [596, -220],
  rect_size: [300, 64],
  size: 20,
  color: C.muted,
  alignment: 3,
});

localizedText(`${WINDOW}/EmblemLabel`, "ui.profile.013", {
  anchor: "top-left",
  pos: [56, -342],
  rect_size: [300, 32],
  size: 24,
  alignment: 0,
});

b.empty(GRID, {
  anchor: "top-left",
  pos: [56, -382],
  rect_size: [COLUMNS * SLOT + (COLUMNS - 1) * SLOT_GAP, 4 * SLOT + 3 * SLOT_GAP],
});

for (let slot = 1; slot <= SLOT_COUNT; slot += 1) {
  const column = (slot - 1) % COLUMNS;
  const row = Math.floor((slot - 1) / COLUMNS);
  // Each slot is one button whose sprite IS the crest, so selecting a mark costs one entity per
  // option instead of a frame plus an icon.
  b.button(`${GRID}/Slot${slot}`, "", {
    anchor: "top-left",
    pos: [column * (SLOT + SLOT_GAP), -row * (SLOT + SLOT_GAP)],
    rect_size: [SLOT, SLOT],
    image_ruid: FALLBACK_EMBLEM_RUID,
    font_size: 1,
  });
  b.patchComponent(`${GRID}/Slot${slot}`, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

const COST = `${WINDOW}/RenameCost`;
b.empty(COST, { anchor: "bottom-left", pos: [56, 228], rect_size: [888, 84], enable: false });
b.sprite(`${COST}/Icon`, { anchor: "left-center", pos: [0, 0], rect_size: [64, 64], image_ruid: "0bc052c88b2d4ed0ae084a994f966747", color: C.white });
localizedText(`${COST}/Name`, "ui.profile.022", { anchor: "top-left", pos: [80, 0], rect_size: [500, 32], size: 24, bold: true });
text(`${COST}/Count`, "", { anchor: "top-right", pos: [0, 0], rect_size: [280, 32], size: 21, alignment: 2 });
localizedText(`${COST}/Description`, "ui.profile.023", { anchor: "bottom-left", pos: [80, 0], rect_size: [804, 42], size: 20 });
b.patch(`${WINDOW}/Notice`, { enable: false });

// Leaves a separate footer line for the first-setup notice (y=136..166; button top is y=128),
// and uses middle-left so the glyphs hug the anchor side rather than the rect's top edge.
text(`${WINDOW}/StatusText`, "", {
  anchor: "bottom-left",
  pos: [56, 180],
  rect_size: [880, 30],
  size: 20,
  color: C.muted,
  alignment: 3,
});

localizedButton(`${WINDOW}/ConfirmButton`, "ui.profile.014", {
  anchor: "bottom-left",
  pos: [56, 40],
  rect_size: [300, 88],
  font_size: 30,
  image_ruid: R.ok,
});
localizedButton(`${WINDOW}/CloseButton`, "ui.profile.015", {
  anchor: "bottom-right",
  pos: [-56, 40],
  rect_size: [220, 88],
  font_size: 26,
});

// Screen transitions cross-fade this root, including every child renderer.
b.upsertComponent("ScreenRoot", "MOD.Core.CanvasGroupComponent", {
  "@type": "MOD.Core.CanvasGroupComponent", Enable: true,
  GroupAlpha: 1, Interactable: true, BlocksRaycasts: true,
});

b.write("ui/ExpeditionProfileUI.ui", {
  lint: true,
  strict: true,
  bind: {
    mlua: "RootDesk/MyDesk/Player/UI/ExpeditionProfileUILogic.mlua",
    props: {
      ScreenRoot: ROOT,
      FirstSetupNotice: `${WINDOW}/Notice`,
      RenameCostRoot: COST,
      RenameTicketIcon: `${COST}/Icon`,
      RenameTicketCountText: `${COST}/Count`,
      NameInput: `${WINDOW}/NameInput`,
      StatusText: `${WINDOW}/StatusText`,
      ConfirmButton: `${WINDOW}/ConfirmButton`,
      CloseButton: `${WINDOW}/CloseButton`,
    },
  },
});

console.log(JSON.stringify({
  output: "ui/ExpeditionProfileUI.ui",
  slots: SLOT_COUNT,
  entities: b.listEntities().length,
}));
