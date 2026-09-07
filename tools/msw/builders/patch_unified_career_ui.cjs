const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');
const b = UIBuilder.read('ui/CharacterDetailUI.ui');
const center = 'ScreenRoot/Window/Center/';
for (const [previous, next] of [['CareerTabButton', 'ActiveCareerButton'], ['HallTabButton', 'RetiredCareerButton']]) {
  if (b.find(center + previous)) b.rename(center + previous, next);
}
for (const [name, label] of [['ActiveCareerButton', '현역'], ['RetiredCareerButton', '은퇴']]) {
  b.patchComponent(center + name, 'MOD.Core.TextGUIRendererComponent', { Text: label });
}
b.patchComponent('ScreenRoot/Window/Title', 'MOD.Core.TextGUIRendererComponent', {
  Text: '대원 기록 · 호감도 · 외형',
});
b.text('ScreenRoot/Window/RetiredInfoText', '은퇴 대원의 공적 기록을 보관합니다.', {
  pos: [555, -15], rect_size: [440, 620], size: 28, color: '#24344D',
  alignment: 4, bestfit: true, min_size: 24, enable: false,
});
b.patchComponent('ScreenRoot/Window/RetiredInfoText', 'MOD.Core.TextGUIRendererComponent', { Font: 'Maple' });
b.write('ui/CharacterDetailUI.ui', {
  bind: { mlua: 'RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua', props: {
    ActiveCareerButton: center + 'ActiveCareerButton', RetiredCareerButton: center + 'RetiredCareerButton',
    AppearancePanel: 'ScreenRoot/Window/Right', RetiredInfoText: 'ScreenRoot/Window/RetiredInfoText',
  } },
});
