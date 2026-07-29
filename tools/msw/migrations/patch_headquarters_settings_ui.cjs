const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  menu: "f01d920b688a4937bb597e7b897d5740",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
  inner: "360816ef52c648b788f50821e360e732",
};

const C = {
  ink: "#4D2F19",
  muted: "#705437",
  cream: "#FFF1C8",
  white: "#FFFFFF",
};

const b = UIBuilder.read("ui/HeadquartersUI.ui");

function text(path, value, options = {}) {
  const size = options.size || 26;
  b.text(path, value, {
    size,
    color: C.ink,
    bestfit: true,
    min_size: Math.min(24, size),
    max_size: size,
    overflow: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.bestfit !== false,
    MinSize: options.min_size || Math.min(24, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 28;
  const imageRuid = options.image_ruid || R.button;
  const textColor = options.color || (imageRuid === R.ok ? C.ink : C.cream);
  b.button(path, value, {
    rect_size: [260, 88],
    font_size: fontSize,
    image_ruid: imageRuid,
    bg_color: C.white,
    color: textColor,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: Math.min(22, fontSize),
    MaxSize: fontSize,
  });
}

// Hide decorative class/role badges on the home plaza cards.
["Guardian", "Scout", "Mage"].forEach((key) => {
  const badge = `ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/RoleBadge`;
  const role = `ScreenRoot/Window/ContentRoot/HOME/PlazaPanel/${key}Card/Role`;
  if (b.find(badge)) b.patch(badge, { enable: false });
  if (b.find(role)) b.patch(role, { enable: false });
});

button("ScreenRoot/Window/ContentRoot/HOME/SettingsButton", "설정", {
  pos: [700, 288],
  rect_size: [180, 88],
  font_size: 26,
  image_ruid: R.ok,
});

b.empty("ScreenRoot/Window/ContentRoot/SETTINGS", {
  pos: [0, 0],
  rect_size: [1600, 760],
  enable: false,
});
b.patch("ScreenRoot/Window/ContentRoot/SETTINGS", { display_order: 40 });

text("ScreenRoot/Window/ContentRoot/SETTINGS/Title", "설정", {
  pos: [0, 280],
  rect_size: [600, 56],
  size: 36,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 2,
  alignment: 4,
});

b.panel("ScreenRoot/Window/ContentRoot/SETTINGS/Panel", {
  pos: [0, 20],
  rect_size: [980, 420],
  image_ruid: R.menu,
});

text("ScreenRoot/Window/ContentRoot/SETTINGS/Body",
  "스탯 표기 언어를 바꿀 수 있습니다.\n한국어(힘) / 영어(STR)", {
  pos: [0, 80],
  rect_size: [860, 120],
  size: 28,
  color: C.cream,
  alignment: 4,
});

button("ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelToggleButton", "스탯 표기: 한국어", {
  pos: [0, -40],
  rect_size: [520, 96],
  font_size: 28,
  image_ruid: R.ok,
});

button("ScreenRoot/Window/ContentRoot/SETTINGS/BackHomeButton", "돌아가기", {
  pos: [0, -160],
  rect_size: [320, 88],
  font_size: 28,
  image_ruid: R.button,
});

b.write("ui/HeadquartersUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
    mlua: "RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua",
    props: {
      SettingsButton: "ScreenRoot/Window/ContentRoot/HOME/SettingsButton",
      StatLabelToggleButton: "ScreenRoot/Window/ContentRoot/SETTINGS/StatLabelToggleButton",
      SettingsBodyText: "ScreenRoot/Window/ContentRoot/SETTINGS/Body",
      SettingsBackButton: "ScreenRoot/Window/ContentRoot/SETTINGS/BackHomeButton",
    },
  },
});

console.log("settings_ui_patched");
