const { UIBuilder } = require('./lib/project_ui_builder.cjs');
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
function patchFootprintTooltip(b) {
  const tip='ScreenRoot/Window/TraceTooltip', content=tip+'/Content';
  // Patch this subtree independently: do not restore the older full-screen layout on existing UIs.
  if (!b.find(tip)) b.panel(tip,{rect_size:[660,230],color:'#211B15',alpha:0.98,raycast:true,enable:false,display_order:2600});
  b.patch(tip,{rect_size:[660,230],enable:false});
  b.patchComponent(tip,'MOD.Core.SpriteGUIRendererComponent',{RaycastTarget:true});
  b.upsertComponent(tip,'MOD.Core.UITouchReceiveComponent',{Enable:true});
  if (b.find(tip+'/Text')) b.remove(tip+'/Text');
  b.scrollLayout(content,{anchor:'top-left',pos:[16,-16],rect_size:[628,198],layout_type:1,spacing:0,padding:[0,0,0,0],v_scroll_dir:3});
  b.upsertComponent(content,'MOD.Core.SpriteGUIRendererComponent',{
    ...b.getComponent(tip,'MOD.Core.SpriteGUIRendererComponent'),RaycastTarget:true,Color:{r:1,g:1,b:1,a:0}
  });
  b.patchComponent(content,'MOD.Core.ScrollLayoutGroupComponent',{ChildAlignment:0,ScrollBarVisible:1,ScrollBarThickness:10});
  b.upsertComponent(content,'MOD.Core.MaskComponent',{Enable:true,Shape:0,Padding:{left:0,right:0,top:0,bottom:0},Softness:{x:0,y:0}});
  b.text(content+'/Text','',{anchor:'top-left',pos:[0,0],rect_size:[612,198],size:21,color:'#F3E5CA',alignment:0,overflow:0});
  b.patchComponent(content+'/Text','MOD.Core.TextGUIRendererComponent',{IsRichText:false,BestFit:false,SizeFit:false});
  return b;
}
function patchJournalTouchTargets(b) {
  const journal='ScreenRoot/Window/Journal';
  const width=b.getComponent(journal,'MOD.Core.UITransformComponent').RectSize.x;
  // Keep the existing log viewport height; reserve a separate right-hand action
  // column instead of placing the larger button over the scroll hit area.
  const gridWidth=width-236, cellWidth=gridWidth-26;
  if (cellWidth < 400) throw new Error('Journal is too narrow for the touch action column');
  const rows=b.getComponent(journal+'/Rows','MOD.Core.UITransformComponent');
  const grid=b.getComponent(journal+'/Rows','MOD.Core.GridViewComponent');
  const template=b.getComponent(journal+'/RowTemplate','MOD.Core.UITransformComponent');
  b.patch(journal+'/Latest',{anchor:'top-right',pivot:[1,1],pos:[-16,-16],rect_size:[180,88]});
  b.patch(journal+'/Rows',{anchor:'top-left',pivot:[0,1],pos:[20,rows.anchoredPosition.y],rect_size:[gridWidth,rows.RectSize.y]});
  b.patchComponent(journal+'/Rows','MOD.Core.GridViewComponent',{CellSize:{x:cellWidth,y:grid.CellSize.y}});
  b.patch(journal+'/RowTemplate',{rect_size:[cellWidth,template.RectSize.y]});
  return b;
}
function patchFootprintAppearance(b) {
  const layer='ScreenRoot/Window/MapPanel/GraphClip/GraphHost/FootprintLayer';
  const template=layer+'/Template', backgrounds=layer+'/BackdropLayer';
  const S='MOD.Core.SpriteGUIRendererComponent';
  b.patch(template,{rect_size:[33,33]});
  b.patchComponent(template,S,{ImageRUID:{DataId:'e4aa3b7736c741fc851b058cc88248e2'},Color:{r:1,g:1,b:1,a:1}});
  b.patchComponent(template+'/Glow',S,{ImageRUID:{DataId:'e4aa3b7736c741fc851b058cc88248e2'}});
  // All plates share a lower sibling layer, so a later plate cannot dim an earlier footprint.
  const size=b.getComponent(layer,'MOD.Core.UITransformComponent').RectSize;
  if (!b.find(backgrounds)) b.empty(backgrounds,{anchor:'stretch',rect_size:[size.x,size.y],display_order:-1});
  b.patch(backgrounds,{anchor:'stretch',display_order:-1,enable:true});
  b.sprite(backgrounds+'/Template',{rect_size:[24,32],image_ruid:'2860136c06ab075439721c027de365af',
    sprite_type:1,color:'#0B1422',alpha:0.24,raycast:false,enable:false});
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
  b.button(journal+'/Latest','',{anchor:'top-right',pos:[-16,-16],rect_size:[180,88],font_size:24,bg_color:'#4A3E2B'});
  b.gridView(journal+'/Rows',{anchor:'top-left',pos:[12,-40],rect_size:[1292,138],cell_size:[1264,26],fixed_count:1,fixed_type:0,spacing:[0,1],use_scroll:true,scroll_bar_visible:1,scroll_bar_thickness:10});
  b.text(journal+'/RowTemplate','',{rect_size:[1264,26],size:20,color:'#EBDDC5',alignment:0,overflow:1,enable:false});
  b.patchComponent(journal+'/RowTemplate','MOD.Core.TextGUIRendererComponent',{Font:'Maple',IsRichText:false});
  b.empty(graph+'/FootprintLayer',{anchor:'stretch',rect_size:[1320,590],display_order:850});
  b.sprite(graph+'/FootprintLayer/Template',{rect_size:[24,40],image_ruid:'e4aa3b7736c741fc851b058cc88248e2',sprite_type:0,color:'#F3D495',alpha:0.85,raycast:true,enable:false});
  b.upsertComponent(graph+'/FootprintLayer/Template','MOD.Core.UITouchReceiveComponent',{Enable:true});
  b.sprite(graph+'/FootprintLayer/Template/Glow',{rect_size:[50,58],image_ruid:'e4aa3b7736c741fc851b058cc88248e2',sprite_type:0,color:'#FFF7CF',alpha:1,raycast:false,enable:false});
  b.upsertComponent(graph+'/FootprintLayer/Template/Glow','MOD.Core.CanvasGroupComponent',{GroupAlpha:0,BlocksRaycasts:false,Interactable:false});
  b.polygon(graph+'/FootprintLayer/Template/BloodDrop',{pos:[22,-7],rect_size:[16,22],points:[[0,11],[-6,1],[-7,-3],[-5,-8],[0,-10],[5,-8],[7,-3],[6,1]],color:'#C94B4B',enable:false});
  patchFootprintAppearance(b);
  patchFootprintTooltip(b);
  patchJournalTouchTargets(b);
  return b;
}
module.exports={patchJournal,patchHeaderLayout,patchFootprintTooltip,patchJournalTouchTargets,patchFootprintAppearance};
if(require.main===module) {
  const b=UIBuilder.read('ui/ManualExplorationUI.ui');
  if(process.argv.includes('--appearance-only')) patchFootprintAppearance(b).write('ui/ManualExplorationUI.ui');
  else if(process.argv.includes('--touch-only')) patchJournalTouchTargets(b).write('ui/ManualExplorationUI.ui');
  else if(process.argv.includes('--footprints-only')) patchFootprintTooltip(b).write('ui/ManualExplorationUI.ui');
  else patchJournal(b).write('ui/ManualExplorationUI.ui',{
    bind:{mlua:'RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua',props:{AbandonButton:'ScreenRoot/Window/AbandonButton'}}
  });
}
