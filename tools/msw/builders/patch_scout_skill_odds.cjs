"use strict";
// Authors the scout unique-skill probability link and card (lib/scout_skill_odds_ui.cjs). Idempotent; the project
// UIBuilder write policy restores the same layout if the scout panel is regenerated.
// Usage: node tools/msw/builders/patch_scout_skill_odds.cjs
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { applyScoutSkillOdds } = require("./lib/scout_skill_odds_ui.cjs");

const file = path.join(path.resolve(__dirname, "../../.."), "ui", "FacilityManagementUI" + ".ui");
const b = UIBuilder.read(file);
applyScoutSkillOdds(b);
b.write(file, { lint: true, strict: true });
console.log(JSON.stringify({ output: "ui/FacilityManagementUI", entities: b.listEntities().length }));
