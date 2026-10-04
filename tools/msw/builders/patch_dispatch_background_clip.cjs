"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
function apply(b) {
  const root = "ScreenRoot/Window/Content/DungeonStep/BackgroundClip";
  if (!b.find(root)) b.mask(root, {pos:[-238,0], rect_size:[936,600], alpha:0, enable:false});
  b.patch(root, {pos:[-238,0], rect_size:[936,600], enable:false, display_order:0});
  if (!b.find(root + "/Artwork")) b.sprite(root + "/Artwork", {
    anchor:"stretch", rect_size:[960,600], color:"#FFFFFF", raycast:false
  });
  b.patchComponent(root + "/Artwork", "MOD.Core.SpriteGUIRendererComponent", {
    Type:0, PreserveSprite:1, Color:{r:1,g:1,b:1,a:1}, RaycastTarget:false
  });
  return b;
}
module.exports={apply};
if (require.main === module) apply(UIBuilder.read("ui/ExpeditionDispatchUI.ui")).write("ui/ExpeditionDispatchUI.ui");
