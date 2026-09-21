const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const b = UIBuilder.read('ui/OperationsAdminUI.ui');
const base = 'ScreenRoot/SafeArea/Window/Content/';
if (!b.find(base + 'PlayerIdentity')) {
  b.text(base + 'PlayerIdentity', '계정코드 | 원정대명 | 레벨', {
    anchor: 'middle-left', pos: [24, -80], rect_size: [460, 340], size: 22,
    alignment: 0, overflow: 0, enable: false
  });
  b.scrollLayout(base + 'PlayerScroll', {
    anchor: 'middle-left', pos: [500, -80], rect_size: [640, 340],
    layout_type: 0, use_scroll: true, h_scroll_dir: 1, enable: false
  });
  b.text(base + 'PlayerScroll/Columns', '메소 | 차원결정 | 원정대토큰 | 조각 | 스카우트 | 치료소 | 대원 | 교관', {
    anchor: 'middle-left', pos: [8, 0], rect_size: [1600, 320], size: 22,
    alignment: 0, overflow: 0, enable: true
  });
}
b.write('ui/OperationsAdminUI.ui', {
  bind: {
    mlua: 'RootDesk/MyDesk/Operator/UI/OperatorPlayerManagementUILogic.mlua',
    props: {
      IdentityText: base + 'PlayerIdentity',
      ColumnText: base + 'PlayerScroll/Columns'
    }
  }
});
console.log('player-table-ui-ok');
