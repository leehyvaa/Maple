// Dungeon battle presentation overlay (2026-10-13): encounter intro + regular battle result banner.
// Lives under IllustratedLoadingUI next to StartupBlackout so the shared black cover can take over in the
// same frame. Art: Assets/UI/BattleTransition/manifest.json (group D3vBO). Re-running gives the same result.
const fs = require('node:fs');
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');

const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/IllustratedLoadingUI.ui');
const manifest = JSON.parse(fs.readFileSync(path.join(root, 'Assets/UI/BattleTransition/manifest.json'), 'utf8'));
const ruid = id => {
  const asset = manifest.assets.find(a => a.id === id);
  if (!asset || !asset.ruid) throw new Error('BattleTransition manifest asset missing: ' + id);
  return asset.ruid;
};

const S = 'MOD.Core.SpriteGUIRendererComponent';
const T = 'MOD.Core.TextGUIRendererComponent';
const C = 'MOD.Core.CanvasGroupComponent';
const b = UIBuilder.read(file);
const R = 'BattleTransition';

function canvas(name, blocks) {
  const data = { GroupAlpha: 1, Interactable: false, BlocksRaycasts: blocks === true };
  if (b.getComponent(name, C)) b.patchComponent(name, C, data);
  else b.addComponent(name, C, data);
}
function art(name, image, size, pos, color) {
  b.sprite(name, { anchor: 'middle-center', pos: pos || [0, 0], rect_size: size, image_ruid: image,
    color: color || '#FFFFFF', sprite_type: 0, raycast: false });
  b.patchComponent(name, S, { Type: 0, PreserveSprite: 0, RaycastTarget: false });
  canvas(name, false);
}
function solid(name, size, raycast) {
  b.sprite(name, { anchor: size ? 'middle-center' : 'stretch', rect_size: size || [1920, 1080], color: '#000000',
    alpha: 1, raycast: raycast === true });
  b.patchComponent(name, S, { Color: { r: 0, g: 0, b: 0, a: 1 }, RaycastTarget: raycast === true });
}
function label(name, text, size, pos, rect, color, outline) {
  b.text(name, text, { size, color, bold: true, alignment: 4, outline: true, outline_color: outline,
    outline_width: 4, anchor: 'middle-center', pos, rect_size: rect });
  b.patchComponent(name, T, { Font: 'Maple', FontStyle: 1 });
  canvas(name, false);
}

b.empty(R, { anchor: 'stretch', rect_size: [1920, 1080], enable: false });
canvas(R, true);
solid(`${R}/Shade`, null, true);
b.patchComponent(`${R}/Shade`, S, { Color: { r: 0, g: 0, b: 0, a: 0 } });
art(`${R}/Burst`, ruid('light-burst'), [1000, 1000], [0, 40], '#FFE2A8');
art(`${R}/Emblem`, ruid('battle-emblem'), [460, 437], [0, 40]);
label(`${R}/Title`, '', 92, [0, -250], [1100, 140], '#FFEDB8', '#2A1606');
b.empty(`${R}/Result`, { anchor: 'middle-center', pos: [0, 40], rect_size: [1300, 420] });
canvas(`${R}/Result`, false);
art(`${R}/Result/VictoryBanner`, ruid('victory-banner'), [1100, 277]);
art(`${R}/Result/DefeatBanner`, ruid('defeat-banner'), [1100, 281]);
label(`${R}/Result/Label`, '', 104, [0, -6], [820, 170], '#FFE080', '#2A1606');
for (const [name, pos] of [['SlashA', [0, 140]], ['SlashB', [0, -30]], ['SlashC', [0, -190]]]) {
  art(`${R}/${name}`, ruid('slash-streak'), [2200, 90], pos, '#FFF1CF');
}
for (const name of ['ShutterL', 'ShutterR']) {
  solid(`${R}/${name}`, [1600, 2800], false);
  canvas(`${R}/${name}`, false);
  b.patch(`${R}/${name}`, { pos: [0, 0] });
}

// Sibling order is render order: veil, burst, emblem, title, result, slashes, shutters.
const order = ['Shade', 'Burst', 'Emblem', 'Title', 'Result', 'SlashA', 'SlashB', 'SlashC', 'ShutterL', 'ShutterR'];
order.forEach((name, index) => b.patch(`${R}/${name}`, { display_order: index }));
['VictoryBanner', 'DefeatBanner', 'Label'].forEach((name, index) => b.patch(`${R}/Result/${name}`, { display_order: index }));
// The shared black cover must stay above the overlay; the loading art stays below it. The starvation
// blackout (build_supply_blackout_ui.cjs) keeps the last slot.
const covers = b.find('SupplyBlackout') ? ['LoadingRoot', R, 'StartupBlackout', 'SupplyBlackout'] : ['LoadingRoot', R, 'StartupBlackout'];
covers.forEach((name, index) => b.patch(name, { display_order: index }));

b.write(file, { bind: { mlua: path.join(root, 'RootDesk/MyDesk/Shared/UIShell/Motion/BattleTransitionOverlayLogic.mlua'),
  props: {
    Root: R, RootCanvas: R, Shade: `${R}/Shade`, Burst: `${R}/Burst`, Emblem: `${R}/Emblem`, Title: `${R}/Title`,
    SlashA: `${R}/SlashA`, SlashB: `${R}/SlashB`, SlashC: `${R}/SlashC`, ShutterL: `${R}/ShutterL`, ShutterR: `${R}/ShutterR`,
    Result: `${R}/Result`, VictoryBanner: `${R}/Result/VictoryBanner`, DefeatBanner: `${R}/Result/DefeatBanner`,
    ResultLabel: `${R}/Result/Label`,
  } } });
