"use strict";

// 2026-10-16 arrow-dodge layout: the 424px square field is shown at UIScale 2 (848px) by
// ManualExplorationArrowPresenterLogic, so the shared title/score/hint move into two side cards
// authored here; the title sits at the top of the left card instead of a plate above the field.
// ArrowHud starts disabled; the presenter enables it while the arrow minigame owns the popup.
const POPUP = 'ScreenRoot/ActivityRoot/MiniGamePopup';
const SKIN = '2860136c06ab075439721c027de365af';
const C = { rim:'#3E5C47', fill:'#14241C', accent:'#9BD67A' };

function apply(b) {
  const p = name => `${POPUP}/ArrowHud${name ? '/' + name : ''}`;
  const plate = (name, pos, size, color, order) => {
    b.panel(p(name), { pos, rect_size: size, anchor: 'middle-center', pivot: [.5, .5],
      image_ruid: SKIN, color, alpha: 0.94, raycast: false });
    b.patch(p(name), { display_order: order });
  };
  const card = (name, pos, size, order) => {
    plate(name, pos, size, C.rim, order);
    plate(`${name}/Inset`, [0, 0], [size[0] - 6, size[1] - 6], C.fill, 0);
  };
  b.empty(p(''), { pos: [0, 0], rect_size: [1920, 1080], enable: false });
  if (b.find(p('Title'))) b.remove(p('Title'));
  card('Left', [-700, -36], [400, 600], 0);
  // Separates the title block from the score/time block.
  plate('Left/Accent', [0, 140], [340, 3], C.accent, 1);
  card('Right', [700, -36], [400, 600], 1);
  plate('Right/Accent', [0, 292], [340, 3], C.accent, 1);
  return b;
}
// 2026-10-16 density: a seventh arrow (ManualMiniGamePatternData ARROW 7) and a half-size player.
const PANEL = `${POPUP}/ArrowPanel`;
function cloneSubtree(b, from, to) {
  // Copies every component (transform included) so the clone rasterizes exactly like its source.
  const root = `/ui/ManualExplorationUI/${PANEL}/${from}`;
  const rows = b.listEntities().filter(e => e.path === root || e.path.startsWith(root + '/'))
    .sort((x, y) => x.path.split('/').length - y.path.split('/').length);
  for (const row of rows) {
    const source = b.find(row.path);
    const target = `${PANEL}/${to}${row.path.slice(root.length)}`;
    if (!b.find(target)) b.empty(target, { pos: [0, 0], rect_size: [1, 1] });
    for (const component of source.jsonString['@components']) {
      b.upsertComponent(target, component['@type'], JSON.parse(JSON.stringify(component)));
    }
    b.patch(target, { enable: source.jsonString.enable });
  }
}
function applyDensity(b) {
  cloneSubtree(b, 'Arrow6', 'Arrow7');
  cloneSubtree(b, 'Telegraph6', 'Telegraph7');
  // The half-size player is applied at runtime by ManualExplorationArrowPresenterLogic (an authored UIScale
  // is not loaded), so the file keeps the neutral 1x scale.
  for (const name of ['Player', 'HitFlash']) {
    b.patchComponent(`${PANEL}/${name}`, 'MOD.Core.UITransformComponent', { UIScale: { x: 1, y: 1, z: 1 } });
  }
  return b;
}
module.exports = { apply, applyDensity, ARROW_HUD_COLORS: C };
if (require.main === module) {
  const { workspaceSkill } = require('../lib/workspace_skill.cjs');
  const { UIBuilder } = require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
  // `--density` runs only the seventh-arrow / half-size-player step on the current file.
  const step = process.argv[2] === '--density' ? applyDensity : b => applyDensity(apply(b));
  step(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui', { lint: true, strict: true });
}
