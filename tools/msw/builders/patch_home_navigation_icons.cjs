"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const W = "ScreenRoot/Window";
const H = `${W}/ContentRoot/HOME`;
const S = "MOD.Core.SpriteGUIRendererComponent";
const T = "MOD.Core.TextGUIRendererComponent";
const ICONS = {
  settings: "9f77afb7bf01465aad58e2f554f0f82f",
  mail: "d78f512b28fe41408256606cd3b5b1cf",
  event: "2532d84c76374be680b06a000df602c4",
};

function patchHomeNavigationIcons(file = "ui/HeadquartersUI.ui") {
  const b = UIBuilder.read(file);
  const mail = `${H}/MailboxButton`;
  const tasks = `${W}/ObjectivesButton`;
  // Use the neighbouring footer tile, never an already-replaced mailbox icon, as the skin.
  b.patchComponent(tasks, S, structuredClone(b.getComponent(`${H}/ScoutButton`, S)));
  // Reapply the footer destination even after the legacy layout builder ran.
  b.patch(tasks, { anchor: "center", pivot: [0.5, 0.5], pos: [603, -468], rect_size: [234, 120] });
  b.patchComponent(tasks, S, { ImageRUID: { DataId: "50426b5b1ee44bc5a1c10355b0e9ad03" }, Type: 1 });
  b.patchComponent(tasks, T, { Text: "ui.p2.home.objectives", IsLocalizationKey: true, Enable: true });
  for (const [path, ruid, x] of [
    [`${W}/SettingsButton`, ICONS.settings, -280],
    [mail, ICONS.mail, -380],
    [`${W}/LiveOpsButton`, ICONS.event, -480],
  ]) {
    b.patch(path, { anchor: "top-right", pivot: [0.5, 0.5], pos: [x, -51], rect_size: [88, 88], display_order: 20 });
    // Generated square icons share a centered pivot and transparent silhouette.
    b.patchComponent(path, S, { ImageRUID: { DataId: ruid }, Type: 0, PreserveSprite: 0,
      LocalPosition: { x: 0, y: 0 }, LocalScale: { x: 1, y: 1 },
      OverrideSorting: false,
      Color: { r: 1, g: 1, b: 1, a: 1 }, RaycastTarget: true });
    b.patchComponent(path, T, { Text: "", IsLocalizationKey: false, Enable: false });
  }
  b.write(file, { lint: true, strict: true });
  return ICONS;
}

function patchMissionWindow(file = "ui/QuestAchievementUI.ui") {
  const b = UIBuilder.read(file);
  const path = "ScreenRoot/SafeArea/Window";
  const type = "MOD.Core.UITransformComponent";
  const size = b.getComponent(path, type).RectSize;
  const scale = { x: 1720 / size.x, y: 900 / size.y, z: 1 };
  b.patch(path, { anchor: "center", pivot: [0.5, 0.5], pos: [0, 0] });
  b.patchComponent(path, type, { UIScale: scale, Scale: scale });
  b.patchComponent(path, S, { LocalScale: { x: 1, y: 1 } });
  require("./patch_modal_close_scale.cjs").compensateCloseScale(b, path);
  b.write(file, { lint: true, strict: true });
}

module.exports = { patchHomeNavigationIcons, patchMissionWindow, ICONS };
if (require.main === module) { patchHomeNavigationIcons(); patchMissionWindow(); }
