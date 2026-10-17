// Adds live expedition takeover controls through the maintained UI builder.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const mlua = 'RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua';
// 2026-10-16: the map button keeps the 탐험 포기 look but sits inside the top-right corner of the node map
// (MapPanel centre -228,128, size 1416x776 → corner 480,516; 20 units in). 탐험 포기 stays in its header slot.
for (const spec of [
  {file:'ui/ManualExplorationUI.ui', path:'ScreenRoot/Window/CommandPanel/TakeoverButton',
    prop:'MapTakeoverButton', anchor:'center', pos:[356,452], size:[208,88], fontSize:24,
    color:'#fff8e8', imageRuid:'9bb8e4d004fb46bb9c1b528b3c1ebf9f'},
  {file:'ui/ExpeditionPresentationUI.ui', path:'SafeArea/NodeScreen/TakeoverButton',
    prop:'CombatTakeoverButton', anchor:'bottom-right', pos:[-190,64], size:[280,88], fontSize:26,
    color:'#653122', imageRuid:'e22dca176e7c48b39d5b40554b546e22'},
]) {
  const b = UIBuilder.read(spec.file);
  if (!b.listEntities().some(e => e.path.endsWith('/'+spec.path))) {
    b.button(spec.path, '수동으로 전환', {anchor:spec.anchor, pivot:[.5,.5], pos:spec.pos,
      rect_size:spec.size, font_size:spec.fontSize, color:spec.color, bg_color:'#ffffff',
      image_ruid:spec.imageRuid, sprite_type:1, enable:false});
  }
  b.patch(spec.path, {anchor:spec.anchor,pivot:[.5,.5],pos:spec.pos,rect_size:spec.size,
    display_order:1400,enable:false});
  b.patchComponent(spec.path, 'MOD.Core.TextGUIRendererComponent', {
    Font:'Maple',FontStyle:1,FontSize:spec.fontSize,BestFit:false,Overflow:1,
    HorizontalAlignment:2,VerticalAlignment:512,
  });
  b.write(spec.file, {bind:{mlua,props:{[spec.prop]:spec.path}}});
}
