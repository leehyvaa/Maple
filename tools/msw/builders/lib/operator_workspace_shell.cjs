'use strict';
const T = 'MOD.Core.TextGUIRendererComponent';
const INK = '#1F2937';
const MUTED = '#475569';
const LINE = '#CBD5E1';
const NAVY = '#172B4D';
const BLUE = '#1D4ED8';
const DANGER = '#B91C1C';
const CANVAS = '#F5F7FB';
const WHITE = '#FFFFFF';

function rgba(hex, alpha = 1) {
  const value = parseInt(hex.slice(1), 16);
  return { r: ((value >> 16) & 255) / 255, g: ((value >> 8) & 255) / 255, b: (value & 255) / 255, a: alpha };
}

function author(b) {
  const w = 'ScreenRoot/SafeArea/Window';
  const legacy = ['QuickTitle', 'Intro', 'Tutorial', 'Invasion', 'Content', 'New', 'SupportInboxButton', 'AccountsButton', 'ExportAllButton'];
  for (let index = 1; index <= 6; index += 1) legacy.push('Tab' + index);
  for (const name of legacy) if (b.find(w + '/' + name)) b.patch(w + '/' + name, { enable: false });
  for (const name of ['PlayerIdentity', 'PlayerScroll']) {
    if (b.find(w + '/Content/' + name)) b.patch(w + '/Content/' + name, { enable: false });
  }
  b.patch(w, { pos: [0, 0], rect_size: [1760, 980] });
  if (b.find(w + '/ConfirmPopup')) b.patch(w + '/ConfirmPopup', { enable: false });
  b.panel(w + '/OpsCanvas', { pos: [0, 0], rect_size: [1760, 980], color: CANVAS, alpha: 1, enable: false });
  b.patch(w + '/OpsCanvas', { display_order: -8, enable: false });
  b.panel(w + '/OpsHeader', { pos: [0, 446], rect_size: [1760, 88], color: NAVY, alpha: 1 });
  b.patch(w + '/OpsHeader', { display_order: 20 });
  const text = (path, value, pos, size, color, align = 'left', font = 24) => {
    b.text(path, value, { anchor: 'center', pivot: [0.5, 0.5], pos, rect_size: size, size: font, color, alignment: align === 'right' ? 5 : 3 });
    b.patchComponent(path, T, {
      Font: 'Maple', IsLocalizationKey: false, IsRichText: false, BestFit: false, FontSize: font, Overflow: 1,
      HorizontalAlignment: align === 'right' ? 4 : align === 'center' ? 2 : 1, VerticalAlignment: 512, FontColor: rgba(color),
    });
  };
  const button = (path, value, pos, size, role) => {
    const background = role === 'primary' ? BLUE : role === 'danger' ? DANGER : role === 'row' ? '#DBEAFE' : WHITE;
    const foreground = role === 'primary' || role === 'danger' ? '#FFFFFF' : '#334155';
    b.button(path, value, {
      anchor: 'center', pivot: [0.5, 0.5], pos, rect_size: size, font_size: 22, color: foreground, bg_color: background,
    });
    b.patchComponent(path, T, {
      Font: 'Maple', IsLocalizationKey: false, IsRichText: false, BestFit: false, FontSize: 22, Overflow: 1,
      FontColor: rgba(foreground),
    });
  };
  text(w + '/OpsTitle', '운영 관리', [-620, 446], [360, 64], WHITE, 'left', 36);
  text(w + '/OpsEnv', '환경 확인 중', [-180, 446], [280, 64], '#DBEAFE', 'left', 21);
  text(w + '/OpsActor', '운영자 확인 중', [180, 446], [420, 64], WHITE, 'left', 21);
  button(w + '/BackButton', '뒤로', [520, 446], [140, 88], 'secondary');
  if (b.find(w + '/CloseButton')) b.patch(w + '/CloseButton', { anchor: 'center', pivot: [0.5, 0.5], pos: [800, 430], rect_size: [88, 88], display_order: 40 });
  if (b.find(w + '/Title')) b.patch(w + '/Title', { enable: false });
  const nav = [
    ['NavAccounts', '계정 관리', -660], ['NavCases', '문의·사건', -400], ['NavEvents', '이벤트·공지', -110],
    ['NavMail', '우편', 180], ['NavAudit', '운영 이력', 430], ['NavTools', '도구·설정', 700],
  ];
  nav.forEach(([name, label, x]) => button(w + '/' + name, label, [x, 350], [240, 88], 'secondary'));
  text(w + '/Breadcrumb', '계정 관리 > 전체 계정', [-430, 262], [820, 36], MUTED, 'left', 21);
  text(w + '/PageTitle', '전체 계정', [-500, 222], [680, 48], INK, 'left', 36);
  text(w + '/PageHint', '행을 누르면 계정 상세로 이동합니다.', [80, 222], [760, 40], MUTED, 'left', 21);
  button(w + '/PrimaryAction', '새로고침', [700, 230], [220, 88], 'primary');
  b.empty(w + '/PageHost', { pos: [0, -150], rect_size: [1720, 680] });
  b.patch(w + '/PageHost', { display_order: 10 });
  const host = w + '/PageHost';
  b.panel(host + '/GridPage', { pos: [0, 0], rect_size: [1720, 680], color: WHITE, alpha: 1 });
  text(host + '/GridPage/Identity', '', [0, 280], [1640, 48], INK, 'left', 24);
  const sections = ['개요', '재화', '대원', '교관', '장비', '아이템', '시설', '우편', '제한', '이력'];
  sections.forEach((label, index) => button(host + '/GridPage/Section' + index, label, [-760 + index * 168, 190], [160, 88], 'secondary'));
  button(host + '/GridPage/SearchExact', '계정코드', [-620, 90], [180, 88], 'primary');
  button(host + '/GridPage/SearchName', '원정대명', [-420, 90], [180, 88], 'secondary');
  b.textInput(host + '/GridPage/SearchInput', { pos: [-40, 90], rect_size: [520, 88], font_size: 24, placeholder: '', char_limit: 64, bg_color: WHITE });
  b.patchComponent(host + '/GridPage/SearchInput', 'MOD.Core.TextGUIRendererInputComponent', { Text: '', AutoClear: false });
  b.patchComponent(host + '/GridPage/SearchInput', T, { Font: 'Maple', FontSize: 24, IsLocalizationKey: false, FontColor: rgba(INK) });
  text(host + '/GridPage/SearchLabel', '검색어', [-360, 140], [160, 32], MUTED, 'left', 21);
  button(host + '/GridPage/SearchButton', '검색', [300, 90], [140, 88], 'primary');
  button(host + '/GridPage/RefreshButton', '새로고침', [470, 90], [180, 88], 'secondary');
  button(host + '/GridPage/FilterButton', '필터', [680, 90], [140, 88], 'secondary');
  const columns = [
    ['Code', '계정코드', -700, 180, 'left'], ['Name', '원정대명', -470, 240, 'left'], ['Level', '레벨', -250, 120, 'right'],
    ['Gold', '메소', -90, 180, 'right'], ['Crystal', '차원결정', 120, 180, 'right'], ['Token', '토큰', 320, 160, 'right'],
    ['Members', '대원', 490, 120, 'right'], ['State', '상태', 680, 220, 'left'],
  ];
  columns.forEach(([name, label, x, width, align]) => {
    button(host + '/GridPage/Head' + name, label, [x, -10], [width, 64], 'secondary');
  });
  for (const extra of ['Row4', 'Row5']) if (b.find(host + '/GridPage/' + extra)) b.remove(host + '/GridPage/' + extra);
  for (let row = 1; row <= 3; row += 1) {
    const y = -80 - (row - 1) * 88;
    button(host + '/GridPage/Row' + row, '', [0, y], [1640, 88], 'row');
    columns.forEach(([name, , x, width, align]) => text(host + '/GridPage/Row' + row + '/' + name, '', [x, 0], [width - 12, 64], INK, align, 24));
  }
  text(host + '/GridPage/Coverage', '계정을 확인하고 있습니다.', [-360, -300], [900, 48], MUTED, 'left', 21);
  button(host + '/GridPage/PrevPage', '이전', [360, -300], [160, 88], 'secondary');
  button(host + '/GridPage/NextPage', '다음', [560, -300], [160, 88], 'secondary');
  b.panel(host + '/GridPage/FilterEditor', { pos: [0, 80], rect_size: [1640, 180], color: '#EFF6FF', alpha: 1, enable: false });
  b.textInput(host + '/GridPage/FilterEditor/Field', { pos: [-560, 20], rect_size: [280, 88], font_size: 22, placeholder: '', char_limit: 40, bg_color: WHITE });
  b.textInput(host + '/GridPage/FilterEditor/Value', { pos: [40, 20], rect_size: [360, 88], font_size: 22, placeholder: '', char_limit: 40, bg_color: WHITE });
  for (const path of ['Field', 'Value']) {
    b.patchComponent(host + '/GridPage/FilterEditor/' + path, 'MOD.Core.TextGUIRendererInputComponent', { Text: '', AutoClear: false });
    b.patchComponent(host + '/GridPage/FilterEditor/' + path, T, { Font: 'Maple', FontSize: 22, IsLocalizationKey: false, FontColor: rgba(INK) });
  }
  text(host + '/GridPage/FilterEditor/FieldLabel', '열', [-560, 72], [200, 32], MUTED, 'left', 21);
  text(host + '/GridPage/FilterEditor/ValueLabel', '값', [40, 72], [200, 32], MUTED, 'left', 21);
  button(host + '/GridPage/FilterEditor/OpGte', '이상', [280, 20], [120, 88], 'secondary');
  button(host + '/GridPage/FilterEditor/OpLte', '이하', [410, 20], [120, 88], 'secondary');
  button(host + '/GridPage/FilterEditor/OpBetween', '범위', [540, 20], [120, 88], 'secondary');
  button(host + '/GridPage/FilterEditor/Apply', '적용', [700, 20], [140, 88], 'primary');
  text(host + '/GridPage/FilterChip', '', [0, 140], [1500, 36], INK, 'left', 21);
  b.panel(host + '/ActionPage', { pos: [0, 40], rect_size: [1720, 620], color: WHITE, alpha: 1, enable: false });
  text(host + '/ActionPage/Body', '', [0, 120], [1600, 280], INK, 'left', 24);
  text(host + '/ActionPage/QuantityLabel', '수량', [-620, -40], [160, 36], MUTED, 'left', 21);
  text(host + '/ActionPage/ReasonLabel', '사유', [-180, -40], [160, 36], MUTED, 'left', 21);
  text(host + '/ActionPage/CaseLabel', '문의/사건', [360, -40], [200, 36], MUTED, 'left', 21);
  b.textInput(host + '/ActionPage/Quantity', { pos: [-620, -100], rect_size: [280, 88], font_size: 24, placeholder: '', char_limit: 15, bg_color: WHITE });
  b.textInput(host + '/ActionPage/Reason', { pos: [-80, -100], rect_size: [520, 88], font_size: 24, placeholder: '', char_limit: 180, bg_color: WHITE });
  b.textInput(host + '/ActionPage/CaseId', { pos: [460, -100], rect_size: [360, 88], font_size: 24, placeholder: '', char_limit: 80, bg_color: WHITE });
  for (const path of ['Quantity', 'Reason', 'CaseId']) {
    b.patchComponent(host + '/ActionPage/' + path, 'MOD.Core.TextGUIRendererInputComponent', { Text: '', AutoClear: false, LineType: 0 });
    b.patchComponent(host + '/ActionPage/' + path, T, { Font: 'Maple', FontSize: 24, IsLocalizationKey: false, FontColor: rgba(INK) });
  }
  text(host + '/ActionPage/ErrorText', '', [0, -180], [1500, 48], DANGER, 'left', 21);
  button(host + '/ActionPage/ReviewButton', '서버에서 영향 확인', [-220, -280], [360, 88], 'primary');
  button(host + '/ActionPage/CommitButton', '실행', [220, -280], [280, 88], 'danger');
  b.panel(host + '/ResultPage', { pos: [0, 40], rect_size: [1720, 620], color: WHITE, alpha: 1, enable: false });
  text(host + '/ResultPage/Body', '', [0, 80], [1600, 360], INK, 'left', 24);
  button(host + '/ResultPage/StatusButton', '상태 확인', [-420, -240], [240, 88], 'primary');
  button(host + '/ResultPage/AccountButton', '해당 계정으로', [-140, -240], [280, 88], 'secondary');
  button(host + '/ResultPage/AuditButton', '운영 이력 보기', [220, -240], [280, 88], 'secondary');
  b.panel(host + '/ToolsPage', { pos: [0, 40], rect_size: [1720, 620], color: WHITE, alpha: 1, enable: false });
  const tools = [
    ['Events', '이벤트 일정', -520, 160], ['Notices', '예약 공지', -180, 160], ['NoticeNow', '즉시 공지', 160, 160], ['Flags', '기능 설정', 500, 160],
    ['GlobalMail', '전체 우편', -520, 40], ['BulkMail', '선택 계정 보상', -160, 40], ['Cases', '사건 관리', 220, 40], ['Restrict', '경제 제한', 560, 40],
    ['Roles', '역할', -520, -80], ['Export', '계정 데이터 내보내기', -140, -80], ['Diagnostics', '진단', 280, -80], ['Tests', '테스트 도구', 600, -80],
    ['Console', '고급 콘솔', 0, -220],
  ];
  tools.forEach(([name, label, x, y]) => button(host + '/ToolsPage/' + name, label, [x, y], [320, 88], name === 'Console' || name === 'Tests' ? 'secondary' : 'primary'));
  text(host + '/ToolsPage/Hint', '테스트 도구는 Maker에서만 동작합니다. 게시 빌드에서는 서버가 거절합니다.', [0, -320], [1400, 48], MUTED, 'center', 21);
  if (b.find(w + '/StatusText')) {
    b.patch(w + '/StatusText', { pos: [0, -470], rect_size: [1600, 40] });
    b.patchComponent(w + '/StatusText', T, { Font: 'Maple', FontSize: 21, IsLocalizationKey: false, HorizontalAlignment: 1, FontColor: rgba(MUTED) });
  }
  b.patchComponent(host + '/GridPage', 'MOD.Core.SpriteGUIRendererComponent', { Color: rgba(WHITE) });
  b.patch(host + '/GridPage/FilterEditor', { enable: false });
  b.patch(host + '/ActionPage', { enable: false });
  b.patch(host + '/ResultPage', { enable: false });
  b.patch(host + '/ToolsPage', { enable: false });
  b.patch(host + '/GridPage', { enable: true });
}

module.exports = { author };
