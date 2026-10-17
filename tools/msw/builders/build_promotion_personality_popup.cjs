'use strict';

// Reuse the authored engraving comparison skin/tree through UIBuilder only.
// Re-running updates our subtree in place and preserves its binding UUIDs.
const path = require('node:path');
const fs = require('node:fs');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));
const source = UIBuilder.read(path.join(root, 'ui/MagicEngravingUI.ui'));
const targetPath = path.join(root, 'ui/ExpeditionMaintenanceUI.ui');
const target = UIBuilder.read(targetPath);
const from = '/ui/MagicEngravingUI/ScreenRoot/ChaosChoicePopup';
const to = 'ScreenRoot/PromotionPersonalityPopup';
const entries = source.listEntities().filter(e => e.path === from || e.path.startsWith(from + '/'));
entries.sort((a, b) => a.depth - b.depth || a.path.localeCompare(b.path));
for (const entry of entries) {
  const name = to + entry.path.slice(from.length);
  const original = source.find(entry.path).jsonString;
  target.empty(name);
  for (const component of original['@components']) {
    target.upsertComponent(name, component['@type'], structuredClone(component));
  }
  target.patch(name, { enable: entry.enable, localize: false, display_order: original.displayOrder });
}
target.patch(to, { enable: false, display_order: 1000 });
// The root is a dim film, never a button surface: a full-screen glossy button skin read as a giant blue card.
target.patchComponent(to, 'MOD.Core.SpriteGUIRendererComponent', {
  ImageRUID: { DataId: '2860136c06ab075439721c027de365af' }, Color: { r: 0.09019608, g: 0.07058824, b: 0.0509803928, a: 0.84 }, Type: 1,
});
// Personality descriptions include prose and several modifiers; give both cards more vertical room.
target.patch(to + '/Window', { rect_size: [960, 740] });
for (const card of ['PreviousCard', 'CandidateCard']) {
  const base = to + '/Window/' + card;
  target.patch(base, { rect_size: [380, 480], pos: [card === 'PreviousCard' ? -220 : 220, -10] });
  // The description sits straight on the card: a second inner panel behind it read as a box in a box (2026-10-18).
  target.patch(base + '/OptionBox', { pos: [0, -64], rect_size: [340, 300], display_order: 0, enable: false });
  target.patch(base + '/OptionText', { pos: [0, -78], rect_size: [300, 38], display_order: 2 });
  target.patch(base + '/DetailText', { pos: [0, -126], rect_size: [300, 220], display_order: 3 });
  target.patchComponent(base + '/DetailText', 'MOD.Core.TextGUIRendererComponent', {
    Text: '', FontSize: 18, BestFit: true, MinSize: 18, MaxSize: 18,
    HorizontalAlignment: 1, VerticalAlignment: 256, IsRichText: false,
  });
  target.patchComponent(base + '/OptionText', 'MOD.Core.TextGUIRendererComponent', { Text: '', IsRichText: false });
  target.patch(base + (card === 'PreviousCard' ? '/KeepButton' : '/ApplyButton'), { rect_size: [320, 88] });
}
const labels = {
  '/Window/Title': 'ui.character.promotion_choice_title',
  '/Window/PreviousCard/Title': 'ui.character.promotion_choice_previous',
  '/Window/CandidateCard/Title': 'ui.character.promotion_choice_candidate',
  '/Window/PreviousCard/KeepButton': 'ui.character.promotion_choice_keep',
  '/Window/CandidateCard/ApplyButton': 'ui.character.promotion_choice_apply',
};
for (const [suffix, text] of Object.entries(labels)) {
  target.patchComponent(to + suffix, 'MOD.Core.TextGUIRendererComponent', { Text: text });
  target.patch(to + suffix, { localize: true });
}
// The title/status are filled with already-localized runtime text.
target.patch(to + '/Window/Title', { localize: false });
target.patchComponent(to + '/Window/Title', 'MOD.Core.TextGUIRendererComponent', { IsRichText: false, BestFit: true, MinSize: 18, MaxSize: 30 });
target.patchComponent(to + '/Window/Subtitle', 'MOD.Core.TextGUIRendererComponent', { Text: '' });
const skin = source.getComponent(from + '/Window/PreviousCard/KeepButton', 'MOD.Core.SpriteGUIRendererComponent');
for (const [name, text, x] of [
  ['RetryButton', 'ui.character.promotion_choice_reload', -170],
  ['CloseButton', 'ui.character.promotion_choice_close', 170],
]) {
  target.button(to + '/Window/' + name, text, { anchor: 'bottom-center', pos: [x, 14], rect_size: [300, 88], font_size: 24, image_ruid: skin.ImageRUID.DataId });
  target.patch(to + '/Window/' + name, { localize: true });
}
target.patch(to + '/Window/RetryButton', { enable: false });
require('./patch_labeled_action_buttons.cjs').applyLabeledActions(target, 'ExpeditionMaintenanceUI');
target.write(targetPath, { bind: {
  mlua: path.join(root, 'RootDesk/MyDesk/Character/UI/PromotionPersonalityUILogic.mlua'),
  props: {
    PopupRoot: to, OwnerRoot: 'ScreenRoot', TitleText: to + '/Window/Title', StatusText: to + '/Window/Subtitle',
    PreviousName: to + '/Window/PreviousCard/OptionText', PreviousDetail: to + '/Window/PreviousCard/DetailText',
    CandidateName: to + '/Window/CandidateCard/OptionText', CandidateDetail: to + '/Window/CandidateCard/DetailText',
    KeepButton: to + '/Window/PreviousCard/KeepButton', ApplyButton: to + '/Window/CandidateCard/ApplyButton',
    RetryButton: to + '/Window/RetryButton', CloseButton: to + '/Window/CloseButton',
  },
}});

// Register the static labels with the project's locale-switch controller as well.
const bindingPath = path.join(root, 'RootDesk/MyDesk/Data/Catalogs/LocalizedUIBindingData.csv');
const bindingLines = fs.readFileSync(bindingPath, 'utf8').trimEnd().split(/\r?\n/);
const header = bindingLines.shift();
const bindings = new Map(bindingLines.map(line => [line.split(',')[0], line]));
for (const [suffix, key] of Object.entries({
  ...labels,
  '/Window/RetryButton': 'ui.character.promotion_choice_reload',
  '/Window/CloseButton': 'ui.character.promotion_choice_close',
})) {
  if (suffix === '/Window/Title') continue; // dynamic member name, not a static binding
  const uiPath = '/ui/ExpeditionMaintenanceUI/' + to + suffix;
  bindings.set(uiPath, uiPath + ',' + key);
}
fs.writeFileSync(bindingPath, header + '\n' + [...bindings.values()].sort().join('\n') + '\n');
