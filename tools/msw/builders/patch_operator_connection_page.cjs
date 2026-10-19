'use strict';
const { UIBuilder } = require('./lib/project_ui_builder.cjs');

function applyConnectionPage(b) {
  const R = Object.fromEntries(require('../../../Docs/Assets/HomeBlueSoftVolumeAssets.json').assets.map(a => [a.id, a.ruid]));
  const root = 'ScreenRoot/SafeArea/Window/PageHost/ConnectionPage';
  const textType = 'MOD.Core.TextGUIRendererComponent';
  const spriteType = 'MOD.Core.SpriteGUIRendererComponent';
  const ownRole = 'ScreenRoot/SafeArea/Window/CategoryBar/OwnRole';
  // Keep the authored category buttons intact; the role has its own line beneath them.
  if (!b.find(ownRole)) {
    b.text(ownRole, '현재 역할: 확인 중', { pos: [0, -48], rect_size: [600, 32], size: 24, color: '#253F64', enable: false });
    b.patchComponent(ownRole, textType, { Font: 'Maple', FontSize: 24, IsRichText: false,
      IsLocalizationKey: false, BestFit: false, SizeFit: false, HorizontalAlignment: 1, VerticalAlignment: 512, Overflow: 0 });
  }
  const skin = (path, id, type = 1) => b.patchComponent(path, spriteType, {
    ImageRUID: { DataId: R[id] }, Color: { r: 1, g: 1, b: 1, a: 1 }, Type: type, PreserveSprite: 0,
  });
  const font = (path, size, centered = false) => b.patchComponent(path, textType, {
    Font: 'Maple', FontSize: size, IsRichText: false, IsLocalizationKey: false, BestFit: false, SizeFit: false,
    HorizontalAlignment: centered ? 2 : 1, VerticalAlignment: 512,
  });
  const label = (name, value, y, height = 44) => {
    b.text(root + '/' + name, value, { pos: [0, y], rect_size: [1320, height], size: 24, color: '#253F64' });
    font(root + '/' + name, 24);
  };
  b.panel(root, { pos: [0, -66], rect_size: [1450, 740], color: '#FFFFFF', enable: false });
  skin(root, 'panel-content');
  [['COLLECTOR', '로그 수집기'], ['DISCORD', 'Discord 알림']].forEach(([id, title], i) => {
    const path = root + '/' + id;
    b.button(path, title, { pos: [-342 + 684 * i, 302], rect_size: [660, 88], font_size: 24, color: '#FFFFFF', bg_color: '#FFFFFF' });
    skin(path, 'button-secondary-safe'); font(path, 24, true);
  });
  label('Environment', '현재 환경: 서버에서 확인 중', 222);
  label('Origin', '서버: 연결 상태를 조회하세요.', 170);
  label('Purpose', '유저 데이터 · 문의 상세 로그 · 계정 초기화 백업을 기존 서버에 보관합니다.', 114, 64);
  label('TokenLabel', '수집용 인증 토큰 (등록하거나 교체할 때만 입력)', 48);
  b.textInput(root + '/Token', { pos: [0, -12], rect_size: [1320, 64], font_size: 24,
    char_limit: 512, content_type: 7, color: '#253F64', bg_color: '#FFFFFF', placeholder: '' });
  skin(root + '/Token', 'panel-row', 0); font(root + '/Token', 24);
  b.patchComponent(root + '/Token', 'MOD.Core.TextGUIRendererInputComponent', {
    Text: '', ContentType: 7, CharacterLimit: 512, AutoClear: false, LineType: 0, AllowAutomaticTranslation: false,
  });
  label('Hint', '인증 정보는 저장 후 다시 표시하지 않습니다. 개발용과 라이브 설정은 따로 등록합니다.', -86, 64);
  label('Status', '', -178, 100);
  [['SAVE', '연결 확인 후 저장'], ['CHECK', '저장된 연결 검사'], ['STATUS', '상태 새로고침']].forEach(([id, title], i) => {
    const path = root + '/' + id;
    b.button(path, title, { pos: [-450 + 450 * i, -286], rect_size: [410, 88], font_size: 24, color: '#FFFFFF', bg_color: '#FFFFFF' });
    skin(path, i === 0 ? 'button-primary-safe' : 'button-secondary-safe'); font(path, 24, true);
  });
  return b;
}
if (require.main === module) {
  const b = UIBuilder.read('ui/OperationsAdminUI.ui');
  applyConnectionPage(b).write('ui/OperationsAdminUI.ui');
}
module.exports = { applyConnectionPage };
