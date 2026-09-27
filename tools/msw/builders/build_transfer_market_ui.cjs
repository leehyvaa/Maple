const {
  UIBuilder,
} = require("./lib/project_ui_builder.cjs");
const { R, C, applyCloseChrome } = require("./lib/dungeon_explorers_theme.cjs");
const { MARKET_ROW_COUNT, removeRetiredMarketRows } = require('./patch_shop_market_layout_v2.cjs');
const UI_PATH = "ui/TransferMarketUI.ui";
const b = UIBuilder.read(UI_PATH);
function text(p, v, o = {}) {
  b.text(p, v, o);
  const a = Number.parseInt(o.alignment ?? 4, 10) || 0;
  b.patchComponent(p, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: o.best_fit ?? false,
    MinSize: o.min_size ?? Math.min(o.size ?? 24, 24),
    MaxSize: o.max_size ?? o.size ?? 24,
    Overflow: o.overflow ?? 2,
    HorizontalAlignment: [1, 2, 4][((a % 3) + 3) % 3],
    VerticalAlignment: [256, 512, 1024][Math.min(Math.max(Math.floor(a / 3), 0), 2)],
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
  applyCloseChrome(b, p);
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
  pos: [0, -16],
  rect_size: [1680, 980],
  image_ruid: R.panel,
  color: "#FFFFFF",
  raycast: true,
});
b.panel("ScreenRoot/Window/HeaderBar", {
  anchor: "top-center",
  pos: [0, -8],
  rect_size: [1620, 112],
  image_ruid: R.menu,
  pivot: [0.5, 1],
  raycast: false,
});
b.patch("ScreenRoot/Window/HeaderBar", { display_order: 1 });
for (const leftover of [
  "ScreenRoot/Window/HeaderBar/Title",
  "ScreenRoot/Window/HeaderBar/BalanceText",
  "ScreenRoot/Window/HeaderBar/RefreshButton",
]) {
  if (b.find(leftover)) {
    b.remove(leftover);
  }
}
text("ScreenRoot/Window/Title", "이적시장", {
  anchor: "top-left",
  pos: [100, -34],
  rect_size: [400, 50],
  size: 40,
  bold: true,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 3,
  pivot: [0, 1],
  alignment: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
button("ScreenRoot/Window/RefreshButton", "명단 갱신", {
  anchor: "top-left",
  pivot: [0, 1],
  pos: [520, -16],
  rect_size: [220, 88],
});
b.patch("ScreenRoot/Window/RefreshButton", { display_order: 920 });
text("ScreenRoot/Window/BalanceText", "보유 메소 0", {
  anchor: "top-right",
  pos: [-292, -34],
  rect_size: [360, 50],
  size: 27,
  bold: true,
  color: "#FFF1C8",
  best_fit: true,
  min_size: 24,
  pivot: [1, 1],
  alignment: 5,
});
b.patch("ScreenRoot/Window/BalanceText", { display_order: 910 });
closeButton("ScreenRoot/Window/CloseButton");
b.panel("ScreenRoot/Window/ListPanel", {
  pos: [-400, -8],
  rect_size: [740, 680],
  color: "#FFF3D6",
  alpha: 1,
  raycast: true,
});
b.patch("ScreenRoot/Window/ListPanel", { display_order: 20 });
text("ScreenRoot/Window/ListPanel/Header", "유저 방출 · 일일 생성 명단", {
  anchor: "top-center",
  pos: [0, -16],
  rect_size: [680, 44],
  size: 28,
  bold: true,
  color: "#55351B",
  pivot: [0.5, 1],
});
text("ScreenRoot/Window/ListPanel/ColumnHeader", "구분  이름        Lv  힘 민 지 체 감 운  전투력  현재가  시간", {
  anchor: "top-center",
  pos: [0, -64],
  rect_size: [680, 32],
  size: 20,
  bold: true,
  color: "#7A3E12",
  pivot: [0.5, 1],
});
for (let i = 1; i <= 6; i += 1) {
  const leftover = `ScreenRoot/Window/ListPanel/ListingButton${i}`;
  if (b.find(leftover)) {
    b.remove(leftover);
  }
}
removeRetiredMarketRows(b);
for (let i = 1; i <= MARKET_ROW_COUNT; i += 1) {
  button(`ScreenRoot/Window/ListPanel/ListingRow${i}`, "", {
    anchor: "top-center",
    pos: [0, -92 - (i - 1) * 58],
    rect_size: [680, 56],
    font_size: 22,
    min_size: 18,
    color: C.ink,
    pivot: [0.5, 1],
  });
}
button("ScreenRoot/Window/ListPanel/PreviousButton", "이전", {
  anchor: "bottom-left",
  pos: [24, 16],
  rect_size: [190, 88],
  pivot: [0, 0],
});
text("ScreenRoot/Window/ListPanel/PageText", "1 / 1", {
  anchor: "bottom-center",
  pos: [0, 20],
  rect_size: [180, 40],
  size: 26,
  bold: true,
  color: "#5B432D",
  pivot: [0.5, 0],
});
button("ScreenRoot/Window/ListPanel/NextButton", "다음", {
  anchor: "bottom-right",
  pos: [-24, 16],
  rect_size: [190, 88],
  pivot: [1, 0],
});
b.panel("ScreenRoot/Window/DetailPanel", {
  pos: [400, -8],
  rect_size: [760, 680],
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
for (const leftover of [
  "ScreenRoot/Window/DetailPanel/BidMinusButton",
  "ScreenRoot/Window/DetailPanel/BidPlusButton",
]) {
  if (b.find(leftover)) {
    b.remove(leftover);
  }
}
b.textInput("ScreenRoot/Window/DetailPanel/BidAmountInput", {
  anchor: "bottom-center",
  pos: [-180, 140],
  rect_size: [340, 92],
  text: "",
  placeholder: "입찰 금액",
  char_limit: 12,
  content_type: 2,
  line_type: 0,
  font_size: 28,
  color: C.ink,
  bg_color: C.white,
  alpha: 1,
  image_ruid: R.inner,
  pivot: [0.5, 0],
});
b.patchComponent("ScreenRoot/Window/DetailPanel/BidAmountInput", "MOD.Core.TextGUIRendererComponent", {
  Font: "Maple",
  FontStyle: 1,
  BestFit: true,
  MinSize: 22,
  MaxSize: 28,
  Overflow: 2,
  HorizontalAlignment: 2,
  VerticalAlignment: 512,
  Padding: { left: 16, right: 16, top: 8, bottom: 8 },
});
button("ScreenRoot/Window/DetailPanel/BidButton", "입찰하기", {
  anchor: "bottom-center",
  pos: [175, 140],
  rect_size: [340, 92],
  image_ruid: R.ok,
  pivot: [0.5, 0],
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
text("ScreenRoot/Window/StatusText", "서버 데이터 확인 중", {
  anchor: "bottom-center",
  pos: [0, 64],
  rect_size: [1120, 40],
  size: 25,
  color: "#FFF1C8",
  outline: true,
  outline_color: "#4A2E18",
  outline_width: 2,
  pivot: [0.5, 0],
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
  BidAmountInput: "ScreenRoot/Window/DetailPanel/BidAmountInput",
  BidButton: "ScreenRoot/Window/DetailPanel/BidButton",
};
for (let i = 1; i <= MARKET_ROW_COUNT; i += 1)
  props[`ListingRow${i}`] = `ScreenRoot/Window/ListPanel/ListingRow${i}`;
b.write(UI_PATH, {
  lint: true,
  strict: true,
  lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua", props },
});
require('./patch_shop_market_layout_v2.cjs').patchMarket();
console.log(
  JSON.stringify({
    output: "ui/TransferMarketUI.ui",
    entities: b.listEntities().length,
  }),
);
