const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const fs = require('node:fs');
const path = require('node:path');

// System overlays that UIPresentationOverlayOrderLogic.EnsureGlobalOrder() keeps ABOVE the shared
// popup/toast pair, bottom to top: the account-reset blocker covers notices while a reset runs,
// and the inert Maker platform-chrome mock sits above every game overlay (16_UI_Implementation_Spec
// §MakerSystemOverlayUI, Architecture_Guide overlay order).
const SYSTEM_TOP_OVERLAYS = ['AccountResetOverlayUI', 'MakerSystemOverlayUI'];
function auditOverlayOrder(rows) {
  const failures = [];
  const popup = rows.find(r => r.name === 'PopupGroup');
  const toast = rows.find(r => r.name === 'ToastGroup');
  if (!popup || !toast) return ['GLOBAL_OVERLAY_MISSING'];
  for (const field of ['groupOrder', 'displayOrder']) {
    if (!Number.isFinite(popup[field]) || !Number.isFinite(toast[field]) || toast[field] <= popup[field])
      failures.push('OVERLAY_ORDER:ToastGroup:' + field);
    for (const row of rows.filter(r => !['PopupGroup','ToastGroup', ...SYSTEM_TOP_OVERLAYS].includes(r.name) && r.groupType !== 3)) {
      if (!Number.isFinite(row[field]) || popup[field] <= row[field])
        failures.push('OVERLAY_ORDER:PopupGroup:' + field + ':' + row.name);
    }
    let below = toast;
    for (const name of SYSTEM_TOP_OVERLAYS) {
      const row = rows.find(r => r.name === name);
      if (!row) continue;
      if (!Number.isFinite(row[field]) || row[field] <= below[field])
        failures.push('OVERLAY_ORDER:' + name + ':' + field);
      below = row;
    }
  }
  return failures;
}

function collectOverlayGroups(uiDir = 'ui') {
  return fs.readdirSync(uiDir).filter(f => f.endsWith('.ui')).map(file => {
    const b = UIBuilder.read(path.join(uiDir, file));
    const root = b.listEntities()[0];
    const g = b.getComponent(root.path, 'MOD.Core.UIGroupComponent');
    return {name: root.name, groupType: g?.GroupType, groupOrder: g?.GroupOrder,
      displayOrder: b.find(root.path).jsonString.displayOrder};
  });
}

const files = [
  "ui/ExpeditionPresentationUI.ui",
  "ui/AutoExplorationUI.ui",
  "ui/ShopUI.ui",
  "ui/ExpeditionDispatchUI.ui",
  "ui/FacilityManagementUI.ui",
  "ui/MailboxUI.ui",
  "ui/ExpeditionMaintenanceUI.ui",
  "ui/ManualExplorationUI.ui",
  "ui/HeadquartersUI.ui",
  "ui/SkillChoiceUI.ui",
  "ui/TransferMarketUI.ui",
  "ui/CharacterDetailUI.ui",
  "ui/RewardSummaryUI.ui",
  "ui/PopupGroup.ui",
  "ui/ToastGroup.ui",
  "ui/PartyStatusHudUI.ui",
  "ui/LiveOpsEventBoardUI.ui",
  "ui/GMMessageBannerUI.ui",
  "ui/QuestAchievementUI.ui",
  "ui/DialogUI.ui",
  "ui/OperationsAdminUI.ui",
  "ui/OperatorCommandConsoleUI.ui",
];

const TRANSFORM = 'MOD.Core.UITransformComponent';
const SPRITE = 'MOD.Core.SpriteGUIRendererComponent';

function effectiveRectSize(builder, entity) {
  const rootPath = entity.path.split('/').slice(0, 3).join('/');
  function localSize(path) {
    const t = builder.getComponent(path, TRANSFORM);
    if (!t) return [NaN, NaN];
    if (path === rootPath) return [t.RectSize.x, t.RectSize.y];
    const parent = localSize(path.slice(0, path.lastIndexOf('/')));
    return ['x', 'y'].map((axis, index) => Math.abs(t.AnchorsMax[axis] - t.AnchorsMin[axis]) > 0.001
      ? parent[index] * (t.AnchorsMax[axis] - t.AnchorsMin[axis]) + t.OffsetMax[axis] - t.OffsetMin[axis]
      : t.RectSize[axis]);
  }
  const size = localSize(entity.path);
  for (let path = entity.path; ; path = path.slice(0, path.lastIndexOf('/'))) {
    const t = builder.getComponent(path, TRANSFORM);
    size[0] *= Math.abs(t?.UIScale?.x ?? 1);
    size[1] *= Math.abs(t?.UIScale?.y ?? 1);
    if (path === rootPath) break;
  }
  return size;
}

function hasDefaultSpriteTint(sprite) {
  const c = sprite?.Color;
  return c && ['r', 'g', 'b'].every(axis => Math.abs(c[axis] - 26 / 255) < 0.0001)
    && Math.abs(c.a - 60 / 255) < 0.0001;
}

// A direct child named "TouchArea" extends a button's real touch area: the engine
// resolves a raycast hit on the child upward to the parent ButtonComponent. Only a
// child that can do exactly that is counted — enabled, fixed-anchor, a fully
// transparent sprite with RaycastTarget, no input component of its own, and a rect
// that contains the button's center. Returns its effective size or null.
const INPUT_COMPONENTS = ['MOD.Core.ButtonComponent', 'MOD.Core.TextInputComponent',
  'MOD.Core.SliderComponent', 'MOD.Core.ScrollLayoutGroupComponent', 'MOD.Core.UITouchReceiveComponent'];
function touchAreaSize(builder, entity) {
  const childPath = entity.path + '/TouchArea';
  const child = builder.find(childPath);
  if (!child || child.jsonString.enable === false) return null;
  const components = child.jsonString['@components'] || [];
  if (components.some(c => INPUT_COMPONENTS.includes(c['@type']))) return null;
  const sprite = components.find(c => c['@type'] === SPRITE);
  if (!sprite || sprite.Enable === false || sprite.RaycastTarget !== true || (sprite.Color?.a ?? 1) > 0.01) return null;
  const t = components.find(c => c['@type'] === TRANSFORM);
  if (!t || ['x', 'y'].some(axis => Math.abs(t.AnchorsMax[axis] - t.AnchorsMin[axis]) > 0.001
    || Math.abs(t.AnchorsMin[axis] - 0.5) > 0.001
    || Math.abs(t.anchoredPosition[axis] + (0.5 - t.Pivot[axis]) * t.RectSize[axis]) > t.RectSize[axis] / 2)) return null;
  return effectiveRectSize(builder, { path: childPath });
}

function siblingRect(builder, entity) {
  const t = builder.getComponent(entity.path, TRANSFORM);
  const parentPath = entity.path.slice(0, entity.path.lastIndexOf('/'));
  const p = builder.getComponent(parentPath, TRANSFORM);
  if (!t || !p) return null;
  const result = {};
  for (const axis of ['x', 'y']) {
    const parentSize = p.RectSize[axis], min = t.AnchorsMin[axis], max = t.AnchorsMax[axis];
    const pivot = t.Pivot[axis], scale = Math.abs(t.UIScale?.[axis] ?? 1);
    const stretched = Math.abs(max - min) > 0.001;
    const size = stretched ? parentSize * (max - min) + t.OffsetMax[axis] - t.OffsetMin[axis] : t.RectSize[axis];
    const origin = stretched
      ? parentSize * (min - p.Pivot[axis]) + t.OffsetMin[axis] + pivot * size
      : parentSize * (min - p.Pivot[axis]) + t.anchoredPosition[axis];
    result[axis] = [origin - pivot * size * scale, origin + (1 - pivot) * size * scale];
  }
  return result;
}

function auditDismissControl(builder, entity, entities = builder.listEntities()) {
  const failures = [];
  const sprite = builder.getComponent(entity.path, SPRITE);
  // Retired/S-popup CloseButton targets have no rendered chrome; generic touch
  // checks still inspect their authored rectangles elsewhere in this audit.
  if (entity.enable === false || sprite?.Enable === false) return failures;
  // A labeled footer/home action is not square icon chrome. Keep its minimum
  // touch contract; only the icon-specific maximum and child-icon rules differ.
  if (isLabeledDismissAction(builder, entity, entities)) {
    if (effectiveRectSize(builder, entity).some(size => !Number.isFinite(size) || size < 88 - 0.0001)) failures.push('CLOSE_HIT_TARGET');
    return failures;
  }
  // Compact S-popup X (16_UI_Implementation_Spec: small icons keep their size, a transparent TouchArea child
  // extends input): the 88..96 hit contract is measured on the validated TouchArea, never on a look-alike.
  const buttonSize = effectiveRectSize(builder, entity);
  const hitArea = touchAreaSize(builder, entity);
  const hitSize = buttonSize.map((size, axis) => hitArea && Number.isFinite(hitArea[axis]) ? Math.max(size, hitArea[axis]) : size);
  if (hitSize.some(size => !Number.isFinite(size) || size < 88 - 0.0001 || size > 96 + 0.0001)) failures.push('CLOSE_HIT_TARGET');
  if (!sprite || (sprite.Color?.a ?? 1) < 0.99) failures.push('CLOSE_PARENT_NOT_OPAQUE');
  const icons = entities.filter(row => row.path.startsWith(entity.path + '/')
    && row.path.slice(entity.path.length + 1).indexOf('/') < 0
    && ['Icon', 'ThemeIcon', 'BackArrow', 'ThemeCloseIcon'].includes(row.name) && row.enable !== false
    && [SPRITE, 'MOD.Core.PolygonGUIRendererComponent'].some(type => {
      const renderer = builder.getComponent(row.path, type);
      return renderer && renderer.Enable !== false && (renderer.Color?.a ?? 1) > 0.01;
    }));
  if (icons.length !== 1) failures.push('CLOSE_VISIBLE_ICON_COUNT');
  for (const icon of icons) {
    // Current M X includes transparent margins in its 88x88 image. L uses the
    // authored compact arrow/theme icon; hidden legacy Icon children do not count.
    const size = effectiveRectSize(builder, icon);
    // ThemeCloseIcon is the compact close glyph: icon-close at 60% of the visible button (blue_sky_polish
    // closeSize*.6, e.g. 33.6 on a 56 X). Only a TouchArea-backed compact X may use it.
    const valid = icon.name === 'Icon' ? size.every(value => Math.abs(value - 88) < 0.0001)
      : icon.name === 'ThemeCloseIcon' ? hitArea !== null && size.every((value, axis) => Math.abs(value - buttonSize[axis] * 0.6) < 0.01)
      : size.every(value => value >= 40 - 0.0001 && value <= 56 + 0.0001);
    if (!valid) failures.push('CLOSE_ICON_SIZE');
  }
  const parentPath = entity.path.slice(0, entity.path.lastIndexOf('/'));
  const rect = siblingRect(builder, entity);
  const order = builder.find(entity.path).jsonString.displayOrder ?? 0;
  for (const sibling of entities) {
    if (sibling.path === entity.path || sibling.enable === false
      || sibling.path.slice(0, sibling.path.lastIndexOf('/')) !== parentPath) continue;
    const s = builder.getComponent(sibling.path, SPRITE);
    if (!s || s.Enable === false || ((s.Color?.a ?? 1) <= 0.01 && !s.RaycastTarget)) continue;
    const other = siblingRect(builder, sibling);
    if (rect && other && rect.x[0] < other.x[1] && rect.x[1] > other.x[0]
      && rect.y[0] < other.y[1] && rect.y[1] > other.y[0]
      && (builder.find(sibling.path).jsonString.displayOrder ?? 0) >= order) {
      failures.push('CLOSE_Z_ORDER:' + sibling.path);
    }
  }
  return failures;
}

function isLabeledDismissAction(builder, entity, entities) {
  const text = builder.getComponent(entity.path, 'MOD.Core.TextGUIRendererComponent');
  const value = String(text?.Text ?? '').trim();
  const size = effectiveRectSize(builder, entity);
  return text?.Enable !== false && (text?.FontColor?.a ?? 1) > 0.01
    && (text?.FontSize ?? 0) >= 18 && [...value].length > 1
    && size[0] >= size[1] * 1.5
    && !entities.some(row => row.path.startsWith(entity.path + '/')
      && ['Icon', 'ThemeIcon', 'BackArrow'].includes(row.name) && row.enable !== false);
}

function isDismissBackdrop(builder, entity) {
  // Dimmers intentionally retain translucency while their Button handles outside
  // dismissal. A name alone is insufficient: require full parent coverage and
  // a real input surface without a rendered label.
  const catalog = fs.readFileSync(path.join(__dirname, '../../RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua'), 'utf8');
  const registered = [...catalog.matchAll(/\bdim\s*=\s*"([^"]+)"/g)].some(m=>m[1].split('|').includes(entity.path));
  const segment = /^DismissOutside(?:Left|Right|Top|Bottom)$/.test(entity.name) && registered;
  // A popup root registered as its own dim (engraving scroll picker/chaos choice) is a backdrop
  // too. Flagging it as a translucent button once pushed it to opaque button artwork.
  if (!segment && !registered && !/Dim$|^(Backdrop|Shade|Dimmer|PopupBack)$/.test(entity.name)) return false;
  const sprite = builder.getComponent(entity.path, SPRITE);
  const text = builder.getComponent(entity.path, 'MOD.Core.TextGUIRendererComponent');
  if (!sprite || sprite.Enable === false || sprite.RaycastTarget !== true
    || (text?.Enable !== false && String(text?.Text ?? '').trim() !== '' && (text?.FontColor?.a ?? 1) > 0.01)) return false;
  if (segment) {
    const owner = entity.path.slice(0,entity.path.lastIndexOf('/'));
    return ['Left','Right','Top','Bottom'].every(side=>builder.hasComponent(owner+'/DismissOutside'+side,'MOD.Core.ButtonComponent'));
  }
  const rect = siblingRect(builder, entity);
  const parent = builder.getComponent(entity.path.slice(0, entity.path.lastIndexOf('/')), TRANSFORM);
  return rect && parent && ['x', 'y'].every(axis => parent.RectSize[axis] >= 88
    && rect[axis][0] <= -parent.Pivot[axis] * parent.RectSize[axis] + 0.0001
    && rect[axis][1] >= (1 - parent.Pivot[axis]) * parent.RectSize[axis] - 0.0001);
}
const responsivePackageFiles = new Set([
  "ui/LiveOpsEventBoardUI.ui",
  "ui/GMMessageBannerUI.ui",
  "ui/QuestAchievementUI.ui",
  "ui/DialogUI.ui",
  "ui/OperationsAdminUI.ui",
  "ui/OperatorCommandConsoleUI.ui",
  "ui/MailboxUI.ui",
]);
const longTextPaths = new Set([
  "/ui/LiveOpsEventBoardUI/ScreenRoot/SafeArea/Window/Detail/BodyText",
  "/ui/GMMessageBannerUI/BannerRoot/SafeArea/Frame/MessageText",
  "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window/Detail/DescriptionText",
  "/ui/DialogUI/ScreenRoot/SafeArea/DialogPanel/BodyText",
  "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/Content/Editor/BodyText",
  "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/ConfirmPopup/Message",
  "/ui/OperatorCommandConsoleUI/ScreenRoot/SafeArea/Window/ResultText",
  "/ui/MailboxUI/ScreenRoot/SafeArea/Window/DetailPanel/DetailText",
]);
function auditFiles(selectedFiles = files) {
const failures = [], warnings = [], facts = [];
for (const file of selectedFiles) {
  const builder = UIBuilder.load(file);
  const entities = builder.listEntities();
  let buttons = 0;
  let smallText = 0;
  let suspiciousAlpha = 0;
  let safeAreaCount = 0;
  let longTextReady = 0;
  for (const entity of entities) {
    // The builder's kind also reflects its original model. Decorative art may keep
    // a UIButton origin after its ButtonComponent is removed; only actual buttons count.
    if (builder.hasComponent(entity.path, 'MOD.Core.ButtonComponent')) {
      buttons += 1;
      const hitArea = touchAreaSize(builder, entity);
      const touchSize = effectiveRectSize(builder, entity).map((size, axis) =>
        hitArea && Number.isFinite(hitArea[axis]) ? Math.max(size, hitArea[axis]) : size);
      if (!isDismissBackdrop(builder, entity) && touchSize.some(size => !Number.isFinite(size) || size < 88 - 0.0001)) {
        failures.push(`${file}:TOUCH_TARGET:${entity.path}:${touchSize.join("x")}`);
      }
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      const alpha = sprite?.Color?.a;
      if (sprite?.Enable !== false && alpha > 0.01 && alpha < 0.99 && !isDismissBackdrop(builder, entity)) {
        suspiciousAlpha += 1;
        failures.push(`${file}:TRANSLUCENT_BUTTON:${entity.path}:${alpha}`);
      }
    }
    if (entity.kind === "SPR" && !["Dim", "Backdrop", "Shade", "LoadingOverlay", "SubmittingOverlay"].includes(entity.name)) {
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      const alpha = sprite?.Color?.a;
      if (hasDefaultSpriteTint(sprite)) {
        suspiciousAlpha += 1;
        failures.push(`${file}:DEFAULT_TINT_ALPHA:${entity.path}:${alpha}`);
      }
    }
    const textRenderer = builder.getComponent(entity.path, "MOD.Core.TextGUIRendererComponent")
      || builder.getComponent(entity.path, "MOD.Core.TextComponent");
    const textValue = textRenderer?.Text || "";
    const fontSize = textRenderer?.FontSize;
    if (longTextPaths.has(entity.path)) {
      if (textRenderer?.BestFit !== true || (textRenderer?.MinSize ?? 0) < 18
          || ![1, 2].includes(textRenderer?.Overflow)) {
        failures.push(`${file}:LONG_TEXT_CONTRACT:${entity.path}`);
      } else {
        longTextReady += 1;
      }
    }
    if (textValue !== "" && fontSize != null && fontSize < 24) {
      smallText += 1;
      if (!/(Badge|TypeText|Node|Edge|Arrow|Debug|Counter)/.test(entity.path)) {
        warnings.push(`${file}:SMALL_TEXT:${entity.path}:${fontSize}`);
      }
    }

    if (entity.name === "CloseButton") {
      for (const failure of auditDismissControl(builder, entity, entities)) {
        failures.push(`${file}:${failure}:${entity.path}`);
      }
    }

    if (entity.name === "Title" && /\/ScreenRoot\/Window\/Title$/.test(entity.path)) {
      const displayOrder = builder.find(entity.path)?.jsonString?.displayOrder ?? 0;
      if (displayOrder < 800) warnings.push(`${file}:HEADER_Z_ORDER:${entity.path}:${displayOrder}`);
    }

    if (entity.name === "OpenButton") {
      failures.push(`${file}:LEGACY_OPEN_BUTTON_PRESENT:${entity.path}`);
    }

    if (entity.name === "SafeArea") {
      safeAreaCount += 1;
      const transform = builder.getComponent(entity.path, "MOD.Core.UITransformComponent");
      if (transform?.AnchorsMin?.x !== 0 || transform?.AnchorsMin?.y !== 0
          || transform?.AnchorsMax?.x !== 1 || transform?.AnchorsMax?.y !== 1) {
        failures.push(`${file}:SAFE_AREA_NOT_STRETCHED:${entity.path}`);
      }
    }
  }
  if (responsivePackageFiles.has(file) && safeAreaCount === 0) failures.push(`${file}:SAFE_AREA_MISSING`);
  const rootName = file.split("/").pop().replace(".ui", "");
  const root = builder.getComponent(`/ui/${rootName}`, "MOD.Core.CanvasGroupComponent");
  if (root?.GroupAlpha !== 1) failures.push(`${file}:ROOT_ALPHA:${root?.GroupAlpha}`);
  const group = builder.getComponent(`/ui/${rootName}`, "MOD.Core.UIGroupComponent");
  facts.push({ file, entities: entities.length, buttons, smallText, suspiciousAlpha, safeAreaCount, longTextReady, groupOrder: group?.GroupOrder });
}

// Maker normalizes the numeric ranks on import. Validate the ordering relation,
// including screens outside the selected layout set, not historical rank literals.
failures.push(...auditOverlayOrder(collectOverlayGroups()));
return {
  ok: failures.length === 0,
  referenceLandscape: [1920, 1080],
  referenceMobileLandscape: [960, 540],
  safeAreaStrategy: "stretch anchors + 88 reference-unit minimum touch target after authored ancestor scaling",
  longTextStrategy: "BestFit + MinSize >= 18 + wrap/ellipsis overflow",
  facts,
  failures,
  warningCount: warnings.length,
  warningSamples: warnings.slice(0, 40),
};
}

if (require.main === module) {
  const result = auditFiles();
  console.log(JSON.stringify(result, null, 2));
  process.exitCode = result.ok ? 0 : 1;
}
module.exports = { SYSTEM_TOP_OVERLAYS, auditFiles, auditDismissControl, siblingRect, effectiveRectSize, touchAreaSize, hasDefaultSpriteTint, auditOverlayOrder, collectOverlayGroups, isLabeledDismissAction, isDismissBackdrop };
