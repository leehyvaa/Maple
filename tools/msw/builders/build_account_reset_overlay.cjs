'use strict';
// A separate top-level group remains above startup/loading and every operator page.
const fs = require('fs');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const file = 'ui/AccountResetOverlayUI.ui';
const b = fs.existsSync(file) ? UIBuilder.read(file) : new UIBuilder('AccountResetOverlayUI');
b.patchComponent('/', 'MOD.Core.UIGroupComponent', { DefaultShow: true, GroupOrder: 100, GroupType: 2 });
b.panel('Blocker', { anchor: 'stretch', rect_size: [0, 0], color: '#15263C', alpha: 0.94, raycast: true, enable: false });
b.text('Blocker/Message', '', { rect_size: [1000, 240], size: 32, color: '#FFFFFF', alignment: 4 });
b.patchComponent('Blocker/Message', 'MOD.Core.TextGUIRendererComponent', { Font: 'Maple', IsLocalizationKey: false, AllowAutomaticTranslation: false });
b.write(file, { bind: { mlua: 'RootDesk/MyDesk/Operator/UI/OperatorAccountResetUILogic.mlua', props: {
  AccountBlocker: 'Blocker', AccountBlockerText: 'Blocker/Message'
} } });
