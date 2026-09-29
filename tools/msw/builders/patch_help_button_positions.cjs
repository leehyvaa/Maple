// Reapply after the screen builders and patch_ui_dismiss_policy.cjs.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
function patchHelpButton(b,name) {
  const w = 'ScreenRoot/Window';
  const p = w + (name === 'ManualExplorationUI' ? '/RuleCodexButton' : '/ContextHelpButton');
  const scale = b.getComponent(w, 'MOD.Core.UITransformComponent').UIScale;
  const sx = scale.x || 1, sy = scale.y || 1;
  let anchor = 'top-left', pos = [64 / sx, -64 / sy];
  let neighbor = null;
  if (name === 'ManualExplorationUI') {
    neighbor = w+'/AbandonButton';
  } else {
    const home = b.find(w+'/DismissHomeButton');
    const back = b.find(w+'/CloseButton');
    if (home?.jsonString.enable) neighbor = w+'/DismissHomeButton';
    else if (back?.jsonString.enable
      && b.getComponent(w+'/CloseButton','MOD.Core.UITransformComponent').AnchorsMin.x === 0) {
      // Reserve the home position just as the runtime PositionHelpButton does.
      neighbor = home ? w+'/DismissHomeButton' : w+'/CloseButton';
    }
  }
  if (neighbor) {
    const t = b.getComponent(neighbor, 'MOD.Core.UITransformComponent');
    const anchors=['middle-center','middle-left','middle-right','top-center','top-left','top-right',
      'bottom-center','bottom-left','bottom-right'];
    anchor=anchors[t.AlignmentOption];
    if (!anchor) throw new Error('Help neighbor requires a fixed anchor');
    pos = [t.anchoredPosition.x + (1-t.Pivot.x)*t.RectSize.x*(t.UIScale?.x ?? 1) + 60 / sx,
      t.anchoredPosition.y + (0.5-t.Pivot.y)*t.RectSize.y*(t.UIScale?.y ?? 1)];
  }
  b.patch(p, {anchor, pivot:[.5,.5], pos, rect_size:[88/sx,88/sy], display_order:1510});
  b.patchComponent(p, 'MOD.Core.TextGUIRendererComponent', {
    Text:'?', IsLocalizationKey:false, Font:'Maple', FontSize:40, BestFit:false,
    HorizontalAlignment:2, VerticalAlignment:512, Overflow:2,
  });
  return b;
}
module.exports={patchHelpButton};
if(require.main===module) {
  const names=process.argv.includes('--facility-only') ? ['FacilityManagementUI']
    : process.argv.includes('--manual-only') ? ['ManualExplorationUI']
    : ['ManualExplorationUI', 'FacilityManagementUI', 'AutoExplorationUI'];
  for(const name of names) patchHelpButton(UIBuilder.read(`ui/${name}.ui`),name).write(`ui/${name}.ui`);
}
