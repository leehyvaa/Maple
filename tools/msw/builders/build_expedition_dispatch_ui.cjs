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
  success: "#DDF4D2",
  white: "#FFFFFF",
};

const b = new UIBuilder("ExpeditionDispatchUI", 4, true);
b.patchComponent("/", "MOD.Core.UIGroupComponent", {
  DefaultShow: true,
  GroupOrder: 4,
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
    pos: [-160, -48],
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
  pos: [0, -90],
  rect_size: [1640, 900],
  image_ruid: R.panel,
  raycast: true,
});
b.patch("ScreenRoot/Window", { display_order: 10 });

text("ScreenRoot/Window/Title", "던전 탐험하기", {
  anchor: "top-left",
  pos: [160, -48],
  rect_size: [720, 70],
  size: 42,
  bold: true,
  color: C.cream,
  outline: true,
  outline_color: C.ink,
  outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
text("ScreenRoot/Window/StepText", "1 / 3  소대 현황", {
  anchor: "top-right",
  pos: [-300, -52],
  rect_size: [420, 56],
  size: 27,
  bold: true,
  color: C.success,
});
b.patch("ScreenRoot/Window/StepText", { display_order: 900 });
closeButton("ScreenRoot/Window/CloseButton");

panel("ScreenRoot/Window/Content", {
  pos: [0, -25],
  rect_size: [1460, 650],
  image_ruid: R.inner,
  raycast: true,
});
b.patch("ScreenRoot/Window/Content", { display_order: 20 });
text("ScreenRoot/Window/Content/DetailText", "소대 현황을 불러오는 중입니다.", {
  anchor: "bottom-center",
  pos: [0, 22],
  rect_size: [1260, 54],
  size: 24,
  color: C.cream,
  overflow: 1,
});
b.patch("ScreenRoot/Window/Content/DetailText", { display_order: 800 });
text("ScreenRoot/Window/StatusText", "서버 연결 중", {
  anchor: "bottom-left",
  pos: [120, 45],
  rect_size: [900, 44],
  size: 24,
  color: C.cream,
  alignment: 3,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 900 });
button("ScreenRoot/Window/BackButton", "이전 단계", {
  anchor: "bottom-right",
  pos: [-120, 45],
  rect_size: [240, 88],
  enable: false,
});
b.patch("ScreenRoot/Window/BackButton", { display_order: 900 });

b.empty("ScreenRoot/Window/Content/SquadStep", { anchor: "stretch" });
text("ScreenRoot/Window/Content/SquadStep/Guide", "출격할 소대를 선택하세요", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [1120, 56],
  size: 32,
  bold: true,
  color: C.cream,
});
for (const [index, y] of [[1, 140], [2, 15], [3, -110]]) {
  button(
    `ScreenRoot/Window/Content/SquadStep/Squad${index}Button`,
    `${index}소대  ·  출격 안 함`,
    {
      pos: [-125, y],
      rect_size: [960, 110],
      font_size: 28,
      image_ruid: index === 1 ? R.ok : R.button,
    },
  );
  button(
    `ScreenRoot/Window/Content/SquadStep/Formation${index}Button`,
    "캐릭터 편성",
    {
      pos: [525, y],
      rect_size: [300, 96],
      font_size: 27,
      image_ruid: R.button,
    },
  );
}

b.empty("ScreenRoot/Window/Content/DungeonStep", {
  anchor: "stretch",
  enable: false,
});
text("ScreenRoot/Window/Content/DungeonStep/Guide", "등급과 던전을 선택하세요", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [1120, 56],
  size: 32,
  bold: true,
  color: C.cream,
});
for (const [id, label, y] of [
  ["LowerButton", "하급", 150],
  ["IntermediateButton", "중급", 45],
  ["UpperButton", "상급", -60],
  ["HighestButton", "최상급", -165],
]) {
  button(`ScreenRoot/Window/Content/DungeonStep/${id}`, label, {
    pos: [-520, y],
    rect_size: [260, 88],
    font_size: 28,
    image_ruid: id === "LowerButton" ? R.ok : R.button,
  });
}
for (const [index, y] of [[1, 100], [2, -25], [3, -150]]) {
  button(
    `ScreenRoot/Window/Content/DungeonStep/Dungeon${index}Button`,
    `던전 ${index}`,
    {
      pos: [150, y],
      rect_size: [900, 112],
      font_size: 29,
      image_ruid: index === 1 ? R.ok : R.button,
    },
  );
}

b.empty("ScreenRoot/Window/Content/ModeStep", {
  anchor: "stretch",
  enable: false,
});
text("ScreenRoot/Window/Content/ModeStep/Guide", "탐험 방식을 선택하세요", {
  anchor: "top-center",
  pos: [0, -36],
  rect_size: [1120, 58],
  size: 34,
  bold: true,
  color: C.cream,
});
text(
  "ScreenRoot/Window/Content/ModeStep/Hint",
  "수동 탐험은 계정당 한 소대만 진행할 수 있습니다.",
  {
    anchor: "top-center",
    pos: [0, -100],
    rect_size: [1120, 46],
    size: 24,
    color: C.cream,
  },
);
b.empty("ScreenRoot/Window/Content/ModeStep/ManualSlot", {
  pos: [-310, 5],
  rect_size: [540, 240],
});
panel("ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualUnavailableCard", {
  pos: [0, 0],
  rect_size: [540, 240],
  image_ruid: R.button,
});
text("ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualUnavailableCard/Text", "수동 탐험 이용 중\n다른 소대는 자동 탐험만 가능합니다", {
  rect_size: [470, 150],
  size: 29,
  bold: true,
  color: C.cream,
  overflow: 2,
});
button(
  "ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualButton",
  "수동 탐험\n행동마다 멈추고 직접 지휘",
  {
    pos: [0, 0],
    rect_size: [540, 240],
    font_size: 30,
    image_ruid: R.ok,
  },
);
button(
  "ScreenRoot/Window/Content/ModeStep/AutoButton",
  "자동 탐험\n남은 시간과 결과를 소대별로 확인",
  {
    pos: [310, 5],
    rect_size: [540, 240],
    font_size: 30,
    image_ruid: R.ok,
  },
);

b.write("ui/ExpeditionDispatchUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: {
      mlua: "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua",
    props: {
      ScreenRoot: "ScreenRoot",
      DungeonStep: "ScreenRoot/Window/Content/DungeonStep",
      SquadStep: "ScreenRoot/Window/Content/SquadStep",
      ModeStep: "ScreenRoot/Window/Content/ModeStep",
      CloseButton: "ScreenRoot/Window/CloseButton",
      BackButton: "ScreenRoot/Window/BackButton",
      LowerButton: "ScreenRoot/Window/Content/DungeonStep/LowerButton",
      IntermediateButton: "ScreenRoot/Window/Content/DungeonStep/IntermediateButton",
      UpperButton: "ScreenRoot/Window/Content/DungeonStep/UpperButton",
      HighestButton: "ScreenRoot/Window/Content/DungeonStep/HighestButton",
      Dungeon1Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon1Button",
      Dungeon2Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon2Button",
      Dungeon3Button: "ScreenRoot/Window/Content/DungeonStep/Dungeon3Button",
      Squad1Button: "ScreenRoot/Window/Content/SquadStep/Squad1Button",
      Squad2Button: "ScreenRoot/Window/Content/SquadStep/Squad2Button",
      Squad3Button: "ScreenRoot/Window/Content/SquadStep/Squad3Button",
      Formation1Button: "ScreenRoot/Window/Content/SquadStep/Formation1Button",
      Formation2Button: "ScreenRoot/Window/Content/SquadStep/Formation2Button",
      Formation3Button: "ScreenRoot/Window/Content/SquadStep/Formation3Button",
      ManualButton: "ScreenRoot/Window/Content/ModeStep/ManualSlot/ManualButton",
      AutoButton: "ScreenRoot/Window/Content/ModeStep/AutoButton",
      StepText: "ScreenRoot/Window/StepText",
      DetailText: "ScreenRoot/Window/Content/DetailText",
      StatusText: "ScreenRoot/Window/StatusText",
    },
  },
});

console.log(
  JSON.stringify({
    output: "ui/ExpeditionDispatchUI.ui",
    entities: b.listEntities().length,
  }),
);
