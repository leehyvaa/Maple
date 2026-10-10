// Transfer market "시장 목록 | 내 입찰 목록" tabs and the per-row yellow bid badge (2026-10-10 feedback).
// Builder-only and repeatable: the old list header becomes the first tab (keeps its UUID and locale
// binding ui.asset.358), a sibling tab filters to the viewer's top bids, and each listing row gets a
// BidBadge between its origin label and the member name.
const path = require('path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const T = 'MOD.Core.TextGUIRendererComponent';
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const B = 'MOD.Core.ButtonComponent';
const W = 'ScreenRoot/Window';
const L = W + '/ListPanel';
const ACCENT = 'c44efbc7036f465f90789982b6c6a61d';     // UI.BLUE_BUTTON_SAFE.ACCENT (yellow, selected)
const SECONDARY = '7f63a8c392644f75bf670122c4e99292';  // UI.BLUE_BUTTON_SAFE.SECONDARY (blue)
const NAVY = { r: 0.12, g: 0.22, b: 0.38, a: 1 };
const WHITE = { r: 1, g: 1, b: 1, a: 1 };
const ROWS = 6;

function rect(b, p, x, y, w, h) {
  // Top-left anchored rect in the parent's space (y grows downward, as in patch_shop_market_layout_v2).
  b.patch(p, { anchor: 'top-left', pivot: [0, 1], pos: [x, -y], rect_size: [w, h] });
  b.patchComponent(p, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
}

function tabSkin(b, p, selected) {
  b.patchComponent(p, S, { ImageRUID: { DataId: selected ? ACCENT : SECONDARY }, Color: WHITE, Type: 1,
    PreserveSprite: 0, RaycastTarget: true });
  b.patchComponent(p, T, { Font: 'Maple', FontSize: 28, MinSize: 22, MaxSize: 28, BestFit: true,
    FontColor: selected ? NAVY : WHITE, HorizontalAlignment: 2, VerticalAlignment: 512, Overflow: 1, FontStyle: 1 });
}

function patchTabs(b) {
  // The header already sits on the roster bar (screen y 136..216); split it into two 88px tabs centred on it.
  // The bar starts 24px left of ListPanel (Window x -720 vs -696), so the first tab starts there too.
  const market = L + '/Header';
  rect(b, market, -24, -116, 240, 88);
  // Copy a complete authored ButtonComponent instead of hand-writing a partial one.
  if (!b.hasComponent(market, B)) b.upsertComponent(market, B, JSON.parse(JSON.stringify(b.getComponent(W + '/RefreshButton', B))));
  tabSkin(b, market, true);
  const mine = L + '/MyBidsTab';
  if (!b.find(mine)) b.button(mine, '내 입찰 목록', { anchor: 'top-left', pivot: [0, 1], pos: [224, 116], rect_size: [240, 88] });
  rect(b, mine, 224, -116, 240, 88);
  tabSkin(b, mine, false);
  b.patch(mine, { display_order: (b.find(market).jsonString.displayOrder ?? 0) });
}

function patchRows(b) {
  // Source 8..64, badge 66..126, name 130..236; the stars stay centred under the name.
  for (let i = 1; i <= ROWS; i++) {
    const row = L + '/ListingRow' + i;
    rect(b, row + '/Source', 8, 8, 56, 72);
    b.patchComponent(row + '/Source', T, { FontSize: 26, MinSize: 18, MaxSize: 26, BestFit: true });
    const badge = row + '/BidBadge';
    if (!b.find(badge)) {
      b.sprite(badge, { anchor: 'top-left', pivot: [0, 1], pos: [66, -24], rect_size: [60, 40], image_ruid: ACCENT,
        raycast: false, enable: false });
      const label = JSON.parse(JSON.stringify(b.getComponent(row + '/Source', T)));
      label.Text = '입찰';
      b.upsertComponent(badge, T, label);
    }
    rect(b, badge, 66, 24, 60, 40);
    b.patch(badge, { enable: false });
    b.patchComponent(badge, S, { ImageRUID: { DataId: ACCENT }, Color: WHITE, Type: 1, PreserveSprite: 0, RaycastTarget: false });
    b.patchComponent(badge, T, { Font: 'Maple', FontSize: 22, MinSize: 16, MaxSize: 22, BestFit: true, FontColor: NAVY,
      HorizontalAlignment: 2, VerticalAlignment: 512, Overflow: 1, FontStyle: 1 });
    rect(b, row + '/Name', 130, 4, 106, 40);
    rect(b, row + '/AbilityRating', 134, 62, 98, 18);
  }
  // Column titles follow the narrower origin column and the shifted name column.
  rect(b, L + '/ColumnSource', 24, 16, 64, 48);
  rect(b, L + '/ColumnName', 146, 16, 106, 48);
}

function patchMarketBidTabs(file) {
  const b = UIBuilder.read(file);
  patchTabs(b);
  patchRows(b);
  b.write(file, { lint: true, strict: true, bind: { mlua: 'RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua',
    props: { MarketTabButton: L + '/Header', MyBidsTabButton: L + '/MyBidsTab' } } });
  return b;
}

module.exports = { patchMarketBidTabs };
if (require.main === module) patchMarketBidTabs(path.join('ui', 'TransferMarketUI' + '.' + 'ui'));
