"use strict";
// Same hover target and tooltip skin as the dimension-crystal counter; preserve existing chip UUIDs.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const root=path.resolve(__dirname,'../../..');
const file=path.join(root,'ui/FacilityManagementUI.ui');
const b=UIBuilder.read(file), source=UIBuilder.read(path.join(root,'ui/ShopUI.ui'));
const original='ScreenRoot/Window/HeaderBar/CrystalTooltip';
const S='MOD.Core.SpriteGUIRendererComponent',T='MOD.Core.TextGUIRendererComponent';
const skin=source.getComponent(original,S);
for(const name of ['ScoutTicketChip','ScoutInstantChip']){
 const chip='ScreenRoot/Window/'+name,hover=chip+'/HoverArea',tip=chip+'/BalanceTooltip';
 b.button(hover,'',{pos:[0,0],rect_size:[150,72],bg_color:{r:1,g:1,b:1,a:0}});
 b.upsertComponent(hover,'MOD.Core.UITouchReceiveComponent');
 b.patchComponent(hover,'MOD.Core.ButtonComponent',{Transition:0});
 b.patch(hover,{display_order:10});
 b.sprite(tip,{pos:[0,-44],pivot:[0.5,1],rect_size:[320,124],image_ruid:skin.ImageRUID.DataId,enable:false});
 b.upsertComponent(tip,S,skin);
 b.patch(tip,{enable:false,display_order:20});
 for(const name of ['Body','Hint']){
  const p=tip+'/'+name,isBody=name==='Body';
  b.text(p,'',{anchor:isBody?'top-center':'bottom-center',pivot:[0.5,isBody?1:0],
   pos:[0,isBody?-20:10],rect_size:[290,isBody?64:28]});
  b.upsertComponent(p,T,source.getComponent(original+'/'+name,T));
  b.patch(p,{localize:false});
 }
}
b.write(file);
const check=UIBuilder.read(file);
for(const name of ['ScoutTicketChip','ScoutInstantChip']){
 const chip='ScreenRoot/Window/'+name;
 if(!check.hasComponent(chip+'/HoverArea','MOD.Core.UITouchReceiveComponent'))throw Error('missing hover receiver');
 if(check.find(chip+'/BalanceTooltip').jsonString.enable)throw Error('tooltip must start hidden');
}
console.log('Scout ticket tooltip builder checks passed');
