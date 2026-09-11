const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
function patchHeaderLayout(b) {
  const root='ScreenRoot/Window', command=root+'/CommandPanel', header=root+'/HeaderStatus';
  // One non-rendering layout root keeps the resource bindings and delta templates intact.
  b.patch(header,{anchor:'middle-center',pivot:[0.5,0.5],pos:[0,0],rect_size:[1840,1000]});
  b.patch(header+'/SupplyChip',{pos:[560,0]});
  b.patch(header+'/MobilityChip',{pos:[740,0]});
  b.patch(header+'/ClosureChip',{pos:[650,310]});
  b.patch(header+'/PortStatusBadge',{pos:[650,374],rect_size:[416,28]});
  b.patch(command+'/StatusText',{pos:[0,-70],rect_size:[370,52]});
  b.patch(command+'/RivalSummaryText',{pos:[0,-130],rect_size:[360,46]});
  if(b.find(command+'/LegendText')) b.patch(command+'/LegendText',{pos:[0,-188],rect_size:[366,132]});
  b.patch(root+'/ThemeBadge',{enable:false});
  const old=root+'/MapPanel/AbandonButton', target=root+'/AbandonButton';
  if(b.find(old)) {
    if(!b.find(target)) {
      const source=b.find(old).jsonString;
      b.empty(target,{enable:source.enable,visible:source.visible});
      for(const component of source['@components']) b.upsertComponent(target,component['@type'],component);
    }
    b.remove(old);
  }
  b.patch(target,{anchor:'top-right',pivot:[1,1],pos:[-122,-18],rect_size:[190,88],display_order:1500});
  return b;
}
function patchJournal(b) {
  patchHeaderLayout(b);
  const root='ScreenRoot/Window', map=root+'/MapPanel', graph=map+'/GraphClip/GraphHost';
  b.patch(map,{pos:[-245,55],rect_size:[1320,590]});
  for(const p of [map+'/GraphClip',graph,graph+'/EdgeLayer',graph+'/NodeLayer',graph+'/RivalLayer'])
    b.patch(p,{rect_size:[1320,590],offset_min:[0,0],offset_max:[0,0]});
  const journal=root+'/Journal';
  b.panel(journal,{pos:[-245,-352],rect_size:[1320,190],color:'#211B15',alpha:0.94,raycast:true,display_order:30});
  b.text(journal+'/Title','',{anchor:'top-left',pos:[18,-8],rect_size:[760,28],size:20,color:'#D6BF8F',alignment:3});
  b.button(journal+'/Latest','',{anchor:'top-right',pos:[-16,-4],rect_size:[180,34],font_size:18,bg_color:'#4A3E2B'});
  b.gridView(journal+'/Rows',{anchor:'top-left',pos:[12,-40],rect_size:[1292,138],cell_size:[1264,26],fixed_count:1,fixed_type:0,spacing:[0,1],use_scroll:true,scroll_bar_visible:1,scroll_bar_thickness:10});
  b.text(journal+'/RowTemplate','',{rect_size:[1264,26],size:20,color:'#EBDDC5',alignment:0,overflow:1,enable:false});
  b.patchComponent(journal+'/RowTemplate','MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsRichText:false});
  b.empty(graph+'/FootprintLayer',{anchor:'stretch',rect_size:[1320,590],display_order:850});
  b.sprite(graph+'/FootprintLayer/Template',{rect_size:[32,40],image_ruid:'d6472fa501f54833b037f1af514594f6',sprite_type:0,color:'#F3D495',alpha:0.85,raycast:true,enable:false});
  b.upsertComponent(graph+'/FootprintLayer/Template','MOD.Core.UITouchReceiveComponent',{Enable:true});
  b.sprite(graph+'/FootprintLayer/Template/Glow',{rect_size:[50,58],image_ruid:'d6472fa501f54833b037f1af514594f6',sprite_type:0,color:'#FFF7CF',alpha:1,raycast:false,enable:false});
  b.upsertComponent(graph+'/FootprintLayer/Template/Glow','MOD.Core.CanvasGroupComponent',{GroupAlpha:0,BlocksRaycasts:false,Interactable:false});
  b.polygon(graph+'/FootprintLayer/Template/BloodDrop',{pos:[22,-7],rect_size:[16,22],points:[[0,11],[-6,1],[-7,-3],[-5,-8],[0,-10],[5,-8],[7,-3],[6,1]],color:'#C94B4B',enable:false});
  b.panel(root+'/TraceTooltip',{rect_size:[520,230],color:'#211B15',alpha:0.98,raycast:false,enable:false,display_order:2600});
  b.text(root+'/TraceTooltip/Text','',{rect_size:[490,206],size:21,color:'#F3E5CA',alignment:3,overflow:1});
  return b;
}
module.exports={patchJournal,patchHeaderLayout};
if(require.main===module) patchJournal(UIBuilder.read('ui/ManualExplorationUI.ui')).write('ui/ManualExplorationUI.ui',{
  bind:{mlua:'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua',props:{AbandonButton:'ScreenRoot/Window/AbandonButton'}}
});
