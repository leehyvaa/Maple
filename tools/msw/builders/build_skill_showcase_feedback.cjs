// Additive and repeatable: preserve the existing showcase and its actor identities.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { readCsv } = require('./dataset_generation_support.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/SkillShowcaseUI.ui');
const b = UIBuilder.read(file);
const icon = readCsv(path.join(root, 'RootDesk/MyDesk/Data/Catalogs/PresentationAssetData.csv'))
  .rows.find(row => row.assetKey === 'STATUS.DEFAULT.ICON').ruid;
b.empty('ScreenRoot/Audio', { rect_size: [1, 1] });
for (const phase of ['CAST', 'HIT']) {
  const p = 'ScreenRoot/Audio/' + phase;
  b.empty(p, { rect_size: [1, 1] });
  b.upsertComponent(p, 'MOD.Core.SoundComponent', {
    Enable: true, AudioClipRUID: '', Bgm: false, Loop: false, Mute: false,
    Pitch: 1, Volume: 0, PlayOnEnable: false, SetCameraAsListener: false,
  });
}
// Recipe 5 slot/icon/count composition, sized like the combat overhead strip.
for (const side of ['Caster', 'Target']) {
  const actor = 'ScreenRoot/Stage/' + side;
  const height = b.getComponent(actor, 'MOD.Core.UITransformComponent').RectSize.y;
  const strip = actor + '/PreviewStatus';
  b.empty(strip, { anchor: 'bottom-center', pivot: [.5, 0], pos: [0, height * 2 / 3 + 4], rect_size: [148, 28], enable: false });
  for (let i = 1; i <= 5; i++) {
    const slot = strip + '/Slot' + i;
    b.panel(slot, { anchor: 'top-left', pivot: [0, 1], pos: [(i - 1) * 30, 0], rect_size: [28, 28], color: '#267FB2', raycast: false, enable: false });
    b.sprite(slot + '/Icon', { rect_size: [24, 24], image_ruid: icon, sprite_type: 0, color: '#FFFFFF', raycast: false });
    b.patchComponent(slot + '/Icon', 'MOD.Core.SpriteGUIRendererComponent', { PreserveSprite: 0, LocalPosition: { x: 0, y: 0 } });
    b.text(slot + '/Count', '', { anchor: 'bottom-right', pivot: [1, 0], pos: [-1, 0], rect_size: [26, 18], size: 16, bold: true, outline: true, color: '#FFFFFF', alignment: 8 });
  }
}
b.text('ScreenRoot/Stage/FeedbackHint', '파랑: 버프 · 빨강: 디버프 | 숫자: 중첩 / 잔여 횟수 | 재사용으로 중첩 표시 시연', {
  anchor: 'bottom-center', pivot: [.5, 0], pos: [0, 8], rect_size: [1080, 25], size: 18, color: '#BCD5E8',
});
b.write(file, { lint: true, strict: true });
console.log('Skill showcase audio components and overhead status strips authored.');
