'use strict';
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const {authorSkillStoneIcon} = require('./patch_skill_stone_icons.cjs');
function alignMailAssetGrid(b) {
  const U='MOD.Core.UITransformComponent',w='ScreenRoot/SafeArea/Window',page=w+'/PageHost/AssetPage';
  const bar=b.getComponent(w+'/CategoryBar',U),host=b.getComponent(w+'/PageHost',U);
  const origin=b.getComponent(page,U).anchoredPosition.y;
  // Both category and asset header targets are 88px high; their bands retain 16px clearance.
  const headerY=bar.anchoredPosition.y-44-16-44-host.anchoredPosition.y-origin;
  for(const n of ['Search','TabALL','TabCURRENCY','TabITEM','TabSKILL','TabEQUIPMENT']){
    const p=page+'/'+n,t=b.getComponent(p,U);b.patch(p,{pos:[t.anchoredPosition.x,headerY]});
  }
  const grid=b.getComponent(page+'/Grid',U),bottom=grid.anchoredPosition.y-grid.RectSize.y/2;
  const top=headerY-44-16;
  b.patch(page+'/Grid',{pos:[grid.anchoredPosition.x,(top+bottom)/2],rect_size:[grid.RectSize.x,top-bottom]});
  return b;
}
function applyMailAssetGrid(b) {
  const host='ScreenRoot/SafeArea/Window/PageHost', page=host+'/AssetPage';
  b.panel(page,{pos:[0,0],rect_size:[1450,626],color:'#FFFFFF',alpha:1,enable:false});
  b.textInput(page+'/Search',{pos:[-515,262],rect_size:[400,88],font_size:23,char_limit:100,
    placeholder:'품목 이름 검색',color:'#1F2937',bg_color:'#F1F5F9'});
  const tabs=[['ALL','전체'],['CURRENCY','재화'],['ITEM','아이템'],['SKILL','스킬석'],['EQUIPMENT','장비']];
  tabs.forEach(([key,label],i)=>b.button(page+'/Tab'+key,label,{pos:[-201+i*202,262],rect_size:[186,88],
    font_size:24,color:'#1F2937',bg_color:'#DBEAFE'}));
  b.gridView(page+'/Grid',{pos:[0,-24],rect_size:[1450,452],fixed_count:14,fixed_type:0,
    cell_size:[88,88],spacing:[16,16],padding:[0,0,0,0],use_scroll:true,scroll_bar_visible:1,scroll_bar_thickness:8});
  const template=page+'/Grid/Template';
  b.button(template,'',{rect_size:[88,88],color:'#1F2937',bg_color:'#E2E8F0',enable:false});
  b.sprite(template+'/Icon',{pos:[0,9],rect_size:[60,60],image_ruid:'e4d8d71d4c9449c18a55ae1f0f275deb',
    sprite_type:0,color:'#FFFFFF',alpha:1,raycast:false});
  b.text(template+'/Label','',{pos:[0,-29],rect_size:[84,25],size:17,color:'#1F2937',overflow:1});
  b.patchComponent(template+'/Label','MOD.Core.TextGUIRendererComponent',{IsRichText:false});
  authorSkillStoneIcon(b,template+'/Icon');
  b.text(page+'/Count','',{pos:[0,-287],rect_size:[1420,40],size:22,color:'#475569',alignment:3});
  b.sprite(host+'/ActionPage/AssetIcon',{pos:[-615,214],rect_size:[88,88],image_ruid:'e4d8d71d4c9449c18a55ae1f0f275deb',
    sprite_type:0,color:'#FFFFFF',alpha:1,raycast:false,enable:false});
  authorSkillStoneIcon(b,host+'/ActionPage/AssetIcon');
  return alignMailAssetGrid(b);
}
module.exports={applyMailAssetGrid,alignMailAssetGrid};
if(require.main===module) applyMailAssetGrid(UIBuilder.read('ui/OperationsAdminUI.ui')).write('ui/OperationsAdminUI.ui');
