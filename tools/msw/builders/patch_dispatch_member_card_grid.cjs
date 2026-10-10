"use strict";
// Dispatch member grid (playtest 2026-10-11): four member cards per row inside the 944-wide roster column.
// The horizontal 296x200 card (avatar left, name/power right) fitted only three; the card is now 232x222 with
// the portrait on top and the name and combat power stacked underneath. Two rows plus 8 top/bottom padding fill
// the 460-high viewport, so the cards no longer touch the list frame.
// UISafeContentLayoutLogic recomputes the column count from the live width (capped at 4) and never resizes cells.
// Usage: node tools/msw/builders/patch_dispatch_member_card_grid.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ExpeditionDispatchUI" + ".ui");
const SCROLL = "ScreenRoot/Window/Content/MembersStep/MemberScroll";
const CARD = `${SCROLL}/ItemTemplate`;
const T = "MOD.Core.TextGUIRendererComponent";
const X = "MOD.Core.UITransformComponent";

function keptScale(b, rel) {
  // patch() rebuilds the transform; Maker loads the serialized Scale, so both scale fields are restored.
  const transform = b.getComponent(`/ui/ExpeditionDispatchUI/${rel}`, X);
  const kept = { UIScale: { ...transform.UIScale } };
  if (transform.Scale != null) kept.Scale = { ...transform.Scale };
  return kept;
}

function place(b, rel, pos, size) {
  const kept = keptScale(b, rel);
  b.patch(rel, { anchor: "middle-center", pivot: [0.5, 0.5], pos, rect_size: size });
  b.patchComponent(rel, X, kept);
}

function apply(b) {
  place(b, CARD, [0, 0], [232, 222]);
  place(b, `${CARD}/Avatar`, [0, 24], [124, 124]);
  place(b, `${CARD}/NameLevelText`, [0, -56], [212, 30]);
  b.patchComponent(`${CARD}/NameLevelText`, T, { FontSize: 22, BestFit: true, MinSize: 16, MaxSize: 22,
    Alignment: 4 });
  place(b, `${CARD}/PowerText`, [0, -86], [212, 26]);
  b.patchComponent(`${CARD}/PowerText`, T, { FontSize: 19, BestFit: true, MinSize: 15, MaxSize: 19,
    Alignment: 4 });
  // League entry and the maintenance gallery keep stars; on this card they share the power row.
  place(b, `${CARD}/AbilityRating`, [0, -86], [116, 20]);
  b.patchComponent(SCROLL, "script.RecycleScrollView", { CrossAxisItemCount: 4, Padding: { x: 0, y: 8, z: 0, w: 8 } });
  return b;
}

module.exports = { apply };
if (require.main === module) {
  apply(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI", card: CARD, size: [232, 222], columns: 4 }));
}
