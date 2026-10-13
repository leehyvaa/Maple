"use strict";
const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup';

function apply(b) {
  const p = name => `${BASE}/MiningPanel/${name}`;
  const order = (path, value) => b.patch(path, {display_order:value});
  // Keep the footer behind the shared progress track (sibling order 5).
  b.patch(`${BASE}/MiningPanel`, {pos:[0,0],display_order:4});
  b.patch(p('OreArt'), {pos:[0,0]});
  for (const name of ['OreLabel','OreSubLabel','QualityLabel','QualitySubLabel','Hint'])
    b.patch(p(name), {enable:false});
  b.empty(p('Miner'), {pos:[194,34],rect_size:[180,180],enable:false});
  order(p('Miner'),20);
  b.avatar(p('Miner/Avatar'), {pos:[0,-55],pivot:[.5,0],rect_size:[124,170],preserve_avatar:1,raycast:false});
  const costume = {...b.getComponent('ScreenRoot/ActivityRoot/Guardian','MOD.Core.CostumeManagerComponent'),
    CustomOneHandedWeaponEquip:'',CustomTwoHandedWeaponEquip:'',CustomSubWeaponEquip:''};
  b.upsertComponent(p('Miner/Avatar'),'MOD.Core.CostumeManagerComponent',costume);
  b.empty(p('Miner/Pickaxe'), {pos:[-32,25],rect_size:[100,150]});
  order(p('Miner/Pickaxe'),25);
  b.line(p('Miner/Pickaxe/Handle'), {points:[{pos:[0,-12],color:'#64482D',width:10},{pos:[0,60],color:'#C7A267',width:10}],is_flexible:false,rect_size:[100,150]});
  b.line(p('Miner/Pickaxe/HandleLight'), {points:[{pos:[-2,-8],color:'#E4C894',width:2},{pos:[-2,57],color:'#E4C894',width:2}],is_flexible:false,rect_size:[100,150]});
  b.polygon(p('Miner/Pickaxe/Head'), {points:[[-39,46],[-31,62],[-12,73],[12,73],[31,62],[39,46],[14,61],[-14,61]].reverse(),color:'#9FCBD3',rect_size:[100,150]});
  b.line(p('Miner/Pickaxe/HeadEdge'), {points:[[-39,46],[-31,62],[-12,73],[12,73],[31,62],[39,46]].map(pos=>({pos,color:'#E1F5EF',width:2})),is_flexible:false,rect_size:[100,150]});
  applyGauge(b);
  b.patch(p('Impact'), {pos:[0,0],enable:false});
  b.panel(p('Footer'), {pos:[0,-300],rect_size:[820,222],color:'#10232B',alpha:.94,raycast:false});
  order(p('Footer'),1);
  require('./patch_mining_ore_sprites.cjs').apply(b);
  require('./patch_mining_polish_ui.cjs').apply(b);
  require('./patch_mining_variant_b_ui.cjs').apply(b);
  // Retain the pickaxe/gauge vector source; draw it through the proven HUD pixel renderer.
  for (const entry of b.listEntities().filter(e => e.path.includes(`/${BASE}/MiningPanel/`))) {
    const type = b.hasComponent(entry.path, 'MOD.Core.PolygonGUIRendererComponent') ? 'MOD.Core.PolygonGUIRendererComponent'
      : b.hasComponent(entry.path, 'MOD.Core.LineGUIRendererComponent') ? 'MOD.Core.LineGUIRendererComponent' : null;
    if (!type) continue;
    b.setComponentEnabled(entry.path, type, false);
    if (b.hasComponent(entry.path, 'MOD.Core.PixelGUIRendererComponent'))
      b.removeComponent(entry.path, 'MOD.Core.PixelGUIRendererComponent');
    b.empty(`${entry.path}/Pixels`, {pos:[0,0], rect_size:[1,1], display_order:0});
    b.patch(`${entry.path}/Pixels`, {display_order:-1});
    b.upsertComponent(`${entry.path}/Pixels`, 'MOD.Core.PixelGUIRendererComponent', {Enable:true, Width:1, Height:1, RaycastTarget:false});
  }
  return b;
}

function applyGauge(b) {
  const p = name => `${BASE}/MiningPanel/${name}`;
  const arc = (radius, start, end, color, width) => Array.from({length:33}, (_,i) => {
    const a=(start+(end-start)*i/32)*Math.PI/180;
    return {pos:[Math.sin(a)*radius,Math.cos(a)*radius],color,width};
  });
  // Upright 90-degree corner above the hand; runtime mirrors this gauge on the ore's left.
  b.patch(p('Arc'), {pos:[178,24],rect_size:[300,300],display_order:40});
  b.patchComponent(p('Arc'),'MOD.Core.UITransformComponent',{
    UIRotation:{x:0,y:0,z:45},UIScale:{x:1,y:1,z:1}
  });
  const sector = (inner, outer) => [
    ...arc(outer,-45,45,'#13232C',1).map(point=>point.pos),
    ...arc(inner,45,-45,'#13232C',1).map(point=>point.pos)
  ].reverse();
  b.polygon(p('Arc/Frame'), {points:sector(78,132),color:'#13232C',rect_size:[300,300]});
  b.setComponentEnabled(p('Arc/Frame'),'MOD.Core.PolygonGUIRendererComponent',false);
  for (const [name,start,end,color,width,radius] of [
    ['ZoneRed',-45,45,'#DB4D45',44,105],
    ['ZoneYellow',-17,17,'#FACC45',44,105],['ZoneGreen',-8,8,'#54D16B',44,105],['ZoneBlue',-1.5,1.5,'#4D9EFF',44,105]]) {
    b.line(p(`Arc/${name}`), {points:arc(radius,start,end,color,width),is_flexible:false,is_smooth:true,rect_size:[280,280]});
    b.setComponentEnabled(p(`Arc/${name}`),'MOD.Core.LineGUIRendererComponent',false);
  }
  b.patch(p('Arc/Needle/Bar'), {pos:[0,105],rect_size:[5,54]});
  b.patch(p('Arc/Needle/Head'), {pos:[0,139],rect_size:[18,14]});
  b.patchComponent(p('Arc/Needle/Head'),'MOD.Core.UITransformComponent',{UIScale:{x:.6,y:.6,z:1}});
  return b;
}
module.exports={apply,applyGauge};
if(require.main===module) {
  const {UIBuilder}=require('./lib/project_ui_builder.cjs');
  const b=UIBuilder.read('ui/ManualExplorationUI.ui');
  apply(b).write('ui/ManualExplorationUI.ui',{lint:true,strict:true});
}
