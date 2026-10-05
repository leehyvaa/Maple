// Reapply the approved 03-blue-soft-volume theme to ExpeditionMaintenanceUI
// Preserves all existing control IDs, UUIDs, hierarchy and event callbacks.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'), 'utf8'));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));
const b = UIBuilder.read(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));

const W = 'ScreenRoot/Window';
const G = W + '/Gallery';
const S = 'MOD.Core.SpriteGUIRendererComponent';
const T = 'MOD.Core.TextGUIRendererComponent';
const white = { r: 1, g: 1, b: 1, a: 1 };
const mint = { r: 0.28, g: 0.88, b: 0.72, a: 1 };
const navyText = { r: 0.12, g: 0.20, b: 0.35, a: 1 };
const subText = { r: 0.28, g: 0.38, b: 0.52, a: 1 };

function skin(p, id, type = 1) {
  b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Color: white, Type: type, PreserveSprite: 0, Enable: true });
}

function icon(p, id, x, y, size) {
  if (!b.find(p)) {
    b.sprite(p, { image_ruid: r[id], sprite_type: 0, color: '#FFFFFF', pos: [x, y], rect_size: [size, size], raycast: false });
  } else {
    b.patch(p, { pos: [x, y], rect_size: [size, size] });
    b.patchComponent(p, S, { ImageRUID: { DataId: r[id] }, Color: white, Enable: true, PreserveSprite: 1 });
  }
  b.patchComponent(p, S, { PreserveSprite: 1 });
}

function text(p, size, color = white, bold = true) {
  b.patchComponent(p, T, {
    Font: 'Maple',
    FontSize: size,
    FontColor: color,
    FontStyle: bold ? 1 : 0,
    BestFit: false,
    Enable: true,
  });
}

function button(p, id = 'button-secondary', size = 26) {
  skin(p, id, 0);
  text(p, size, white, true);
}

// 1. Overall Window Background
skin(W, 'panel-window', 1);

// Disable competing legacy headers if present
if (b.find(W + '/LargeScreenHeader')) {
  b.patch(W + '/LargeScreenHeader', { enable: false });
  b.patchComponent(W + '/LargeScreenHeader', S, { Enable: false });
}
// The shared full-screen surface stays as the opaque backdrop (same art as Shop/Dispatch):
// UILargeScreenLayoutLogic hides the Window sprite on L screens, and the home stays mounted underneath.
if (b.find(W + '/LargeScreenSurface')) {
  b.patchComponent(W + '/LargeScreenSurface', S, {
    ImageRUID: { DataId: '291459e4c394492781779ab4c599bcad' },
    Color: { r: 1, g: 1, b: 1, a: 1 },
    Enable: true,
  });
}

// 2. Top Header Bar (WarehouseHeader)
// Width 2600 (30%+ wider than 1920) and pos.y = 12 pushes rounded corners outside screen edges on all devices,
// creating an edge-to-edge flat rectangular blue header bar as requested.
skin(W + '/WarehouseHeader', 'header-blue', 0);
b.patch(W + '/WarehouseHeader', {
  pos: [0, 12],
  rect_size: [2600, 144],
  anchor: 'top-center',
  pivot: [0.5, 1],
  display_order: 1,
});
b.patchComponent(W + '/WarehouseHeader', S, {
  Color: white,
  Enable: true,
  OrderInLayer: 0,
});

// Clean legacy leaf nodes if present
for (const old of [W + '/WarehouseHeader/ThemeLeafLeft', W + '/WarehouseHeader/ThemeLeafRight', G + '/Quick/ThemeLeaf']) {
  if (b.find(old)) b.remove(old);
}

// Decorative leaves on header
const leafColor = { r: 0.75, g: 0.86, b: 1, a: 0.16 };
icon(W + '/WarehouseHeader/ThemeLeafLeft1', 'icon-leaf', -530, 8, 64);
b.patchComponent(W + '/WarehouseHeader/ThemeLeafLeft1', S, { Color: leafColor, OrderInLayer: 1 });
icon(W + '/WarehouseHeader/ThemeLeafLeft2', 'icon-leaf', -450, -12, 50);
b.patchComponent(W + '/WarehouseHeader/ThemeLeafLeft2', S, { Color: leafColor, OrderInLayer: 1 });
icon(W + '/WarehouseHeader/ThemeLeafRight1', 'icon-leaf', 450, 12, 50);
b.patchComponent(W + '/WarehouseHeader/ThemeLeafRight1', S, { Color: leafColor, OrderInLayer: 1 });
icon(W + '/WarehouseHeader/ThemeLeafRight2', 'icon-leaf', 530, -8, 64);
b.patchComponent(W + '/WarehouseHeader/ThemeLeafRight2', S, { Color: leafColor, OrderInLayer: 1 });

// Header Title ("정비하기")
text(W + '/Title', 40, white, true);
b.patch(W + '/Title', { pos: [0, -36], rect_size: [720, 64], display_order: 50 });
b.patchComponent(W + '/Title', T, {
  Outline: true,
  OutlineColor: { r: 0.15, g: 0.25, b: 0.45, a: 0.8 },
  OutlineWidth: 2,
  OrderInLayer: 2,
  Enable: true,
});

// Close / Back Button with exact button-square.png + icon-back.png
skin(W + '/CloseButton', 'button-square', 0);
b.patch(W + '/CloseButton', { pos: [68, -68], rect_size: [88, 88], display_order: 60 });
b.patchComponent(W + '/CloseButton', S, { OrderInLayer: 2, Enable: true, Outline: false });
b.patchComponent(W + '/CloseButton', T, { Text: '', Enable: false });

// Clean out legacy conflicting children to avoid any residual visual artifacts
for (const oldChild of [W + '/CloseButton/Icon', W + '/CloseButton/BackMark', W + '/CloseButton/BackArrow']) {
  if (b.find(oldChild)) b.remove(oldChild);
}

// Dedicated icon-back sprite inside CloseButton (preserves aspect ratio, perfectly centered)
icon(W + '/CloseButton/ThemeIcon', 'icon-back', 0, 0, 56);
b.patch(W + '/CloseButton/ThemeIcon', {
  anchor: 'middle-center',
  pivot: [0.5, 0.5],
  pos: [0, 0],
  rect_size: [56, 56],
  display_order: 65,
});
b.patchComponent(W + '/CloseButton/ThemeIcon', S, {
  ImageRUID: { DataId: r['icon-back'] },
  Color: white,
  PreserveSprite: 1,
  RaycastTarget: false,
  OrderInLayer: 3,
  Enable: true,
});

// Roster Count Label ("대원 12 / 15")
text(G + '/Count/Label', 26, white, true);
b.patch(G + '/Count', { pos: [630, 546], rect_size: [260, 64], display_order: 50 });
b.patchComponent(G + '/Count', S, { Color: { r: 1, g: 1, b: 1, a: 0 } });
b.patchComponent(G + '/Count/Label', T, { OrderInLayer: 2 });

// 3. Main Navigation Tabs (TabBar)
b.patchComponent(W + '/TabBar', S, { Color: { r: 1, g: 1, b: 1, a: 0 } });
button(W + '/TabBar/CharacterTabButton', 'button-secondary', 28);
button(W + '/TabBar/InstructorTabButton', 'button-secondary', 28);

// Configure Tab Selected Underlines with center anchor/pivot
function setupTabSelected(p) {
  if (b.find(p)) {
    b.patchComponent(p, S, { Color: mint, Type: 1, Enable: true });
    b.patch(p, {
      anchor: 'middle-center',
      pivot: [0.5, 0.5],
      pos: [0, -36],
      rect_size: [240, 6],
    });
  }
}
setupTabSelected(W + '/TabBar/CharacterTabButton/Selected');
setupTabSelected(W + '/TabBar/InstructorTabButton/Selected');

// 4. Filters and Sort Buttons
for (let i = 0; i <= 3; i++) {
  const p = G + '/Filter' + i;
  button(p, 'button-secondary', 24);
  const sel = p + '/Selected';
  if (b.find(sel)) {
    b.patchComponent(sel, S, { Color: mint, Type: 1 });
    b.patch(sel, {
      anchor: 'middle-center',
      pivot: [0.5, 0.5],
      pos: [0, -28],
      rect_size: [140, 5],
    });
  }
}
button(G + '/Sort', 'button-secondary', 24);

// 5. Left Roster Panel (Well & RosterGrid)
skin(G + '/Well', 'panel-content', 1);
b.patch(G + '/Well', { pos: [-230, -26], rect_size: [1000, 600] });
b.patchComponent(G + '/Well', S, { Color: white, Enable: true });
text(G + '/ScrollHint', 22, subText, false);

// Card Template
const tpl = G + '/RosterGrid/Template';
skin(tpl, 'panel-window', 1);
b.patchComponent(tpl, S, { Color: white, OutlineWidth: 3 });
skin(tpl + '/Band', 'button-secondary', 0);
b.patchComponent(tpl + '/Band', S, { Color: white });
// Show only the bottom half of an undistorted dark panel: flat top, rounded bottom.
skin(tpl + '/Band', 'panel-dark', 3);
b.patchComponent(tpl + '/Band', S, {
  FillMethod: 1, FillOrigin: 0, FillAmount: 0.5,
  LocalScale: { x: 1, y: 2 }, LocalPosition: { x: 0, y: 26 }, RaycastTarget: false,
});
text(tpl + '/Band/Name', 22, white, true);
text(tpl + '/Band/Promotion', 18, { r: 0.82, g: 0.90, b: 1, a: 1 }, false);
text(tpl + '/Level', 20, navyText, true);
skin(tpl + '/Status', 'button-square', 0);
text(tpl + '/Status/Label', 18, white, true);

// 6. Right Detail Panel (Quick)
// Extended downwards to match bottom of Left Roster Panel perfectly
skin(G + '/Quick', 'panel-content', 1);
b.patch(G + '/Quick', { pos: [520, -18], rect_size: [430, 756] });
b.patchComponent(G + '/Quick', S, { Color: white, Enable: true });

icon(G + '/Quick/ThemeLeaf1', 'icon-leaf', 160, 328, 52);
b.patchComponent(G + '/Quick/ThemeLeaf1', S, { Color: { r: 0.75, g: 0.86, b: 1, a: 0.15 } });
icon(G + '/Quick/ThemeLeaf2', 'icon-leaf', 118, 290, 38);
b.patchComponent(G + '/Quick/ThemeLeaf2', S, { Color: { r: 0.75, g: 0.86, b: 1, a: 0.12 } });

b.patch(G + '/Quick/Avatar', { pos: [0, 208], rect_size: [350, 250] });
b.patch(G + '/Quick/Name', { pos: [0, 48], rect_size: [372, 48] });
text(G + '/Quick/Name', 36, navyText, true);
b.patch(G + '/Quick/Info', { pos: [0, 0], rect_size: [372, 40] });
text(G + '/Quick/Info', 24, subText, false);

b.patch(G + '/Quick/Personality', { pos: [0, -58], rect_size: [370, 58] });
button(G + '/Quick/Personality', 'button-secondary', 24);

b.patch(G + '/Quick/Stats', { pos: [0, -150], rect_size: [350, 108] });
text(G + '/Quick/Stats', 24, navyText, true);

b.patch(G + '/Quick/Appearance', { pos: [0, -238], rect_size: [370, 68] });
button(G + '/Quick/Appearance', 'button-secondary', 26);

b.patch(G + '/Quick/Detail', { pos: [0, -320], rect_size: [370, 68] });
button(G + '/Quick/Detail', 'button-secondary', 26);

// Keep the original 370px visual width/hit area and text size. Render the
// nine-slice at 2.5x local resolution so its 40px corner borders become 16px,
// instead of squeezing the complete 459x156 bitmap into a short button.
function compactButton(p, width, height, fontSize) {
  b.patch(p, { rect_size: [width / 0.4, height / 0.4] });
  b.patchComponent(p, 'MOD.Core.UITransformComponent', {
    UIScale: { x: 0.4, y: 0.4, z: 1 },
    Scale: { x: 0.4, y: 0.4, z: 1 }, // Maker import also reads the serialized transform scale.
  });
  b.patchComponent(p, S, { Type: 1 });
  b.patchComponent(p, T, { FontSize: fontSize / 0.4 });
}
for (const [name, height, fontSize] of [['Personality', 58, 24], ['Appearance', 68, 26], ['Detail', 68, 26]]) {
  compactButton(G + '/Quick/' + name, 370, height, fontSize);
}
for (const name of ['CharacterTabButton', 'InstructorTabButton']) {
  const p = W + '/TabBar/' + name;
  compactButton(p, 300, 80, 28);
  b.patch(p + '/Selected', { pos: [0, -90], rect_size: [600, 15] });
}
for (let i = 0; i < 4; i++) {
  const p = G + '/Filter' + i;
  compactButton(p, 180, 64, 24);
  b.patch(p + '/Selected', { pos: [0, -70], rect_size: [350, 12.5] });
}
compactButton(G + '/Sort', 180, 64, 24);

require('./patch_filter_and_grade_alignment.cjs').applyInstructorFilters(b);
require('./patch_retired_maintenance_cards.cjs').removeRetiredCards(b);
require('./patch_retired_maintenance_cards.cjs').removeRetiredInstructorCards(b);
require('./patch_gallery_filter_touch.cjs').applyGalleryFilterTouch(b);
require('./patch_maintenance_gallery_profile.cjs').applyMaintenanceGalleryProfile(b);
b.write(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
console.log('ExpeditionMaintenanceUI blue soft volume refined with exact back icon and extended Quick panel.');
