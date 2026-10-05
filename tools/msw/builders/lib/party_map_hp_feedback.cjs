"use strict";

function applyPartyMapHpFeedback(b) {
  for (let index = 1; index <= 3; index++) {
    const bar = `ScreenRoot/PlayerPartyRoot/Member${index}/HPBar`;
    const fill = b.getComponent(`${bar}/Fill`, "MOD.Core.SpriteGUIRendererComponent");
    const rect = b.getComponent(`${bar}/Fill`, "MOD.Core.UITransformComponent");
    if (!fill || !rect) continue;
    const back = `${bar}/Img_BackValue`;
    if (!b.find(back)) {
      b.sprite(back, {
        anchor: "middle-left", pivot: [0, 0.5],
        pos: [rect.anchoredPosition.x, rect.anchoredPosition.y],
        rect_size: [rect.RectSize.x, rect.RectSize.y],
        image_ruid: fill.ImageRUID.DataId, sprite_type: 3,
        color: {r: 1, g: 0.64, b: 0.22, a: 1}, raycast: false, enable: false,
      });
      b.patchComponent(back, "MOD.Core.SpriteGUIRendererComponent", {FillMethod: 0, FillOrigin: 0});
    }
    b.patch(back, {display_order: 0});
    b.patch(`${bar}/Fill`, {display_order: 1});
    b.patch(`${bar}/Text`, {display_order: 2});
  }
  return b;
}

module.exports = {applyPartyMapHpFeedback};
