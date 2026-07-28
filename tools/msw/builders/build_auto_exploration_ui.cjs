const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  inner: "360816ef52c648b788f50821e360e732",
  paper: "c24adedc9faa457daf4e4aae7cd663bb",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};

const C = {
  ink: "#4D2F19",
  muted: "#705437",
  cream: "#FFF1C8",
  danger: "#8A2B24",
  white: "#FFFFFF",
};

const b = new UIBuilder("AutoExplorationUI", 9, true);
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 9,
  GroupType: 1,
});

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
  const fontSize = options.font_size || 27;
  const imageRuid = options.image_ruid || R.button;
  const textColor = options.color || (imageRuid === R.ok ? C.ink : C.cream);
  b.button(path, value, {
    rect_size: [280, 88],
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
    MinSize: 24,
    MaxSize: fontSize,
    Overflow: 1,
  });
}

function panel(path, options = {}) {
  b.panel(path, {
    image_ruid: R.inner,
    color: C.white,
    alpha: 1,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 1 },
  });
}

function closeButton(path) {
  b.button(path, "", {
    anchor: "top-right",
    pos: [-48, -48],
    rect_size: [88, 88],
    image_ruid: R.button,
    bg_color: { r: 1, g: 1, b: 1, a: 0 },
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 1, g: 1, b: 1, a: 0 },
  });
  b.patchComponent(path, "MOD.Core.ButtonComponent", { Transition: 0 });
  b.patch(path, { display_order: 1000 });
  b.sprite(`${path}/Icon`, {
    rect_size: [48, 48],
    image_ruid: R.close,
    color: C.white,
    alpha: 1,
    raycast: false,
  });
  b.patch(`${path}/Icon`, { display_order: 1001 });
}

// Automatic exploration is entered from Dungeon Exploration. Keep the legacy
// bound opener for compatibility, but do not expose a duplicate standalone menu.
button("OpenButton", "자동 탐험", {
  anchor: "bottom-left",
  pos: [510, 235],
  rect_size: [280, 92],
  image_ruid: R.ok,
  enable: false,
});

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#000000",
  alpha: 0.38,
  raycast: true,
});
b.patch("ScreenRoot/Dim", { display_order: 0 });
panel("ScreenRoot/Window", {
  rect_size: [1320, 840],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

text("ScreenRoot/Window/Title", "자동 탐험 파견", {
  anchor: "top-left",
  pos: [80, -48],
  rect_size: [760, 70],
  size: 42,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");

panel("ScreenRoot/Window/DispatchPanel", {
  pos: [0, -20],
  rect_size: [1140, 620],
  image_ruid: R.inner,
  raycast: true,
});
text("ScreenRoot/Window/DispatchPanel/Guide", "소대의 행동 지침을 선택하세요", {
  anchor: "top-center",
  pos: [0, -30],
  rect_size: [940, 58],
  size: 33,
  bold: true,
  color: C.cream,
});
text(
  "ScreenRoot/Window/DispatchPanel/Overview",
  "선택한 소대는 지침에 따라 자동으로 탐험하며, 남은 시간은 소대 현황에서 확인할 수 있습니다.",
  {
    anchor: "top-center",
    pos: [0, -96],
    rect_size: [980, 48],
    size: 24,
    color: C.cream,
  },
);
button("ScreenRoot/Window/DispatchPanel/SafeButton", "안전 우선", {
  pos: [-270, 90],
  rect_size: [480, 96],
  image_ruid: R.ok,
});
button("ScreenRoot/Window/DispatchPanel/FastButton", "신속 돌파", {
  pos: [270, 90],
  rect_size: [480, 96],
});
button("ScreenRoot/Window/DispatchPanel/TreasureButton", "보물 탐색", {
  pos: [-270, -20],
  rect_size: [480, 96],
});
button("ScreenRoot/Window/DispatchPanel/BossButton", "보스 공략", {
  pos: [270, -20],
  rect_size: [480, 96],
});
text("ScreenRoot/Window/DispatchPanel/DirectiveText", "선택 지침: 안전 우선", {
  pos: [0, -120],
  rect_size: [900, 56],
  size: 28,
  bold: true,
  color: C.cream,
});
button("ScreenRoot/Window/DispatchPanel/DispatchButton", "파견 시작", {
  anchor: "bottom-center",
  pos: [0, 22],
  rect_size: [360, 96],
  font_size: 29,
  image_ruid: R.ok,
});

panel("ScreenRoot/Window/WaitingPanel", {
  pos: [0, -20],
  rect_size: [1140, 620],
  image_ruid: R.paper,
  raycast: true,
  enable: false,
});
text("ScreenRoot/Window/WaitingPanel/WaitingText", "파견 상태 확인 중...", {
  anchor: "top-center",
  pos: [0, -48],
  rect_size: [980, 180],
  size: 34,
  bold: true,
  color: C.ink,
  overflow: 2,
});
text(
  "ScreenRoot/Window/WaitingPanel/Hint",
  "다른 메뉴를 이용해도 자동 탐험은 계속 진행됩니다.",
  {
    pos: [0, 35],
    rect_size: [920, 48],
    size: 25,
    color: C.muted,
  },
);
button("ScreenRoot/Window/WaitingPanel/RefreshButton", "상태 새로고침", {
  pos: [-190, -65],
  rect_size: [340, 92],
});
button("ScreenRoot/Window/WaitingPanel/ClaimButton", "탐험 결과 받기", {
  pos: [190, -65],
  rect_size: [340, 92],
  image_ruid: R.ok,
});
text(
  "ScreenRoot/Window/WaitingPanel/CancelHint",
  "취소하면 탐험을 시작하지 않은 상태로 돌아갑니다.",
  {
    anchor: "bottom-center",
    pos: [0, 128],
    rect_size: [920, 42],
    size: 24,
    color: C.danger,
  },
);
button("ScreenRoot/Window/WaitingPanel/CancelButton", "자동 탐험 취소", {
  anchor: "bottom-center",
  pos: [0, 24],
  rect_size: [340, 92],
  font_size: 27,
  color: C.cream,
});

panel("ScreenRoot/Window/CompletePanel", {
  pos: [0, -20],
  rect_size: [1140, 620],
  image_ruid: R.inner,
  raycast: true,
  enable: false,
});
text("ScreenRoot/Window/CompletePanel/CompleteText", "자동 탐험 정산 완료", {
  anchor: "top-center",
  pos: [0, -68],
  rect_size: [980, 280],
  size: 34,
  bold: true,
  color: C.cream,
  overflow: 2,
});
button("ScreenRoot/Window/CompletePanel/ReturnButton", "소대 현황으로", {
  anchor: "bottom-center",
  pos: [0, 70],
  rect_size: [360, 96],
  font_size: 29,
  image_ruid: R.ok,
});

panel("ScreenRoot/Window/ReplayPanel", {
  pos: [0, -20],
  rect_size: [1140, 620],
  image_ruid: R.inner,
  raycast: true,
  enable: false,
});
text("ScreenRoot/Window/ReplayPanel/ReplayText", "자동 탐험 재생 준비 중", {
  anchor: "top-left",
  pos: [60, -55],
  rect_size: [1020, 310],
  size: 27,
  color: C.cream,
  alignment: 3,
  overflow: 2,
});
button("ScreenRoot/Window/ReplayPanel/ReplayNextButton", "다음 행동", {
  anchor: "bottom-center",
  pos: [-130, 25],
  rect_size: [220, 92],
});
button("ScreenRoot/Window/ReplayPanel/ReplaySkipButton", "재생 완료", {
  anchor: "bottom-center",
  pos: [130, 25],
  rect_size: [220, 92],
  image_ruid: R.ok,
});
button("ScreenRoot/Window/ReplayPanel/ReplaySpeed1Button", "1배", {
  anchor: "bottom-center",
  pos: [-145, 130],
  rect_size: [130, 92],
  font_size: 25,
});
button("ScreenRoot/Window/ReplayPanel/ReplaySpeed2Button", "2배", {
  anchor: "bottom-center",
  pos: [0, 130],
  rect_size: [130, 92],
  font_size: 25,
});
button("ScreenRoot/Window/ReplayPanel/ReplaySpeed4Button", "4배", {
  anchor: "bottom-center",
  pos: [145, 130],
  rect_size: [130, 92],
  font_size: 25,
});

b.write("ui/AutoExplorationUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Exploration/Auto/AutoExplorationUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      DispatchPanel: "ScreenRoot/Window/DispatchPanel",
      WaitingPanel: "ScreenRoot/Window/WaitingPanel",
      CompletePanel: "ScreenRoot/Window/CompletePanel",
      ReplayPanel: "ScreenRoot/Window/ReplayPanel",
      OpenButton: "OpenButton",
      CloseButton: "ScreenRoot/Window/CloseButton",
      SafeButton: "ScreenRoot/Window/DispatchPanel/SafeButton",
      FastButton: "ScreenRoot/Window/DispatchPanel/FastButton",
      TreasureButton: "ScreenRoot/Window/DispatchPanel/TreasureButton",
      BossButton: "ScreenRoot/Window/DispatchPanel/BossButton",
      DispatchButton: "ScreenRoot/Window/DispatchPanel/DispatchButton",
      RefreshButton: "ScreenRoot/Window/WaitingPanel/RefreshButton",
      ClaimButton: "ScreenRoot/Window/WaitingPanel/ClaimButton",
      CancelButton: "ScreenRoot/Window/WaitingPanel/CancelButton",
      ReturnButton: "ScreenRoot/Window/CompletePanel/ReturnButton",
      ReplayNextButton: "ScreenRoot/Window/ReplayPanel/ReplayNextButton",
      ReplaySkipButton: "ScreenRoot/Window/ReplayPanel/ReplaySkipButton",
      ReplaySpeed1Button: "ScreenRoot/Window/ReplayPanel/ReplaySpeed1Button",
      ReplaySpeed2Button: "ScreenRoot/Window/ReplayPanel/ReplaySpeed2Button",
      ReplaySpeed4Button: "ScreenRoot/Window/ReplayPanel/ReplaySpeed4Button",
      DirectiveText: "ScreenRoot/Window/DispatchPanel/DirectiveText",
      WaitingText: "ScreenRoot/Window/WaitingPanel/WaitingText",
      CompleteText: "ScreenRoot/Window/CompletePanel/CompleteText",
      ReplayText: "ScreenRoot/Window/ReplayPanel/ReplayText",
    },
  },
});

console.log(
  JSON.stringify({
    output: "ui/AutoExplorationUI.ui",
    entities: b.listEntities().length,
  }),
);
