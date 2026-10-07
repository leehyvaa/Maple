'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {UIBuilder}=require('../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
test('dedicated freshness label fits the top beside title and above hint without changing status ownership',()=>{
 const b=UIBuilder.read('ui/OperationsAdminUI.ui'), root='ScreenRoot/SafeArea/Window/';
 const target=b.find(root+'DataFreshness');assert.ok(target);
 const t=b.getComponent(root+'DataFreshness','MOD.Core.UITransformComponent');
 assert.equal(t.anchoredPosition.y,385);assert.deepEqual(t.RectSize,{x:464,y:44});
 const left=t.anchoredPosition.x-t.RectSize.x/2, top=t.anchoredPosition.y+t.RectSize.y/2, bottom=t.anchoredPosition.y-t.RectSize.y/2;
 const title=b.getComponent(root+'PageTitle','MOD.Core.UITransformComponent');
 const hint=b.getComponent(root+'PageHint','MOD.Core.UITransformComponent');
 const close=b.getComponent(root+'CloseButton','MOD.Core.UITransformComponent');
 assert.ok(left>title.anchoredPosition.x+title.RectSize.x/2);
 assert.ok(bottom>hint.anchoredPosition.y+hint.RectSize.y/2);
 assert.ok(top<close.anchoredPosition.y-close.RectSize.y/2);
 const text=b.getComponent(root+'DataFreshness','MOD.Core.TextGUIRendererComponent');
 assert.equal(text.Font,'Maple');assert.equal(text.BestFit,true);assert.ok(text.MinSize>=18);
 assert.equal(b.hasComponent(root+'DataFreshness','MOD.Core.ButtonComponent'),false);
 assert.notEqual(b.getId(root+'DataFreshness'),b.getId(root+'StatusText'));
 const bounds=t=>({left:t.anchoredPosition.x-t.RectSize.x/2,right:t.anchoredPosition.x+t.RectSize.x/2,
  bottom:t.anchoredPosition.y-t.RectSize.y/2,top:t.anchoredPosition.y+t.RectSize.y/2});
 const a=bounds(t);
 for(const sibling of ['PageTitle','PageHint','CloseButton','PrimaryAction']) {
  const c=bounds(b.getComponent(root+sibling,'MOD.Core.UITransformComponent'));
  assert.ok(a.right<=c.left||a.left>=c.right||a.top<=c.bottom||a.bottom>=c.top,
   'freshness must coexist with enabled normal-detail '+sibling);
 }
});

test('canonical additive builder recreates removed freshness label on temp copy and is idempotent',()=>{
 const fs=require('node:fs'),os=require('node:os'),path=require('node:path');
 const {applyDataFreshness}=require('../../builders/lib/operator_workspace_shell.cjs');
 const temp=fs.mkdtempSync(path.join(os.tmpdir(),'operator-freshness-'));
 try {
  const file=path.join(temp,'OperationsAdminUI.ui');
  fs.copyFileSync('ui/OperationsAdminUI.ui',file);
  const original=UIBuilder.read(file), header='ScreenRoot/SafeArea/Window/DataFreshness';
  const geometry=e=>original.getComponent(e.path,'MOD.Core.UITransformComponent');
  const baseline=new Map(original.listEntities().filter(e=>e.path!==original.find(header).path)
    .map(e=>[e.path,{id:original.getId(e.path),geometry:structuredClone(geometry(e))}]));
  original.remove(header);original.write(file);
  const rebuild=()=>{const b=UIBuilder.read(file);applyDataFreshness(b);b.write(file);};
  rebuild();const first=UIBuilder.read(file);assert.ok(first.find(header));
  for(const [entity,before] of baseline){
   assert.equal(first.getId(entity),before.id,'UUID changed: '+entity);
   assert.deepEqual(first.getComponent(entity,'MOD.Core.UITransformComponent'),before.geometry,'layout changed: '+entity);
  }
  const expected=first.build();rebuild();assert.deepEqual(UIBuilder.read(file).build(),expected);
 } finally {fs.rmSync(temp,{recursive:true,force:true});}
});
