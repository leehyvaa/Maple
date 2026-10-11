"use strict";
// Dispatch member grid (playtest 2026-10-11): five member cards per row that fill the roster list.
// The card is 178x206 with the portrait on top and the name and combat power stacked underneath. At run time
// UISafeContentLayoutLogic.FitMemberGrid stretches the card width so DISPATCH_MEMBER_GRID_COLUMNS cards fill the
// live list width between the 14-unit side paddings, so the sides never sit empty. Spacing stays 0: the card
// art carries its own transparent rim, which already separates neighbours. The 20-unit top padding keeps
// the first row off the list frame; two rows plus part of the third show in the 460-high viewport.
// ChildAlignmentType 0 (upper-left): a short roster (fewer than five members) starts at the left edge instead of
// being centred in the row.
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
  place(b, CARD, [0, 0], [178, 206]);
  place(b, `${CARD}/Avatar`, [0, 26], [124, 124]);
  place(b, `${CARD}/NameLevelText`, [0, -50], [162, 30]);
  b.patchComponent(`${CARD}/NameLevelText`, T, { FontSize: 22, BestFit: true, MinSize: 16, MaxSize: 22,
    Alignment: 4 });
  place(b, `${CARD}/PowerText`, [0, -78], [162, 26]);
  b.patchComponent(`${CARD}/PowerText`, T, { FontSize: 19, BestFit: true, MinSize: 15, MaxSize: 19,
    Alignment: 4 });
  // League entry and the maintenance gallery keep stars; on this card they share the power row.
  place(b, `${CARD}/AbilityRating`, [0, -78], [116, 20]);
  b.patchComponent(SCROLL, "script.RecycleScrollView", { CrossAxisItemCount: 5,
    Padding: { x: 14, y: 20, z: 14, w: 14 }, ChildAlignmentType: 0 });
  return b;
}

module.exports = { apply };
if (require.main === module) {
  apply(UIBuilder.read(FILE)).write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ExpeditionDispatchUI", card: CARD, size: [178, 206], columns: 5 }));
}
