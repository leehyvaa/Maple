"use strict";
// Dispatch member card stars (playtest 2026-10-02: "캐릭터 별 위치"). The 296x200 card is horizontal (avatar
// left, name right) but the ability stars were centred along the bottom edge, straddling the avatar's feet and
// the gap between the columns. They now sit under the name in the right column. The same placement is kept
// in author_character_ability_stars.cjs so a full re-author does not move them back.
// Usage: node tools/msw/builders/patch_dispatch_member_card_stars.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionDispatchUI" + ".ui");
const R = "ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate/AbilityRating";
const b = UIBuilder.read(FILE);
const transform = b.getComponent(`/ui/ExpeditionDispatchUI/${R}`, "MOD.Core.UITransformComponent");
const scale = { ...transform.UIScale };
b.patch(R, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [64, -36] });
b.patchComponent(R, "MOD.Core.UITransformComponent", { UIScale: scale });
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI", rating: R }));
