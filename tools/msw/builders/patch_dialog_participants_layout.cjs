"use strict";
// Dialog (DialogUI) participant slots use corner pivots, so their authored (±165,165) offsets put the
// 250px portraits at 165..415: they covered the speaker/body text (x 340) and rose 55 units above the
// 360-tall panel. They now sit in the same 40..290 column as the standing avatar portrait, inside the
// panel and clear of the text block. Transforms only; the shared hub/dungeon skin rows are untouched.
// Usage: node tools/msw/builders/patch_dialog_participants_layout.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "DialogUI" + ".ui");
const P = "ScreenRoot/SafeArea/DialogPanel";
const b = UIBuilder.read(FILE);
b.patch(`${P}/LeftParticipant`, { pos: [40, 40] });
b.patch(`${P}/RightParticipant`, { pos: [-40, 40] });
b.patch(`${P}/Portrait`, { pos: [40, 40] });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/DialogUI" }));
