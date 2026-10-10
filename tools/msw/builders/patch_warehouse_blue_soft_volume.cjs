// Reapply the approved 05-inventory-improved theme to Warehouse (EquipmentTab / GrowthItemsTab)
// Preserves all existing control IDs, UUIDs, hierarchy and event callbacks.
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'), 'utf8'));
const r = Object.fromEntries(manifest.assets.map(a => [a.id, a.ruid]));
const b = UIBuilder.read(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
// patch(rect_size/pos) resets transform scale. Capture it before any layout edits
// so repeated authoring can undo the preceding compact text/child compensation.
const priorButtonScales = new Map([...require('./lib/ui_nine_slice_policy.cjs').compactPaths]
  .filter(p => b.find(p)).map(p => [p, { ...b.getComponent(p, 'MOD.Core.UITransformComponent').UIScale }]));

const W = 'ScreenRoot/Window';
const E = W + '/EquipmentTab';
const G = W + '/GrowthItemsTab';
const S = 'MOD.Core.SpriteGUIRendererComponent';
const T = 'MOD.Core.TextGUIRendererComponent';
const UI_TRANSFORM = 'MOD.Core.UITransformComponent';
const GRID_VIEW = 'MOD.Core.GridViewComponent';
const MASK = 'MOD.Core.MaskComponent';
const SOFT_MASK = 'MOD.Core.SoftMaskComponent';
const repairGridOnly = typeof process !== 'undefined' && Array.isArray(process.argv)
  && process.argv.includes('--repair-grid-only');
const white = { r: 1, g: 1, b: 1, a: 1 };
const navyText = { r: 0.12, g: 0.20, b: 0.35, a: 1 };
const slateText = { r: 0.29, g: 0.35, b: 0.43, a: 1 };

function skin(p, id, type = 1) {
  if (!b.find(p)) return;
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

function text(p, size, color = white, bold = true, align = 4) {
  if (!b.find(p)) return;
  b.patchComponent(p, T, {
    Font: 'Maple',
    FontSize: size,
    FontColor: color,
    FontStyle: bold ? 1 : 0,
    BestFit: false,
    Alignment: align,
    Enable: true,
  });
}

function button(p, id = 'button-secondary', size = 26, color = white) {
  if (!b.find(p)) return;
  // Layout below is authored in display units. Undo the previous write's
  // compact transform before authoring again; the project writer reapplies it.
  const transformType = 'MOD.Core.UITransformComponent';
  const previousScale = priorButtonScales.get(b.find(p).path);
  if (previousScale?.x === 0.4 && previousScale?.y === 0.4) {
    const priorText = b.getComponent(p, T);
    const restoredText = {};
    for (const key of ['MinSize', 'MaxSize']) {
      if (typeof priorText?.[key] === 'number') restoredText[key] = priorText[key] * 0.4;
    }
    if (priorText?.Padding) restoredText.Padding = Object.fromEntries(
      Object.entries(priorText.Padding).map(([key, value]) => [key, typeof value === 'number' ? value * 0.4 : value]));
    if (priorText) b.patchComponent(p, T, restoredText);
    const fullPath = b.find(p).path;
    for (const child of b.listEntities().filter(e => e.path.startsWith(fullPath + '/'))) {
      const t = b.getComponent(child.path, transformType);
      b.patch(child.path, { pos: [t.anchoredPosition.x * 0.4, t.anchoredPosition.y * 0.4] });
      const scale = { x: t.UIScale.x * 0.4, y: t.UIScale.y * 0.4, z: 1 };
      b.patchComponent(child.path, transformType, { UIScale: scale, Scale: scale });
    }
  }
  b.patchComponent(p, transformType, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  skin(p, id, 0);
  text(p, size, color, true);
}

function repairWarehouseGrids(builder) {
  const equipmentPanel = E + '/EquipmentGridPanel';
  const equipmentGrid = equipmentPanel + '/EquipmentGrid';
  const equipmentTemplate = equipmentGrid + '/EquipmentGridSlot1';
  const equipmentContent = equipmentTemplate + '/MotionContent';
  const growthPanel = G + '/StorageGridPanel';
  const growthGrid = G + '/GrowthItemScroll';
  const growthTemplate = growthGrid + '/GrowthItemSlot1';
  const growthContent = growthTemplate + '/MotionContent';
  const required = [equipmentPanel, equipmentGrid, equipmentTemplate, equipmentContent, equipmentContent + '/Icon',
    growthPanel, growthGrid, growthTemplate, growthContent, growthContent + '/Icon', E + '/CurrentPanel'];
  for (const p of required) if (!builder.find(p)) throw new Error(`Warehouse grid repair target missing: ${p}`);
  for (const tab of [E, G]) {
    if (builder.hasComponent(tab, MASK) || builder.hasComponent(tab, SOFT_MASK)) {
      throw new Error(`Warehouse grid repair requires an unmasked tab container: ${tab}`);
    }
  }
  const windowTransform = builder.getComponent(W, UI_TRANSFORM);
  const detailTransform = builder.getComponent(E + '/CurrentPanel', UI_TRANSFORM);
  if (windowTransform?.RectSize?.x !== 1920 || windowTransform?.RectSize?.y !== 1080
      || detailTransform?.AlignmentOption !== 0 || detailTransform?.Pivot?.x !== 0.5
      || detailTransform?.UIScale?.x !== 1 || !(detailTransform?.RectSize?.x > 0)
      || detailTransform.anchoredPosition.x + detailTransform.RectSize.x / 2 > windowTransform.RectSize.x / 2) {
    throw new Error('Warehouse grid repair preflight geometry changed; review before applying');
  }
  const equipmentLayout = builder.getComponent(equipmentGrid, GRID_VIEW);
  const growthLayout = builder.getComponent(growthGrid, GRID_VIEW);
  if (equipmentLayout?.ScrollBarThickness !== 12 || growthLayout?.ScrollBarThickness !== 16) {
    throw new Error('Warehouse grid repair scrollbar contract changed; review before applying');
  }

  // Current grid contract, owned by patch_warehouse_browse_controls.cjs (2026-10-09 warehouse browse layout):
  // list panels 980x760 aligned to the WEAPON..CONSUMABLE tab edges, 924x704 viewports, ten square columns
  // with 10 gaps and no padding, hidden scroll bars, and the 112-unit motion card scaled down to the cell.
  // This script must not restore the retired 8x112 grid (1008-wide panel), which overlapped the new layout.
  const cell = (924 - 9 * 10) / 10;
  for (const panel of [equipmentPanel, growthPanel]) builder.patch(panel, { pos: [-248, -75], rect_size: [980, 760] });
  builder.patch(equipmentGrid, { pos: [0, 0], rect_size: [924, 704] });
  builder.patch(growthGrid, { pos: [-248, -75], rect_size: [924, 704] });
  for (const [grid, template, content] of [[equipmentGrid, equipmentTemplate, equipmentContent],
    [growthGrid, growthTemplate, growthContent]]) {
    builder.patchComponent(grid, GRID_VIEW, {
      FixedCount: 10, FixedType: 0, CellSize: { x: cell, y: cell }, Spacing: { x: 10, y: 10 },
      Padding: { left: 0, right: 0, top: 0, bottom: 0 }, ScrollBarVisible: 2, UseScroll: true,
    });
    builder.patch(template, { rect_size: [cell, cell] });
    const motionScale = builder.getComponent(content, UI_TRANSFORM).UIScale;
    // Keep Maker's serialized float when it already matches; only repair a different scale.
    if (Math.abs((motionScale?.x ?? 1) - cell / 112) > 1e-6 || Math.abs((motionScale?.y ?? 1) - cell / 112) > 1e-6) {
      builder.patchComponent(content, UI_TRANSFORM, {
        UIScale: { x: cell / 112, y: cell / 112, z: 1 }, Scale: { x: cell / 112, y: cell / 112, z: 1 } });
    }
  }

  const repairedPanel = builder.getComponent(equipmentPanel, UI_TRANSFORM);
  const panelRight = repairedPanel.anchoredPosition.x + repairedPanel.RectSize.x / 2;
  const detailLeft = detailTransform.anchoredPosition.x - detailTransform.RectSize.x / 2;
  // The detail card is independently authored. Keep its current width/origin;
  // require the browse layout's tab gutter (CONSUMABLE right edge 242 -> MATERIAL left edge 254).
  if (panelRight !== 242 || detailLeft - panelRight < 12) {
    throw new Error(`Warehouse grid repair gap changed: panelRight=${panelRight} detailLeft=${detailLeft}`);
  }
}

if (repairGridOnly) {
  repairWarehouseGrids(b);
  b.write(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
  console.log('Warehouse grid-only repair applied.');
} else {

// 1. Warehouse Category Tabs (WarehouseTabs)
// Left 4 tabs span exactly across the top of Left Panel (x: -697 to +239):
// WEAPON, ARMOR, ACCESSORY, CONSUMABLE
// Right 2 tabs span exactly across the top of Right Panel (x: +261 to +711):
// MATERIAL, SKILL_STONE
b.patch(W + '/WarehouseTabs', { pos: [0, 356], rect_size: [1480, 72] });
const leftTabs = [
  { name: 'WEAPON', x: -584, w: 226 },
  { name: 'ARMOR', x: -348, w: 226 },
  { name: 'ACCESSORY', x: -112, w: 226 },
  { name: 'CONSUMABLE', x: 124, w: 226 },
];
const rightTabs = [
  { name: 'MATERIAL', x: 371, w: 220 },
  { name: 'SKILL_STONE', x: 601, w: 220 },
];

for (let i = 0; i < leftTabs.length; i++) {
  const p = W + '/WarehouseTabs/' + leftTabs[i].name;
  b.patch(p, { pos: [leftTabs[i].x, 0], rect_size: [leftTabs[i].w, 68] });
  button(p, i === 0 ? 'button-accent' : 'button-secondary', 26, i === 0 ? navyText : white);
}

for (let i = 0; i < rightTabs.length; i++) {
  const p = W + '/WarehouseTabs/' + rightTabs[i].name;
  b.patch(p, { pos: [rightTabs[i].x, 0], rect_size: [rightTabs[i].w, 68] });
  button(p, 'button-secondary', 26, white);
}

// 2. Left Equipment Grid Panel (EquipmentGridPanel)
// Extended vertically down to y = -455 (height 760) to fill the screen
repairWarehouseGrids(b);
skin(E + '/EquipmentGridPanel', 'panel-content', 1);
b.patch(E + '/EquipmentGridPanel', { display_order: 10 });

// Slot Template in EquipmentGrid: Sky-Blue slot-empty
const eqTpl = E + '/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1';
const eqContent = eqTpl + '/MotionContent';
skin(eqContent, 'slot-empty', 0);

// Slot Icon
if (b.find(eqContent + '/Icon')) {
  b.patchComponent(eqContent + '/Icon', S, { PreserveSprite: 1 });
}

// Level Badge on Slot
if (b.find(eqContent + '/LevelBadge')) {
  b.patch(eqContent + '/LevelBadge', {
    anchor: 'top-left',
    pivot: [0, 1],
    pos: [5, -5],
    rect_size: [50, 22],
    display_order: 50,
  });
  skin(eqContent + '/LevelBadge', 'chip-navy', 0);
  text(eqContent + '/LevelBadge/Label', 15, white, true, 4);
}

// Equipped Badge on Slot
if (b.find(eqContent + '/EquippedBadge')) {
  b.patch(eqContent + '/EquippedBadge', {
    anchor: 'top-right',
    pivot: [1, 1],
    pos: [-5, -5],
    rect_size: [22, 22],
    display_order: 50,
  });
  b.patchComponent(eqContent + '/EquippedBadge', S, {
    Color: { r: 0.18, g: 0.80, b: 0.44, a: 1 },
    Type: 0,
    Enable: true,
  });
  text(eqContent + '/EquippedBadge/Label', 14, white, true, 4);
}

// Hide legacy owner label on grid slot
if (b.find(eqContent + '/OwnerLabel')) {
  b.patch(eqContent + '/OwnerLabel', { enable: false });
}

// 3. Left Growth Items Grid Panel (GrowthItemsTab)
skin(G + '/StorageGridPanel', 'panel-content', 1);
const grTpl = G + '/GrowthItemScroll/GrowthItemSlot1/MotionContent';
if (b.find(grTpl)) {
  skin(grTpl, 'slot-empty', 0);
  if (b.find(grTpl + '/Icon')) {
    // AspectOnly shifts these native item sprites outside virtualized cells in Maker.
    b.patchComponent(grTpl + '/Icon', S, { PreserveSprite: 0 });
  }
}

// 4. Right Item Detail Panel (CurrentPanel)
// Preserve the independently authored detail card's current geometry.
const D = E + '/CurrentPanel';
skin(D, 'panel-content', 1);
b.patch(D, { display_order: 10 });
b.patchComponent(D, S, { Color: white, Enable: true });

// Keep the item detail panel free of decorative marks, including behind the M/P badge.
for (const name of ['ThemeLeaf1', 'ThemeLeaf2']) {
  if (b.find(D + '/' + name)) b.remove(D + '/' + name);
}

// Header Row inside CurrentPanel (local y = 325):
// [LevelBadge] [Title] [AttackTypeBadge]
if (b.find(D + '/EquipmentLevel')) {
  b.patch(D + '/EquipmentLevel', { pos: [-160, 325], rect_size: [60, 32] });
  skin(D + '/EquipmentLevel', 'chip-navy', 0);
  text(D + '/EquipmentLevel', 18, white, true, 4);
}

if (b.find(D + '/Title')) {
  b.patch(D + '/Title', { pos: [0, 325], rect_size: [240, 40] });
  text(D + '/Title', 28, navyText, true, 4);
}

if (b.find(D + '/AttackTypeBadge')) {
  b.patch(D + '/AttackTypeBadge', { pos: [175, 325], rect_size: [36, 36] });
  skin(D + '/AttackTypeBadge', 'button-square', 0);
  b.patchComponent(D + '/AttackTypeBadge', S, { Color: { r: 0.12, g: 0.20, b: 0.35, a: 1 } });
  text(D + '/AttackTypeBadge/Label', 20, white, true, 4);
}

// Central Item Large Icon (local y = 220)
if (b.find(D + '/ItemIcon')) {
  b.patch(D + '/ItemIcon', { pos: [0, 220], rect_size: [130, 130] });
  b.patchComponent(D + '/ItemIcon', S, { PreserveSprite: 1 });
}

// Stats Scroll (local y = 60, height = 180)
if (b.find(D + '/StatsScroll')) {
  b.patch(D + '/StatsScroll', { pos: [0, 60], rect_size: [400, 180] });
  b.patchComponent(D + '/StatsScroll', 'MOD.Core.ScrollLayoutGroupComponent', {
    ScrollBarThickness: 8,
    ScrollBarBackgroundColor: { r: 0, g: 0, b: 0, a: 0 },
    ScrollBarHandleColor: { r: 0.35, g: 0.45, b: 0.60, a: 0.35 },
  });
  b.patch(D + '/StatsScroll/Body', { pos: [0, 0], rect_size: [390, 180] });
  text(D + '/StatsScroll/Body', 17, navyText, false, 0);
}

// Socket Bars (Engraving 1, 2, 3) with ivory panel-row-ivory and smooth socket-dot
for (let i = 1; i <= 3; i++) {
  const p = D + '/Engraving' + i;
  if (!b.find(p)) continue;
  b.patch(p, { pos: [0, -60 - (i - 1) * 52], rect_size: [400, 42] });
  skin(p, 'panel-row-ivory', 1);
  b.patchComponent(p, S, { Color: white, Enable: true });

  // Circular Grey Socket Dot with white outline
  const fill = p + '/Fill';
  if (b.find(fill)) {
    b.patch(fill, { pos: [-165, 0], rect_size: [26, 26] });
    skin(fill, 'socket-dot', 0);
    b.patchComponent(fill, S, { PreserveSprite: 1, Color: white });
  }

  // Socket Label Text ("빈 소켓")
  const lbl = p + '/Label';
  if (b.find(lbl)) {
    b.patch(lbl, { pos: [12, 0], rect_size: [300, 32] });
    text(lbl, 18, slateText, false, 4);
  }
}

// 5. Action Buttons inside CurrentPanel at the bottom:
// [EngravingButton] [DismantleButton]
// Positioned at y = -380 in EquipmentTab (local y = -305 in CurrentPanel), sitting neatly inside CurrentPanel's white background
b.patch(E + '/EngravingButton', { pos: [370, -380], rect_size: [210, 76], display_order: 25 });
button(E + '/EngravingButton', 'button-secondary', 26, white);
icon(E + '/EngravingButton/ThemeLeafLeft', 'icon-leaf', -70, 0, 36);
b.patchComponent(E + '/EngravingButton/ThemeLeafLeft', S, { Color: { r: 0.75, g: 0.86, b: 1, a: 0.20 } });
icon(E + '/EngravingButton/ThemeLeafRight', 'icon-leaf', 70, 0, 36);
b.patchComponent(E + '/EngravingButton/ThemeLeafRight', S, { Color: { r: 0.75, g: 0.86, b: 1, a: 0.20 } });

b.patch(E + '/DismantleButton', { pos: [600, -380], rect_size: [210, 76], display_order: 25 });
button(E + '/DismantleButton', 'button-danger', 26, white);

// Disable unused legacy equipment texts
for (const unused of [E + '/EquipmentText', E + '/ItemInfoText', E + '/DamageReductionText']) {
  if (b.find(unused)) b.patch(unused, { enable: false });
}

b.write(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
console.log('Warehouse blue soft volume applied with exact parts from ui-parts-v1.');
}
