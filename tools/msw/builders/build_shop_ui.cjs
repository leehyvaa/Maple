const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const { R, C } = require("./lib/dungeon_explorers_theme.cjs");

const b = UIBuilder.read("ui/ShopUI.ui");
b.patchComponent("/", "MOD.Core.UIGroupComponent", { DefaultShow: true, GroupOrder: 15, GroupType: 1 });

function text(path, value, options = {}) {
  const size = options.size || 25;
  b.text(path, value, {
    size,
    color: options.color || C.cream,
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
  if (b.hasComponent(path, "MOD.Core.SpriteGUIRendererComponent")) {
    b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", { RaycastTarget: false });
  }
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
    color: options.color || C.ink,
    ...options,
  });
  b.patchComponent(path, "MOD.Core.SpriteGUIRendererComponent", { Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patchComponent(path, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 21, MaxSize: fontSize, Overflow: 1,
  });
}

b.empty("ScreenRoot", { anchor: "stretch", enable: false });
b.panel("ScreenRoot/Dim", { anchor: "stretch", image_ruid: R.dim, color: "#000000", alpha: 0.24, raycast: true });
b.sprite("ScreenRoot/Window", {
  pos: [0, -16], rect_size: [1740, 1020], image_ruid: R.panel, color: "#FFFFFF", alpha: 1, raycast: true,
});
b.patchComponent("ScreenRoot/Window", "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 1 },
});
if (b.find("ScreenRoot/Window/Frame")) {
  b.remove("ScreenRoot/Window/Frame");
}
panel("ScreenRoot/Window/InnerFill", {
  anchor: "top-center",
  pos: [0, -148],
  rect_size: [1684, 844],
  image_ruid: R.inner,
  pivot: [0.5, 1],
  raycast: false,
});
b.patch("ScreenRoot/Window/InnerFill", { display_order: 1 });
if (b.find("ScreenRoot/Window/RefreshButton")) {
  b.remove("ScreenRoot/Window/RefreshButton");
}
for (const leftover of [
  "ScreenRoot/Window/Title",
  "ScreenRoot/Window/BalanceText",
]) {
  if (b.find(leftover)) {
    b.remove(leftover);
  }
}

panel("ScreenRoot/Window/HeaderBar", {
  anchor: "top-center", pos: [0, -8], rect_size: [1696, 136], image_ruid: R.menu, pivot: [0.5, 1], raycast: false,
});
b.patch("ScreenRoot/Window/HeaderBar", { display_order: 900 });

text("ScreenRoot/Window/HeaderBar/Title", "원정대 상점", {
  anchor: "top-left", pos: [36, -10], rect_size: [900, 52], size: 40, bold: true,
  color: C.cream, outline: true, outline_color: C.ink, outline_width: 3, pivot: [0, 1],
  alignment: 3,
});
b.patchComponent("ScreenRoot/Window/HeaderBar/Title", "MOD.Core.TextGUIRendererComponent", {
  HorizontalAlignment: 1, VerticalAlignment: 512,
});
text("ScreenRoot/Window/HeaderBar/BalanceText", "보유 원정대 토큰 0  ·  차원 결정 0", {
  anchor: "top-left", pos: [36, -66], rect_size: [1100, 40], size: 26, bold: true,
  color: C.gold, outline: true, outline_color: C.ink, outline_width: 3, pivot: [0, 1],
  alignment: 3,
});
b.patchComponent("ScreenRoot/Window/HeaderBar/BalanceText", "MOD.Core.TextGUIRendererComponent", {
  HorizontalAlignment: 1, VerticalAlignment: 512,
});
button("ScreenRoot/Window/CloseButton", "", {
  anchor: "top-right", pos: [-64, -52], rect_size: [88, 88], image_ruid: R.close, color: C.white,
});
b.patchComponent("ScreenRoot/Window/CloseButton", "MOD.Core.ButtonComponent", { Transition: 0 });
b.patchComponent("ScreenRoot/Window/CloseButton", "MOD.Core.SpriteGUIRendererComponent", {
  Color: { r: 1, g: 1, b: 1, a: 0 },
});
b.patch("ScreenRoot/Window/CloseButton", { display_order: 1000 });
b.sprite("ScreenRoot/Window/CloseButton/Icon", {
  pos: [0, 0], rect_size: [46, 46], image_ruid: R.close, color: C.white, alpha: 1, raycast: false,
});
b.patch("ScreenRoot/Window/CloseButton/Icon", { display_order: 1001 });

panel("ScreenRoot/Window/TopBar", { anchor: "top-center", pos: [0, -160], rect_size: [1580, 96], image_ruid: R.menu, pivot: [0.5, 1] });
b.patch("ScreenRoot/Window/TopBar", { display_order: 50 });
button("ScreenRoot/Window/TopBar/PackageTabButton", "패키지", { pos: [-549, 0], rect_size: [342, 88], image_ruid: R.ok, color: C.ink });
button("ScreenRoot/Window/TopBar/CashTabButton", "✓ 캐시샵", { pos: [-183, 0], rect_size: [342, 88], image_ruid: R.ok, color: C.ink });
button("ScreenRoot/Window/TopBar/SupplyTabButton", "아이템샵", { pos: [183, 0], rect_size: [342, 88], color: C.ink });
button("ScreenRoot/Window/TopBar/ChargeTabButton", "차원 결정 충전", {
  pos: [549, 0], rect_size: [342, 88], font_size: 24, color: C.ink,
});
text("ScreenRoot/Window/TopBar/InventoryText", "", {
  pos: [740, 0], rect_size: [1, 1], size: 18, color: C.ink, enable: false,
});

const positions = [
  [-385, 189], [385, 189],
  [-385, 3], [385, 3],
  [-385, -183], [385, -183],
];

for (let index = 1; index <= 6; index += 1) {
  const [x, y] = positions[index - 1];
  const root = `ScreenRoot/Window/ProductCard${index}`;
  if (b.find(`${root}/ProductButton${index}`)) {
    b.remove(`${root}/ProductButton${index}`);
  }
  if (b.find(`${root}/ProductPrice${index}`)) {
    b.remove(`${root}/ProductPrice${index}`);
  }
  button(root, "", {
    pos: [x, y], rect_size: [740, 170], image_ruid: R.paper, color: C.cream,
  });
  b.patchComponent(root, "MOD.Core.TextGUIRendererComponent", {
    Text: "",
    FontColor: { r: 1, g: 1, b: 1, a: 0 },
  });
  text(`${root}/ProductName${index}`, "상품명", {
    anchor: "top-center", pos: [0, -40], rect_size: [700, 40], size: 28, bold: true,
    alignment: 4, color: C.cream, outline: true, outline_color: C.ink, outline_width: 3, pivot: [0.5, 1],
  });
  b.patchComponent(`${root}/ProductName${index}`, "MOD.Core.TextGUIRendererComponent", {
    HorizontalAlignment: 2, VerticalAlignment: 512,
  });
  text(`${root}/ProductDesc${index}`, "상품 설명", {
    anchor: "top-center", pos: [0, -82], rect_size: [700, 36], size: 24,
    bestfit: true, min_size: 19, overflow: 2, alignment: 4, color: C.cream,
    outline: true, outline_color: C.ink, outline_width: 3, pivot: [0.5, 1],
  });
  b.patchComponent(`${root}/ProductDesc${index}`, "MOD.Core.TextGUIRendererComponent", {
    HorizontalAlignment: 2, VerticalAlignment: 512,
  });
  panel(`${root}/PriceBox${index}`, {
    anchor: "stretch-bottom", rect_size: [740, 44], image_ruid: R.inner,
    color: "#E8E4DC", alpha: 1, raycast: false,
  });
  b.patchComponent(`${root}/PriceBox${index}`, "MOD.Core.SpriteGUIRendererComponent", {
    Color: { r: 0.91, g: 0.894, b: 0.863, a: 1 },
    RaycastTarget: false,
  });
  text(`${root}/PriceBox${index}/ProductPrice${index}`, "캐시 0", {
    anchor: "stretch", size: 24, bold: true, color: C.ink, alignment: 4,
  });
  b.panel(`${root}/DoubleBadge${index}`, {
    anchor: "top-left", pos: [12, -8], rect_size: [76, 28], image_ruid: R.inner,
    color: "#E87820", alpha: 1, enable: false, text: "2배", text_size: 20,
    text_bold: true, text_color: "#FFFFFF", text_alignment: 4, raycast: false,
  });
  b.patchComponent(`${root}/DoubleBadge${index}`, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 16, MaxSize: 20, Overflow: 1,
  });
  b.patchComponent(`${root}/DoubleBadge${index}`, "MOD.Core.SpriteGUIRendererComponent", { RaycastTarget: false });
  b.patch(`${root}/DoubleBadge${index}`, { display_order: 40 });
  b.panel(`${root}/LimitBadge${index}`, {
    anchor: "top-left", pos: [96, -8], rect_size: [118, 28], image_ruid: R.inner,
    color: "#2AA8C8", alpha: 1, enable: false, text: "1회 한정", text_size: 18,
    text_bold: true, text_color: "#FFFFFF", text_alignment: 4, raycast: false,
  });
  b.patchComponent(`${root}/LimitBadge${index}`, "MOD.Core.TextGUIRendererComponent", {
    Font: "Maple", FontStyle: 1, BestFit: true, MinSize: 14, MaxSize: 18, Overflow: 1,
  });
  b.patchComponent(`${root}/LimitBadge${index}`, "MOD.Core.SpriteGUIRendererComponent", { RaycastTarget: false });
  b.patch(`${root}/LimitBadge${index}`, { display_order: 41 });
  text(`${root}/BonusAmount${index}`, "+0", {
    anchor: "top-right", pos: [-16, -8], rect_size: [110, 40], size: 36, bold: true,
    color: "#FF9A2E", outline: true, outline_color: C.ink, outline_width: 3, enable: false,
    pivot: [1, 1],
  });
  b.patch(`${root}/BonusAmount${index}`, { display_order: 42 });
  b.patch(root, { display_order: 10 });
}

panel("ScreenRoot/Window/BottomBar", {
  anchor: "bottom-center", pos: [0, 16], rect_size: [1580, 150], image_ruid: R.menu, pivot: [0.5, 0],
});
b.patch("ScreenRoot/Window/BottomBar", { display_order: 20 });
for (const legacyName of ["PreviousPageButton", "PageText", "NextPageButton"]) {
  const legacyPath = `ScreenRoot/Window/BottomBar/${legacyName}`;
  if (b.find(legacyPath)) b.remove(legacyPath);
}
const paginationRoot = "/ui/ShopUI/ScreenRoot/Window/BottomBar/Pagination";
if (!b.find(paginationRoot)) {
  b.empty("ScreenRoot/Window/BottomBar/Pagination", {
    anchor: "center", pos: [-430, 24], rect_size: [680, 96], display_order: 10,
  });
  b.button("ScreenRoot/Window/BottomBar/Pagination/Prev", "‹", {
    anchor: "left-center", pos: [44, 0], rect_size: [88, 88], image_ruid: R.back,
    display_order: 1,
  });
  b.button("ScreenRoot/Window/BottomBar/Pagination/Next", "›", {
    anchor: "right-center", pos: [-44, 0], rect_size: [88, 88], image_ruid: R.arrowRight,
    display_order: 2,
  });
  b.scrollLayout("ScreenRoot/Window/BottomBar/Pagination/ScrollLayout", {
    anchor: "center", pos: [0, 0], rect_size: [472, 88], layout_type: 0,
    spacing: 8, cell_size: [88, 88], use_scroll: false, display_order: 3,
  });
  b.empty("ScreenRoot/Window/BottomBar/Pagination/Item", {
    anchor: "center", rect_size: [88, 88], enable: false, display_order: 4,
  });
  b.button("ScreenRoot/Window/BottomBar/Pagination/Item/Default", "", {
    anchor: "stretch", image_ruid: R.button, display_order: 1,
  });
  b.button("ScreenRoot/Window/BottomBar/Pagination/Item/Selected", "", {
    anchor: "stretch", image_ruid: R.ok, enable: false, display_order: 2,
  });
}
b.upsertComponent(paginationRoot, "script.UICenteredPagination", {
  UseEllipsis: true,
  TotalPagesToShow: 5,
  OuterPagesToShow: 1,
});
b.upsertComponent(`${paginationRoot}/Item`, "script.UIPaginationItem", {});
text("ScreenRoot/Window/BottomBar/SelectionText", "상품을 누르면 구매 확인이 열립니다.", {
  pos: [280, 26], rect_size: [900, 54], size: 24, color: C.cream,
  outline: true, outline_color: C.ink, outline_width: 3,
});
if (b.find("ScreenRoot/Window/BottomBar/PurchaseButton")) {
  b.remove("ScreenRoot/Window/BottomBar/PurchaseButton");
}
text("ScreenRoot/Window/BottomBar/StatusText", "서버 상품 정보를 기다리고 있습니다.", {
  anchor: "bottom-center", pos: [0, 4], rect_size: [1450, 30], size: 24, color: C.cream,
  outline: true, outline_color: C.ink, outline_width: 3,
});

b.empty("ScreenRoot/ConfirmPopup", { anchor: "stretch", enable: false });
b.patch("ScreenRoot/ConfirmPopup", { display_order: 2000 });
b.panel("ScreenRoot/ConfirmPopup/Dim", {
  anchor: "stretch", image_ruid: R.dim, color: "#000000", alpha: 0.55, raycast: true,
});
panel("ScreenRoot/ConfirmPopup/Panel", {
  pos: [0, 0], rect_size: [780, 800], image_ruid: R.panel, raycast: true,
});
text("ScreenRoot/ConfirmPopup/Panel/Name", "상품명", {
  anchor: "top-center", pos: [0, -22], rect_size: [700, 54], size: 32, bold: true,
  color: C.cream, outline: true, outline_color: C.ink, outline_width: 3,
});
b.patch("ScreenRoot/ConfirmPopup/Panel/Name", { display_order: 30 });
text("ScreenRoot/ConfirmPopup/Panel/Owned", "보유 0", {
  anchor: "top-right", pos: [-20, -94], rect_size: [240, 36], size: 24, bold: true,
  alignment: 5, color: "#E87820", pivot: [1, 1],
});
b.patch("ScreenRoot/ConfirmPopup/Panel/Owned", { display_order: 31 });
text("ScreenRoot/ConfirmPopup/Panel/PayBalance", "재화 0", {
  anchor: "top-left", pos: [20, -94], rect_size: [280, 36], size: 24, bold: true,
  alignment: 3, color: "#E87820", pivot: [0, 1],
});
b.patch("ScreenRoot/ConfirmPopup/Panel/PayBalance", { display_order: 32 });
b.sprite("ScreenRoot/ConfirmPopup/Panel/IconFrame", {
  anchor: "top-center", pos: [0, -130], rect_size: [220, 220], image_ruid: R.itemSlot,
  color: C.white, alpha: 1, raycast: false,
});
b.sprite("ScreenRoot/ConfirmPopup/Panel/Icon", {
  anchor: "top-center", pos: [0, -148], rect_size: [184, 184], image_ruid: R.star,
  color: C.white, alpha: 1, raycast: false,
});
text("ScreenRoot/ConfirmPopup/Panel/Desc", "상품 설명", {
  anchor: "top-center", pos: [0, -368], rect_size: [680, 70], size: 24,
  bestfit: true, min_size: 18, overflow: 1, color: C.ink,
});
text("ScreenRoot/ConfirmPopup/Panel/Price", "가격 0", {
  anchor: "top-center", pos: [0, -454], rect_size: [680, 38], size: 26, bold: true,
  color: C.ink,
});
b.empty("ScreenRoot/ConfirmPopup/Panel/QuantityRow", {
  anchor: "top-center", pos: [0, -520], rect_size: [380, 88],
});
button("ScreenRoot/ConfirmPopup/Panel/QuantityRow/Minus", "", {
  pos: [-126, 0], rect_size: [88, 88], image_ruid: R.arrowLeft, color: C.ink,
});
b.patchComponent("ScreenRoot/ConfirmPopup/Panel/QuantityRow/Minus", "MOD.Core.TextGUIRendererComponent", {
  Text: "", FontColor: { r: 1, g: 1, b: 1, a: 0 },
});
text("ScreenRoot/ConfirmPopup/Panel/QuantityRow/Count", "1", {
  pos: [0, 0], rect_size: [140, 56], size: 36, bold: true, color: C.ink,
});
button("ScreenRoot/ConfirmPopup/Panel/QuantityRow/Plus", "", {
  pos: [126, 0], rect_size: [88, 88], image_ruid: R.arrowRight, color: C.ink,
});
b.patchComponent("ScreenRoot/ConfirmPopup/Panel/QuantityRow/Plus", "MOD.Core.TextGUIRendererComponent", {
  Text: "", FontColor: { r: 1, g: 1, b: 1, a: 0 },
});
button("ScreenRoot/ConfirmPopup/Panel/YesButton", "예", {
  anchor: "bottom-center", pos: [-150, 28], rect_size: [240, 88], font_size: 28,
  image_ruid: R.ok, color: C.ink,
});
button("ScreenRoot/ConfirmPopup/Panel/NoButton", "아니요", {
  anchor: "bottom-center", pos: [150, 28], rect_size: [240, 88], font_size: 28, color: C.ink,
});
text("ScreenRoot/ConfirmPopup/Panel/Prompt", "구매하시겠습니까?", {
  anchor: "bottom-center", pos: [0, 128], rect_size: [680, 40], size: 28, bold: true,
  color: C.ink, pivot: [0.5, 0],
});

const props = {
  ScreenRoot: "ScreenRoot",
  CloseButton: "ScreenRoot/Window/CloseButton",
  PackageTabButton: "ScreenRoot/Window/TopBar/PackageTabButton",
  CashTabButton: "ScreenRoot/Window/TopBar/CashTabButton",
  SupplyTabButton: "ScreenRoot/Window/TopBar/SupplyTabButton",
  ChargeTabButton: "ScreenRoot/Window/TopBar/ChargeTabButton",
  PaginationEntity: "ScreenRoot/Window/BottomBar/Pagination",
  BalanceText: "ScreenRoot/Window/HeaderBar/BalanceText",
  InventoryText: "ScreenRoot/Window/TopBar/InventoryText",
  SelectionText: "ScreenRoot/Window/BottomBar/SelectionText",
  StatusText: "ScreenRoot/Window/BottomBar/StatusText",
  ConfirmPopup: "ScreenRoot/ConfirmPopup",
  ConfirmIcon: "ScreenRoot/ConfirmPopup/Panel/Icon",
  ConfirmName: "ScreenRoot/ConfirmPopup/Panel/Name",
  ConfirmDesc: "ScreenRoot/ConfirmPopup/Panel/Desc",
  ConfirmOwned: "ScreenRoot/ConfirmPopup/Panel/Owned",
  ConfirmPayBalance: "ScreenRoot/ConfirmPopup/Panel/PayBalance",
  ConfirmPrice: "ScreenRoot/ConfirmPopup/Panel/Price",
  ConfirmPrompt: "ScreenRoot/ConfirmPopup/Panel/Prompt",
  ConfirmQuantityRow: "ScreenRoot/ConfirmPopup/Panel/QuantityRow",
  ConfirmQuantityMinus: "ScreenRoot/ConfirmPopup/Panel/QuantityRow/Minus",
  ConfirmQuantityPlus: "ScreenRoot/ConfirmPopup/Panel/QuantityRow/Plus",
  ConfirmQuantityText: "ScreenRoot/ConfirmPopup/Panel/QuantityRow/Count",
  ConfirmYesButton: "ScreenRoot/ConfirmPopup/Panel/YesButton",
  ConfirmNoButton: "ScreenRoot/ConfirmPopup/Panel/NoButton",
};
for (let index = 1; index <= 6; index += 1) {
  props[`ProductButton${index}`] = `ScreenRoot/Window/ProductCard${index}`;
  props[`ProductName${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductName${index}`;
  props[`ProductDesc${index}`] = `ScreenRoot/Window/ProductCard${index}/ProductDesc${index}`;
  props[`ProductPrice${index}`] = `ScreenRoot/Window/ProductCard${index}/PriceBox${index}/ProductPrice${index}`;
  props[`ProductDoubleBadge${index}`] = `ScreenRoot/Window/ProductCard${index}/DoubleBadge${index}`;
  props[`ProductLimitBadge${index}`] = `ScreenRoot/Window/ProductCard${index}/LimitBadge${index}`;
  props[`ProductBonusAmount${index}`] = `ScreenRoot/Window/ProductCard${index}/BonusAmount${index}`;
}

require('./patch_skill_stone_icons.cjs').applySkillStoneIcons(b);
b.write("ui/ShopUI.ui", {
  lint: true,
  strict: true,
  lint_verbose: true,
  bind: { mlua: "RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", props },
});
require('./patch_shop_market_layout_v2.cjs').patchShop();
console.log(JSON.stringify({ output: "ui/ShopUI.ui", entities: b.listEntities().length }));
