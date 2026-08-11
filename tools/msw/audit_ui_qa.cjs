const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const files = [
  "ui/ExpeditionPresentationUI.ui",
  "ui/AutoExplorationUI.ui",
  "ui/SeasonPassUI.ui",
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

const failures = [];
const warnings = [];
const facts = [];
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
for (const file of files) {
  const builder = UIBuilder.load(file);
  const entities = builder.listEntities();
  let buttons = 0;
  let smallText = 0;
  let suspiciousAlpha = 0;
  let safeAreaCount = 0;
  let longTextReady = 0;
  for (const entity of entities) {
    if (entity.kind === "BTN") {
      buttons += 1;
      if (entity.size[0] < 88 || entity.size[1] < 88) {
        failures.push(`${file}:TOUCH_TARGET:${entity.path}:${entity.size.join("x")}`);
      }
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      const alpha = sprite?.Color?.a;
      if (alpha > 0.01 && alpha < 0.99) {
        suspiciousAlpha += 1;
        failures.push(`${file}:TRANSLUCENT_BUTTON:${entity.path}:${alpha}`);
      }
    }
    if (entity.kind === "SPR" && !["Dim", "Backdrop", "Shade", "LoadingOverlay", "SubmittingOverlay"].includes(entity.name)) {
      const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      const alpha = sprite?.Color?.a;
      if (alpha != null && Math.abs(alpha - 0.235294119) < 0.02) {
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
      const buttonJson = builder.find(entity.path)?.jsonString;
      const buttonSprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
      const iconPath = `${entity.path}/Icon`;
      const icon = entities.find((candidate) => candidate.path === iconPath);
      const iconJson = icon ? builder.find(icon.path)?.jsonString : null;
      if (entity.size[0] < 88 || entity.size[0] > 96 || entity.size[1] < 88 || entity.size[1] > 96) {
        failures.push(`${file}:CLOSE_HIT_TARGET:${entity.path}:${entity.size.join("x")}`);
      }
      if ((buttonSprite?.Color?.a ?? 1) > 0.01) {
        failures.push(`${file}:CLOSE_PARENT_VISIBLE:${entity.path}:${buttonSprite?.Color?.a}`);
      }
      if (!icon || icon.size[0] < 40 || icon.size[0] > 56 || icon.size[1] < 40 || icon.size[1] > 56) {
        failures.push(`${file}:CLOSE_ICON_SIZE:${iconPath}:${icon ? icon.size.join("x") : "missing"}`);
      }
      if ((buttonJson?.displayOrder ?? 0) < 900 || (iconJson?.displayOrder ?? 0) <= (buttonJson?.displayOrder ?? 0)) {
        failures.push(`${file}:CLOSE_Z_ORDER:${entity.path}:${buttonJson?.displayOrder ?? 0}/${iconJson?.displayOrder ?? "missing"}`);
      }
    }

    if (entity.name === "Title" && /\/ScreenRoot\/Window\/Title$/.test(entity.path)) {
      const displayOrder = builder.find(entity.path)?.jsonString?.displayOrder ?? 0;
      if (displayOrder < 800) warnings.push(`${file}:HEADER_Z_ORDER:${entity.path}:${displayOrder}`);
    }

    if (entity.name === "OpenButton" && entity.enable) {
      warnings.push(`${file}:DEBUG_OPEN_BUTTON_ENABLED:${entity.path}`);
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
  if (rootName === "PopupGroup" && group?.GroupOrder < 50) failures.push(`${file}:OVERLAY_ORDER:${group?.GroupOrder}`);
  if (rootName === "ToastGroup" && group?.GroupOrder < 60) failures.push(`${file}:OVERLAY_ORDER:${group?.GroupOrder}`);
  facts.push({ file, entities: entities.length, buttons, smallText, suspiciousAlpha, safeAreaCount, longTextReady, groupOrder: group?.GroupOrder });
}

console.log(JSON.stringify({
  ok: failures.length === 0,
  referenceLandscape: [1920, 1080],
  referenceMobileLandscape: [960, 540],
  safeAreaStrategy: "stretch anchors + 88px minimum touch target",
  longTextStrategy: "BestFit + MinSize >= 18 + wrap/ellipsis overflow",
  facts,
  failures,
  warningCount: warnings.length,
  warningSamples: warnings.slice(0, 40),
}, null, 2));
process.exitCode = failures.length === 0 ? 0 : 1;
