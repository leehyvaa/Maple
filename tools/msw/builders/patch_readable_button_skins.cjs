"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const TARGETS = {
  HeadquartersUI: Array.from({ length: 6 }, (_, i) => `ScreenRoot/Window/ContentRoot/REPORT/ListCard/Row${i + 1}`),
  PopupGroup: ["PopupBack/ReceiptCard/Confirm"],
};

function apply(builder, name) {
  const targets = TARGETS[name];
  if (!targets) throw new Error(`Unsupported button-skin owner: ${name}`);
  for (const target of targets) {
    // Keep the authored skin, label, geometry, binding and visibility. Remove only
    // the builder's fallback dark/translucent tint from these ordinary buttons.
    builder.patchComponent(target, "MOD.Core.SpriteGUIRendererComponent", {
      Color: { r: 1, g: 1, b: 1, a: 1 },
    });
  }
  return builder;
}

if (require.main === module) {
  for (const name of Object.keys(TARGETS)) {
    const file = `ui/${name}.ui`;
    apply(UIBuilder.read(file), name).write(file);
  }
}
module.exports = { apply, TARGETS };
