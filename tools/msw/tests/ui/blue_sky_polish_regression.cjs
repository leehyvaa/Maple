"use strict";
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../../../..');
const {UIBuilder}=require(root+'/.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {groups,polish,buttonRuids}=require(root+'/tools/msw/builders/lib/blue_sky_polish.cjs');
const {shared}=require(root+'/tools/msw/builders/complete_non_dungeon_blue_sky.cjs');
const {apply}=require(root+'/tools/msw/builders/patch_non_dungeon_blue_sky.cjs');
const U='MOD.Core.UITransformComponent',S='MOD.Core.SpriteGUIRendererComponent';
const out=console.log;console.log=()=>{};
let buttons=0,headers=0,closeIcons=0;
for(const name of groups){
 const b=UIBuilder.read(root+'/ui/'+name+'.ui');
 if(shared.includes(name)){apply(b);polish(b,name);}
 for(const e of b.listEntities()){
  const s=b.getComponent(e.path,S);
  if(s&&buttonRuids.has(s.ImageRUID?.DataId)){assert.equal(s.Type,1,e.path);buttons++;}
  if(e.name!=='BlueSkyHeader'&&e.name!=='ThemeHeader')continue;
  const wp=e.path.substring(0,e.path.lastIndexOf('/')),w=b.getComponent(wp,U),h=b.getComponent(e.path,U);
  if(b.find(wp).jsonString.name!=='Window')continue;
  assert.equal(h.RectSize.x,w.RectSize.x-12,e.path+' width');
  assert.equal(h.anchoredPosition.y,-6,e.path+' top');
  assert.equal(s.Type,1,e.path+' rounded border');headers++;
  for(const n of ['Close','CloseButton']){
   const p=wp+'/'+n;if(!b.find(p))continue;
   const c=b.getComponent(p,U),top=c.anchoredPosition.y+c.RectSize.y/2,bottom=top-c.RectSize.y;
   assert(top<=-6&&bottom>=-6-h.RectSize.y,p+' outside header');
   const icon=['ThemeIcon','Icon','ThemeCloseIcon'].map(n=>p+'/'+n).find(p=>b.hasComponent(p,S));
   assert(icon,p+' missing close icon');
   assert(b.getComponent(icon,U).RectSize.x<=c.RectSize.x*.61,p+' oversized close icon');closeIcons++;
  }
 }
 assert.equal(b.validate().filter(e=>e.severity==='error').length,0,name);
}
const support=UIBuilder.read(root+'/ui/SupportInquiryUI.ui'),p='ScreenRoot/Window/Inbox/';
const card=support.getComponent(p+'DetailCard',U);
for(const n of ['Reference','Purchase','Details']){
 const c=support.getComponent(p+n,U);
 for(const axis of ['x','y'])assert(Math.abs(c.anchoredPosition[axis]-card.anchoredPosition[axis])+c.RectSize[axis]/2<=card.RectSize[axis]/2-12,n+' not contained');
}
for(const n of ['HeadquartersUI','ExpeditionMaintenanceUI','CharacterDetailUI','ExpeditionDispatchUI','FacilityManagementUI','QuestAchievementUI','ShopUI','TransferMarketUI','MailboxUI','ManualExplorationUI','AutoExplorationUI']){
 assert(!groups.includes(n),n+' reference must remain excluded');
 const b=UIBuilder.read(root+'/ui/'+n+'.ui'),before=JSON.stringify(b.build());polish(b,n);assert.equal(JSON.stringify(b.build()),before,n);
}
const catalog=fs.readFileSync(root+'/RootDesk/MyDesk/Shared/UIShell/Screen/HubThemeCatalogLogic.mlua','utf8');
const rows=[...catalog.matchAll(/JSONDecode\(\[==\[(.*?)\]==\]\)/g)].map(m=>JSON.parse(m[1]));
const codex=rows.find(g=>g.name==='RuleCodexUI');
const list=codex.rows.find(r=>r.p.endsWith('/TopicList'));
assert.equal(list.old.recycler.alignment,0);assert.equal(list.hub.recycler.alignment,1);
assert.equal(list.hub.recycler.padding.x,list.hub.recycler.padding.z);
console.log=out;console.log(JSON.stringify({result:'PASS',groups:groups.length,buttons,headers,closeIcons,referenceGroupsProtected:11}));
