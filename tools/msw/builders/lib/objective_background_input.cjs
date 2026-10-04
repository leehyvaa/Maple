"use strict";

const WINDOW = "/ui/QuestAchievementUI/ScreenRoot/SafeArea/Window";
const BUTTON = "MOD.Core.ButtonComponent";
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";

function applyObjectiveBackgroundInput(builder) {
  if (!builder.listEntities().some(entity => entity.path === WINDOW)) return;
  // The window catches input over the dimmer but has no button state, sound or action.
  if (builder.hasComponent(WINDOW, BUTTON)) builder.removeComponent(WINDOW, BUTTON);
  builder.patchComponent(WINDOW, SPRITE, { RaycastTarget: true });
}

module.exports = { applyObjectiveBackgroundInput, WINDOW };
