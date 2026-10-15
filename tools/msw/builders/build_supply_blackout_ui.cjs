// Starvation blackout overlay (2026-10-15): faint black blinks while the party has no supply, and the
// supply-exhaustion rout's closing dark rim + full black. Lives under IllustratedLoadingUI next to
// StartupBlackout so the shared black cover takes over the final black frame without a gap.
// The rim reuses the white low-HP vignette art tinted black at runtime. Re-running gives the same result.
const path = require('node:path');
const { UIBuilder } = require('./lib/project_ui_builder.cjs');
const { VIGNETTE_RUID } = require('./lib/low_health_vignette_ui.cjs');

const root = path.resolve(__dirname, '../../..');
const file = path.join(root, 'ui/IllustratedLoadingUI.ui');
const S = 'MOD.Core.SpriteGUIRendererComponent';
const C = 'MOD.Core.CanvasGroupComponent';
const R = 'SupplyBlackout';
const b = UIBuilder.read(file);

b.empty(R, { anchor: 'stretch', rect_size: [1920, 1080], enable: false });
const canvas = { GroupAlpha: 1, Interactable: false, BlocksRaycasts: false };
if (b.getComponent(R, C)) b.patchComponent(R, C, canvas); else b.addComponent(R, C, canvas);
b.sprite(`${R}/Edge`, { anchor: 'stretch', pos: [0, 0], image_ruid: VIGNETTE_RUID, sprite_type: 0,
  color: { r: 0, g: 0, b: 0, a: 0 }, raycast: false });
b.patchComponent(`${R}/Edge`, S, { Type: 0, PreserveSprite: 0, RaycastTarget: false });
b.sprite(`${R}/Shade`, { anchor: 'stretch', pos: [0, 0], color: { r: 0, g: 0, b: 0, a: 0 }, raycast: false });
b.patchComponent(`${R}/Shade`, S, { Color: { r: 0, g: 0, b: 0, a: 0 }, RaycastTarget: false });

// The rim draws under the veil. The overlay goes after its siblings without reordering them (the live file
// keeps BattleTransition above StartupBlackout); the hand-over hides it in the frame the cover turns black.
['Edge', 'Shade'].forEach((name, index) => b.patch(`${R}/${name}`, { display_order: index }));
const siblings = b.listEntities().filter((e) => e.depth === 1 && e.name !== R)
  .map((e) => b.find(e.path).jsonString.displayOrder || 0);
b.patch(R, { display_order: Math.max(0, ...siblings) + 1 });

b.write(file, { bind: { mlua: path.join(root, 'RootDesk/MyDesk/Shared/UIShell/Motion/SupplyBlackoutOverlayLogic.mlua'),
  props: { Root: R, RootCanvas: R, Edge: `${R}/Edge`, Shade: `${R}/Shade` } } });
