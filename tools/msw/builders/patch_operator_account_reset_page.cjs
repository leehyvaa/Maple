'use strict';
// Operator account reset page: target ProfileCode, scope checkboxes, typed confirmation.
// Copy is filled at runtime by OperatorAccountResetUILogic; authored text is only a fallback.
const { UIBuilder } = require('./lib/project_ui_builder.cjs');

const T = 'MOD.Core.TextGUIRendererComponent';
const S = 'MOD.Core.SpriteGUIRendererComponent';
const U = 'MOD.Core.UITransformComponent';
const I = 'MOD.Core.TextGUIRendererInputComponent';
const WHITE = '#FFFFFF';
const INK = '#253F64';
const MUTED = '#526985';
const DANGER = '#AB3D52';
const SCOPES = [
  ['ALL', '전체'], ['TUTORIAL', '튜토리얼'], ['PROFILE', '원정대 정보'], ['ROSTER', '대원 목록'], ['INVENTORY', '장비·아이템'],
  ['CURRENCY', '재화'], ['PURCHASE', '결제 혜택'], ['FACILITY', '시설·교관'], ['RUNS', '진행 탐험'], ['PROGRESS', '기록·업적'],
  ['MAIL', '우편'], ['LEAGUE', '리그'], ['MARKET', '이적시장'],
];

function rgba(hex, alpha = 1) {
  const value = parseInt(hex.slice(1), 16);
  return { r: ((value >> 16) & 255) / 255, g: ((value >> 8) & 255) / 255, b: (value & 255) / 255, a: alpha };
}

function applyAccountResetLayout(b) {
  // PageHost includes the shell heading/category bands. Keep this form below them.
  const page = 'ScreenRoot/SafeArea/Window/PageHost/ResetPage';
  const rect = (name, pos, size) => b.patch(name ? page + '/' + name : page,
    { anchor: 'center', pivot: [0.5, 0.5], pos, rect_size: size });
  rect('', [0, -66], [1450, 740]);
  for (const name of ['TargetLabel', 'ReasonLabel', 'CaseLabel']) {
    const t = b.getComponent(page + '/' + name, U);
    rect(name, [t.anchoredPosition.x, 326], [t.RectSize.x, t.RectSize.y]);
  }
  for (const name of ['Target', 'Reason', 'CaseId']) {
    const t = b.getComponent(page + '/' + name, U);
    rect(name, [t.anchoredPosition.x, 280], [t.RectSize.x, 54]);
  }
  rect('ScopeLabel', [0, 222], [1380, 30]);
  SCOPES.forEach(([id], index) => rect('Scope' + id,
    [-588 + (index % 7) * 196, 160 - Math.floor(index / 7) * 104], [180, 88]));
  rect('Body', [0, -58], [1380, 132]);
  rect('ConfirmLabel', [-470, -150], [440, 28]);
  rect('Confirm', [-470, -196], [440, 54]);
  rect('RiskAck', [130, -196], [740, 88]);
  rect('ErrorText', [0, -258], [1380, 24]);
  ['ReviewButton', 'CommitButton', 'StatusButton', 'CancelButton'].forEach((name, i) =>
    rect(name, [-525 + i * 350, -318], [330, 88]));
  return b;
}

function applyAccountResetPage(b) {
  const assets = require('../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
  const R = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
  const page = 'ScreenRoot/SafeArea/Window/PageHost/ResetPage';
  const skin = (p, id, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: R[id] }, Color: rgba(WHITE), Type: type, Enable: true, PreserveSprite: 0 });
  const rect = (p, pos, size) => {
    b.patch(p, { anchor: 'center', pivot: [0.5, 0.5], pos, rect_size: size });
    b.patchComponent(p, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  };
  const font = (p, size, color, align = 1, vertical = 512) => b.patchComponent(p, T, {
    Enable: true, Font: 'Maple', FontSize: size, FontColor: rgba(color), BestFit: false, SizeFit: false,
    IsLocalizationKey: false, IsRichText: false, Overflow: 1, HorizontalAlignment: align, VerticalAlignment: vertical,
  });
  const text = (p, value, pos, size, f, color, vertical = 512) => {
    b.text(p, value, { pos, rect_size: size, size: f, color }); rect(p, pos, size); font(p, f, color, 1, vertical);
  };
  const button = (p, value, pos, size, role, f = 21) => {
    b.button(p, value, { pos, rect_size: size, font_size: f, color: WHITE, bg_color: WHITE }); rect(p, pos, size);
    // 88px buttons use the 64x72 slice-safe copies (slice_safe_button_regression).
    skin(p, 'button-' + role + '-safe', 1); font(p, f, WHITE, 2);
  };
  const input = (p, pos, size, limit) => {
    b.textInput(p, { pos, rect_size: size, font_size: 23, placeholder: '', char_limit: limit, color: INK, bg_color: WHITE });
    rect(p, pos, size); skin(p, 'panel-row', 0); font(p, 23, INK);
    b.patchComponent(p, I, { Text: '', AutoClear: false, LineType: 0, CharacterLimit: limit, IsLocalizationKey: false, AllowAutomaticTranslation: false });
    b.patchComponent(p, T, { Padding: { left: 16, right: 16, top: 0, bottom: 0 } });
  };

  b.panel(page, { pos: [0, 0], rect_size: [1450, 880], color: WHITE });
  rect(page, [0, 0], [1450, 880]); skin(page, 'panel-content');
  text(page + '/TargetLabel', '대상 프로필 코드', [-470, 268], [440, 30], 20, MUTED);
  input(page + '/Target', [-470, 226], [440, 54], 32);
  text(page + '/ReasonLabel', '사유', [80, 268], [600, 30], 20, MUTED);
  input(page + '/Reason', [80, 226], [600, 54], 180);
  text(page + '/CaseLabel', '문의/사건 번호', [545, 268], [290, 30], 20, MUTED);
  input(page + '/CaseId', [545, 226], [290, 54], 80);
  text(page + '/ScopeLabel', '초기화 영역', [0, 172], [1380, 30], 20, MUTED);
  SCOPES.forEach(([id, label], index) => {
    const row = Math.floor(index / 7);
    const column = index % 7;
    button(page + '/Scope' + id, label, [-588 + column * 196, 224 - row * 104], [186, 88], 'secondary', 20);
  });
  text(page + '/Body', '', [0, -10], [1380, 130], 20, INK, 256);
  text(page + '/ConfirmLabel', '확인: 대상 프로필 코드 다시 입력', [-470, -140], [440, 28], 20, MUTED);
  input(page + '/Confirm', [-470, -180], [440, 54], 32);
  button(page + '/RiskAck', '', [130, -180], [740, 88], 'secondary', 20);
  text(page + '/ErrorText', '', [0, -228], [1380, 34], 20, DANGER);
  button(page + '/ReviewButton', '서버에서 영향 확인', [-525, -332], [330, 88], 'primary');
  button(page + '/CommitButton', '초기화 예약', [-175, -332], [330, 88], 'danger');
  button(page + '/StatusButton', '진행 상태 확인', [175, -332], [330, 88], 'secondary');
  button(page + '/CancelButton', '실행 전 취소', [525, -332], [330, 88], 'secondary');
  // Header and validation copy stay clear of the expanded scope and acknowledgement bands.
  for(const name of ['TargetLabel','ReasonLabel','CaseLabel']) {
    const t=b.getComponent(page+'/'+name,U);rect(page+'/'+name,[t.anchoredPosition.x,390],[t.RectSize.x,t.RectSize.y]);
  }
  for(const name of ['Target','Reason','CaseId']) {
    const t=b.getComponent(page+'/'+name,U);rect(page+'/'+name,[t.anchoredPosition.x,344],[t.RectSize.x,t.RectSize.y]);
  }
  rect(page+'/ScopeLabel',[0,286],[1380,30]);
  rect(page+'/ErrorText',[0,-260],[1380,34]);
  b.patch(page, { enable: false });
  return applyAccountResetLayout(b);
}

if (require.main === module) {
  const b = UIBuilder.read('ui/OperationsAdminUI.ui');
  applyAccountResetPage(b);
  b.write('ui/OperationsAdminUI.ui');
  console.log('operator account reset page authored');
}

module.exports = { applyAccountResetPage, applyAccountResetLayout };
