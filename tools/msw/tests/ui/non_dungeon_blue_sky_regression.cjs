"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../../..');
const {UIBuilder}=require(path.join(root,'.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs'));
const {apply,targets,roles,isThemeTarget}=require(path.join(root,'tools/msw/builders/patch_non_dungeon_blue_sky.cjs'));
const {applySolidStripPolicy,stripRole}=require(path.join(root,'tools/msw/builders/lib/ui_solid_strip_policy.cjs'));
const {applyProgressPolicy,role:progressRole}=require(path.join(root,'tools/msw/builders/lib/ui_progress_policy.cjs'));
const {extra,shared}=require(path.join(root,'tools/msw/builders/complete_non_dungeon_blue_sky.cjs'));
const protectedGroups=['ManualExplorationUI','AutoExplorationUI','PartyStatusHudUI','ExpeditionPresentationUI','RewardSummaryUI','CombatReportUI','IllustratedLoadingUI'];
for(const n of protectedGroups)assert(!targets.includes(n)&&!extra.includes(n)&&!shared.includes(n),n);
// Maker serializes component colors with float precision; compare policy values semantically.
function samePolicy(actual,expected,label){
 if(typeof actual==='number'&&typeof expected==='number'){assert(Math.abs(actual-expected)<1e-7,label);return;}
 if(actual&&expected&&typeof actual==='object'&&typeof expected==='object'){assert.deepEqual(Object.keys(actual).sort(),Object.keys(expected).sort(),label);for(const key of Object.keys(expected))samePolicy(actual[key],expected[key],label+'.'+key);return;}
 assert.deepEqual(actual,expected,label);
}
const originalLog=console.log;console.log=()=>{};
let screens=0;
for(const n of [...new Set([...targets,...extra])].filter(n=>!shared.includes(n))){
 const b=UIBuilder.read(path.join(root,'ui',n+'.ui'));
 const progress=b.listEntities().filter(e=>progressRole(e.path)||stripRole(b,e.path)).map(e=>({path:e.path,s:structuredClone(b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent')),slider:structuredClone(b.getComponent(e.path,'MOD.Core.SliderComponent'))}));
 applyProgressPolicy(b);applySolidStripPolicy(b);
 for(const e of progress){samePolicy(e.s,b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent'),e.path+' progress policy');samePolicy(e.slider,b.getComponent(e.path,'MOD.Core.SliderComponent'),e.path+' slider policy');}
 for(const e of b.listEntities()){
  const s=b.getComponent(e.path,'MOD.Core.SpriteGUIRendererComponent');
  if(s?.Color?.a>0&&isThemeTarget(e)&&!progressRole(e.path)&&!stripRole(b,e.path))assert(!roles.has(s.ImageRUID?.DataId),'Legacy skin: '+e.path);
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
const {readCsv}=require(path.join(root,'tools/msw/builders/dataset_generation_support.cjs'));
const assetRows=readCsv(path.join(root,'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv')).rows;
const assetRuids=new Map(assetRows.map(row=>[row.assetKey,row.ruid]));
function resolvedRuid(value){if(!value.startsWith('asset:'))return value;const ruid=assetRuids.get(value.slice(6));assert.ok(ruid,'Missing registered theme reference '+value);assert.match(ruid,/^[a-f0-9]{32}$/);return ruid;}
assert.match(catalog,/method table ResolveAssetReferences\(table source\)/);
const groups=[...catalog.matchAll(/JSONDecode\(\[==\[(.*?)\]==\]\)/g)].map(m=>JSON.parse(m[1]));
assert.equal(groups.length,shared.length);
let entries=0;
for(const g of groups){
 assert(shared.includes(g.name));const b=UIBuilder.read(path.join(root,'ui',g.name+'.ui'));
 for(const row of g.rows){
  assert(b.find(row.p),'Missing shared entity: '+row.p);
  assert(row.old&&row.hub,'Missing reversible styles');
  if(row.old.s){const s=b.getComponent(row.p,'MOD.Core.SpriteGUIRendererComponent');assert.equal(s.ImageRUID.DataId,resolvedRuid(row.old.s.ruid));samePolicy(s.Color,row.old.s.color,row.p+' sprite color');assert.equal(s.Type,row.old.s.type);}
  if(row.old.t){const t=b.getComponent(row.p,'MOD.Core.TextGUIRendererComponent');assert.equal(t.Font,row.old.t.font);assert.equal(t.FontSize,row.old.t.size);samePolicy(t.FontColor,row.old.t.color,row.p+' text color');}
  if(row.old.enabled!==undefined){assert.equal(row.old.enabled,false);assert.equal(row.hub.enabled,true);assert.equal(b.find(row.p).jsonString.enable,false);}
  for(const style of [row.old,row.hub]){
   if(style.s){resolvedRuid(style.s.ruid);assert(Number.isInteger(style.s.type));assert(style.s.color);}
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
