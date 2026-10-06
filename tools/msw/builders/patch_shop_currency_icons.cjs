"use strict";
// Shop currency icons (2026-10-06). Card prices and the confirm cost rows wrote the wallet name in words
// ("유료 차원 결정 16"); they now draw the dimension-crystal / expedition-token art in front of the amount.
// Adds one hidden CurrencyIcon per price pill and PriceIcon / PayBalanceIcon in the confirm cost box.
// ShopUILogic owns the art, visibility and the icon-to-number spacing; text geometry is unchanged, only the
// card price is centred so the icon+number pair sits in the middle of the pill. Idempotent.
// Usage: node tools/msw/builders/patch_shop_currency_icons.cjs
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const FILE = path.join(root, "ui", "ShopUI" + ".ui");
const P = "ScreenRoot/ConfirmPopup/Panel";
const S = "MOD.Core.SpriteGUIRendererComponent", T = "MOD.Core.TextGUIRendererComponent";
const ICON = 32;

function icon(b, target, pos) {
  // Item art keeps PreserveSprite=None so wide crystal sprites stay inside the square.
  b.sprite(target, { anchor: "middle-left", pivot: [0, 0.5], pos, rect_size: [ICON, ICON], sprite_type: 0,
    color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
  b.patchComponent(target, S, { PreserveSprite: 0 });
  b.patch(target, { enable: false });
}

function applyShopCurrencyIcons(b) {
  for (let i = 1; i <= 6; i += 1) {
    const box = `ScreenRoot/Window/ProductCard${i}/PriceBox${i}`;
    icon(b, `${box}/CurrencyIcon`, [12, 0]);
    b.patchComponent(`${box}/ProductPrice${i}`, T, { HorizontalAlignment: 2 });
  }
  // Rows start 44 inside the cost box bevel; the icon takes that slot and the text pads past it at runtime.
  b.sprite(`${P}/PriceIcon`, { anchor: "top-left", pivot: [0, 0.5], pos: [76, -338], rect_size: [ICON, ICON],
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
  b.sprite(`${P}/PayBalanceIcon`, { anchor: "top-left", pivot: [0, 0.5], pos: [76, -388], rect_size: [ICON, ICON],
    sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
  for (const n of ["PriceIcon", "PayBalanceIcon"]) {
    b.patchComponent(`${P}/${n}`, S, { PreserveSprite: 0 });
    b.patch(`${P}/${n}`, { enable: false });
  }
  return b;
}

module.exports = { applyShopCurrencyIcons };

if (require.main === module) {
  const b = UIBuilder.read(FILE);
  applyShopCurrencyIcons(b);
  b.write(FILE, { lint: true, strict: true });
  console.log(JSON.stringify({ output: "ui/ShopUI", currencyIcons: true }));
}
