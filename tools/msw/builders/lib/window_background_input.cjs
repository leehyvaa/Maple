"use strict";

const WINDOWS = [
  "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window",
  "/ui/ExpeditionProfileUI/ScreenRoot/Window",
  "/ui/MailboxUI/ScreenRoot/SafeArea/Window",
  "/ui/LiveOpsEventBoardUI/ScreenRoot/SafeArea/Window",
];
const BUTTON = "MOD.Core.ButtonComponent";
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";

function applyWindowBackgroundInput(builder) {
  const paths = new Set(builder.listEntities().map(entity => entity.path));
  for (const window of WINDOWS) {
    if (!paths.has(window)) continue;
    // The window catches input over the dimmer but has no button state, sound or action.
    if (builder.hasComponent(window, BUTTON)) builder.removeComponent(window, BUTTON);
    builder.patchComponent(window, SPRITE, { RaycastTarget: true });
  }
}

module.exports = { applyWindowBackgroundInput, WINDOWS };
