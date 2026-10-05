const { UIBuilder } = require('./lib/project_ui_builder.cjs');

const FILE = 'ui/HeadquartersUI.ui';
const WINDOW = '/ui/HeadquartersUI/ScreenRoot/Window';
const HOME = `${WINDOW}/ContentRoot/HOME`;
const LEGACY_FILE = 'ui/NotificationBadgeGroup.ui';
const LEGACY_ROOT = '/ui/NotificationBadgeGroup';
const DOT_SIZE = 14;
const DOT_COLOR = '#F28C28';
const DOT_POINTS = Array.from({ length: 48 }, (_, index) => {
  const angle = index * Math.PI * 2 / 48;
  return [Math.cos(angle) * DOT_SIZE / 2, Math.sin(angle) * DOT_SIZE / 2];
});
const DOTS = {
  ManagementBadgeRoot: `${HOME}/ManagementButton/NotificationBadge`,
  ExplorationBadgeRoot: `${HOME}/ManualButton/NotificationBadge`,
  MailBadgeRoot: `${HOME}/MailboxButton/NotificationBadge`,
  QuestBadgeRoot: `${WINDOW}/ObjectivesButton/NotificationBadge`,
  EventBadgeRoot: `${WINDOW}/LiveOpsButton/NotificationBadge`,
};

const builder = UIBuilder.read(FILE);

for (const target of Object.values(DOTS)) {
  const headerBadge = target === DOTS.MailBadgeRoot || target === DOTS.EventBadgeRoot;
  if (builder.hasComponent(target, 'MOD.Core.SpriteGUIRendererComponent')) {
    builder.removeComponent(target, 'MOD.Core.SpriteGUIRendererComponent');
  }
  builder.polygon(target, {
    anchor: 'top-right', pivot: [0.5, 0.5], pos: headerBadge ? [-14, -30] : [-8, -8], rect_size: [DOT_SIZE, DOT_SIZE],
    points: DOT_POINTS, color: DOT_COLOR, enable: false,
  });
  if (builder.hasComponent(target, 'MOD.Core.TextGUIRendererComponent')) {
    builder.removeComponent(target, 'MOD.Core.TextGUIRendererComponent');
  }
}

builder.write(FILE, {
  lint: true, strict: true,
  bind: {
    mlua: 'RootDesk/MyDesk/Shared/UIShell/Screen/NotificationBadgeLogic.mlua',
    props: DOTS,
  },
});

// Retire the old overlay so no independently sorted dot survives a screen transition.
const legacy = UIBuilder.read(LEGACY_FILE);
if (legacy.find(`${LEGACY_ROOT}/BadgeLayerRoot`)) legacy.remove(`${LEGACY_ROOT}/BadgeLayerRoot`);
legacy.patch(LEGACY_ROOT, { enable: false });
legacy.patchComponent(LEGACY_ROOT, 'MOD.Core.UIGroupComponent', { DefaultShow: false });
legacy.write(LEGACY_FILE, { lint: true, strict: true });

console.log(JSON.stringify({ file: FILE, dotSize: DOT_SIZE, dotColor: DOT_COLOR, dots: DOTS }));
