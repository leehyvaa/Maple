const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {UIBuilder} = require('../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {apply, pruneRetiredArt} = require('../../builders/patch_arrow_dodge_ui.cjs');
const {inventory} = require('../../builders/generate_ui_tour.cjs');
const {localizeTourInventory} = require('../../builders/lib/tour_locale_refs.cjs');
const BASE = 'ScreenRoot/ActivityRoot/MiniGamePopup';
function quiet(fn) {
  const log=console.log; console.log=()=>{};
  try { return fn(); } finally { console.log=log; }
}

test('retired decoration cleanup preserves all live entities and is repeatable', () => quiet(() => {
  const b=UIBuilder.read('ui/ManualExplorationUI.ui');
  const before=new Map(b.listEntities().map(e=>[e.path,JSON.stringify(b.find(e.path))]));
  b.panel(BASE+'/ArrowPanel/Arena/Stone0_0',{enable:false});
  b.empty(BASE+'/ArrowPanel/Arena/Stone0_0/OldArt',{enable:true});
  pruneRetiredArt(b); pruneRetiredArt(b);
  assert.equal(b.listEntities().length,before.size);
  for(const e of b.listEntities())assert.equal(JSON.stringify(b.find(e.path)),before.get(e.path),e.path);
  for(const path of ['MiningPanel/Decor','MiningPanel/DecorB','MiningPanel/Footer','MiningPanel/FooterB'])
    assert.ok(b.find(BASE+'/'+path),path+' must retain both supported skins');
}));

test('reapplying arrow authoring preserves forest visibility and anchor identities', () => quiet(() => {
  const b=UIBuilder.read('ui/ManualExplorationUI.ui');
  const anchors=['Player','Player/Avatar','Arrow1','Telegraph1','HitFlash'];
  const ids=anchors.map(p=>b.getId(BASE+'/ArrowPanel/'+p));
  apply(b); const size=b.listEntities().length; apply(b);
  assert.equal(b.listEntities().length,size);
  anchors.forEach((p,i)=>assert.equal(b.getId(BASE+'/ArrowPanel/'+p),ids[i]));
  for(const p of ['Clearing','Clearing/Inner','Grass0','Grass7'])
    assert.equal(b.find(BASE+'/ArrowPanel/Arena/'+p).jsonString.enable,true,p);
  // 2026-10-15 square field: every edge is equally far from the player; bamboo/leaf ornaments and gold accents are gone.
  const rect=p=>{const s=b.getComponent(BASE+'/ArrowPanel/'+p,'MOD.Core.UITransformComponent').RectSize;return [s.x,s.y];};
  assert.deepEqual(rect('Arena'),[424,424]); assert.deepEqual(rect('Arena/Clearing'),[382,382]);
  for(const p of ['Arena/Stone0_0','Arena/Border','Player/Cloak','Telegraph1/Lane','Arena/Grass8','Arena/Grass15',
    'Arena/Bamboo00','Arena/Bamboo12','Arena/LeafTop0','Arena/LeafBottom7','Decor/Header/Accent','Decor/Footer/Accent'])
    assert.equal(b.find(BASE+'/ArrowPanel/'+p),null,p);
}));

test('manual exploration tour metadata matches the optimized UI', () => quiet(() => {
  const group=inventory().groups.find(g=>g.key==='ManualExplorationUI');
  localizeTourInventory({groups:[group],pages:[]},process.cwd(),{appendMissingTitles:false});
  const source=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Testing/UITourCatalogLogic.mlua','utf8');
  const match=source.match(/JSONDecode\(\[=\[(\{"key":"ManualExplorationUI".*?\})\]=\]\)/);
  assert.ok(match); assert.deepEqual(JSON.parse(match[1]),group);
}));
