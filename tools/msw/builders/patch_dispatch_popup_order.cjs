"use strict";
// Dispatch dungeon step draw order (playtest 2026-10-02: "몬스터 hover 정보가 맵 선택에 가림"). The monster
// drop popup was DungeonStep's first child, so the five dungeon (map) buttons and the tier column drew on top
// of it. The popup now draws above every step control and only the shared skill/item card stays above it.
// Usage: node tools/msw/builders/patch_dispatch_popup_order.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { D } = require("./patch_dispatch_choice_touch.cjs");

const FILE = path.join(root, "ui", "ExpeditionDispatchUI" + ".ui");
const b = UIBuilder.read(FILE);
const prefix = `/ui/ExpeditionDispatchUI/${D}/`;
const top = ["DropPopup", "InfoTooltip"];
const rest = b.listEntities().map(e => e.path)
  .filter(p => p.startsWith(prefix) && !p.slice(prefix.length).includes("/"))
  .map(p => p.slice(prefix.length)).filter(n => !top.includes(n))
  .sort((x, y) => b._entityJson(b.find(`${D}/${x}`)).displayOrder - b._entityJson(b.find(`${D}/${y}`)).displayOrder);
[...rest, ...top].forEach((name, i) => b.patch(`${D}/${name}`, { display_order: i }));

// The drop list kept the flat 20px grey default scrollbar; use the thin warehouse/engraving style.
b.patchComponent(`${D}/DropPopup/List`, "MOD.Core.ScrollLayoutGroupComponent", {
  ScrollBarThickness: 8, ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 },
  ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.6, a: 0.35 },
});

b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI", order: [...rest, ...top] }));
