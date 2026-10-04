"use strict";
// Instant-reward list inset (playtest 2026-10-02: "즉시 보상 아이템 정보 UI가 위에 가려짐"). The recycler's
// Content stretched 30px past the top and bottom of the masked ScrollViewport, and RecycleScrollView places
// the first row at Content's top edge, so the mask clipped the top 30px of row 1. Content now matches the
// viewport height and padding centres the 590px rows in the 620px content with a 12px top gap.
// Usage: node tools/msw/builders/patch_reward_summary_list_inset.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "RewardSummaryUI" + ".ui");
const C = "ScreenRoot/Window/ScrollViewport/Content";
const b = UIBuilder.read(FILE);
const transform = b.getComponent(`/ui/RewardSummaryUI/${C}`, "MOD.Core.UITransformComponent");
const scale = { ...transform.UIScale };
b.patchComponent(C, "MOD.Core.UITransformComponent", {
  OffsetMin: { x: 15, y: 0 }, OffsetMax: { x: -15, y: 0 }, RectSize: { x: 620, y: 340 },
  anchoredPosition: { x: 0, y: 0 }, UIScale: scale,
});
b.patchComponent(C, "script.RecycleScrollView", {
  Padding: { x: 15, y: 12, z: 15, w: 12 },
});
b.write(FILE, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/RewardSummaryUI", content: C }));
