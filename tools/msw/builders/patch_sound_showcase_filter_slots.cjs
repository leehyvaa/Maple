"use strict";
// 2026-10-15: the effects tab gained an 8th filter (곡괭이 pickaxe audition candidates). Add Sub8 as an exact copy of
// Sub7 (same skin, font and click target) and respace all eight slots inside the list column (x -699..-17), so the
// row never runs into the detail panel. build_sound_showcase.cjs authors the same layout for a full rebuild.
const R = "ScreenRoot/";

function applyEightFilterSlots(b) {
  if (!b.find(R + "Sub8")) {
    b.button(R + "Sub8", "전체", { pos: [0, 140], rect_size: [80, 88] });
    const source = b.find(R + "Sub7").jsonString["@components"] || [];
    for (const component of source) {
      const type = component["@type"];
      if (type === "MOD.Core.UITransformComponent") continue;
      b.upsertComponent(R + "Sub8", type, JSON.parse(JSON.stringify(component)));
    }
  }
  for (let index = 1; index <= 8; index++) {
    b.patch(R + "Sub" + index, { pos: [-659 + (index - 1) * 86, 140], rect_size: [80, 88] });
  }
  return b;
}

module.exports = { applyEightFilterSlots };

if (require.main === module) {
  const { UIBuilder } = require("./lib/project_ui_builder.cjs");
  const b = UIBuilder.read("ui/SoundShowcaseUI.ui");
  applyEightFilterSlots(b).write("ui/SoundShowcaseUI.ui", { lint: true, strict: true });
}
