// Canonical builder for ui/SkillMasteryUI.ui (the skill mastery popup). Kept as a script rather
// than one-off builder calls because the popup has five repeated rows that must stay identical.
// The "+" opener that launches this popup is authored by build_expedition_maintenance_ui.cjs,
// since it belongs to that file's entity tree and to its uiEntityMax budget.
const path = require("node:path");
const fs = require("node:fs");
const { UIBuilder } = require(path.join(process.cwd(),
  "tools/msw/builders/lib/project_ui_builder.cjs"));

const MAX_SLOTS = 5;
const ROW_HEIGHT = 74;
const ROW_TOP = 118;

// Regeneration upserts existing paths so UI bindings and author-owned children survive.
const popup = fs.existsSync("ui/SkillMasteryUI.ui")
  ? UIBuilder.read("ui/SkillMasteryUI.ui") : new UIBuilder("SkillMasteryUI", 30, true);

// Full-screen dimmer. raycast:true so a click outside the window cannot reach the tab behind it.
popup.sprite("Backdrop", {
  anchor: "stretch", pos: [0, 0], rect_size: [1920, 1080],
  color: { r: 0, g: 0, b: 0, a: 0.62 }, raycast: true,
});

popup.panel("Window", {
  anchor: "middle-center", pos: [0, 0], rect_size: [920, 660],
  color: { r: 0.09, g: 0.10, b: 0.13, a: 0.98 },
});

popup.text("Window/TitleText", "", {
  size: 34, bold: true, alignment: 4, anchor: "middle-center",
  pos: [0, 278], rect_size: [700, 52],
});
popup.button("Window/CloseButton", "X", {
  anchor: "middle-center", pos: [418, 278], rect_size: [56, 56], font_size: 28,
  bg_color: { r: 0.22, g: 0.10, b: 0.12, a: 1.0 },
});
popup.text("Window/HeadlineText", "", {
  size: 24, alignment: 4, anchor: "middle-center", pos: [0, 232], rect_size: [820, 40],
});
popup.text("Window/StoneBalanceText", "", {
  size: 22, alignment: 4, anchor: "middle-center", pos: [-250, 190], rect_size: [380, 34],
});
popup.text("Window/RefundNoticeText", "", {
  size: 18, alignment: 4, anchor: "middle-center", pos: [0, -246], rect_size: [860, 34],
  color: { r: 0.72, g: 0.74, b: 0.80, a: 1.0 },
});
popup.text("Window/EmptyText", "", {
  size: 24, alignment: 4, anchor: "middle-center", pos: [0, 0], rect_size: [700, 40],
  enable: false,
});

popup.empty("Window/RowContainer", {
  anchor: "middle-center", pos: [0, -10], rect_size: [860, 400],
});

for (let index = 1; index <= MAX_SLOTS; index += 1) {
  const row = `Window/RowContainer/Row${index}`;
  const y = ROW_TOP - (index - 1) * ROW_HEIGHT;
  popup.panel(row, {
    anchor: "middle-center", pos: [0, y], rect_size: [860, 66],
    color: { r: 0.15, g: 0.17, b: 0.22, a: 0.95 },
  });
  popup.text(`${row}/NameText`, "", {
    size: 22, bold: true, alignment: 3, overflow: 2, bestfit: true, min_size: 14, max_size: 22,
    anchor: "middle-center", pos: [-306, 0], rect_size: [220, 44],
  });
  popup.text(`${row}/LevelText`, "", {
    size: 22, alignment: 4, anchor: "middle-center", pos: [-158, 0], rect_size: [92, 44],
  });
  // Bar background plus a left-pivoted fill. The controller resizes the fill's width, which is
  // why the fill is a child of the background rather than a sibling.
  popup.sprite(`${row}/ExpBarBg`, {
    anchor: "middle-center", pos: [30, 0], rect_size: [300, 22],
    color: { r: 0.06, g: 0.07, b: 0.09, a: 1.0 },
  });
  popup.sprite(`${row}/ExpBarBg/ExpBarFill`, {
    anchor: "middle-left", pos: [0, 0], rect_size: [300, 22], pivot: [0, 0.5],
    color: { r: 0.31, g: 0.68, b: 0.54, a: 1.0 },
  });
  popup.text(`${row}/ExpText`, "", {
    size: 17, alignment: 4, anchor: "middle-center", pos: [30, 0], rect_size: [300, 22],
  });
  popup.button(`${row}/MinusButton`, "-", {
    anchor: "middle-center", pos: [226, 0], rect_size: [48, 48], font_size: 28,
    bg_color: { r: 0.24, g: 0.26, b: 0.32, a: 1.0 },
  });
  popup.text(`${row}/SpendText`, "", {
    size: 20, alignment: 4, anchor: "middle-center", pos: [296, 0], rect_size: [92, 44],
  });
  popup.button(`${row}/PlusButton`, "+", {
    anchor: "middle-center", pos: [366, 0], rect_size: [48, 48], font_size: 28,
    bg_color: { r: 0.24, g: 0.26, b: 0.32, a: 1.0 },
  });
}

popup.button("Window/ConfirmButton", "", {
  anchor: "middle-center", pos: [0, -290], rect_size: [280, 70], font_size: 26,
  bg_color: { r: 0.18, g: 0.42, b: 0.34, a: 1.0 },
});
// No controller script entity: SkillMasteryUILogic is a @Logic singleton, so it runs without
// being attached to any entity and only needs the UUID bindings below.

const bind = {
  mlua: "RootDesk/MyDesk/Skill/UI/SkillMasteryUILogic.mlua",
  props: {
    windowPanel: "Window",
    titleText: "Window/TitleText",
    headlineText: "Window/HeadlineText",
    stoneBalanceText: "Window/StoneBalanceText",
    refundNoticeText: "Window/RefundNoticeText",
    emptyText: "Window/EmptyText",
    confirmButton: "Window/ConfirmButton",
    closeButton: "Window/CloseButton",
    rowContainer: "Window/RowContainer",
  },
};
for (let index = 1; index <= MAX_SLOTS; index += 1) {
  const row = `Window/RowContainer/Row${index}`;
  bind.props[`row${index}Panel`] = row;
  bind.props[`row${index}NameText`] = `${row}/NameText`;
  bind.props[`row${index}LevelText`] = `${row}/LevelText`;
  bind.props[`row${index}ExpText`] = `${row}/ExpText`;
  bind.props[`row${index}ExpFill`] = `${row}/ExpBarBg/ExpBarFill`;
  bind.props[`row${index}SpendText`] = `${row}/SpendText`;
  bind.props[`row${index}MinusButton`] = `${row}/MinusButton`;
  bind.props[`row${index}PlusButton`] = `${row}/PlusButton`;
}

// Emit the current authored hub style; the project writer then applies the
// explicit EXP strip policy without changing its left-pivoted width contract.
require("./patch_non_dungeon_blue_sky.cjs").apply(popup);
require("./lib/blue_sky_polish.cjs").polish(popup, "SkillMasteryUI");
popup.write("ui/SkillMasteryUI.ui", { bind });
console.log(JSON.stringify({ output: "ui/SkillMasteryUI.ui", entities: popup.listEntities().length }));
