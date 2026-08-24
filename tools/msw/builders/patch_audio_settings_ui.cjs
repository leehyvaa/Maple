"use strict";

const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { R } = require("./lib/dungeon_explorers_theme.cjs");

const b = UIBuilder.read("ui/HeadquartersUI.ui");
const settings = "/ui/HeadquartersUI/ScreenRoot/Window/ContentRoot/SETTINGS";

function patchSlider(name, y, label) {
  const root = `${settings}/${name}`;
  if (!b.find(root)) {
    b.empty(`ScreenRoot/Window/ContentRoot/SETTINGS/${name}`, {
      anchor: "center", pos: [0, y], rect_size: [700, 64], display_order: 21,
    });
    b.slider(`ScreenRoot/Window/ContentRoot/SETTINGS/${name}/Slider`, {
      anchor: "center", pos: [55, 0], rect_size: [360, 30], image_ruid: R.progressBack,
      min_val: 0, max_val: 1, value: 1, use_handle: true, display_order: 1,
    });
    b.text(`ScreenRoot/Window/ContentRoot/SETTINGS/${name}/Text`, "100%", {
      anchor: "right-center", pos: [-44, 0], rect_size: [82, 48], font_size: 22,
      color: "#26324A", display_order: 2,
    });
  } else {
    b.patch(root, { pos: [0, y], rect_size: [700, 64] });
	}
	b.patch(`${root}/Slider`, { anchor: "center", pos: [55, 0], rect_size: [360, 30] });
	b.patch(`${root}/Text`, { anchor: "right-center", pos: [-48, 0], rect_size: [82, 48] });
  const labelPath = `${root}/Label`;
  if (!b.find(labelPath)) {
    b.text(`ScreenRoot/Window/ContentRoot/SETTINGS/${name}/Label`, label, {
      anchor: "left-center", pos: [82, 0], rect_size: [150, 48], font_size: 22,
      color: "#26324A", alignment: 3, display_order: 3,
    });
  }
  b.upsertComponent(root, "script.UISlider", {
    UseMultiplier: true, Multiplier: 100, RenderPrecision: 0, RenderPostfixStr: "%",
  });
}

b.patch(`${settings}/LanguageDropdown`, { pos: [0, 145] });
if (b.find(`${settings}/StatLabelSelector`)) b.remove(`${settings}/StatLabelSelector`);
patchSlider("VolumeSlider", -30, "전체 음량");
patchSlider("BGMVolumeSlider", -100, "배경음악");
patchSlider("SFXVolumeSlider", -170, "효과음");
if (b.find(`${settings}/VerboseToggle`)) b.remove(`${settings}/VerboseToggle`);

b.write("ui/HeadquartersUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
    props: {
      BGMVolumeSliderEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/BGMVolumeSlider",
      SFXVolumeSliderEntity: "ScreenRoot/Window/ContentRoot/SETTINGS/SFXVolumeSlider",
    },
  },
});

console.log("audio_settings_ui_patched");
