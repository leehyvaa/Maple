"use strict";

const U = "MOD.Core.UITransformComponent";
const S = "MOD.Core.SpriteGUIRendererComponent";
const L = "MOD.Core.LineGUIRendererComponent";

// Item art only: navigation, skills, statuses and avatar appearance choices keep their own presentation.
function isItemIcon(path) {
  return /^\/ui\/ExpeditionMaintenanceUI\/.*(?:MotionContent\/Icon|AvatarPanel\/Equipment(?:WEAPON|ARMOR|ACCESSORY)\/Icon|CurrentPanel\/ItemIcon|GrowthItemTooltip\/IconBox)$/.test(path)
    || /^\/ui\/ManualExplorationUI\/.*(?:BagDragGhost\/Icon|InventoryRoot\/(?:ItemTemplate|LossEffects\/Template)\/Icon)$/.test(path)
    || /^\/ui\/ShopUI\/.*(?:ProductCard\d+\/IconFrame\/Icon|ConfirmPopup\/Panel\/Icon)$/.test(path)
    || /^\/ui\/RewardSummaryUI\/.*ItemTemplate\/Icon$/.test(path)
    || /^\/ui\/ExpeditionDispatchUI\/.*(?:DropPopup\/List\/ItemTemplate\/Icon|InfoTooltip\/Icon)$/.test(path)
    || /^\/ui\/MagicEngravingUI\/.*(?:EquipmentGrid\/ItemTemplate\/Icon|StatSection\/EquipmentIcon|GridContainer\/Item\d+\/Icon|SelectedScrollIcon|StoneIcon)$/.test(path)
    || /^\/ui\/ExpeditionPresentationUI\/.*DropFx\/IconTemplate$/.test(path)
    || /^\/ui\/ExpeditionProfileUI\/.*RenameCost\/Icon$/.test(path);
}

function roundedPoints(width, height, color = "#727272") {
  const thickness = Math.max(1, Math.min(2, Math.min(width, height) / 56));
  const x = width / 2 - thickness / 2, y = height / 2 - thickness / 2;
  const radius = Math.min(width, height) * 8 / 56;
  const points = [];
  for (const [cx, cy, start] of [[x-radius,y-radius,0],[-x+radius,y-radius,90],[-x+radius,-y+radius,180],[x-radius,-y+radius,270]]) {
    for (let i=0;i<8;i++) {
      const a=(start+i*90/7)*Math.PI/180;
      points.push({pos:[cx+radius*Math.cos(a),cy+radius*Math.sin(a)],color,width:thickness});
    }
  }
  return points;
}

function applyItemGradeFrames(b) {
  let changed = 0;
  // Retire lower-band decoration; keep icons and their bindings untouched.
  for (const e of b.listEntities()) {
    if (/\/GradeFrame$/.test(e.path) && !b.hasComponent(e.path, L)) { b.remove(e.path); changed++; }
    if (/\/ExplorationGradeStrip$/.test(e.path) && e.enable !== false) { b.patch(e.path,{enable:false}); changed++; }
  }
  for (const e of b.listEntities()) {
    if (!isItemIcon(e.path) || !b.hasComponent(e.path,S)) continue;
    const frame = `${e.path}/GradeFrame`;
    const size = b.getComponent(e.path,U).RectSize;
    const w=size.x+8, h=size.y+8;
    const points=roundedPoints(w,h);
    const current=b.getComponent(frame,L);
    const transform=b.getComponent(frame,U);
    if (current && transform?.RectSize.x===w && transform?.RectSize.y===h
      && current.Loop && current.Points.length===32) continue;
    b.line(frame,{pos:[0,0],rect_size:[w,h],pivot:[0.5,0.5],points,loop:true,
      is_flexible:false,is_smooth:true,enable:false});
    b.patch(frame,{display_order:1000});
    changed++;
  }
  return changed;
}

module.exports = {isItemIcon,roundedPoints,applyItemGradeFrames};
