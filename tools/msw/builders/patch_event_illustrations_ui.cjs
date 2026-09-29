"use strict";
const path = require("node:path");
const fs = require("node:fs");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const root = path.resolve(__dirname, "../../..");

function patchEventIllustrationsUi() {
  const file = path.join(root, "ui/ManualExplorationUI.ui");
  const b = UIBuilder.read(file);
  const window = "ScreenRoot/EventRoot/Window";
  const art = JSON.parse(fs.readFileSync(path.join(root, "GameCatalog/assets/events/prompts.json"), "utf8"));
  const first = art.find(row => row.id === "evt_abandoned_cart");
  if (!/^[a-f0-9]{32}$/.test(first?.ruid || "")) throw new Error("Event illustration is not registered");
  b.sprite(`${window}/Illustration`, { pos: [-300, 25], rect_size: [480, 320],
    image_ruid: first.ruid, sprite_type: 0, color: "#FFFFFF", alpha: 1, raycast: false, enable: false });
  b.patch(`${window}/Illustration`, { display_order: 8 });
  b.patch(`${window}/EventLog`, { anchor: "middle-center", pivot: [0.5, 0.5], pos: [280, 15], rect_size: [560, 490] });
  b.patchComponent(`${window}/EventLog`, "MOD.Core.TextGUIRendererComponent", {
    HorizontalAlignment: 1, VerticalAlignment: 256, BestFit: true, MinSize: 22, MaxSize: 26
  });
  b.write(file, { bind: { mlua: path.join(root, "RootDesk/MyDesk/Exploration/UI/ManualExplorationEventPresentationSupportLogic.mlua"),
    props: { EventIllustration: `${window}/Illustration` } } });
}
if (require.main === module) patchEventIllustrationsUi();
module.exports = { patchEventIllustrationsUi };
