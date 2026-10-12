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
  // Pre-workspace controls retired on 2026-10-10 are removed, not hidden; Content and New still host the catalog editor.
  for (const name of ['QuickTitle', 'Intro', 'Tutorial', 'Invasion', 'SupportInboxButton', 'AccountsButton', 'ExportAllButton',
    'Tab1', 'Tab2', 'Tab3', 'Tab4', 'Tab5', 'Tab6']) if (b.find(w + '/' + name)) b.remove(w + '/' + name);
  for (const name of ['Content', 'New']) if (b.find(w + '/' + name)) b.patch(w + '/' + name, { enable: false });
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
  text(host + '/GridPage/SearchLabel', '검색어', [-40, 148], [240, 32], MUTED, 'left', 21);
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
  for (let row = 1; row <= 5; row += 1) {
    const y = -72 - (row - 1) * 76;
    button(host + '/GridPage/Row' + row, '', [0, y], [1640, 72], 'row');
    columns.forEach(([name, , x, width, align]) => text(host + '/GridPage/Row' + row + '/' + name, '', [x, 0], [width - 12, 64], INK, align, 24));
  }
  text(host + '/GridPage/Coverage', '계정을 확인하고 있습니다.', [-360, -340], [900, 40], MUTED, 'left', 21);
  button(host + '/GridPage/PrevPage', '이전', [360, -340], [160, 72], 'secondary');
  button(host + '/GridPage/NextPage', '다음', [560, -340], [160, 72], 'secondary');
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
  tools.forEach(([name, label, x, y]) => button(host + '/ToolsPage/' + name, label, [x, y], [320, 88], name === 'Console' ? 'secondary' : 'primary'));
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
  applyBlueWorkspace(b);
}

function applyBlueWorkspace(b) {
  const assets = require('../../../../Docs/Assets/HomeBlueSoftVolumeAssets.json');
  const R = Object.fromEntries(assets.assets.map(a => [a.id, a.ruid]));
  const S = 'MOD.Core.SpriteGUIRendererComponent', U = 'MOD.Core.UITransformComponent', I = 'MOD.Core.TextGUIRendererInputComponent';
  const w = 'ScreenRoot/SafeArea/Window', h = w + '/PageHost', g = h + '/GridPage', e = w + '/Content/Editor';
  const hide = p => { if (b.find(p)) b.patch(p, { enable: false }); };
  const skin = (p, id, type = 1) => b.patchComponent(p, S, { ImageRUID: { DataId: R[id] }, Color: rgba(WHITE), Type: type, Enable: true, PreserveSprite: 0 });
  const rect = (p, pos, size) => {
    b.patch(p, { anchor: 'center', pivot: [0.5, 0.5], pos, rect_size: size });
    b.patchComponent(p, U, { UIScale: { x: 1, y: 1, z: 1 }, Scale: { x: 1, y: 1, z: 1 } });
  };
  const font = (p, size = 24, color = '#253F64', align = 1) => b.patchComponent(p, T, {
    Enable: true, Font: 'Maple', FontSize: size, FontColor: rgba(color), BestFit: false, SizeFit: false,
    IsLocalizationKey: false, IsRichText: false, Overflow: 1, HorizontalAlignment: align, VerticalAlignment: 512,
  });
  const text = (p, value, pos, size, f = 24, color = '#253F64') => {
    b.text(p, value, { pos, rect_size: size, size: f, color }); rect(p, pos, size); font(p, f, color);
  };
  const button = (p, value, pos, size, role = 'secondary', f = 23) => {
    b.button(p, value, { pos, rect_size: size, font_size: f, color: WHITE, bg_color: WHITE }); rect(p, pos, size);
    skin(p, role === 'row' ? 'panel-row' : 'button-' + role, 0); font(p, f, role === 'row' ? '#253F64' : WHITE, 2);
  };
  const panel = (p, pos, size, id = 'panel-content') => { b.panel(p, { pos, rect_size: size, color: WHITE }); rect(p, pos, size); skin(p, id); };
  // Retheme all surviving controls, including the UUID-bound editor and confirmation.
  for (const entity of b.listEntities()) {
    if (!entity.path.includes('/ScreenRoot/SafeArea/Window')) continue;
    const p = entity.path;
    if (b.getComponent(p, T)) font(p, 23);
    if (b.getComponent(p, 'MOD.Core.ButtonComponent')) { skin(p, 'button-secondary', 0); if (b.getComponent(p, T)) font(p, 23, WHITE, 2); }
    if (b.getComponent(p, I)) { skin(p, 'panel-row', 0); font(p, 25); b.patchComponent(p, T, { Padding: { left: 16, right: 16, top: 0, bottom: 0 } }); }
  }
  for (const name of ['WarehouseHeader', 'LargeScreenHeader', 'LargeScreenSurface', 'OpsCanvas', 'TimezoneText']) hide(w + '/' + name);
  rect(w, [0, 0], [1840, 1000]); skin(w, 'panel-window');
  rect(w + '/OpsHeader', [0, 452], [1800, 76]); skin(w + '/OpsHeader', 'header-blue');
  text(w + '/OpsTitle', '운영 관리', [-615, 452], [370, 62], 34, WHITE);
  rect(w + '/OpsEnv', [215, 452], [350, 50]); font(w + '/OpsEnv', 21, WHITE, 4);
  rect(w + '/OpsActor', [555, 452], [270, 50]); font(w + '/OpsActor', 21, WHITE, 4);
  button(w + '/BackButton', '이전 화면', [-767, -411], [212, 64]);
  button(w + '/CloseButton', '홈으로', [797, 452], [140, 62]); hide(w + '/CloseButton/ThemeIcon');
  panel(w + '/Sidebar', [-767, -19], [244, 844], 'panel-dark'); b.patch(w + '/Sidebar', { display_order: -1 });
  text(w + '/Sidebar/Label', '운영 업무', [0, 375], [194, 40], 21, '#CCDFF7');
  const nav = [['NavAccounts', '계정 관리'], ['NavCases', '문의 · 사건'], ['NavEvents', '이벤트 · 공지'], ['NavMail', '우편 · 보상'], ['NavAudit', '운영 이력'], ['NavTools', '설정 · 도구']];
  nav.forEach(([name, label], i) => {
    button(w + '/' + name, label, [-767, 282 - i * 108], [218, 84], 'secondary', 25);
    panel(w + '/' + name + '/Selected', [-102, 0], [6, 44], 'button-accent'); hide(w + '/' + name + '/Selected');
  });
  rect(w + '/Breadcrumb', [-287, 377], [620, 32]); font(w + '/Breadcrumb', 20, '#526985');
  rect(w + '/PageTitle', [-222, 331], [750, 52]); font(w + '/PageTitle', 34);
  rect(w + '/PageHint', [107, 287], [1408, 36]); font(w + '/PageHint', 21, '#526985');
  button(w + '/PrimaryAction', '개인 보상', [739, 346], [228, 62], 'primary');
  b.empty(w + '/CategoryBar', { pos: [128, 225], rect_size: [1448, 64] });
  for (let i = 1; i <= 5; i++) button(w + '/CategoryBar/Item' + i, '', [-576 + (i - 1) * 288, 0], [274, 60]);
  rect(h, [128, -123], [1450, 626]); rect(g, [0, 0], [1450, 626]); skin(g, 'panel-content');
  rect(g + '/Identity', [0, 268], [1380, 40]); font(g + '/Identity', 22);
  for (let i = 0; i < 10; i++) { rect(g + '/Section' + i, [-612 + i * 136, 211], [126, 56]); font(g + '/Section' + i, 21, WHITE, 2); }
  for (const [name, x, width] of [['SearchExact', -596, 164], ['SearchName', -420, 164], ['SearchInput', -105, 440], ['SearchButton', 194, 128], ['RefreshButton', 366, 192], ['FilterButton', 585, 214]]) rect(g + '/' + name, [x, 251], [width, 58]);
  rect(g + '/SearchLabel', [-105, 294], [430, 24]); font(g + '/SearchLabel', 18, '#526985');
  rect(g + '/FilterChip', [0, 199], [1360, 26]); font(g + '/FilterChip', 19);
  const columns = [['Code', -581, 192], ['Name', -343, 264], ['Level', -148, 100], ['Gold', -3, 178], ['Crystal', 178, 174], ['Token', 345, 144], ['Members', 476, 108], ['State', 612, 154]];
  for (const [name, x, width] of columns) { rect(g + '/Head' + name, [x, 146], [width, 46]); font(g + '/Head' + name, 21, WHITE, 2); }
  for (let row = 1; row <= 5; row++) {
    button(g + '/Row' + row, '', [0, 82 - (row - 1) * 70], [1384, 64], 'row');
    for (const [name, x, width] of columns) { rect(g + '/Row' + row + '/' + name, [x, 0], [width - 14, 56]); font(g + '/Row' + row + '/' + name, 22); }
  }
  text(g + '/Empty', '등록된 항목이 없습니다.', [0, 10], [1300, 100], 27, '#526985'); hide(g + '/Empty');
  rect(g + '/Coverage', [-223, -263], [922, 60]); font(g + '/Coverage', 20, '#526985');
  text(g + '/PageCount', '', [275, -263], [122, 48], 20);
  rect(g + '/PrevPage', [431, -263], [152, 60]); rect(g + '/NextPage', [601, -263], [152, 60]);
  rect(g + '/FilterEditor', [0, 155], [1400, 180]); skin(g + '/FilterEditor', 'panel-window'); b.patch(g + '/FilterEditor', { display_order: 100 });
  for (const [name, x, width] of [['Field', -493, 330], ['Value', -130, 330], ['OpGte', 120, 136], ['OpLte', 266, 136], ['OpBetween', 412, 136], ['Apply', 558, 136]]) rect(g + '/FilterEditor/' + name, [x, 0], [width, 60]);
  text(g + '/FilterEditor/FieldLabel', '열 (예: expeditionLevel)', [-493, 57], [330, 36], 21);
  text(g + '/FilterEditor/ValueLabel', '값 (범위: 최솟값,최댓값)', [-130, 57], [330, 36], 21);
  for (const page of ['ActionPage', 'ResultPage', 'ToolsPage']) { rect(h + '/' + page, [0, 0], [1450, 626]); skin(h + '/' + page, 'panel-content'); }
  const a = h + '/ActionPage', r = h + '/ResultPage', t = h + '/ToolsPage';
  rect(a + '/Body', [0, 167], [1350, 235]); font(a + '/Body', 25);
  for (const [name, x, width] of [['Quantity', -498, 332], ['Reason', 0, 620], ['CaseId', 520, 336]]) {
    rect(a + '/' + (name === 'CaseId' ? 'CaseLabel' : name + 'Label'), [x, 2], [width, 36]);
    rect(a + '/' + name, [x, -57], [width, 68]); b.patchComponent(a + '/' + name, I, { CharacterLimit: name === 'Reason' ? 400 : 120 });
  }
  rect(a + '/ErrorText', [0, -137], [1340, 62]); font(a + '/ErrorText', 23, '#AB3D52');
  button(a + '/TemplatePicker', '템플릿 선택', [488, 58], [336, 58], 'primary'); hide(a + '/TemplatePicker');
  rect(a + '/ReviewButton', [-182, -247], [370, 70]); skin(a + '/ReviewButton', 'button-primary', 0);
  rect(a + '/CommitButton', [245, -247], [340, 70]); skin(a + '/CommitButton', 'button-danger', 0);
  rect(r + '/Body', [0, 54], [1330, 446]); font(r + '/Body', 25);
  for (const [name, x, width] of [['StatusButton', -457, 294], ['AccountButton', -72, 348], ['AuditButton', 348, 348]]) rect(r + '/' + name, [x, -246], [width, 70]);
  button(r + '/BulkRun', '발송 실행 / 재개', [-457, -246], [360, 70], 'primary');
  button(r + '/BulkPause', '일시 정지', [-36, -246], [360, 70]);
  button(r + '/BulkStatus', '상태 새로고침', [385, -246], [360, 70]);
  for (const name of ['BulkRun', 'BulkPause', 'BulkStatus']) hide(r + '/' + name);
  ['Events', 'Notices', 'NoticeNow', 'Flags', 'GlobalMail', 'Tests', 'Roles', 'Console'].forEach((name, i) => { rect(t + '/' + name, [-456 + i % 3 * 456, 167 - Math.floor(i / 3) * 136], [418, 100]); font(t + '/' + name, 27, WHITE, 2); });
  for (const name of ['BulkMail', 'Cases', 'Restrict', 'Export', 'Diagnostics']) hide(t + '/' + name);
  rect(t + '/Hint', [0, -252], [1320, 80]); font(t + '/Hint', 23, '#526985');
  rect(w + '/Content', [128, -123], [1450, 626]); skin(w + '/Content', 'panel-content');
  rect(w + '/Content/Grid', [-535, 33], [328, 510]); skin(w + '/Content/Grid', 'panel-content');
  button(w + '/Content/Grid/ItemTemplate', '', [0, 0], [304, 82], 'row', 21);
  rect(e, [190, 0], [1050, 626]); skin(e, 'panel-content');
  rect(e + '/BodyText', [0, 261], [978, 72]); font(e + '/BodyText', 22, '#526985');
  for (let i = 0; i < 7; i++) {
    const y = 191 - i * 59, field = i === 0 ? 'KeyInput' : i === 1 ? 'ValueInput' : 'Field' + i;
    rect(e + '/' + field, [126, y], [678, 50]); font(e + '/' + field, 25);
    b.patchComponent(e + '/' + field, I, { CharacterLimit: i === 6 ? 400 : 120 });
    rect(e + '/Label' + i, [-372, y], [252, 48]); font(e + '/Label' + i, 23);
  }
  button(e + '/Toggle', '켜짐 · 눌러서 끄기', [126, -104], [678, 50], 'primary');
  button(e + '/TemplatePicker', '우편 템플릿 선택', [126, 51], [678, 64], 'primary'); hide(e + '/TemplatePicker');
  text(e + '/TemplateSummary', '', [0, -74], [966, 154], 24, '#526985'); hide(e + '/TemplateSummary');
  button(e + '/DeleteButton', '삭제', [-299, -254], [272, 68], 'danger');
  button(e + '/ApplyButton', '변경 내용 확인', [167, -254], [450, 68], 'primary'); if (b.find(e + '/OpenCommandButton')) b.remove(e + '/OpenCommandButton');
  button(w + '/New', '+ 새로 작성', [-407, -375], [302, 68], 'primary'); hide(w + '/New'); if (b.find(e + '/AccountDetail')) b.remove(e + '/AccountDetail');
  rect(w + '/StatusText', [128, -472], [1430, 50]); font(w + '/StatusText', 21, '#526985');
  const q = w + '/ConfirmPopup'; rect(q, [0, -5], [1200, 780]); skin(q, 'panel-window'); b.patch(q, { display_order: 1000 });
  text(q + '/Heading', '실행 전 최종 확인', [0, 319], [1080, 64], 32);
  rect(q + '/Message', [0, 33], [1080, 474]); font(q + '/Message', 25);
  for (const name of ['Cancel', 'Confirm']) if (b.find(q + '/' + name)) b.remove(q + '/' + name);
  button(q + '/CancelButton', '돌아가서 수정', [-263, -310], [430, 74]); button(q + '/ConfirmButton', '확인 후 실행', [263, -310], [430, 74], 'primary');
  rect(g + '/FilterEditor', [0, 127], [1400, 240]);
  button(g + '/FilterEditor/ChooseField', '원정대 레벨 · 변경', [-493, -79], [330, 54]);
  button(g + '/FilterEditor/Clear', '조건 전체 해제', [488, -79], [276, 54]);
  text(g + '/FilterEditor/FieldLabel', '필터 항목 (직접 입력 가능)', [-493, 57], [330, 36], 21);
  button(a + '/ReadRestriction', '현재 제한 조회', [488, 58], [336, 58], 'primary'); hide(a + '/ReadRestriction');
  button(r + '/CancelPending', '실행 전 취소', [456, -149], [348, 64], 'danger'); hide(r + '/CancelPending');
  const ex = h + '/ExportPage';
  panel(ex, [0, 0], [1450, 626]); hide(ex);
  text(ex + '/Info', '', [0, 242], [1320, 108], 23);
  b.textInput(ex + '/Data', { pos: [0, -5], rect_size: [1320, 350], font_size: 21, char_limit: 20000,
    line_type: 2, color: '#253F64', bg_color: WHITE });
  skin(ex + '/Data', 'panel-row'); font(ex + '/Data', 21);
  b.patchComponent(ex + '/Data', T, { VerticalAlignment: 256, Padding: { left: 18, right: 18, top: 16, bottom: 16 } });
  button(ex + '/Prev', '이전 조각', [-205, -249], [350, 68]);
  button(ex + '/Next', '다음 조각', [205, -249], [350, 68], 'primary');
  rect(q + '/DismissOutsideTop', [0, 915], [3840, 1050]); rect(q + '/DismissOutsideBottom', [0, -915], [3840, 1050]);
  rect(q + '/DismissOutsideLeft', [-1260, 0], [1320, 780]); rect(q + '/DismissOutsideRight', [1260, 0], [1320, 780]);
}

function applyDataFreshness(b) {
  // Independent additive step runs after canonical geometry repairs; never re-author the whole live tree here.
  const path = 'ScreenRoot/SafeArea/Window/DataFreshness';
  if (!b.find(path)) b.text(path, '', {
    pos: [387, 385], rect_size: [464, 44], size: 20, color: '#526985',
    alignment: 3, bestfit: true, min_size: 18, max_size: 20, enable: false,
  });
  b.patch(path, { pos: [387, 385], rect_size: [464, 44] });
  b.patchComponent(path, T, {
    Font: 'Maple', FontSize: 20, BestFit: true, MinSize: 18, MaxSize: 20,
    Overflow: 1, SizeFit: false, IsRichText: false, IsLocalizationKey: false,
  });
}

module.exports = { author, applyDataFreshness };
