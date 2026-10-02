"use strict";
// Expedition profile (ExpeditionProfileUI): the content column is 888 wide (x 416..1304 in the
// 1720 window). The 8-column emblem grid (792) is centred in that column instead of hugging its
// left edge, the name field and its length hint fill the column, and the rename-ticket icon moves
// from the row centre (where it covered the ticket name and description) to the row's left edge with
// the ticket text left-aligned beside it; the confirm button and status line are centred in the column.
// Usage: node tools/msw/builders/patch_profile_layout_blue_soft.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionProfileUI" + ".ui");
const W = "ScreenRoot/Window";
const b = UIBuilder.read(FILE);
b.patch(`${W}/EmblemGrid`, { pos: [416 + (888 - 792) / 2, -302] });
b.patch(`${W}/NameInput`, { pos: [416, -180], rect_size: [600, 64] });
b.patch(`${W}/NameHint`, { pos: [1036, -180], rect_size: [268, 64] });
b.patch(`${W}/RenameCost/Icon`, { anchor: "middle-left", pivot: [0, 0.5], pos: [6, 0], rect_size: [64, 64] });
// The ticket name and cost line read from the icon; the confirm button and its hint sit centred under the grid.
const T = "MOD.Core.TextGUIRendererComponent";
for (const p of ["RenameCost/Name", "RenameCost/Description"]) b.patchComponent(`${W}/${p}`, T, { HorizontalAlignment: 1 });
b.patch(`${W}/ConfirmButton`, { pos: [416 + (888 - 300) / 2, 40] });
b.patch(`${W}/StatusText`, { pos: [416, 136], rect_size: [888, 30] });
b.patchComponent(`${W}/StatusText`, T, { HorizontalAlignment: 2 });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionProfileUI" }));
