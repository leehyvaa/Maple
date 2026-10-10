const assert = require('node:assert/strict');
const path = require('node:path');
const { workspaceSkill } = require('../../lib/workspace_skill.cjs');
const { UIBuilder } = require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
const root = path.resolve(__dirname, '../../../..');
const b = UIBuilder.read(path.join(root, 'ui/ExpeditionMaintenanceUI.ui'));
const cell = 'ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1';
const content = cell + '/MotionContent';
assert.equal(b.getId(cell), '37db649d-1603-44bb-b4d6-951c677f5431', 'keep the bound click target');
const entities = b.build().ContentProto.Entities;
const parentIndex = entities.findIndex(e => e.path === b.find(content).path);
assert(parentIndex >= 0);
for (const child of ['Icon', 'OwnerLabel', 'EquippedBadge', 'EquippedBadge/Label']) {
  const target = b.find(content + '/' + child);
  assert(target, child);
  assert(entities.findIndex(e => e.id === target.id) > parentIndex, 'parent must precede cloned children');
}
assert(b.getComponent(content, 'MOD.Core.SpriteGUIRendererComponent'));
assert(b.getComponent(content, 'MOD.Core.CanvasGroupComponent'));
assert.equal(b.getComponent(cell, 'MOD.Core.SpriteGUIRendererComponent').Color.a, 0);
assert.equal(b.getComponent(cell, 'MOD.Core.ButtonComponent').Transition, 0);
// Warehouse browse layout (patch_warehouse_browse_controls.cjs, 16_UI_Implementation_Spec): both grids
// are 924-wide viewports with ten square columns, 10 gaps and no padding; the scroll bar is hidden
// (ScrollBarVisible=Hide), so it takes no width. The 112-unit card content is scaled down to the cell.
function assertGridFits(grid, expectedWidth) {
  const layout = b.getComponent(grid, 'MOD.Core.GridViewComponent');
  const viewport = b.getComponent(grid, 'MOD.Core.UITransformComponent').RectSize;
  const bar = layout.ScrollBarVisible === 2 ? 0 : layout.ScrollBarThickness;
  const width = layout.FixedCount * layout.CellSize.x + (layout.FixedCount - 1) * layout.Spacing.x
    + layout.Padding.left + layout.Padding.right + bar;
  assert(width <= viewport.x + 1e-6, `${grid}: cards, gaps, padding and scrollbar must fit the viewport`);
  assert.equal(layout.FixedCount, 10);
  assert.equal(layout.ScrollBarVisible, 2);
  assert.equal(layout.CellSize.x, layout.CellSize.y);
  assert(Math.abs(layout.CellSize.x - (expectedWidth - 9 * layout.Spacing.x) / 10) < 1e-6, `${grid}: ten columns fill the viewport`);
  assert.equal(viewport.x, expectedWidth);
  return layout;
}
function assertContentFillsCell(contentPath, layout) {
  // The 112-unit motion card keeps its authored size and is scaled to the cell (rendered size == cell).
  const t = b.getComponent(contentPath, 'MOD.Core.UITransformComponent');
  for (const axis of ['x', 'y']) assert(Math.abs(t.RectSize[axis] * t.UIScale[axis] - layout.CellSize[axis]) < 1e-4,
    `${contentPath}: rendered ${axis} matches the cell`);
}
const grid = cell.slice(0, cell.lastIndexOf('/'));
const layout = assertGridFits(grid, 924);
assertContentFillsCell(content, layout);
assert(b.getComponent(content + '/Icon', 'MOD.Core.SpriteGUIRendererComponent'));
assert.equal(b.getComponent(content + '/Icon', 'MOD.Core.UITransformComponent').RectSize.x, 84);
const growthGrid = 'ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll';
const growthLayout = assertGridFits(growthGrid, 924);
assertContentFillsCell(growthGrid + '/GrowthItemSlot1/MotionContent', growthLayout);
console.log('equipment motion hierarchy and bounds: passed');
