const { UIBuilder } = require('../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs');

const FILE = 'ui/NotificationBadgeGroup.ui';
const ROOT = '/ui/NotificationBadgeGroup';
const LAYER = `${ROOT}/BadgeLayerRoot`;
const DOT_RUID = '3af9b8375087419fb1b509de5060f6cf';
const DOTS = ['ManagementBadge', 'ExplorationBadge', 'MailBadge', 'SeasonBadge', 'QuestBadge'];

const builder = UIBuilder.read(FILE);

if (builder.find(`${LAYER}/MarketBadge`)) builder.remove(`${LAYER}/MarketBadge`);

for (const [index, name] of DOTS.entries()) {
  const target = `${LAYER}/${name}`;
  builder.patch(target, { pos: [-120 + index * 60, 0], rect_size: [28, 28] });
  builder.patchComponent(target, 'MOD.Core.SpriteGUIRendererComponent', {
    ImageRUID: { DataId: DOT_RUID },
    Color: { r: 1, g: 1, b: 1, a: 1 },
    RaycastTarget: false,
  });
  if (builder.hasComponent(target, 'MOD.Core.TextGUIRendererComponent')) {
    builder.removeComponent(target, 'MOD.Core.TextGUIRendererComponent');
  }
}

builder.patchComponent(ROOT, 'MOD.Core.CanvasGroupComponent', {
  BlocksRaycasts: false,
  Interactable: false,
});
builder.write(FILE, { lint: true, strict: true, lint_verbose: true });

console.log(JSON.stringify({ file: FILE, dotRuid: DOT_RUID, dots: DOTS.length }));
