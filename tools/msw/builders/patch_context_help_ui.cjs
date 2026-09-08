const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const { R, C } = require('./lib/dungeon_explorers_theme.cjs');
const files = ['HeadquartersUI', 'ExpeditionDispatchUI', 'AutoExplorationUI', 'ExpeditionMaintenanceUI',
  'FacilityManagementUI', 'CharacterDetailUI', 'ShopUI', 'MailboxUI'];
const contextualScreens = new Set(['FacilityManagementUI', 'AutoExplorationUI']);
for (const name of files) {
  const b = UIBuilder.read(`ui/${name}.ui`);
  const window = name === 'MailboxUI' ? 'ScreenRoot/SafeArea/Window' : 'ScreenRoot/Window';
  if (!contextualScreens.has(name)) {
    for (const child of ['ContextHelpButton', 'ContextHelpPanel']) {
      if (b.find(`${window}/${child}`)) b.remove(`${window}/${child}`);
    }
    b.write(`ui/${name}.ui`);
    continue;
  }
  b.button(`${window}/ContextHelpButton`, '', { anchor: 'top-right', pivot: [0.5, 0.5],
    pos: [-350, -52], rect_size: [108, 72], font_size: 24, image_ruid: R.button, color: C.cream, bg_color: '#FFFFFF' });
  b.patch(`${window}/ContextHelpButton`, { display_order: 1050 });
  const root = `${window}/ContextHelpPanel`;
  b.empty(root, { anchor: 'stretch', enable: false });
  b.patch(root, { display_order: 2200 });
  b.button(`${root}/CloseButton`, '', { anchor: 'stretch', image_ruid: R.dim, bg_color: '#172033', alpha: 0.55 });
  b.panel(`${root}/Card`, { rect_size: [760, 360], image_ruid: R.modal, color: '#FFFFFF', alpha: 1, raycast: true });
  b.text(`${root}/Card/HelpTitle`, '', { anchor: 'top-center', pivot: [0.5, 1], pos: [0, -32], rect_size: [660, 54], size: 30, bold: true, color: C.ink });
  b.text(`${root}/Card/HelpBody`, '', { anchor: 'top-center', pivot: [0.5, 1], pos: [0, -108], rect_size: [660, 140], size: 25,
    color: C.ink });
  b.patchComponent(`${root}/Card/HelpBody`, 'MOD.Core.TextGUIRendererComponent', { BestFit: false, Overflow: 0, HorizontalAlignment: 1, VerticalAlignment: 256 });
  b.button(`${root}/Card/DismissButton`, '', { anchor: 'bottom-center', pivot: [0.5, 0], pos: [0, 26], rect_size: [160, 60], font_size: 24, image_ruid: R.button, color: C.cream });
  for (const entry of b.listEntities().filter(e => e.path.includes('/ContextHelp'))) {
    if (b.hasComponent(entry.path, 'MOD.Core.TextGUIRendererComponent')) {
      b.patchComponent(entry.path, 'MOD.Core.TextGUIRendererComponent', { Font: 'Maple' });
    }
  }
  b.write(`ui/${name}.ui`);
}
const codex = UIBuilder.read('ui/RuleCodexUI.ui');
codex.patch('ScreenRoot/SafeArea/Window/Detail/BodyText', { pos: [0, -155], rect_size: [720, 270] });
codex.patchComponent('ScreenRoot/SafeArea/Window/Detail/BodyText', 'MOD.Core.TextGUIRendererComponent', {
  FontSize: 25, BestFit: false, Overflow: 0, HorizontalAlignment: 1, VerticalAlignment: 256,
});
codex.write('ui/RuleCodexUI.ui');
