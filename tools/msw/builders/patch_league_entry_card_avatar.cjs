"use strict";
// League entry roster card avatar fit (2026-10-03 UI pass). The 185x140 card drew the avatar at native size,
// so hats overflowed the card top and the feet sat under the name line. The avatar is scaled to 0.74 and
// dropped 8 units so the whole character stays inside the card above NameLevelText.
// Usage: node tools/msw/builders/patch_league_entry_card_avatar.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "LeagueEntryUI" + ".ui");
const A = "ScreenRoot/Window/ContentRoot/MyPanel/MemberScroll/ItemTemplate/Avatar";
const b = UIBuilder.read(FILE);
b.patch(A, { anchor: "top-center", pivot: [0.5, 1], pos: [0, -8], rect_size: [108, 100] });
// Maker loads the serialized Scale; UIScale alone is ignored at runtime, so both carry the factor.
b.patchComponent(A, "MOD.Core.UITransformComponent", { UIScale: { x: 0.74, y: 0.74, z: 1 }, Scale: { x: 0.74, y: 0.74, z: 1 } });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/LeagueEntryUI", avatarScale: 0.74 }));
