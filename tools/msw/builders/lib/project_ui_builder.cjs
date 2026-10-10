"use strict";

const { workspaceSkill } = require("../../lib/workspace_skill.cjs");
const native = require(workspaceSkill("msw-ui-system/scripts/msw_ui_builder.cjs"));
const { applyPolicy } = require("./ui_nine_slice_policy.cjs");
const { applyProgressPolicy } = require("./ui_progress_policy.cjs");
const { applySolidStripPolicy } = require("./ui_solid_strip_policy.cjs");
const { applyItemGradeFrames } = require("./item_grade_frame_policy.cjs");
const { applyWarehouseDetailLayout } = require("./warehouse_detail_layout.cjs");
const { applyHomeEnergyButton, applyLeagueRechargeButton } = require("./home_energy_button.cjs");
const { applyModalFilmPolicy } = require("./ui_modal_film_policy.cjs");
const { applyObjectiveBackgroundInput } = require("./objective_background_input.cjs");
const { applyObjectiveHeader } = require("./objective_header.cjs");
const { applyScoutConfirmationUI } = require("./scout_confirmation_ui.cjs");
const { ensureScoutSkillOdds } = require("./scout_skill_odds_ui.cjs");
const { applyFacilityUpgradeDialog } = require("./facility_upgrade_dialog_ui.cjs");

class UIBuilder extends native.UIBuilder {
  static load(filepath) {
    const builder = native.UIBuilder.load(filepath);
    Object.setPrototypeOf(builder, UIBuilder.prototype);
    return builder;
  }
  static read(filepath) { return UIBuilder.load(filepath); }
  orderParentsBeforeChildren(identifier) {
    // Moving existing children under a newly appended parent must also order the import records.
    // Maker otherwise creates a placeholder parent before it reaches the authored parent record.
    const root = this.find(identifier);
    if (!root) throw new Error(`UI ordering target not found: ${identifier}`);
    const entries = this.build().ContentProto.Entities;
    const selected = entries.filter(e => e.path === root.path || e.path.startsWith(root.path + "/"));
    const byPath = new Map(selected.map(e => [e.path, e]));
    if (byPath.size !== selected.length) throw new Error(`Duplicate UI paths under ${root.path}`);
    const ordered = [], visited = new Set();
    const visit = entity => {
      if (visited.has(entity.path)) return;
      const parent = byPath.get(entity.path.slice(0, entity.path.lastIndexOf("/")));
      if (parent) visit(parent);
      visited.add(entity.path);
      ordered.push(entity);
    };
    for (const entity of selected) visit(entity);
    let next = 0;
    for (let index = 0; index < entries.length; index++) {
      if (byPath.has(entries[index].path)) entries[index] = ordered[next++];
    }
    return this;
  }
  write(filepath, options) {
    applyScoutConfirmationUI(this);
    ensureScoutSkillOdds(this);
    applyFacilityUpgradeDialog(this);
    applyModalFilmPolicy(this);
    applyPolicy(this);
    applyProgressPolicy(this);
    applySolidStripPolicy(this);
    applyItemGradeFrames(this);
    applyWarehouseDetailLayout(this);
    applyHomeEnergyButton(this);
    applyLeagueRechargeButton(this);
    applyObjectiveBackgroundInput(this);
    applyObjectiveHeader(this);
    return super.write(filepath, options);
  }
}

module.exports = { ...native, UIBuilder };
