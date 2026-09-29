"use strict";

// Shared monster-info tooltip card (Icon / Title / Grade / Level / Divider / Description), the same shape
// and palette as the maintenance SkillTooltip so MonsterInfoTooltipPresenterLogic can fill any copy of it.
// The root is middle-center anchored with a top-left pivot: the presenter positions it at the pointer in
// parent-local coordinates. It never takes raycasts, so it cannot steal the hover it belongs to.
const TOOLTIP_SKIN = "c26a3cc43a2347979a54ad4d35292271";
const ICON_PLACEHOLDER = "4f30579266774c469f4b867cecb74f10";

function authorInfoTooltip(b, path) {
  b.panel(path, {
    anchor: "middle-center", pivot: [0, 1], pos: [0, 0], rect_size: [480, 300],
    image_ruid: TOOLTIP_SKIN, sprite_type: 1, color: { r: 0.035, g: 0.14, b: 0.2, a: 0.91 },
    raycast: false, enable: false,
  });
  b.sprite(`${path}/Icon`, {
    anchor: "top-left", pos: [20, -20], rect_size: [72, 72], image_ruid: ICON_PLACEHOLDER,
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false,
  });
  const line = (name, pos, size, fontSize, color, bold) => b.text(`${path}/${name}`, "", {
    anchor: "top-left", pos, rect_size: size, size: fontSize, color, bold, alignment: 3,
  });
  line("Title", [110, -18], [350, 44], 26, "#FFFFFF", true);
  line("Grade", [110, -62], [350, 30], 20, "#D4EAF4", false);
  line("Level", [110, -94], [350, 30], 20, "#B9DEEF", false);
  b.sprite(`${path}/Divider`, {
    anchor: "top-left", pos: [20, -138], rect_size: [440, 1], image_ruid: TOOLTIP_SKIN,
    sprite_type: 1, color: { r: 0.65, g: 0.81, b: 0.9, a: 0.4 }, raycast: false,
  });
  b.text(`${path}/Description`, "", {
    anchor: "top-left", pos: [22, -158], rect_size: [436, 140], size: 22, color: "#F0F6FA", alignment: 0,
  });
  return b;
}

// One hover target holding a skill icon and the "?" mark of a random skill. A Button (not a touch
// receiver) so the hover works inside scroll views without taking the drag.
function authorSkillSlot(b, path, pos, size) {
  b.button(path, "", {
    anchor: "middle-center", pos, rect_size: [size, size], font_size: 20,
    bg_color: { r: 0.12, g: 0.2, b: 0.35, a: 0.18 },
  });
  b.sprite(`${path}/Icon`, {
    anchor: "middle-center", pos: [0, 0], rect_size: [size - 8, size - 8], image_ruid: ICON_PLACEHOLDER,
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false,
  });
  b.text(`${path}/Mark`, "", {
    anchor: "middle-center", pos: [0, 0], rect_size: [size, size], size: Math.round(size * 0.6),
    color: "#1F3359", bold: true, alignment: 4, enable: false,
  });
  return b;
}

module.exports = { authorInfoTooltip, authorSkillSlot, TOOLTIP_SKIN, ICON_PLACEHOLDER };
