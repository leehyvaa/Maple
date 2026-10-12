"use strict";

// Mining UI design candidate B ("ember forge"): a hanging title plaque, side depth rails and a split footer
// (wide strike button left, progress + status chips right). It lives beside A's Decor/Footer, authored hidden;
// ManualExplorationMiningPresenterLogic.MiningUIVariant = "B" swaps the two sets and the control layout at runtime.
// Ore art, the miner avatar, the pickaxe and the zone gauge are shared and untouched.
const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel';
const SKIN = '2860136c06ab075439721c027de365af';
const IRON = '#5A4A3C', SOOT = '#17120F', EMBER = '#F08A3C', SPARK = '#FFC66B';

function apply(b) {
  const p = name => `${BASE}/${name}`;
  function plate(name, pos, size, color, order = 0, alpha = 1) {
    b.panel(p(name), {anchor:'middle-center', pivot:[.5,.5], pos, rect_size:size,
      image_ruid:SKIN, color, alpha, raycast:false});
    b.patch(p(name), {display_order:order});
  }
  function inset(name, pos, size, rim, fill, order = 0, alpha = 1) {
    plate(name, pos, size, rim, order, alpha);
    plate(`${name}/Inset`, [0,0], [size[0]-6,size[1]-6], fill, 0, alpha);
  }
  function stud(name, pos, color, size = 10) {
    plate(name, pos, [size,size], color, 1);
    b.patchComponent(p(name), 'MOD.Core.UITransformComponent', {UIRotation:{x:0,y:0,z:45}});
  }

  b.empty(p('DecorB'), {pos:[0,0], rect_size:[1022,820], enable:false});
  b.patch(p('DecorB'), {display_order:0});
  // Narrow hanging plaque instead of A's full-width brass header; rails carry the ember accent outward.
  plate('DecorB/PlaqueShadow', [0,326], [716,142], '#050403', 0, .6);
  inset('DecorB/Plaque', [0,334], [700,128], IRON, '#1C1612', 1);
  plate('DecorB/Plaque/TopBar', [0,58], [694,6], EMBER, 1);
  for (const [i, x] of [-1,1].entries()) {
    plate(`DecorB/Wing${i}`, [x*428,334], [156,3], EMBER, 1, .55);
    stud(`DecorB/WingStud${i}`, [x*503,334], SPARK);
  }
  inset('DecorB/Ribbon', [0,251], [960,56], '#2A211B', '#100C0A', 2, .9);
  plate('DecorB/Ribbon/TipLeft', [-477,0], [6,56], EMBER, 1);
  plate('DecorB/Ribbon/TipRight', [477,0], [6,56], EMBER, 1);
  // Depth rails with ember notches replace A's corner brackets.
  for (const [i, x] of [-1,1].entries()) {
    plate(`DecorB/Rail${i}`, [x*497,22], [4,380], '#4A3E35', 1, .9);
    for (const [j, y] of [-168,-112,-56,0,56,112,168].entries()) {
      plate(`DecorB/Rail${i}/Notch${j}`, [-x*6,y], [j % 3 === 0 ? 18 : 10,3], EMBER, 0, j % 3 === 0 ? 1 : .6);
    }
  }
  // Warmer grounding shadow; ManualExplorationMiningArtLogic rasterizes it with A's once per session.
  const ellipse=Array.from({length:48},(_,i)=>{const a=i*Math.PI/24;return [Math.cos(a)*160,Math.sin(a)*28];});
  b.polygon(p('DecorB/OreShadow'), {pos:[0,-108],rect_size:[324,58],points:ellipse,color:'#0A0705'});
  b.patch(p('DecorB/OreShadow'), {display_order:3});
  b.setComponentEnabled(p('DecorB/OreShadow'), 'MOD.Core.PolygonGUIRendererComponent', false);
  b.empty(p('DecorB/OreShadow/Pixels'), {pos:[0,0],rect_size:[1,1]});
  b.upsertComponent(p('DecorB/OreShadow/Pixels'), 'MOD.Core.PixelGUIRendererComponent', {Enable:true,Width:1,Height:1,RaycastTarget:false});

  // Split footer: strike button on the left, round/progress and the two status chips stacked on the right.
  inset('FooterB', [0,-296], [1022,232], IRON, SOOT, 1, .97);
  b.patch(p('FooterB'), {enable:false});
  plate('FooterB/TopGlow', [0,106], [1016,12], EMBER, 1, .18);
  plate('FooterB/TopStrip', [0,114], [1022,4], EMBER, 2);
  plate('FooterB/Divider', [25,-22], [2,150], '#3A2F27', 2);
  plate('FooterB/ActionShadow', [-250,-30], [458,118], '#050302', 2, .8);
  inset('FooterB/ActionRim', [-250,-22], [458,118], SPARK, '#3B1E0E', 3);
  inset('FooterB/ProgressBed', [265,22], [440,34], '#3A2F27', '#0E0B09', 2);
  inset('FooterB/ScoreChip', [160,-54], [204,64], IRON, '#221B16', 2);
  inset('FooterB/InputChip', [380,-54], [204,64], IRON, '#221B16', 2);
  plate('FooterB/ScoreChip/Accent', [-99,0], [3,52], SPARK, 1);
  plate('FooterB/InputChip/Accent', [-99,0], [3,52], '#8A6F55', 1);
  for (const x of [-500,500]) {
    for (const y of [-102,96]) stud(`FooterB/Stud${x<0?'L':'R'}${y<0?'B':'T'}`, [x,y], '#8A6F55', 8);
  }
  return b;
}

module.exports={apply};
if (require.main === module) {
  // Scoped patch through the base builder, same as patch_mining_polish_ui.cjs.
  const {workspaceSkill}=require('../lib/workspace_skill.cjs');
  const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
  const target='ui/ManualExplorationUI.ui';
  apply(UIBuilder.read(target)).write(target,{lint:true,strict:true});
}
