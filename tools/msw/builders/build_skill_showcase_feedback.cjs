// Additive and repeatable: preserve the existing showcase and its actor identities.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { readCsv } = require('./dataset_generation_support.cjs');
const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/SkillShowcaseUI.ui');
const b = UIBuilder.read(file);
const {cooldown,stackBadge}=require('./lib/skill_icon_ui.cjs');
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
  b.empty(strip, { anchor: 'bottom-center', pivot: [.5, 0], pos: [0, height * 2 / 3 + 4], rect_size: [188, 36], enable: false });
  for (let i = 1; i <= 5; i++) {
    const slot = strip + '/Slot' + i;
    b.panel(slot, { anchor: 'top-left', pivot: [0, 1], pos: [(i - 1) * 38, 0], rect_size: [36, 36], color: '#267FB2', raycast: false, enable: false });
    b.sprite(slot + '/Icon', { rect_size: [32, 32], image_ruid: icon, sprite_type: 0, color: '#FFFFFF', raycast: false });
    b.patchComponent(slot + '/Icon', 'MOD.Core.SpriteGUIRendererComponent', { PreserveSprite: 0, LocalPosition: { x: 0, y: 0 } });
    stackBadge(b,slot,36);
  }
}
b.text('ScreenRoot/Stage/FeedbackHint', '파랑: 버프 · 빨강: 디버프 | 숫자: 중첩 / 잔여 횟수 | 재사용으로 중첩 표시 시연', {
  anchor: 'bottom-center', pivot: [.5, 0], pos: [0, 8], rect_size: [1080, 25], size: 18, color: '#BCD5E8',
});
b.sprite('ScreenRoot/SkillIcon',{pos:[-208,340],rect_size:[82,82],image_ruid:'c26a3cc43a2347979a54ad4d35292271',sprite_type:0,color:'#B2AC99',raycast:false});
b.sprite('ScreenRoot/SkillIcon/Icon',{rect_size:[72,72],image_ruid:icon,sprite_type:0,color:'#FFFFFF',raycast:false});
b.patchComponent('ScreenRoot/SkillIcon/Icon','MOD.Core.SpriteGUIRendererComponent',{PreserveSprite:0,LocalPosition:{x:0,y:0}});
cooldown(b,'ScreenRoot/SkillIcon',74);
b.patch('ScreenRoot/SkillName',{pos:[356,350],rect_size:[992,58]});
b.patch('ScreenRoot/Status',{pos:[356,303],rect_size:[992,32]});
for(let i=1;i<=10;i++) {
 const p='ScreenRoot/Row'+i;
 b.sprite(p+'/Icon',{anchor:'middle-left',pivot:[0,.5],pos:[8,0],rect_size:[38,38],image_ruid:icon,sprite_type:0,color:'#FFFFFF',raycast:false});
 b.patchComponent(p+'/Icon','MOD.Core.SpriteGUIRendererComponent',{PreserveSprite:0,LocalPosition:{x:0,y:0}});
 b.patchComponent(p,'MOD.Core.TextGUIRendererComponent',{Padding:{left:58,right:8,top:0,bottom:0},HorizontalAlignment:1});
}
b.write(file, { lint: true, strict: true });
console.log('Skill showcase audio components and overhead status strips authored.');
