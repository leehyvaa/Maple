'use strict';

// Onboarding presentation layers: first-entry feature cards, the per-screen help overlay,
// and the forced tutorial's draw order. Idempotent: re-running reuses existing entity UUIDs.
//   FeatureIntroCardUI (43) - one card above every screen, shown once per account and screen.
//   HelpOverlayUI      (44) - shared "?" button plus the stepped help film (one feature per tap).
//   TutorialGroup      (40) - must draw above SkillLoadoutUI (39) for the skill stone steps.
const path = require('node:path');
const fs = require('node:fs');
const root = path.resolve(__dirname, '../../..');
const { UIBuilder } = require(path.join(root, 'tools/msw/builders/lib/project_ui_builder.cjs'));

const PANEL = { r: 0.109803922, g: 0.13333334, b: 0.1882353, a: 0.98 };
const GOLD = { r: 1, g: 0.8392157, b: 0.419607848, a: 1 };
const INK = { r: 0.9607843, g: 0.9411765, b: 0.9019608, a: 1 };
const FILM = { r: 0.02745098, g: 0.03529412, b: 0.0627451, a: 0.62 };
const WHITE = { r: 1, g: 1, b: 1, a: 1 };
const S = 'MOD.Core.SpriteGUIRendererComponent';
// Blue-sky theme parts shared with the screens' own back/home/help buttons.
const BLUE = Object.fromEntries(JSON.parse(fs.readFileSync(path.join(root, 'Docs/Assets/HomeBlueSoftVolumeAssets.json'), 'utf8'))
  .assets.map((asset) => [asset.id, asset.ruid]));

function film(builder, name) {
  // Sliced + FillCenter renders the base face as a full rectangle; Simple stretched its rounded corners into a diamond.
  builder.patchComponent(name, S, { Type: 1, FillCenter: true, Color: FILM, RaycastTarget: true });
}

function open(file, group, order) {
  const full = path.join(root, 'ui', file);
  const builder = fs.existsSync(full) ? UIBuilder.read(full) : new UIBuilder(group, order, true);
  builder.patchComponent('/', 'MOD.Core.UIGroupComponent', { GroupOrder: order, GroupType: 1, DefaultShow: true });
  return { builder, full };
}

function runtimeText(builder, name, options) {
  // Runtime-filled copy: never a locale key in the file, never auto-translated.
  builder.text(name, '', options);
  builder.patch(name, { localize: false });
  builder.patchComponent(name, 'MOD.Core.TextGUIRendererComponent', { AllowAutomaticTranslation: false, IsRichText: false });
}

function buildIntroCard() {
  const { builder: b, full } = open('FeatureIntroCardUI.ui', 'FeatureIntroCardUI', 43);
  b.empty('CardRoot', { anchor: 'stretch', pos: [0, 0], enable: false });
  b.sprite('CardRoot/Dim', { anchor: 'stretch', pos: [0, 0], color: FILM, raycast: true, sprite_type: 1 });
  film(b, 'CardRoot/Dim');
  b.panel('CardRoot/Card', { rect_size: [760, 460], color: PANEL, raycast: true });
  // POP_IN animates alpha only through the target's own CanvasGroup.
  b.upsertComponent('CardRoot/Card', 'MOD.Core.CanvasGroupComponent', { Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
  b.sprite('CardRoot/Card/Accent', { anchor: 'top-center', pos: [0, 0], rect_size: [760, 6], color: GOLD, sprite_type: 0 });
  runtimeText(b, 'CardRoot/Card/Title', { size: 32, bold: true, color: GOLD, rect_size: [680, 56], pos: [0, 168] });
  runtimeText(b, 'CardRoot/Card/Body', { size: 24, color: INK, alignment: 3, bestfit: true, min_size: 18, max_size: 24,
    rect_size: [680, 236], pos: [0, 10] });
  runtimeText(b, 'CardRoot/Card/Page', { size: 20, color: INK, alignment: 3, anchor: 'bottom-left', pos: [40, 36], rect_size: [160, 40] });
  b.button('CardRoot/Card/NextButton', '', { anchor: 'bottom-right', pos: [-32, 24], rect_size: [220, 88], font_size: 26,
    color: '#111827', bg_color: GOLD });
  b.patch('CardRoot/Card/NextButton', { localize: false });
  b.write(full, { bind: { mlua: path.join(root, 'RootDesk/MyDesk/Tutorial/Presentation/FeatureIntroCardLogic.mlua'), props: {
    CardRoot: 'CardRoot', Card: 'CardRoot/Card', TitleText: 'CardRoot/Card/Title', BodyText: 'CardRoot/Card/Body',
    PageText: 'CardRoot/Card/Page', NextButton: 'CardRoot/Card/NextButton' } } });
}

function buildHelpOverlay() {
  const { builder: b, full } = open('HelpOverlayUI.ui', 'HelpOverlayUI', 44);
  b.empty('ButtonLayer', { anchor: 'stretch', pos: [0, 0] });
  // The "?" fades in with the arriving screen: HelpOverlayLogic mirrors that screen root's GroupAlpha here.
  b.upsertComponent('ButtonLayer', 'MOD.Core.CanvasGroupComponent', { Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
  // Same look as the blue-sky ContextHelpButton beside the back/home buttons: square face + help icon, no text.
  b.button('ButtonLayer/HelpButton', '?', { rect_size: [88, 88], font_size: 40, color: '#FFFFFF', bg_color: WHITE, enable: false });
  b.patch('ButtonLayer/HelpButton', { localize: false });
  b.patchComponent('ButtonLayer/HelpButton', S, { ImageRUID: { DataId: BLUE['button-square'] }, Type: 0, Color: WHITE });
  b.patchComponent('ButtonLayer/HelpButton', 'MOD.Core.TextGUIRendererComponent', { Enable: false });
  const colors = b.getComponent('ButtonLayer/HelpButton', 'MOD.Core.ButtonComponent').Colors;
  b.patchComponent('ButtonLayer/HelpButton', 'MOD.Core.ButtonComponent', { Transition: 1, Colors: { ...colors,
    NormalColor: WHITE, SelectedColor: WHITE, HighlightedColor: { r: 0.96, g: 0.98, b: 1, a: 1 },
    PressedColor: { r: 0.78, g: 0.84, b: 0.94, a: 1 }, DisabledColor: { r: 0.7, g: 0.73, b: 0.79, a: 0.75 } } });
  b.sprite('ButtonLayer/HelpButton/ThemeIcon', { image_ruid: BLUE['icon-help'], sprite_type: 0, color: '#FFFFFF',
    pos: [0, 0], rect_size: [52, 52], raycast: false });
  b.patchComponent('ButtonLayer/HelpButton/ThemeIcon', S, { PreserveSprite: 1 });
  b.empty('OverlayRoot', { anchor: 'stretch', pos: [0, 0], enable: false });
  // FADE_IN animates alpha only through the target's own CanvasGroup.
  b.upsertComponent('OverlayRoot', 'MOD.Core.CanvasGroupComponent', { Enable: true, GroupAlpha: 1, Interactable: true, BlocksRaycasts: true });
  b.button('OverlayRoot/Dim', '', { anchor: 'stretch', pos: [0, 0], rect_size: [1920, 1080], bg_color: FILM, sprite_type: 1 });
  film(b, 'OverlayRoot/Dim');
  for (let index = 1; index <= 6; index += 1) {
    const slot = `OverlayRoot/Callout${index}`;
    b.empty(slot, { rect_size: [10, 10], enable: false });
    for (const edge of ['Top', 'Bottom', 'Left', 'Right']) {
      b.sprite(`${slot}/${edge}`, { rect_size: [10, 10], color: GOLD, sprite_type: 0 });
    }
    b.panel(`${slot}/Label`, { rect_size: [360, 124], color: PANEL });
    runtimeText(b, `${slot}/Label/Title`, { size: 22, bold: true, color: GOLD, alignment: 3, rect_size: [328, 34], pos: [0, 36] });
    runtimeText(b, `${slot}/Label/Body`, { size: 18, color: INK, alignment: 0, bestfit: true, min_size: 14, max_size: 18,
      rect_size: [328, 70], pos: [0, -18] });
  }
  runtimeText(b, 'OverlayRoot/CloseHint', { size: 20, color: INK, anchor: 'bottom-center', pos: [0, 24], rect_size: [640, 36] });
  // Stepped guide: one larger blue-sky card (Callout1) with page count and next/close cue.
  require('./patch_help_overlay_steps.cjs').applyHelpOverlaySteps(b);
  b.write(full, { bind: { mlua: path.join(root, 'RootDesk/MyDesk/Help/UI/HelpOverlayLogic.mlua'), props: {
    ButtonLayer: 'ButtonLayer', HelpButton: 'ButtonLayer/HelpButton', OverlayRoot: 'OverlayRoot',
    DimButton: 'OverlayRoot/Dim', CloseHint: 'OverlayRoot/CloseHint' } } });
}

function patchTutorialGroup() {
  const full = path.join(root, 'ui/TutorialGroup.ui');
  const b = UIBuilder.read(full);
  b.patchComponent('/', 'MOD.Core.UIGroupComponent', { GroupOrder: 40 });
  // Guidance copy is now localized and longer in some languages; shrink instead of truncating.
  b.patchComponent('TutorialRoot/MessagePanel/BodyText', 'MOD.Core.TextGUIRendererComponent',
    { BestFit: true, MinSize: 16, MaxSize: 22 });
  b.write(full);
}

buildIntroCard();
buildHelpOverlay();
patchTutorialGroup();
