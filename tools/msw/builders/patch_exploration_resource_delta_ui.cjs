const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b = UIBuilder.read('ui/ManualExplorationUI.ui');
const root = 'ScreenRoot/Window/HeaderStatus';
for (const chip of ['SupplyChip', 'MobilityChip']) {
  const path = `${root}/${chip}/DeltaTemplate`;
  b.text(path, '', { anchor: 'middle-center', pivot: [0.5, 0.5], pos: [14, -16], rect_size: [106, 42], font_size: 32, enable: false, display_order: 990 });
  b.patchComponent(path, 'MOD.Core.TextGUIRendererComponent', { Font: 'Maple', FontStyle: 1, FontSize: 32, OutlineWidth: 0.2, OutlineColor: {r:0.08,g:0.04,b:0.02,a:1}, Underlay: true, UnderlayOffsetY: -1, FontColor: {r:1,g:1,b:1,a:1}, BestFit: false });
  b.upsertComponent(path, 'MOD.Core.CanvasGroupComponent', { '@type':'MOD.Core.CanvasGroupComponent', Enable:true, GroupAlpha:1, Interactable:false, BlocksRaycasts:false });
}
b.write('ui/ManualExplorationUI.ui', { bind: { mlua:'RootDesk/MyDesk/Exploration/Presentation/ExplorationResourceDeltaPresenterLogic.mlua', props: { ScreenRoot:'ScreenRoot', SupplyTemplate:`${root}/SupplyChip/DeltaTemplate`, MobilityTemplate:`${root}/MobilityChip/DeltaTemplate` } } });
