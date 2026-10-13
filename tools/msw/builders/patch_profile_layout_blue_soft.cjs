"use strict";
// Expedition profile (ExpeditionProfileUI): the content column is 888 wide (x 416..1304 in the
// 1720 window). The 8-column emblem grid (792) is centred in that column instead of hugging its
// left edge, the name field and its length hint fill the column, and the rename-ticket icon moves
// from the row centre (where it covered the ticket name and description) to the row's left edge with
// the ticket text left-aligned beside it; the confirm button and footer guidance are centred in the column.
// The name row sits 40px lower and the mark section 80px lower than the original layout. First-setup
// guidance sits below the status line instead of the title bar; the alternate rename-cost row stays above it.
// Usage: node tools/msw/builders/patch_profile_layout_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionProfileUI" + ".ui");
const W = "ScreenRoot/Window";
const b = UIBuilder.read(FILE);
b.patch(`${W}/NameLabel`, { pos: [416, -180] });
b.patch(`${W}/NameInput`, { pos: [416, -220], rect_size: [600, 64] });
b.patch(`${W}/NameHint`, { pos: [1036, -220], rect_size: [268, 64] });
b.patch(`${W}/EmblemLabel`, { pos: [416, -342] });
b.patch(`${W}/EmblemGrid`, { pos: [416 + (888 - 792) / 2, -382] });
b.patch(`${W}/RenameCost`, { pos: [416, 228] });
b.patch(`${W}/RenameCost/Icon`, { anchor: "middle-left", pivot: [0, 0.5], pos: [6, 0], rect_size: [64, 64] });
// The ticket name and cost line read from the icon; the confirm button and its hint sit centred under the grid.
const T = "MOD.Core.TextGUIRendererComponent";
for (const p of ["RenameCost/Name", "RenameCost/Description"]) b.patchComponent(`${W}/${p}`, T, { HorizontalAlignment: 1 });
b.patch(`${W}/ConfirmButton`, { pos: [416 + (888 - 300) / 2, 40] });
b.patch(`${W}/StatusText`, { pos: [416, 180], rect_size: [888, 30] });
b.patchComponent(`${W}/StatusText`, T, { HorizontalAlignment: 2 });
b.patch(`${W}/Notice`, { anchor: "bottom-center", pivot: [0.5, 0], pos: [0, 136] });
b.patchComponent(`${W}/Notice`, T, { VerticalAlignment: 512 });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionProfileUI" }));
