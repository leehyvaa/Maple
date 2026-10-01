const test=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {UIBuilder}=require('../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const {inventory,excluded}=require('../../builders/generate_ui_tour.cjs');
const original=console.log;console.log=()=>{};const data=inventory();console.log=original;
test('every UI file has user preview coverage or an explicit exclusion',()=>{
  for(const file of data.files){const key=file.replace(/\.ui$/,'');assert.ok(excluded[key]||data.pages.some(p=>p.group===key),key);}
  assert.ok(data.pages.length>100);
  assert.ok(!data.pages.some(p=>/OperationsAdmin|OperatorCommand|ReferenceUI/.test(p.group)||/\/Inbox(?:\/|$)/.test(p.focus)));
});
test('conditional user popup owners and four real minigames are covered',()=>{
  const focus=data.pages.map(p=>'/ui/'+p.group+'/'+p.focus);
  const catalog=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua','utf8');
  for(const row of catalog.matchAll(/\{ screen = "([^"]+)", owner = "([^"]+)"[^\n]+size = "([SM])"/g)){
    if(/SUPPORT_INBOX|OPERATIONS_ADMIN|OPERATOR_COMMAND|MINIGAME_TEST|SKILL_SHOWCASE/.test(row[1])||/OperationsAdmin|OperatorCommand|\/Inbox/.test(row[2]))continue;
    assert.ok(focus.includes(row[2])||focus.some(p=>p.startsWith(row[2]+'/')),row[2]);
  }
  for(const name of ['ArrowPanel','LockPanel','MiningPanel','SpikePanel'])assert.ok(focus.some(p=>p.endsWith('/'+name)),name);
  for(const page of ['/ui/ExpeditionPresentationUI/LoadingOverlay','/ui/ExpeditionPresentationUI/SubmittingOverlay','/ui/MotionOverlayGroup/RewardBurst'])assert.ok(focus.includes(page),page);
});
test('catalog source metadata is current and strips every authored custom/input component',()=>{
  const src=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Testing/UITourCatalogLogic.mlua','utf8');
  assert.ok(src.includes(JSON.stringify({types:data.scriptTypes})));
  assert.ok(data.scriptTypes.includes('script.UIPaginationItem'));
  for(const g of data.groups){assert.ok(src.includes(JSON.stringify(g)),g.key);const b=UIBuilder.read('ui/'+g.key+'.ui');
    for(const node of g.nodes){for(const c of b.find(node.path).jsonString['@components']||[]){
      if(c['@type'].startsWith('script.')||/(ButtonComponent|UITouchReceiveComponent|TextGUIRendererInputComponent|SliderComponent|JoystickComponent|GridViewComponent)$/.test(c['@type']))assert.ok(node.remove.includes(c['@type']),g.key+'/'+node.path);
    }}
  }
});
test('preview serialization preserves scale and leaves the whole canvas above the toolbar',()=>{
  const b=UIBuilder.read('ui/UITourUI.ui');
  const p=b.getComponent('ScreenRoot/PreviewHost','MOD.Core.UITransformComponent');
  const toolbar=b.getComponent('ScreenRoot/Toolbar','MOD.Core.UITransformComponent');
  assert.deepEqual(p.Scale,p.UIScale);
  assert.equal(p.UIScale.x,.78);assert.equal(p.UIScale.y,.78);
  assert.ok(p.anchoredPosition.y+p.RectSize.y*p.UIScale.y/2<=540);
  assert.ok(p.anchoredPosition.y-p.RectSize.y*p.UIScale.y/2>=toolbar.anchoredPosition.y+toolbar.RectSize.y/2);
});
test('operations entry and tour navigation controls are wired; preview blocks input',()=>{
  const ops=UIBuilder.read('ui/OperationsAdminUI.ui'),ui=UIBuilder.read('ui/UITourUI.ui');
  assert.ok(ops.hasComponent('ScreenRoot/SafeArea/Window/OpsHeader/UITourButton','MOD.Core.ButtonComponent'));
  for(const name of ['Previous','Next','Close'])assert.ok(ui.hasComponent('ScreenRoot/Toolbar/'+name,'MOD.Core.ButtonComponent'));
  assert.equal(ui.getComponent('ScreenRoot/PreviewHost','MOD.Core.CanvasGroupComponent').Interactable,false);
  const runtime=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Testing/UITourUILogic.mlua','utf8');
  assert.ok(!/GetBridge|Request[A-Z]|SaveAtomic|DataStorage/.test(runtime));
  assert.match(runtime,/Navigate\("OPEN_UI_TOUR"/);
  assert.match(runtime,/Navigate\("OPEN_OPERATIONS_ADMIN"/);
  assert.match(runtime,/DisconnectEvent/);
  const route=fs.readFileSync('RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenRouteLogic.mlua','utf8');
  assert.match(route,/handlers.OPEN_UI_TOUR[\s\S]*?not Environment:IsMakerPlay\(\) or Environment:IsPublishedPlay\(\)/);
});
