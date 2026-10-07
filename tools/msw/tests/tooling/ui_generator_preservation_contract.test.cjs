'use strict';
const test=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const {createRequire}=require('node:module');
const root=path.resolve(__dirname,'../../../..');
const {UIBuilder}=require('../../builders/lib/project_ui_builder.cjs');
const {applyPolicy,safePanelFor}=require('../../builders/lib/ui_nine_slice_policy.cjs');
const {applyProgressPolicy}=require('../../builders/lib/ui_progress_policy.cjs');
const {applySolidStripPolicy,SOLID_RUID}=require('../../builders/lib/ui_solid_strip_policy.cjs');
const S='MOD.Core.SpriteGUIRendererComponent',U='MOD.Core.UITransformComponent';
const blue=require('../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
const r=Object.fromEntries(blue.assets.map(a=>[a.id,a.ruid]));

// Execute actual authoring against actual authored trees, with disk/binding writes disabled.
function author(file,group){
 const source=path.join(root,'tools/msw/builders',file),localRequire=createRequire(source);
 const b=UIBuilder.read(path.join(root,'ui',group+'.ui'));
 const ids=new Map(b.listEntities().map(e=>[e.path,b.getId(e.path)]));
 b.write=function(){applyPolicy(this);applyProgressPolicy(this);applySolidStripPolicy(this);return this;};
 const fakeBuilder=function(){throw new Error('Existing UI must be loaded, not replaced');};
 fakeBuilder.read=()=>b;
 const run=()=>vm.runInNewContext(fs.readFileSync(source,'utf8'),{
  require:n=>n.endsWith('project_ui_builder.cjs')?{UIBuilder:fakeBuilder}:localRequire(n),
  __dirname:path.dirname(source),process,console:{log(){},warn(){}},
 });
 run();for(const [p,id]of ids)assert.equal(b.getId(p),id,p);
 const first=JSON.stringify(b.build());run();assert.equal(JSON.stringify(b.build()),first,'Repeat authoring drift');
 for(const [p,id]of ids)assert.equal(b.getId(p),id,p);
 assert.equal(b.validate().filter(x=>x.severity==='error').length,0);
 return b;
}

test('boss recap regeneration keeps UUIDs and the slice-safe highlight',()=>{
 const b=author('build_boss_victory_ui.cjs','BossVictoryUI');
 const p='ScreenRoot/Stage/Board/Rows/RowTemplate/Highlight';
 assert.equal(b.getComponent(p,S).ImageRUID.DataId,safePanelFor[r['panel-row']]);
 assert.deepEqual(b.getComponent(p,U).RectSize,{x:1040,y:56});
 assert.equal(b.getComponent(p,S).RaycastTarget,false);
});

test('mastery regeneration keeps UUIDs and left-pivoted light EXP strips',()=>{
 const b=author('build_skill_mastery_ui.cjs','SkillMasteryUI');
 for(let i=1;i<=5;i++){
  const p=`Window/RowContainer/Row${i}/ExpBarBg`,fill=p+'/ExpBarFill';
  for(const node of [p,fill])assert.equal(b.getComponent(node,S).ImageRUID.DataId,SOLID_RUID);
  assert.deepEqual(b.getComponent(fill,U).Pivot,{x:0,y:.5});
  assert.deepEqual(b.getComponent(fill,U).RectSize,{x:300,y:22});
  assert.equal(b.getComponent(p,S).RaycastTarget,false);
 }
 const close='Window/CloseButton';
 assert.equal(b.getComponent(close+'/TouchArea',S).RaycastTarget,true);
 assert.deepEqual(b.getComponent(close+'/TouchArea',U).RectSize,{x:88,y:88});
});

test('maintenance tooltip regeneration preserves the current card skin and pointer ownership',()=>{
 const script=path.join(root,'tools/msw/builders/patch_shared_skill_tooltips.cjs'),localRequire=createRequire(script);
 const authored=new Map();
 const load=file=>{
  if(!authored.has(file)){
   const b=UIBuilder.read(file);b.write=function(){return this;};authored.set(file,b);
  }
  return authored.get(file);
 };
 const file=path.join(root,'ui/ExpeditionMaintenanceUI.ui'),b=load(file),p='ScreenRoot/SkillTooltip';
 const ids=new Map(b.listEntities().filter(e=>e.path.startsWith(b.find(p).path)).map(e=>[e.path,b.getId(e.path)]));
 const transform=structuredClone(b.getComponent(p,U));
 const skins=Object.fromEntries(['','/IconFrame','/IconFrame/Inset'].map(n=>[n,b.getComponent(p+n,S).ImageRUID.DataId]));
 const module={exports:{}};
 vm.runInNewContext(fs.readFileSync(script,'utf8'),{
  require:n=>n.endsWith('msw_ui_builder.cjs')?{UIBuilder:{read:load}}:localRequire(n),
  __dirname:path.dirname(script),module,console:{log(){}},
 });
 const apply=module.exports.apply;
 apply();const first=JSON.stringify(b.build());apply();assert.equal(JSON.stringify(b.build()),first);
 for(const [node,id]of ids)assert.equal(b.getId(node),id,node);
 assert.deepEqual(b.getComponent(p,U),transform,'Pointer-local card transform must survive');
 for(const [suffix,skin]of Object.entries(skins)){
  assert.equal(b.getComponent(p+suffix,S).ImageRUID.DataId,suffix?safePanelFor[skin]||skin:skin,p+suffix);
  assert.equal(b.getComponent(p+suffix,S).RaycastTarget,false,p+suffix);
 }
 assert.equal(b.getComponent(p+'/Divider',S).ImageRUID.DataId,SOLID_RUID,'Flat divider must not receive a paper panel frame');
 assert.equal(b.getComponent(p+'/Divider',S).RaycastTarget,false);
});

test('compact header close keeps visible art inside header and 88px input inside window',()=>{
 const b=UIBuilder.read(path.join(root,'ui/MutationDifficultyEditUI.ui'));
 const p='ScreenRoot/Window/CloseButton',c=b.getComponent(p,U),h=b.getComponent('ScreenRoot/Window/BlueSkyHeader',U);
 assert(c.anchoredPosition.y+c.RectSize.y/2<=-6);
 assert(c.anchoredPosition.y-c.RectSize.y/2>=-6-h.RectSize.y);
 const hit=b.getComponent(p+'/TouchArea',U);
 assert.equal(hit.RectSize.x,88);assert.equal(hit.RectSize.y,88);
 assert(c.anchoredPosition.y+44<=0);assert(c.anchoredPosition.x+44<=0);
 assert.equal(b.getComponent(p+'/TouchArea',S).RaycastTarget,true);
 assert.equal(b.getComponent(p+'/TouchArea',S).Color.a,0);
 assert.equal(b.hasComponent(p,'MOD.Core.ButtonComponent'),true);
});

test('maintenance skill icon producer also reapplies the same tooltip skin after authoring',()=>{
 const b=UIBuilder.read(path.join(root,'ui/ExpeditionMaintenanceUI.ui'));
 const tip='ScreenRoot/SkillTooltip',id=b.getId(tip);
 require('../../builders/patch_maintenance_skill_icons.cjs').applyMaintenanceSkillIcons(b);
 assert.equal(b.getId(tip),id);
 assert.equal(b.getComponent(tip,S).ImageRUID.DataId,r['panel-content']);
 assert.equal(b.getComponent(tip+'/Divider',S).ImageRUID.DataId,SOLID_RUID);
 assert.equal(b.getComponent(tip,S).RaycastTarget,false);
 assert.equal(b.getComponent(tip,'MOD.Core.CanvasGroupComponent').BlocksRaycasts,false);
});

test('all shared tooltip producers retain the canonical panel/frame and original ownership',()=>{
 const source=path.join(root,'tools/msw/builders/patch_shared_skill_tooltips.cjs'),localRequire=createRequire(source);
 const authored=new Map(),ids=new Map(),geometry=new Map();
 const load=file=>{
  if(!authored.has(file)){
   const b=UIBuilder.read(file);b.write=function(){return this;};authored.set(file,b);
   ids.set(file,new Map(b.listEntities().map(e=>[e.path,b.getId(e.path)])));
  }return authored.get(file);
 };
 const module={exports:{}};
 vm.runInNewContext(fs.readFileSync(source,'utf8'),{
  require:n=>n.endsWith('msw_ui_builder.cjs')?{UIBuilder:{read:load}}:localRequire(n),
  __dirname:path.dirname(source),module,console:{log(){}}
 });
 for(const [group,card]of module.exports.cards){
  const b=load(path.join(root,'ui',group+'.ui'));
  geometry.set(group,{root:structuredClone(b.getComponent(card,U)),raycast:b.getComponent(card,S).RaycastTarget});
 }
 module.exports.apply();
 const first=new Map([...authored].map(([file,b])=>[file,JSON.stringify(b.build())]));
 module.exports.apply();
 for(const [group,card]of module.exports.cards){
  const file=path.join(root,'ui',group+'.ui'),b=authored.get(file);
  assert.equal(JSON.stringify(b.build()),first.get(file),'Shared generator reapply drift: '+group);
  for(const [p,id]of ids.get(file))assert.equal(b.getId(p),id,p);
  assert.deepEqual(b.getComponent(card,U),geometry.get(group).root);
  assert.equal(b.getComponent(card,S).RaycastTarget,geometry.get(group).raycast);
  assert.equal(b.getComponent(card,S).ImageRUID.DataId,r['panel-content']);
  for(const suffix of ['/IconFrame','/IconFrame/Inset']){
   assert.equal(b.getComponent(card+suffix,S).ImageRUID.DataId,safePanelFor[r['panel-content']]);
   assert.deepEqual(b.getComponent(card+suffix,S).Color,{r:1,g:1,b:1,a:1});
   assert.equal(b.getComponent(card+suffix,S).RaycastTarget,false);
  }
  assert.equal(b.getComponent(card+'/Divider',S).ImageRUID.DataId,SOLID_RUID);
 }
});

test('reversible theme generation leaves shared skill cards with their existing owner',()=>{
 const source=path.join(root,'tools/msw/builders/complete_non_dungeon_blue_sky.cjs'),localRequire=createRequire(source);
 const cards=require('../../builders/patch_shared_skill_tooltips.cjs').cards;
 let captured;
 const module={exports:{}};
 const disk={...fs,writeFileSync:(file,code)=>{
  assert(file.endsWith('HubThemeCatalogLogic.mlua'),'Unexpected catalog producer write');captured=code;
 }};
 const native={UIBuilder:{read:file=>{
  const b=UIBuilder.read(file);b.write=function(){return this;};return b;
 }}};
 vm.runInNewContext(fs.readFileSync(source,'utf8'),{
  require:n=>n==='node:fs'?disk:n.endsWith('msw_ui_builder.cjs')?native:localRequire(n),
  __dirname:path.dirname(source),module,process,console:{log(){},warn(){}}
 });
 module.exports.build({sharedOnly:true});
 assert(captured,'Actual shared-only producer must emit a catalog');
 const groups=[...captured.matchAll(/JSONDecode\(\[==\[(.*?)\]==\]\)/gs)].map(m=>JSON.parse(m[1]));
 assert.equal(groups.length,10);assert(groups.some(g=>g.rows.length>0),'Ordinary screens keep reversible styles');
 for(const group of groups)for(const row of group.rows)for(const [owner,card]of cards){
  const prefix='/ui/'+owner+'/'+card;
  assert(row.p!==prefix&&!row.p.startsWith(prefix+'/'),'Theme catalog claimed a shared skill card: '+row.p);
 }
});
