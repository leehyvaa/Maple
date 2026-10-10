"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { patchAuthoredLayout } = require("./lib/patch_authored_layout.cjs");
const G = "ScreenRoot/Window/Gallery";
function applyGalleryFilterTouch(b) {
  for (const group of [G, `${G}/Instructors`]) {
    const grid = b.getComponent(`${group}/RosterGrid`, 'MOD.Core.UITransformComponent');
    const headerY = grid.anchoredPosition.y + grid.RectSize.y / 2 + 16 + 44;
    for (const [i, name] of ['Filter0', 'Filter1', 'Filter2', 'Sort'].entries()) {
      const p = `${group}/${name}`, t = b.getComponent(p, 'MOD.Core.UITransformComponent');
      const sx = Math.abs(t.UIScale?.x ?? 1), sy = Math.abs(t.UIScale?.y ?? 1);
      if (!(sx > 0 && sy > 0)) throw new Error(`Invalid filter scale: ${p}`);
      patchAuthoredLayout(b,p,{pos:[i < 3 ? -626 + i * 192 : 148,headerY],rect_size:[176/sx,88/sy]});
    }
  }
  // Roster sort offers level and loyalty only; the menu keeps its top edge under the Sort button.
  for (const i of [2, 3]) if (b.find(`${G}/SortMenu/Option${i}`)) b.remove(`${G}/SortMenu/Option${i}`);
  const sortY = b.getComponent(`${G}/Sort`, 'MOD.Core.UITransformComponent').anchoredPosition.y;
  patchAuthoredLayout(b,`${G}/SortMenu`,{pos:[148,sortY-44-16-120],rect_size:[248,240]});
  for(let i=0;i<2;i++) patchAuthoredLayout(b,`${G}/SortMenu/Option${i}`,{pos:[0,52-i*104],rect_size:[216,88]});
  b.patchComponent(`${G}/SortMenu/Option1`,'MOD.Core.TextGUIRendererComponent',{Text:'ui.maintenance.detail.sort_loyalty'});
  patchAuthoredLayout(b,`${G}/Empty/Reset`,{pos:[0,-50],rect_size:[300,88]});
  return b;
}
module.exports = { applyGalleryFilterTouch, G };
if (require.main === module) applyGalleryFilterTouch(UIBuilder.read('ui/ExpeditionMaintenanceUI.ui')).write('ui/ExpeditionMaintenanceUI.ui');
