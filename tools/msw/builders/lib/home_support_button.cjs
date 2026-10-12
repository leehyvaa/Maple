"use strict";
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../../..");
const TR = "MOD.Core.UITransformComponent";
const TEXT = "MOD.Core.TextGUIRendererComponent";
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";

function applyHomeSupportButton(b) {
  const button = "ScreenRoot/Window/SupportButton";
  const reference = "ScreenRoot/Window/ContentRoot/HOME/ChampionsButton";
  const current = b.getComponent(button, TR);
  const facility = b.getComponent(reference, TR);
  const manifest = JSON.parse(fs.readFileSync(path.join(root, "Assets/UI/Support/contact-writing.json"), "utf8"));
  if (!current || !facility || !manifest.ruid) throw new Error("Missing support button, facility reference or writing icon");
  b.patch(button, {
    pos: [facility.anchoredPosition.x, current.anchoredPosition.y],
    rect_size: [facility.RectSize.x, facility.RectSize.y],
  });
  b.patchComponent(button, TR, { UIScale: { ...current.UIScale }, Scale: { ...current.Scale } });
  b.patchComponent(button, TEXT, {
    Font: "Maple", Text: "ui.support.title", IsLocalizationKey: true,
    FontSize: 32, FontStyle: 1, BestFit: true, MinSize: 18, MaxSize: 32,
    HorizontalAlignment: 2, VerticalAlignment: 512,
    Padding: { left: 66, right: 4, top: 0, bottom: 0 },
  });
  b.sprite(button + "/ThemeIcon", {
    anchor: "middle-center", pivot: [0.5, 0.5],
    pos: [-facility.RectSize.x / 2 + 38, 0], rect_size: [64, 64],
    image_ruid: manifest.ruid, sprite_type: 0, color: "#FFFFFF", raycast: false,
  });
  b.patchComponent(button + "/ThemeIcon", SPRITE, { PreserveSprite: 1 });
  if (b.find("ScreenRoot/Window/ShowcaseMenuButton")) {
    b.patchComponent("ScreenRoot/Window/ShowcaseMenuButton", TEXT, {
      Text: "ui.home.showcase_menu", IsLocalizationKey: true, AllowAutomaticTranslation: true,
    });
    for (const [name, x] of [["ShowcaseMenuButton", facility.anchoredPosition.x - facility.RectSize.x - 12], ["AdminButton", facility.anchoredPosition.x]]) {
      b.patch("ScreenRoot/Window/" + name, { pos: [x, -155], rect_size: [facility.RectSize.x, facility.RectSize.y] });
    }
    return b;
  }
  // Legacy layout only, before the showcase menu migration.
  const leftFacility = b.getComponent("ScreenRoot/Window/ContentRoot/HOME/AllianceButton", TR);
  const left = leftFacility.anchoredPosition.x - leftFacility.RectSize.x / 2;
  const supportLeft = facility.anchoredPosition.x - facility.RectSize.x / 2;
  const gap = 12;
  const showcaseWidth = (supportLeft - left - gap * 2) / 2;
  ["SkillShowcaseButton", "SoundShowcaseButton"].forEach((name, index) => {
    const p = "ScreenRoot/Window/" + name;
    const t = b.getComponent(p, TR);
    if (!t) return;
    b.patch(p, { pos: [left + showcaseWidth / 2 + index * (showcaseWidth + gap), t.anchoredPosition.y],
      rect_size: [showcaseWidth, t.RectSize.y] });
    b.patchComponent(p, TR, { UIScale: { ...t.UIScale }, Scale: { ...t.Scale } });
  });
  return b;
}

module.exports = { applyHomeSupportButton };
if (require.main === module) {
  const { UIBuilder } = require("./project_ui_builder.cjs");
  const file = path.join(root, "ui/HeadquartersUI.ui");
  const b = UIBuilder.read(file);
  applyHomeSupportButton(b).write(file);
  console.log("Applied fountain-pen support icon and facility button size.");
}
