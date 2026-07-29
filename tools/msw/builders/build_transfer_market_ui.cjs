const {
  UIBuilder,
} = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};
const UI_PATH = "ui/TransferMarketUI.ui";
const b = UIBuilder.read(UI_PATH);
function text(p, v, o = {}) {
  b.text(p, v, o);
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: o.best_fit ?? false,
    MinSize: o.min_size ?? Math.min(o.size ?? 24, 24),
    MaxSize: o.max_size ?? o.size ?? 24,
    Overflow: o.overflow ?? 2,
  });
}
function button(p, v, o = {}) {
  b.button(p, v, {
    rect_size: [300, 88],
    font_size: 26,
    image_ruid: R.button,
    bg_color: "#FFFFFF",
    alpha: 1,
    color:
      o.color ??
      ((o.image_ruid ?? R.button) === R.ok ? "#653122" : "#FFF1C8"),
    ...o,
  });
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    FontStyle: 1,
    BestFit: true,
    MinSize: o.min_size ?? 22,
    MaxSize: o.font_size ?? 26,
    Overflow: 2,
    Padding: { left: 16, right: 16, top: 8, bottom: 8 },
  });
}
function closeButton(p) {
  button(p, "", {
    anchor: "top-right",
    pos: [-58, -54],
    rect_size: [88, 88],
    image_ruid: R.close,
    alpha: 0,
  });
  b.sprite(`${p}/Icon`, {
    rect_size: [48, 48],
    image_ruid: R.close,
    color: "#FFFFFF",
    alpha: 1,
    raycast: false,
  });
  b.patch(p, { display_order: 1000 });
  b.patch(`${p}/Icon`, { display_order: 1001 });
}
b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.sprite("ScreenRoot/Dim", {
  anchor: "stretch",
  image_ruid: R.dim,
  color: "#17120D",
  alpha: 0.84,
  raycast: true,
});
b.sprite("ScreenRoot/Window", {
  pos: [0, -60],
  rect_size: [1600, 840],
  image_ruid: R.panel,
  color: "#FFFFFF",
  raycast: true,
});
text("ScreenRoot/Window/Title", "이적시장", {
  anchor: "top-left",
  pos: [72, -52],
  rect_size: [600, 66],
  size: 44,
  bold: true,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
text("ScreenRoot/Window/BalanceText", "보유 메소 0", {
  anchor: "top-right",
  pos: [-285, -55],
  rect_size: [360, 55],
  size: 27,
  bold: true,
  color: "#FFF1C8",
  best_fit: true,
  min_size: 24,
});
b.patch("ScreenRoot/Window/BalanceText", { display_order: 910 });
closeButton("ScreenRoot/Window/CloseButton");
b.panel("ScreenRoot/Window/ListPanel", {
  pos: [-390, -10],
  rect_size: [720, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/ListPanel", { display_order: 20 });
text("ScreenRoot/Window/ListPanel/Header", "유저 방출 · 일일 생성 명단", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [650, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
for (let i = 1; i <= 6; i++) {
  const column = (i - 1) % 2;
  const row = Math.floor((i - 1) / 2);
  button(`ScreenRoot/Window/ListPanel/ListingButton${i}`, "매물", {
    anchor: "top-center",
    pos: [column === 0 ? -170 : 170, -90 - row * 150],
    rect_size: [320, 140],
    font_size: 24,
    min_size: 22,
  });
}
button("ScreenRoot/Window/ListPanel/PreviousButton", "이전", {
  anchor: "bottom-left",
  pos: [38, 24],
  rect_size: [190, 88],
});
text("ScreenRoot/Window/ListPanel/PageText", "1 / 1", {
  anchor: "bottom-center",
  pos: [0, 42],
  rect_size: [180, 45],
  size: 26,
  bold: true,
  color: "#5B432D",
});
button("ScreenRoot/Window/ListPanel/NextButton", "다음", {
  anchor: "bottom-right",
  pos: [-38, 24],
  rect_size: [190, 88],
});
b.panel("ScreenRoot/Window/DetailPanel", {
  pos: [375, -10],
  rect_size: [750, 650],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/DetailPanel", { display_order: 20 });
text("ScreenRoot/Window/DetailPanel/Header", "캐릭터 상세 · 입찰 정보", {
  anchor: "top-center",
  pos: [0, -34],
  rect_size: [670, 52],
  size: 32,
  bold: true,
  color: "#55351B",
});
text(
  "ScreenRoot/Window/DetailPanel/DetailText",
  "명단에서 캐릭터를 선택하세요.",
  {
    anchor: "top-center",
    pos: [0, -100],
    rect_size: [670, 245],
    size: 27,
    color: "#4B3A28",
    alignment: 0,
    best_fit: true,
    min_size: 24,
  },
);
text("ScreenRoot/Window/DetailPanel/BidText", "입찰가 -", {
  anchor: "top-center",
  pivot: [0.5, 1],
  pos: [0, -360],
  rect_size: [670, 58],
  size: 28,
  bold: true,
  color: "#7A3E12",
  best_fit: true,
  min_size: 24,
});
button("ScreenRoot/Window/DetailPanel/BidMinusButton", "-", {
  pos: [-230, -150],
  rect_size: [120, 92],
  font_size: 34,
});
button("ScreenRoot/Window/DetailPanel/BidPlusButton", "+", {
  pos: [-90, -150],
  rect_size: [120, 92],
  font_size: 34,
});
button("ScreenRoot/Window/DetailPanel/BidButton", "입찰하기", {
  pos: [165, -150],
  rect_size: [340, 92],
  image_ruid: R.ok,
});
text(
  "ScreenRoot/Window/DetailPanel/PolicyText",
  "입찰금은 낙찰 전까지 보관됩니다.\n방출자는 고정 방출 보상 외 낙찰금을 받지 않습니다.",
  {
    anchor: "bottom-center",
    pos: [0, 26],
    rect_size: [670, 90],
    size: 24,
    bold: true,
    color: "#7A3E12",
    best_fit: true,
    min_size: 22,
  },
);
button("ScreenRoot/Window/RefreshButton", "명단 갱신", {
  anchor: "top-right",
  pivot: [1, 1],
  pos: [-690, -28],
  rect_size: [220, 88],
});
b.patch("ScreenRoot/Window/RefreshButton", { display_order: 920 });
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", {
  anchor: "bottom-center",
  pos: [0, 18],
  rect_size: [1120, 48],
  size: 25,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 2,
});
b.patch("ScreenRoot/Window/StatusText", { display_order: 910 });
const props = {
  ScreenRoot: "ScreenRoot",
  CloseButton: "ScreenRoot/Window/CloseButton",
  RefreshButton: "ScreenRoot/Window/RefreshButton",
  PreviousButton: "ScreenRoot/Window/ListPanel/PreviousButton",
  NextButton: "ScreenRoot/Window/ListPanel/NextButton",
  BalanceText: "ScreenRoot/Window/BalanceText",
  PageText: "ScreenRoot/Window/ListPanel/PageText",
  DetailText: "ScreenRoot/Window/DetailPanel/DetailText",
  BidText: "ScreenRoot/Window/DetailPanel/BidText",
  StatusText: "ScreenRoot/Window/StatusText",
  BidMinusButton: "ScreenRoot/Window/DetailPanel/BidMinusButton",
  BidPlusButton: "ScreenRoot/Window/DetailPanel/BidPlusButton",
  BidButton: "ScreenRoot/Window/DetailPanel/BidButton",
};
for (let i = 1; i <= 6; i++)
  props[`ListingButton${i}`] = `ScreenRoot/Window/ListPanel/ListingButton${i}`;
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua", props },
});
console.log(
  JSON.stringify({
    output: "ui/TransferMarketUI.ui",
    entities: b.listEntities().length,
  }),
);
