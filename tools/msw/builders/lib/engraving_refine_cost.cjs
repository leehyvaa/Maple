'use strict';
const path=require('node:path');
const {UIBuilder}=require('./project_ui_builder.cjs');
function applyEngravingRefineCost(b) {
  const root=path.resolve(__dirname,'../../../..');
  const home=UIBuilder.read(path.join(root,'ui/HeadquartersUI.ui'));
  const r='ScreenRoot/Window/ActionPanel/RefineGroup';
  const goldRuid=home.getComponent('ScreenRoot/Window/MesoIcon','MOD.Core.SpriteGUIRendererComponent').ImageRUID.DataId;
  b.sprite(r+'/GoldIcon',{anchor:'top-center',pivot:[0.5,1],pos:[148,-20],rect_size:[32,32],image_ruid:goldRuid,sprite_type:0,color:'#FFFFFF',raycast:false});
  b.text(r+'/GoldCostText','',{anchor:'top-center',pivot:[0.5,1],pos:[236,-23],rect_size:[132,32],size:24,color:'#20334F',bestfit:true,min_size:20,max_size:24});
  b.patchComponent(r+'/GoldCostText','MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsLocalizationKey:false});
  return b;
}
module.exports={applyEngravingRefineCost};
