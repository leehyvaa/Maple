'use strict';
const {UIBuilder}=require('./project_ui_builder.cjs');
const U='MOD.Core.UITransformComponent', S='MOD.Core.SpriteGUIRendererComponent';
const B='MOD.Core.ButtonComponent', T='MOD.Core.TextGUIRendererComponent';
function copy(b,source,from,to) {
  const node=source.find(from).jsonString;
  if(!b.find(to)) b.empty(to);
  b.patch(to,{enable:node.enable,display_order:node.displayOrder});
  for(const component of node['@components']) b.upsertComponent(to,component['@type'],structuredClone(component));
}
function close(b,source,from,to) {
  for(const e of b.listEntities().filter(e=>e.path.startsWith(b.find(to).path+'/'))) b.patch(e.path,{enable:false});
  copy(b,source,from,to);
  if(b.hasComponent(to,T)) b.setComponentEnabled(to,T,false);
  for(const e of source.listEntities().filter(e=>e.path.startsWith(source.find(from).path+'/'))) {
    copy(b,source,e.path,to+e.path.slice(source.find(from).path.length));
  }
}
function supportShell(b) {
  const reference=UIBuilder.read('ui/QuestAchievementUI.ui'), w='ScreenRoot/Window';
  b.upsertComponent('ScreenRoot',U,structuredClone(reference.getComponent('ScreenRoot',U)));
  copy(b,reference,'ScreenRoot/Dim','ScreenRoot/Dim');
  // Same M footprint as missions; preserve the inquiry's content coordinates.
  const scale={x:1720/1640,y:900/960,z:1};
  b.patchComponent(w,U,{UIScale:scale,Scale:scale});
  // Reuse the HOME-family surface and header already used by the M mission panel.
  b.upsertComponent(w,S,structuredClone(reference.getComponent('ScreenRoot/SafeArea/Window',S)));
  copy(b,reference,'ScreenRoot/SafeArea/Window/ThemeHeader',w+'/ThemeHeader');
  b.patch(w+'/ThemeHeader',{pos:[0,425],rect_size:[1620,100],display_order:0});
  b.patch(w+'/Title',{pos:[-100,425],rect_size:[1220,60],display_order:50});
  b.patchComponent(w+'/Title',T,{FontColor:{r:1,g:1,b:1,a:1},VerticalAlignment:512});
  b.upsertComponent(w,B,{...structuredClone(reference.getComponent('ScreenRoot/SafeArea/Window',B)),Transition:0});
  close(b,reference,'ScreenRoot/SafeArea/Window/CloseButton',w+'/Close');
  b.patch(w+'/Close',{anchor:'top-right',pivot:[.5,.5],pos:[-64/scale.x,-64/scale.y],rect_size:[88,88],display_order:60});
  b.patchComponent(w+'/Close',U,{UIScale:{x:1/scale.x,y:1/scale.y,z:1}});
}
function operationsShell(b) {
  const reference=UIBuilder.read('ui/ExpeditionMaintenanceUI.ui');
  const w='ScreenRoot/SafeArea/Window', source='ScreenRoot/Window';
  b.upsertComponent('ScreenRoot',U,structuredClone(reference.getComponent('ScreenRoot',U)));
  b.patch('ScreenRoot/SafeArea',{anchor:'stretch',pos:[0,0]});
  b.patchComponent('ScreenRoot/SafeArea',U,{OffsetMin:{x:0,y:0},OffsetMax:{x:0,y:0}});
  b.patch('ScreenRoot/Dim',{enable:false});
  b.patchComponent(w,S,{Enable:false});
  for(const name of ['LargeScreenSurface','WarehouseHeader']) {
    copy(b,reference,source+'/'+name,w+'/'+name);
    b.patch(w+'/'+name,{enable:true});
    b.patchComponent(w+'/'+name,S,{Enable:true});
  }
  b.patch(w+'/LargeScreenSurface',{display_order:-2});
  b.patch(w+'/WarehouseHeader',{display_order:-1});
  close(b,reference,source+'/CloseButton',w+'/CloseButton');
  b.patchComponent(w+'/Title',T,{FontColor:{r:1,g:1,b:1,a:1},FontSize:44,BestFit:false});
  b.patch(w+'/Title',{display_order:50});
  b.patch(w+'/CloseButton',{display_order:60});
  const skin=b.getComponent(w+'/SupportInboxButton',S);
  for(const [name,label,x] of [['SupportInboxButton','문의함',-550],['AccountsButton','전체 계정 목록',0],['ExportAllButton','전체 내보내기',550]]) {
    b.button(w+'/'+name,label,{pos:[x,307],rect_size:[500,60],font_size:25,color:'#493725'});
    b.upsertComponent(w+'/'+name,S,structuredClone(skin));
    b.patchComponent(w+'/'+name,T,{Font:'Maple',IsLocalizationKey:false,Text:label});
  }
  for(const name of ['Intro','Tutorial','Invasion']) b.patch(w+'/'+name,{pos:[b.getComponent(w+'/'+name,U).anchoredPosition.x,235],rect_size:[345,56]});
  b.patch(w+'/QuickTitle',{pos:[-685,235],rect_size:[240,56]});
  for(let i=1;i<=6;i++) b.patch(w+'/Tab'+i,{pos:[-660+(i-1)*264,140],rect_size:[248,72]});
  b.patch(w+'/Content',{pos:[0,-110]});
  b.patchComponent(w+'/Content',U,{UIScale:{x:1,y:.85,z:1},Scale:{x:1,y:.85,z:1}});
  b.patch(w+'/StatusText',{pos:[0,-430],rect_size:[1550,32]});
}
module.exports={supportShell,operationsShell};
