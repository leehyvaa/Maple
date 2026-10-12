"use strict";
// Dispatch member card power (2026-10-11): the member step of 탐험하기 shows each member's combat power where the
// ability stars sat (under the name column). ExpeditionDispatchRosterPresenterLogic.ApplyDispatchRosterCard
// fills PowerText and hides AbilityRating; the shared ApplyRosterCard (league entry) and the maintenance gallery
// keep their potential stars. The text starts disabled so a card never shows a stale value before binding.
// Usage: node tools/msw/builders/patch_dispatch_member_card_power.cjs
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const T = "MOD.Core.TextGUIRendererComponent";
const CARD = "ScreenRoot/Window/Content/MembersStep/MemberScroll/ItemTemplate";

function apply(b) {
  const power = `${CARD}/PowerText`;
  if (!b.find(power)) {
    // Same centre as the AbilityRating host (patch_dispatch_member_card_stars.cjs) inside the 296x200 card.
    b.text(power, "", { anchor: "middle-center", pivot: [0.5, 0.5], pos: [64, -36], rect_size: [170, 30],
      size: 20, min_size: 16, max_size: 20, bestfit: true, overflow: 1, alignment: 4, color: "#FFFFFF",
      enable: false });
  }
  b.patchComponent(power, T, { Font: "Maple", FontStyle: 1, RaycastTarget: false });
  return b;
}

module.exports = { apply };
if (require.main === module) {
  apply(UIBuilder.read("ui/ExpeditionDispatchUI.ui")).write("ui/ExpeditionDispatchUI.ui", { lint: true, strict: true });
}
