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
// League duel versus plates (2026-10-23): own expedition left, opponent right. A translucent black band with
// thin gold rules keeps the name readable over the burst; the mark sits on the outer side of each plate.
function plate(side) {
  const P = `${R}/Versus${side}`, left = side === 'Left', outer = left ? -1 : 1;
  b.empty(P, { anchor: 'middle-center', pos: [0, 40], rect_size: [680, 200], enable: false });
  canvas(P, false);
  b.sprite(`${P}/Band`, { anchor: 'middle-center', pos: [0, 0], rect_size: [680, 200], color: '#000000', alpha: 0.62, raycast: false });
  b.patchComponent(`${P}/Band`, S, { Color: { r: 0, g: 0, b: 0, a: 0.62 }, RaycastTarget: false });
  for (const [name, y] of [['TopRule', 98], ['BottomRule', -98]]) {
    b.sprite(`${P}/${name}`, { anchor: 'middle-center', pos: [0, y], rect_size: [680, 4], color: '#E8C46A', alpha: 0.9, raycast: false });
    b.patchComponent(`${P}/${name}`, S, { Color: { r: 0.91, g: 0.77, b: 0.42, a: 0.9 }, RaycastTarget: false });
  }
  b.sprite(`${P}/Emblem`, { anchor: 'middle-center', pos: [outer * 240, 0], rect_size: [150, 150], color: '#FFFFFF',
    sprite_type: 0, raycast: false });
  b.patchComponent(`${P}/Emblem`, S, { Type: 0, PreserveSprite: 1, RaycastTarget: false });
  const textX = left ? 70 : -70, align = left ? 3 : 5;
  b.text(`${P}/Name`, '', { size: 46, color: '#FFFFFF', bold: true, alignment: align, outline: true, outline_color: '#1A0F05',
    outline_width: 4, anchor: 'middle-center', pos: [textX, 22], rect_size: [440, 70], bestfit: true, min_size: 28, max_size: 46 });
  b.patchComponent(`${P}/Name`, T, { Font: 'Maple', FontStyle: 1, IsLocalizationKey: false });
  b.patch(`${P}/Name`, { localize: false });
  b.text(`${P}/Caption`, '', { size: 26, color: '#FFD98A', bold: true, alignment: align, outline: true, outline_color: '#1A0F05',
    outline_width: 3, anchor: 'middle-center', pos: [textX, -38], rect_size: [440, 40] });
  b.patchComponent(`${P}/Caption`, T, { Font: 'Maple', FontStyle: 1, IsLocalizationKey: false });
  b.patch(`${P}/Caption`, { localize: false });
  ['Band', 'TopRule', 'BottomRule', 'Emblem', 'Name', 'Caption'].forEach((name, index) => b.patch(`${P}/${name}`, { display_order: index }));
}
plate('Left');
plate('Right');

// Sibling order is render order: veil, burst, emblem, versus plates, title, result, slashes, shutters.
const order = ['Shade', 'Burst', 'Emblem', 'VersusLeft', 'VersusRight', 'Title', 'Result', 'SlashA', 'SlashB', 'SlashC', 'ShutterL', 'ShutterR'];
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
    VersusLeft: `${R}/VersusLeft`, VersusRight: `${R}/VersusRight`,
    VersusLeftEmblem: `${R}/VersusLeft/Emblem`, VersusRightEmblem: `${R}/VersusRight/Emblem`,
    VersusLeftName: `${R}/VersusLeft/Name`, VersusRightName: `${R}/VersusRight/Name`,
    VersusLeftCaption: `${R}/VersusLeft/Caption`, VersusRightCaption: `${R}/VersusRight/Caption`,
  } } });
