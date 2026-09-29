"use strict";

// ShopUILogic.ProductCopy owns the starter package's purchased/unpurchased copy.
// Other products use the ordinary product-id namespace.
function shopCopyFailures(product, localeByKey) {
  const starter = product.productId === "CASH_STARTER_WEAPON";
  const base = starter ? "ui.shop.starter" : `shop.product.${product.productId.toLowerCase()}`;
  const fields = starter ? ["name", "description_available", "description_purchased", "grant"]
    : ["name", "description", "grant"];
  const failures = [];
  for (const field of fields) {
    if (!localeByKey.has(`${base}.${field}`)) {
      failures.push(`LOCALE_SHOP_PRODUCT_KEY_MISSING:${product.productId}:${field}`);
    }
  }
  if (localeByKey.get(`${base}.name`)?.ko !== product.displayName) {
    failures.push(`LOCALE_KO_SOURCE_MISMATCH:ShopProductData.csv:${product.productId}`);
  }
  return failures;
}

module.exports = { shopCopyFailures };
