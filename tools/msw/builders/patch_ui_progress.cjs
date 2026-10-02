'use strict';
const fs = require('node:fs');
const {UIBuilder} = require('./lib/project_ui_builder.cjs');
const {applyProgressPolicy} = require('./lib/ui_progress_policy.cjs');
const {applyObjectiveProgressBar} = require('./lib/objective_progress_bar.cjs');
for (const name of fs.readdirSync('ui').filter(n => n.endsWith('.ui'))) {
  const file = 'ui/' + name, b = UIBuilder.read(file);
  const changed = applyProgressPolicy(b);
  if (name === 'QuestAchievementUI.ui') applyObjectiveProgressBar(b);
  if (changed.length || name === 'QuestAchievementUI.ui') b.write(file);
}
