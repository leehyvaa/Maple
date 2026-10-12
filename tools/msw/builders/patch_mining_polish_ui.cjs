"use strict";

const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel';
const SKIN = '2860136c06ab075439721c027de365af';

function apply(b) {
  // Mining-only chrome stays under MiningPanel, so the other challenges retain their own skin.
  const p = name => `${BASE}/${name}`;
  function plate(name, pos, size, color, order = 0, alpha = 1) {
    b.panel(p(name), {anchor:'middle-center', pivot:[.5,.5], pos, rect_size:size,
      image_ruid:SKIN, color, alpha, raycast:false});
    b.patch(p(name), {display_order:order});
  }
  function inset(name, pos, size, rim, fill, order = 0) {
    plate(name, pos, size, rim, order);
    plate(`${name}/Inset`, [0,0], [size[0]-4,size[1]-4], fill, 1);
  }
  b.empty(p('Decor'), {pos:[0,0], rect_size:[1022,820]});
  b.patch(p('Decor'), {display_order:0});

  // A brass header and corner brackets frame the open dungeon landscape.
  plate('Decor/HeaderShadow', [0,304], [1030,192], '#061216', 0, .65);
  inset('Decor/Header', [0,310], [1022,184], '#92794D', '#122C32', 1);
  plate('Decor/Header/Highlight', [0,88], [968,2], '#D6BD83', 2, .75);
  plate('Decor/Header/AccentLeft', [-483,0], [4,140], '#58B4AB', 2);
  plate('Decor/Header/AccentRight', [483,0], [4,140], '#58B4AB', 2);
  for (const [i, x] of [-446,446].entries()) {
    plate(`Decor/Header/Gem${i}`, [x,13], [14,14], '#DCC18B', 2);
    b.patchComponent(p(`Decor/Header/Gem${i}`), 'MOD.Core.UITransformComponent', {UIRotation:{x:0,y:0,z:45}});
  }
  for (const [i, [x,y]] of [[-464,188],[464,188],[-464,-165],[464,-165]].entries()) {
    const sx=x<0?1:-1, sy=y<0?1:-1;
    b.empty(p(`Decor/Corner${i}`), {pos:[x,y],rect_size:[48,48]});
    plate(`Decor/Corner${i}/Horizontal`, [sx*21,0], [44,3], '#AB9261', 0, .75);
    plate(`Decor/Corner${i}/Vertical`, [0,sy*20], [3,42], '#AB9261', 0, .75);
    plate(`Decor/Corner${i}/Rivet`, [sx*9,sy*9], [5,5], '#72BEB3', 1);
  }

  // Grounding beneath the ore; the existing art pass rasterizes this vector once.
  const ellipse=Array.from({length:48},(_,i)=>{const a=i*Math.PI/24;return [Math.cos(a)*169,Math.sin(a)*32];});
  b.polygon(p('Decor/OreShadow'), {pos:[0,-107],rect_size:[340,66],points:ellipse,color:'#102B2B'});
  b.setComponentEnabled(p('Decor/OreShadow'), 'MOD.Core.PolygonGUIRendererComponent', false);
  b.empty(p('Decor/OreShadow/Pixels'), {pos:[0,0],rect_size:[1,1]});
  b.upsertComponent(p('Decor/OreShadow/Pixels'), 'MOD.Core.PixelGUIRendererComponent', {Enable:true,Width:1,Height:1,RaycastTarget:false});

  // Footer: feedback, progress, then three distinct hit/action/input cells.
  plate('Footer', [0,-300], [1022,240], '#8B754F', 1);
  plate('Footer/Inset', [0,0], [1018,236], '#0D252B', 1);
  plate('Footer/TopLight', [0,115], [974,2], '#62A99E', 2, .8);
  inset('Footer/ProgressBed', [0,37], [944,70], '#2B5358', '#102E35', 2);
  inset('Footer/HitCard', [-346,-50], [270,88], '#35575B', '#19363D', 2);
  inset('Footer/InputCard', [346,-50], [270,88], '#35575B', '#19363D', 2);
  plate('Footer/ActionShadow', [0,-56], [352,100], '#061417', 2);
  inset('Footer/ActionRim', [0,-48], [352,100], '#E0C289', '#74603C', 3);
  for (const x of [-493,493]) {
    for (const y of [-102,102]) {
      plate(`Footer/Rivet${x<0?'L':'R'}${y<0?'B':'T'}`, [x,y], [7,7], '#D4B678', 3);
    }
  }
  return b;
}

module.exports={apply};
if (require.main === module) {
  // Use the base builder for a scoped patch; project-wide style policies belong to the full generator.
  const {workspaceSkill}=require('../lib/workspace_skill.cjs');
  const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
  const target='ui/ManualExplorationUI.ui';
  apply(UIBuilder.read(target)).write(target,{lint:true,strict:true});
}
