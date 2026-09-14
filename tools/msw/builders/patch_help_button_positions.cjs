// Reapply after the screen builders and patch_ui_dismiss_policy.cjs.
const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
for (const name of ['ManualExplorationUI', 'FacilityManagementUI', 'AutoExplorationUI']) {
  const b = UIBuilder.read(`ui/${name}.ui`);
  const w = 'ScreenRoot/Window';
  const p = w + (name === 'ManualExplorationUI' ? '/RuleCodexButton' : '/ContextHelpButton');
  const scale = b.getComponent(w, 'MOD.Core.UITransformComponent').UIScale;
  const sx = scale.x || 1, sy = scale.y || 1;
  let anchor = 'top-left', pos = [64 / sx, -64 / sy];
  if (name === 'ManualExplorationUI') {
    const t = b.getComponent(w+'/AbandonButton', 'MOD.Core.UITransformComponent');
    anchor = 'top-right';
    pos = [t.anchoredPosition.x - t.Pivot.x * t.RectSize.x - 60 / sx,
      t.anchoredPosition.y + (0.5-t.Pivot.y)*t.RectSize.y];
  }
  b.patch(p, {anchor, pivot:[.5,.5], pos, rect_size:[88/sx,88/sy], display_order:1510});
  b.patchComponent(p, 'MOD.Core.TextGUIRendererComponent', {
    Text:'?', IsLocalizationKey:false, Font:'Maple', FontSize:40, BestFit:false,
    HorizontalAlignment:2, VerticalAlignment:512, Overflow:2,
  });
  b.write(`ui/${name}.ui`);
}
