"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const RETIRED = ["PersonalityKeepButton", "PersonalityApplyButton"]
  .map(name => "ScreenRoot/Window/Right/" + name);
function removeRetiredPersonalityControls(b) {
  for (const target of RETIRED) if (b.find(target)) b.remove(target);
  return b;
}
module.exports = { removeRetiredPersonalityControls, RETIRED };
if (require.main === module) removeRetiredPersonalityControls(UIBuilder.read("ui/CharacterDetailUI.ui")).write("ui/CharacterDetailUI.ui");
