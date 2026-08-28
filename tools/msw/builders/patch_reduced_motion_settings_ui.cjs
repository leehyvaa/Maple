"use strict";

const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const b = UIBuilder.read("ui/HeadquartersUI.ui");
const settings = "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/SETTINGS";
const buttonPath = "ScreenRoot/Window/ContentRoot/SETTINGS/ReducedMotionButton";

if (!b.find(`${settings}/ReducedMotionButton`)) {
  b.button(buttonPath, "감소 모션: 끔", {
    anchor: "center",
    pos: [0, -240],
    rect_size: [700, 88],
    font_size: 24,
    image_ruid: R.button,
    bg_color: C.white,
    color: C.ink,
    display_order: 22,
  });
} else {
  b.patch(buttonPath, { pos: [0, -240], rect_size: [700, 88] });
}

b.patchComponent(buttonPath, "MOD.Core.ButtonComponent", { Transition: 1 });
b.patchComponent(buttonPath, "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 1 },
});
b.patchComponent(buttonPath, "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple",
  FontStyle: 1,
  BestFit: true,
  MinSize: 22,
  MaxSize: 24,
  Overflow: 1,
  IsLocalizationKey: false,
});

b.write("ui/HeadquartersUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
    props: {
      ReducedMotionButton: "ScreenRoot/Window/ContentRoot/SETTINGS/ReducedMotionButton",
    },
  },
});

console.log("reduced_motion_settings_ui_patched");
