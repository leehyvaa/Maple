// Restores instructor tendency selection inside the maintenance gallery.
const path = require('node:path');
const ROOT = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(ROOT, '.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs'));
const DETAIL = 'ScreenRoot/Window/Gallery/Instructors/Detail';

function applyInstructorFlow(b) {
  const source = DETAIL + '/Record';
  const sprite = b.getComponent(source, 'MOD.Core.SpriteGUIRendererComponent');
  const button = b.getComponent(source, 'MOD.Core.ButtonComponent');
  const text = b.getComponent(source, 'MOD.Core.TextGUIRendererComponent');
  for (const [name, label, x] of [['Tendency', 'ui.character.044', -94], ['ConfirmTendency', 'ui.asset.036', 94]]) {
    const target = DETAIL + '/' + name;
    if (!b.find(target)) b.button(target, label, {
      pos: [x, -252], rect_size: [176, 88], font_size: 23,
      image_ruid: sprite.ImageRUID.DataId, bg_color: '#FFFFFF', color: '#FFFFFF', enable: false
    });
    b.patchComponent(target, 'MOD.Core.SpriteGUIRendererComponent', sprite);
    b.patchComponent(target, 'MOD.Core.ButtonComponent', button);
    b.patchComponent(target, 'MOD.Core.TextGUIRendererComponent', {
      ...text, Text: label, FontSize: 23, BestFit: true, MinSize: 18, MaxSize: 23
    });
  }
  // Four concise lines fit in the existing summary without covering member selection.
  b.patchComponent(DETAIL + '/Summary', 'MOD.Core.TextGUIRendererComponent', {
    FontSize: 22, BestFit: true, MinSize: 18, MaxSize: 22
  });
  return b;
}

module.exports = { applyInstructorFlow };
if (require.main === module) {
  const input = process.argv[2] || path.join(ROOT, 'ui/ExpeditionMaintenanceUI.ui');
  const output = process.argv[3] || input;
  applyInstructorFlow(UIBuilder.read(input)).write(output);
}
