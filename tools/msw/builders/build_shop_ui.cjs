const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const R = {
  dim: "6dfb3edaaaf74ce5966eed140e0e09c2",
  panel: "25e9e89579644202805f535d038a9edb",
  inner: "360816ef52c648b788f50821e360e732",
  paper: "c24adedc9faa457daf4e4aae7cd663bb",
  menu: "f01d920b688a4937bb597e7b897d5740",
  button: "9bb8e4d004fb46bb9c1b528b3c1ebf9f",
  buy: "e4e06f1a52ff4be0a2294f9c8d5fc69d",
  ok: "e22dca176e7c48b39d5b40554b546e22",
  close: "221e0368e59b4a5981903eb78ac7513d",
};

const C = {
  ink: "#4D2F19",
  muted: "#705437",
  cream: "#FFF1C8",
  white: "#FFFFFF",
  gold: "#F7C94B",
  green: "#DDF4D2",
};

const b = new UIBuilder("ShopUI", 15, true);
b.patchComponent("/", "MOD.Core.UIGroupComponent", { DefaultShow: true, GroupOrder: 15, GroupType: 1 });

function text(path, value, options = {}) {
  const size = options.size || 25;
  b.text(path, value, {
    size,
    color: options.color || C.ink,
    bestfit: options.bestfit !== false,
    min_size: options.min_size || Math.min(21, size),
    max_size: options.max_size || size,
    overflow: options.overflow === undefined ? 1 : options.overflow,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple",
    BestFit: options.bestfit !== false,
    MinSize: options.min_size || Math.min(21, size),
    MaxSize: options.max_size || size,
    Overflow: options.overflow === undefined ? 1 : options.overflow,
  });
}

function panel(path, options = {}) {
  b.panel(path, { image_ruid: R.inner, color: C.white, alpha: 1, ...options });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 1 } });
}

function button(path, value, options = {}) {
  const fontSize = options.font_size || 25;
  b.button(path, value, {
    rect_size: options.rect_size || [240, 88],
    font_size: fontSize,
    image_ruid: options.image_ruid || R.button,
    bg_color: C.white,
    color: options.color || C.cream,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 21, MaxSize: fontSize, Overflow: 1,
  });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#000000", alpha: 0.24, raycast: true });
panel("ScreenRoot/Window", { pos: [0, -70], rect_size: [1740, 920], image_ruid: R.panel, raycast: true });

text("ScreenRoot/Window/Title", "원정대 상점", {
  anchor: "top-left", pos: [100, -54], rect_size: [480, 64], size: 40, bold: true,
  color: C.cream, outline: true, outline_color: C.ink, outline_width: 3,
});
b.patch("ScreenRoot/Window/Title", { display_order: 900 });
text("ScreenRoot/Window/BalanceText", "캐시 0 · 성장 재화 0", {
  anchor: "top-center", pos: [20, -52], rect_size: [560, 54], size: 28, bold: true, color: C.gold,
});
button("ScreenRoot/Window/RefreshButton", "새로고침", {
  anchor: "top-right", pos: [-190, -52], rect_size: [210, 88], font_size: 24,
});
button("ScreenRoot/Window/CloseButton", "", {
  anchor: "top-right", pos: [-64, -52], rect_size: [88, 88], image_ruid: R.button,
  bg_color: { r: 1, g: 1, b: 1, a: 0 }, color: C.cream,
});
b.patchComponent("ScreenRoot/Window/CloseButton", "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 0 } });
b.patchComponent("ScreenRoot/Window/CloseButton", "MOD.Core.ButtonComponent", { Transition: 0 });
b.patch("ScreenRoot/Window/CloseButton", { display_order: 1000 });
b.sprite("ScreenRoot/Window/CloseButton/Icon", { rect_size: [46, 46], image_ruid: R.close, color: C.white, alpha: 1, raycast: false });
b.patch("ScreenRoot/Window/CloseButton/Icon", { display_order: 1001 });

panel("ScreenRoot/Window/TopBar", { anchor: "top-center", pos: [0, -138], rect_size: [1580, 104], image_ruid: R.menu });
button("ScreenRoot/Window/TopBar/CashTabButton", "✓ 캐시샵", { pos: [-590, 0], rect_size: [260, 88], image_ruid: R.ok, color: C.ink });
button("ScreenRoot/Window/TopBar/SupplyTabButton", "아이템샵", { pos: [-310, 0], rect_size: [260, 88] });
text("ScreenRoot/Window/TopBar/InventoryText", "보유 아이템을 불러오는 중입니다.", {
  pos: [300, 0], rect_size: [920, 58], size: 24, color: C.cream,
});

const positions = [
  // Keep the first row below TopBar (local y 270..374) and the last row
  // above BottomBar (top edge local y -317). This prevents the tab rail and
  // purchase status from being covered by later-created product cards.
  [-385, 165], [385, 165],
  [-385, -25], [385, -25],
  [-385, -215], [385, -215],
];

for (let index = 1; index <= 6; index += 1) {
  const [x, y] = positions[index - 1];
  const root = `ScreenRoot/Window/ProductCard${index}`;
  panel(root, { pos: [x, y], rect_size: [740, 170], image_ruid: R.paper, raycast: true });
  text(`${root}/ProductName${index}`, "상품명", {
    anchor: "top-left", pos: [28, -22], rect_size: [390, 42], size: 28, bold: true, alignment: 3,
  });
  text(`${root}/ProductDesc${index}`, "상품 설명", {
    anchor: "top-left", pos: [28, -66], rect_size: [390, 52], size: 24,
    bestfit: true, min_size: 19, overflow: 2, alignment: 3, color: C.muted,
  });
  text(`${root}/ProductPrice${index}`, "캐시 0", {
    anchor: "bottom-left", pos: [28, 10], rect_size: [260, 36], size: 24, bold: true, color: C.ink, alignment: 3,
  });
  button(`${root}/ProductButton${index}`, "선택", {
    anchor: "bottom-right", pos: [-112, 48], rect_size: [190, 88], font_size: 24, image_ruid: R.buy, color: C.ink,
  });
}

panel("ScreenRoot/Window/BottomBar", { anchor: "bottom-center", pos: [0, 68], rect_size: [1580, 150], image_ruid: R.menu });
button("ScreenRoot/Window/BottomBar/PreviousPageButton", "이전", { pos: [-650, 24], rect_size: [180, 88], font_size: 24 });
text("ScreenRoot/Window/BottomBar/PageText", "1 / 1", { pos: [-500, 24], rect_size: [110, 48], size: 24, color: C.cream, bold: true });
button("ScreenRoot/Window/BottomBar/NextPageButton", "다음", { pos: [-350, 24], rect_size: [180, 88], font_size: 24 });
text("ScreenRoot/Window/BottomBar/SelectionText", "상품을 선택하면 최종 확인할 수 있습니다.", {
  pos: [120, 26], rect_size: [650, 54], size: 24, color: C.cream,
});
button("ScreenRoot/Window/BottomBar/PurchaseButton", "상품을 선택하세요", {
  pos: [600, 24], rect_size: [300, 88], font_size: 25, image_ruid: R.ok, color: C.ink, enable: false,
});
text("ScreenRoot/Window/BottomBar/StatusText", "서버 상품 정보를 기다리고 있습니다.", {
  anchor: "bottom-center", pos: [0, 4], rect_size: [1450, 30], size: 24, color: C.green,
});

const props = {
  ScreenRoot: "ScreenRoot",
  CloseButton: "ScreenRoot/Window/CloseButton",
  RefreshButton: "ScreenRoot/Window/RefreshButton",
  CashTabButton: "ScreenRoot/Window/TopBar/CashTabButton",
  SupplyTabButton: "ScreenRoot/Window/TopBar/SupplyTabButton",
  PreviousPageButton: "ScreenRoot/Window/BottomBar/PreviousPageButton",
  NextPageButton: "ScreenRoot/Window/BottomBar/NextPageButton",
  PurchaseButton: "ScreenRoot/Window/BottomBar/PurchaseButton",
  BalanceText: "ScreenRoot/Window/BalanceText",
  InventoryText: "ScreenRoot/Window/TopBar/InventoryText",
  PageText: "ScreenRoot/Window/BottomBar/PageText",
  SelectionText: "ScreenRoot/Window/BottomBar/SelectionText",
  StatusText: "ScreenRoot/Window/BottomBar/StatusText",
};
for (let index = 1; index <= 6; index += 1) {
  props[`ProductButton${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductButton${index}`;
  props[`ProductName${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductName${index}`;
  props[`ProductDesc${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductDesc${index}`;
  props[`ProductPrice${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductPrice${index}`;
}

b.write("ui/ShopUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
    bind: { mlua: "RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", props },
});
console.log(JSON.stringify({ output: "ui/ShopUI.ui", entities: b.listEntities().length }));
