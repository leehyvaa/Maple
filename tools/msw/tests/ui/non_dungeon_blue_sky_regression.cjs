"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../../..');
const {UIBuilder}=require(path.join(root,'.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs'));
const {apply,targets,roles,isThemeTarget}=require(path.join(root,'tools/msw/builders/patch_non_dungeon_blue_sky.cjs'));
const {extra,shared}=require(path.join(root,'tools/msw/builders/complete_non_dungeon_blue_sky.cjs'));
const protectedGroups=['ManualExplorationUI','AutoExplorationUI','PartyStatusHudUI','ExpeditionPresentationUI','RewardSummaryUI','CombatReportUI','IllustratedLoadingUI'];
for(const n of protectedGroups)assert(!targets.includes(n)&&!extra.includes(n)&&!shared.includes(n),n);
const originalLog=console.log;console.log=()=>{};
let screens=0;
for(const n of [...new Set([...targets,...extra])].filter(n=>!shared.includes(n))){
 const b=UIBuilder.read(path.join(root,'ui',n+'.ui'));
 for(const e of b.listEntities()){
  const s=b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent');
  if(s?.Color?.a>0&&isThemeTarget(e))assert(!roles.has(s.ImageRUID?.DataId),'Legacy skin: '+e.path);
 }
 assert.equal(b.validate().filter(x=>x.severity==='error').length,0,n);screens++;
}
// A migration rerun must leave the complete home reference untouched, including
// invisible hit targets, resource chip, typography, geometry, and sibling order.
const home=UIBuilder.read(path.join(root,'ui/HeadquartersUI.ui'));
const homeSnapshot=()=>home.listEntities().filter(e=>!isThemeTarget(e)).map(e=>structuredClone(home.find(e.path)));
const homeBefore=homeSnapshot();
for(const residual of [false,true]){
 apply(home,()=>true,residual);
 assert.deepEqual(homeSnapshot(),homeBefore,'Migration changed the approved home reference');
}
assert(!home.find('ScreenRoot/Window/BlueSkyHeader'),'Home must not receive an extra title plate');
assert(home.find('ScreenRoot/Window/HeaderBg').jsonString.displayOrder<home.find('ScreenRoot/Window/ResourceChip').jsonString.displayOrder,'Header must stay behind the resource chip');
const catalog=fs.readFileSync(path.join(root,'RootDesk/MyDesk/Shared/UIShell/Screen/HubThemeCatalogLogic.mlua'),'utf8');
const groups=[...catalog.matchAll(/JSONDecode\(\[==\[(.*?)\]==\]\)/g)].map(m=>JSON.parse(m[1]));
assert.equal(groups.length,shared.length);
let entries=0;
for(const g of groups){
 assert(shared.includes(g.name));const b=UIBuilder.read(path.join(root,'ui',g.name+'.ui'));
 for(const row of g.rows){
  assert(b.find(row.p),'Missing shared entity: '+row.p);
  assert(row.old&&row.hub,'Missing reversible styles');
  if(row.old.s){const s=b.getComponent(row.p,'MOD.Core.SpriteGUIRendererComponent');assert.equal(s.ImageRUID.DataId,row.old.s.ruid);assert.deepEqual(s.Color,row.old.s.color);assert.equal(s.Type,row.old.s.type);}
  if(row.old.t){const t=b.getComponent(row.p,'MOD.Core.TextGUIRendererComponent');assert.equal(t.Font,row.old.t.font);assert.equal(t.FontSize,row.old.t.size);assert.deepEqual(t.FontColor,row.old.t.color);}
  if(row.old.enabled!==undefined){assert.equal(row.old.enabled,false);assert.equal(row.hub.enabled,true);assert.equal(b.find(row.p).jsonString.enable,false);}
  for(const style of [row.old,row.hub]){
   if(style.s){assert(Number.isInteger(style.s.type));assert(style.s.color);}
   if(style.t)assert(style.t.size>0);
  }
  entries++;
 }
}
const locale=fs.readFileSync(path.join(root,'RootDesk/MyDesk/Data/Catalogs/LocaleEconomyData.csv'),'utf8');
for(const key of ['name','source','level','remaining'])assert(locale.includes('ui.market.column_'+key+','));
assert(!locale.split(/\r?\n/).some(x=>/ui.market.column_(source|level|remaining),/.test(x)&&x.includes('??')));
const shop=UIBuilder.read(path.join(root,'ui/ShopUI.ui'));
for(let i=1;i<=6;i++)assert.equal(shop.getComponent('ScreenRoot/Window/ProductCard'+i+'/ProductDesc'+i,'MOD.Core.TextGUIRendererComponent').Overflow,1);
for(const [name,owner] of [['RuleCodexUI','ScreenRoot/SafeArea/Window'],['MagicEngravingUI','ScreenRoot/Window']]){
 const b=UIBuilder.read(path.join(root,'ui',name+'.ui')),u='MOD.Core.UITransformComponent';
 const w=b.getComponent(owner,u),t=b.getComponent(owner+'/Title',u),h=b.getComponent(owner+'/BlueSkyHeader',u);
 const bottom=t.anchoredPosition.y+(t.AnchorsMin.y-.5)*w.RectSize.y-t.Pivot.y*t.RectSize.y;
 assert(h.RectSize.y>=w.RectSize.y/2-bottom,'Header must contain the title including its pivot: '+name);
}
console.log=originalLog;console.log(JSON.stringify({screens,sharedGroups:groups.length,reversibleEntries:entries,protectedGroups:protectedGroups.length,result:'PASS'}));
