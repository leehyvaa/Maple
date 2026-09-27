"use strict";
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const CARDS = "ScreenRoot/Window/Gallery/Cards";
function removeRetiredCards(builder) {
  // Render retains this disabled container; actual rows are owned by RosterGrid.
  // Keep Footer: the instructor presenter still owns its page controls.
  for (let index = 1; index <= 8; index++) {
    const path = `${CARDS}/Card${index}`;
    if (builder.find(path)) builder.remove(path);
  }
  return builder;
}
function removeRetiredInstructorCards(builder) {
  for (let index = 1; index <= 6; index++) {
    const path = `ScreenRoot/Window/Gallery/Instructors/Card${index}`;
    if (builder.find(path)) builder.remove(path);
  }
  return builder;
}
module.exports = { removeRetiredCards, removeRetiredInstructorCards, CARDS };
if (require.main === module) {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  removeRetiredCards(b);
  removeRetiredInstructorCards(b).write("ui/ExpeditionMaintenanceUI.ui");
}
