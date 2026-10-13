"use strict";

const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup/MiningPanel';
const SKIN = '2860136c06ab075439721c027de365af';

function applyOreShadow(b) {
  // Share one translucent ground contact under the ore sprites, not under the front chrome.
  for (const decor of ['Decor','DecorB']) {
    const old = `${BASE}/${decor}/OreShadow`;
    if (b.find(old)) b.remove(old);
  }
  const path = `${BASE}/OreArt/Shadow`;
  const ellipse = Array.from({length:64}, (_,i) => {
    const a = i * Math.PI / 32;
    return [Math.cos(a) * 154, Math.sin(a) * 15];
  });
  b.polygon(path, {pos:[0,-134],rect_size:[310,32],points:ellipse,
    color:{r:.025,g:.06,b:.065,a:.22}});
  b.patch(path, {display_order:0});
  b.setComponentEnabled(path,'MOD.Core.PolygonGUIRendererComponent',false);
  b.empty(`${path}/Pixels`, {pos:[0,0],rect_size:[1,1]});
  b.upsertComponent(`${path}/Pixels`,'MOD.Core.PixelGUIRendererComponent',
    {Enable:true,Width:1,Height:1,RaycastTarget:false});
  return b;
}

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

  applyOreShadow(b);
  return applyFooter(b);
}

function applyFooter(b) {
  const p = name => `${BASE}/${name}`;
  function plate(name, pos, size, color, order = 0, alpha = 1) {
    b.panel(p(name), {anchor:'middle-center',pivot:[.5,.5],pos,rect_size:size,
      image_ruid:SKIN,color,alpha,raycast:false});
    b.patch(p(name), {display_order:order});
  }
  function inset(name, pos, size, rim, fill, order = 0) {
    plate(name,pos,size,rim,order);
    plate(`${name}/Inset`,[0,0],[size[0]-4,size[1]-4],fill,1);
  }
  // Two clear rows: progress and hit count, then one large action with an inset SPACE key.
  plate('Footer', [0,-302], [940,204], '#36595E', 1);
  plate('Footer/Inset', [0,0], [936,200], '#102A31', 1);
  plate('Footer/TopLight', [0,99], [880,2], '#73B9AC', 2, .65);
  inset('Footer/ProgressBed', [0,32], [872,26], '#35575B', '#081D23', 2);
  plate('Footer/ActionShadow', [0,-51], [488,96], '#061417', 2, .6);
  inset('Footer/ActionRim', [0,-45], [488,96], '#D3B67F', '#79633D', 3);
  for (const name of ['HitCard','InputCard','RivetLB','RivetLT','RivetRB','RivetRT']) {
    if (b.find(p(`Footer/${name}`))) b.remove(p(`Footer/${name}`));
  }
  const keycap = 'ScreenRoot/ActivityRoot/MiniGamePopup/ActionButton/MiningKeycap';
  b.panel(keycap, {pos:[160,0],rect_size:[112,38],image_ruid:SKIN,
    color:'#745F3B',alpha:1,raycast:false,enable:false,
    text:'SPACE',text_size:20,text_color:'#FFF1CC',text_bold:true,text_alignment:4});
  b.patchComponent(keycap,'MOD.Core.UITransformComponent',{ActivePlatform:1});
  b.patch(keycap,{display_order:10});
  return b;
}

module.exports={apply,applyOreShadow,applyFooter};
if (require.main === module) {
  // Use the base builder for a scoped patch; project-wide style policies belong to the full generator.
  const {workspaceSkill}=require('../lib/workspace_skill.cjs');
  const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
  const target='ui/ManualExplorationUI.ui';
  apply(UIBuilder.read(target)).write(target,{lint:true,strict:true});
}
