"use strict";
// League entry (LeagueEntryUI) release layout, 2026-10-06: the rival roster preview panel ("다른 원정대 출전
// 선수") is held back for launch, so the screen becomes the same two-column pick as expedition dispatch:
// the four-column roster grid on the left and the selected-member card on the right, spanning the full content
// width. RivalPanel and its children are kept (disabled) so LeagueEntryUILogic.RivalPreviewEnabled can bring
// the preview back without rebuilding the screen.
// Usage: node tools/msw/builders/patch_league_entry_hide_rival_preview.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "LeagueEntryUI" + ".ui");
const C = "ScreenRoot/Window/ContentRoot", M = `${C}/MyPanel`, D = `${M}/SelectedDetailPanel`;
const SCROLL = `${M}/MemberScroll`;
// MyPanel spans 1660 of the 1740 content width; inner margin 24 on both sides.
const PANEL = [1660, 536], MARGIN = 24, GAP = 24;
// The card skin carries its own transparent margin, so cells sit edge to edge (no recycler Spacing).
// Keep the grid a few units shorter than the viewport: an exact fit makes RecycleScrollView.Refresh divide
// 0 by 0 (content - viewport) and place every cell at NaN.
const CELL = [280, 145], COLUMNS = 4;
const gridWidth = CELL[0] * COLUMNS;
const scrollWidth = gridWidth + 12;
const left = -PANEL[0] / 2 + MARGIN;
const scrollRight = left + scrollWidth;
const detailWidth = PANEL[0] / 2 - MARGIN - (scrollRight + GAP);
const b = UIBuilder.read(FILE);
const top = (p, y, size) => b.patch(p, { anchor: "top-center", pivot: [0.5, 1], pos: [0, y], rect_size: size });

b.patch(`${C}/RivalPanel`, { enable: false });
b.patch(M, { pos: [0, 30], rect_size: PANEL });

// Roster grid: wider cards, three rows of four (4 + 3 x 145 = 439) fit the 442 viewport without scrolling.
b.patch(SCROLL, { pos: [left + scrollWidth / 2, -42], rect_size: [scrollWidth, 442] });
b.patch(`${SCROLL}/ItemTemplate`, { rect_size: CELL });
b.patchComponent(SCROLL, "script.RecycleScrollView", {
  CrossAxisItemCount: COLUMNS, ChildAlignmentType: 1, Padding: { x: 0, y: 4, z: 0, w: 0 } });
// Team power right-aligned to the roster grid's right edge, on the selection-count row.
b.patch(`${M}/PowerText`, { anchor: "top-left", pivot: [1, 0.5], pos: [PANEL[0] / 2 + scrollRight, -54], rect_size: [340, 32] });

// Selected-member card fills the right column; its text rows widen with it.
b.patch(D, { pos: [scrollRight + GAP + detailWidth / 2, -8], rect_size: [detailWidth, 510] });
const textWidth = detailWidth - 36;
top(`${D}/NameLevelText`, -146, [textWidth, 36]);
top(`${D}/StatusText`, -184, [textWidth, 30]);
top(`${D}/StatsText`, -276, [textWidth, 54]);
top(`${D}/EquipmentText`, -330, [textWidth, 64]);
b.patch(`${D}/EquipmentChangeButton`, { rect_size: [320, 88] });

b.write(FILE, { lint: true, strict: true });
b.injectBindings(path.join(root, "RootDesk/MyDesk/League/UI/LeagueEntryUILogic.mlua"), { RivalPanel: `${C}/RivalPanel` });
console.log(JSON.stringify({ output: "ui/LeagueEntryUI", scrollWidth, detailWidth, cell: CELL }));
