"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const TRANSFORM = "MOD.Core.UITransformComponent";
const MODALS = ["MailboxUI", "LiveOpsEventBoardUI", "QuestAchievementUI"];
const WINDOW = "ScreenRoot/SafeArea/Window";

function compensateCloseScale(builder, window = WINDOW) {
  const button = `${window}/CloseButton`;
  if (!builder.find(button)) throw new Error(`Missing modal close: ${button}`);
  let ancestor = builder.find(window).path;
  let sx = 1, sy = 1;
  while (builder.find(ancestor)) {
    const transform = builder.getComponent(ancestor, TRANSFORM);
    const scale = transform?.UIScale || { x: 1, y: 1 };
    if (!Number.isFinite(scale.x) || !Number.isFinite(scale.y) || scale.x <= 0 || scale.y <= 0) {
      throw new Error(`Invalid modal ancestor scale: ${ancestor}`);
    }
    sx *= scale.x;
    sy *= scale.y;
    ancestor = ancestor.split("/").slice(0, -1).join("/");
  }
  const inverse = { x: 1 / sx, y: 1 / sy, z: 1 };
  builder.patchComponent(button, TRANSFORM, { UIScale: inverse, Scale: { ...inverse } });
  const icon = `${button}/Icon`;
  if (builder.find(icon)?.jsonString.enable !== false
      && builder.getComponent(icon, "MOD.Core.SpriteGUIRendererComponent")?.Enable !== false
      && builder.getComponent(icon, "MOD.Core.SpriteGUIRendererComponent")) {
    const t = builder.getComponent(icon, TRANSFORM);
    builder.patchComponent(icon, TRANSFORM, { RectSize: { x: 88, y: 88 },
      OffsetMin: {x:t.anchoredPosition.x-88*t.Pivot.x,y:t.anchoredPosition.y-88*t.Pivot.y},
      OffsetMax: {x:t.anchoredPosition.x+88*(1-t.Pivot.x),y:t.anchoredPosition.y+88*(1-t.Pivot.y)} });
  }
  return builder;
}

if (require.main === module) {
  for (const name of MODALS) {
    const file = `ui/${name}.ui`;
    compensateCloseScale(UIBuilder.read(file)).write(file);
  }
}
module.exports = { compensateCloseScale, MODALS, WINDOW };
