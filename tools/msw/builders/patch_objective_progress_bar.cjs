'use strict';
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const {applyObjectiveProgressBar} = require('./lib/objective_progress_bar.cjs');
function patchObjectiveProgressBar() {
  const file = 'ui/QuestAchievementUI.ui';
  applyObjectiveProgressBar(UIBuilder.read(file)).write(file);
}
if (require.main === module) patchObjectiveProgressBar();
module.exports = {patchObjectiveProgressBar};
