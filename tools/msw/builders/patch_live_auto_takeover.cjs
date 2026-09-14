// Adds live expedition takeover controls through the maintained UI builder.
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const mlua = 'RootDesk/MyDesk/Exploration/Auto/UI/LiveAutoExplorationUILogic.mlua';
for (const spec of [
  {file:'ui/ManualExplorationUI.ui', path:'ScreenRoot/Window/CommandPanel/TakeoverButton',
    prop:'MapTakeoverButton', anchor:'center', pos:[0,290], size:[386,92]},
  {file:'ui/ExpeditionPresentationUI.ui', path:'SafeArea/NodeScreen/TakeoverButton',
    prop:'CombatTakeoverButton', anchor:'bottom-right', pos:[-190,64], size:[280,88]},
]) {
  const b = UIBuilder.read(spec.file);
  if (!b.listEntities().some(e => e.path.endsWith('/'+spec.path))) {
    b.button(spec.path, '수동으로 전환', {anchor:spec.anchor, pivot:[.5,.5], pos:spec.pos,
      rect_size:spec.size, font_size:26, color:'#653122', bg_color:'#ffffff',
      image_ruid:'e22dca176e7c48b39d5b40554b546e22', sprite_type:1, enable:false});
  }
  b.patch(spec.path, {anchor:spec.anchor,pivot:[.5,.5],pos:spec.pos,rect_size:spec.size,
    display_order:1400,enable:false});
  b.patchComponent(spec.path, 'MOD.Core.TextGUIRendererComponent', {
    Font:'Maple',FontStyle:1,FontSize:26,BestFit:false,Overflow:1,
    HorizontalAlignment:2,VerticalAlignment:512,
  });
  b.write(spec.file, {bind:{mlua,props:{[spec.prop]:spec.path}}});
}
