"use strict";

const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup/LockPanel';
const SKIN = '2860136c06ab075439721c027de365af';
const TYPE = 'MOD.Core.';
// 2026-10-16 'starlight vault' theme: deep indigo surfaces, silver lock, cyan accents (replaces brass/teal).
// Dial judge colors (green #54D16B / red #DB4D45) stay fixed because ManualExplorationLockPresenterLogic paints them.
const V = { deep:'#121633', surface:'#1A2050', well:'#0E1230', rim:'#3B4590', violet:'#8C7BFF', cyan:'#6FE3FF',
  cyanSoft:'#B8F3FF', text:'#EEF1FF', muted:'#A3ACD9', goodRim:'#3FAF7A', badRim:'#B9475A',
  lockBody:'#8E9AC8', lockFace:'#D9DEF5', needleTip:'#B8F3FF' };

function apply(b) {
  const p = name => `${BASE}/${name}`;
  function plate(name, pos, size, color, order = 0) {
    b.panel(p(name), {pos, rect_size:size, anchor:'middle-center', pivot:[.5,.5],
      image_ruid:SKIN, color, alpha:1, raycast:false});
    b.patch(p(name), {display_order:order});
  }
  function card(name, pos, size, rim, fill, order = 0) {
    plate(name, pos, size, rim, order);
    plate(`${name}/Inset`, [0,0], [size[0]-4,size[1]-4], fill, 1);
  }
  b.patch(BASE, {pos:[0,0]});
  b.empty(p('Decor'), {pos:[0,0],rect_size:[1022,820]});
  b.patch(p('Decor'), {display_order:0});
  card('Decor/Header', [0,310], [1022,184], V.rim, V.deep);
  plate('Decor/Header/Highlight', [0,88], [968,2], V.cyan, 2);
  for (const x of [-483,483]) plate(`Decor/Header/Accent${x<0?'L':'R'}`, [x,0], [4,140], V.violet, 2);
  card('Decor/GoodCard', [-354,63], [248,116], V.goodRim, V.surface);
  // 2026-10-15: the lock has no blue zone; this card now explains the red remainder.
  card('Decor/PerfectCard', [354,63], [248,116], V.badRim, V.surface);
  card('Decor/OtherCard', [-354,-76], [248,112], V.rim, V.surface);
  card('Decor/DirectionCard', [354,-76], [248,112], V.rim, V.surface);
  for (const [name,pos,size,font] of [
    ['LegendGood',[-354,85],[224,40],28], ['LegendPerfect',[354,85],[224,40],28],
    ['SideNoteLeft',[-354,-76],[216,90],24], ['SideNoteRight',[354,-76],[216,90],24]
  ]) {
    b.patch(p(name), {pos,rect_size:size});
    b.patchComponent(p(name), TYPE+'TextGUIRendererComponent', {FontSize:font,MinSize:font-2,MaxSize:font});
  }
  for (const [name,color] of [['LegendGood','#54D16B'],['LegendPerfect','#DB4D45']]) {
    b.patch(p(name+'/Swatch'), {pos:[0,-47],rect_size:[190,18]});
    b.patchComponent(p(name+'/Swatch'), TYPE+'SpriteGUIRendererComponent', {Color:hex(color)});
    b.patchComponent(p(name), TYPE+'TextGUIRendererComponent', {FontColor:hex(V.text)});
  }
  card('Footer', [0,-300], [1022,240], V.rim, V.deep, 1);
  plate('Footer/TopLight', [0,115], [974,2], V.cyan, 2);
  card('Footer/ProgressBed', [0,37], [944,70], V.rim, V.well, 2);
  card('Footer/HitCard', [-346,-50], [270,88], V.rim, V.surface, 2);
  card('Footer/InputCard', [346,-50], [270,88], V.rim, V.surface, 2);
  card('Footer/ActionRim', [0,-48], [352,100], V.cyanSoft, V.rim, 3);

  const track=p('Track');
  b.patch(track, {pos:[0,20],rect_size:[392,392]});
  const circle=(radius,n=96)=>Array.from({length:n},(_,i)=>{const a=i*Math.PI*2/n;return [Math.sin(a)*radius,Math.cos(a)*radius];});
  b.polygon(track+'/Disc', {points:circle(194).reverse(),rect_size:[392,392],color:V.well});
  for (const [name,r,width,color] of [['InnerRim',179,2,V.rim]]) {
    const points=circle(r);points.push(points[0]);
    b.line(track+'/'+name,{points:points.map(pos=>({pos,width,color})),rect_size:[392,392],is_flexible:false});
  }
  // The brass outer rim and 48 dotted ticks were removed on 2026-10-16; drop any copy the base patch authored.
  for (const name of ['OuterRim',...Array.from({length:48},(_,i)=>`Tick${i+1}`)]) if (b.find(track+'/'+name)) b.remove(track+'/'+name);
  // A single pixel surface paints the angular bands (green + red since 2026-10-15) with exact, flat boundaries.
  for (const name of ['Dial','ZoneYellow','TargetArc','PerfectArc']) b.patch(track+'/'+name,{enable:false});
  b.setComponentEnabled(track+'/ZoneRed',TYPE+'LineGUIRendererComponent',false);
  b.empty(track+'/ZoneRed/Pixels',{pos:[0,0],rect_size:[354,354]});
  b.upsertComponent(track+'/ZoneRed/Pixels',TYPE+'PixelGUIRendererComponent',{Enable:true,Width:1,Height:1,RaycastTarget:false});
  b.patch(track+'/Needle',{rect_size:[8,166]});
  b.patchComponent(track+'/Needle',TYPE+'SpriteGUIRendererComponent',{Color:hex(V.cyan)});
  b.patch(track+'/Needle/Tip',{pos:[0,166],rect_size:[24,24]});
  // Static dial/lock shapes use the same proven vector-to-pixel path as mining.
  for(const e of b.listEntities().filter(e=>e.path.startsWith('/ui/ManualExplorationUI/'+BASE+'/Track/'))) {
    const type=b.hasComponent(e.path,TYPE+'PolygonGUIRendererComponent')?TYPE+'PolygonGUIRendererComponent'
      : b.hasComponent(e.path,TYPE+'LineGUIRendererComponent')?TYPE+'LineGUIRendererComponent':null;
    if(!type || /\/(Dial|ZoneRed|ZoneYellow|TargetArc|PerfectArc)$/.test(e.path)) continue;
    b.setComponentEnabled(e.path,type,false);
    b.empty(e.path+'/Pixels',{pos:[0,0],rect_size:[1,1]});
    b.upsertComponent(e.path+'/Pixels',TYPE+'PixelGUIRendererComponent',{Enable:true,Width:1,Height:1,RaycastTarget:false});
    b.patch(e.path+'/Pixels',{display_order:-1});
  }
  return b;
}
function hex(value) { const n=parseInt(value.slice(1),16);return {r:(n>>16)/255,g:((n>>8)&255)/255,b:(n&255)/255,a:1}; }
function applyRedLegend(b) {
  // Focused step: recolor only the right legend card for the green/red lock dial.
  const p = name => `${BASE}/${name}`;
  for (const [name,color] of [['Decor/PerfectCard','#9C4A44'],['Decor/PerfectCard/Inset','#3A1C1A'],['LegendPerfect/Swatch','#DB4D45']])
    b.patchComponent(p(name), TYPE+'SpriteGUIRendererComponent', {Color:hex(color)});
  return b;
}
function applyVaultTheme(b) {
  // Focused, idempotent recolor of the existing lock panel into the starlight-vault palette.
  const p = name => `${BASE}/${name}`;
  const sprite = (name, color) => b.patchComponent(p(name), TYPE+'SpriteGUIRendererComponent', {Color:hex(color)});
  const poly = (name, color) => b.patchComponent(p(name), TYPE+'PolygonGUIRendererComponent', {Color:hex(color)});
  for (const [name,rim,fill] of [['Decor/Header',V.rim,V.deep],['Decor/GoodCard',V.goodRim,V.surface],
    ['Decor/PerfectCard',V.badRim,V.surface],['Decor/OtherCard',V.rim,V.surface],['Decor/DirectionCard',V.rim,V.surface],
    ['Footer',V.rim,V.deep],['Footer/ProgressBed',V.rim,V.well],['Footer/HitCard',V.rim,V.surface],
    ['Footer/InputCard',V.rim,V.surface],['Footer/ActionRim',V.cyanSoft,V.rim]]) { sprite(name, rim); sprite(name+'/Inset', fill); }
  sprite('Decor/Header/Highlight', V.cyan); sprite('Footer/TopLight', V.cyan);
  for (const side of ['L','R']) sprite('Decor/Header/Accent'+side, V.violet);
  for (const name of ['LegendGood','LegendPerfect']) b.patchComponent(p(name), TYPE+'TextGUIRendererComponent', {FontColor:hex(V.text)});
  for (const name of ['SideNoteLeft','SideNoteRight','Hint']) b.patchComponent(p(name), TYPE+'TextGUIRendererComponent', {FontColor:hex(V.muted)});
  poly('Track/Disc', V.well); poly('Track/Mechanism', V.deep); poly('Track/Mechanism/Body', V.lockBody);
  poly('Track/Mechanism/Face', V.lockFace); poly('Track/Mechanism/Keyhole', V.deep); poly('Track/Mechanism/KeySlot', V.deep);
  poly('Track/Needle/Tip', V.needleTip); sprite('Track/Needle', V.cyan);
  for (const name of ['Track/InnerRim','Track/Mechanism/Edge','Track/Mechanism/Shackle']) {
    const line = b.getComponent(p(name), TYPE+'LineGUIRendererComponent');
    const color = name.endsWith('Shackle') ? V.lockBody : V.rim;
    b.patchComponent(p(name), TYPE+'LineGUIRendererComponent', {Points:line.Points.map(pt=>({...pt,Color:hex(color)}))});
  }
  return b;
}
module.exports={apply,applyRedLegend,applyVaultTheme,VAULT_THEME:V};
if(require.main===module) {
  const {workspaceSkill}=require('../lib/workspace_skill.cjs');
  const {UIBuilder}=require(workspaceSkill('msw-ui-system/scripts/msw_ui_builder.cjs'));
  // `--red-legend` / `--vault-theme` run only a focused recolor; the full apply is not idempotent on the current file.
  const step=process.argv[2]==='--red-legend'?applyRedLegend:process.argv[2]==='--vault-theme'?applyVaultTheme:apply;
  step(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui',{lint:true,strict:true});
}
