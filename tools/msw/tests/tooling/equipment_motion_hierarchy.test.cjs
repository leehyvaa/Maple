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
function assertGridFits(grid, expectedWidth) {
  const layout = b.getComponent(grid, 'MOD.Core.GridViewComponent');
  const viewport = b.getComponent(grid, 'MOD.Core.UITransformComponent').RectSize;
  const width = layout.FixedCount * layout.CellSize.x + (layout.FixedCount - 1) * layout.Spacing.x
    + layout.Padding.left + layout.Padding.right + layout.ScrollBarThickness;
  assert(width <= viewport.x, `${grid}: cards, gaps, padding and scrollbar must fit the viewport`);
  assert.equal(layout.FixedCount, 8);
  assert.deepEqual(layout.CellSize, { x: 112, y: 112 });
  assert.equal(viewport.x, expectedWidth);
  return layout;
}
const grid = cell.slice(0, cell.lastIndexOf('/'));
const layout = assertGridFits(grid, 994);
assert.deepEqual(b.getComponent(content, 'MOD.Core.UITransformComponent').RectSize, layout.CellSize);
assert(b.getComponent(content + '/Icon', 'MOD.Core.SpriteGUIRendererComponent'));
assert.equal(b.getComponent(content + '/Icon', 'MOD.Core.UITransformComponent').RectSize.x, 84);
const growthGrid = 'ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll';
const growthLayout = assertGridFits(growthGrid, 998);
assert.deepEqual(b.getComponent(growthGrid + '/GrowthItemSlot1/MotionContent', 'MOD.Core.UITransformComponent').RectSize,
  growthLayout.CellSize);
console.log('equipment motion hierarchy and bounds: passed');
