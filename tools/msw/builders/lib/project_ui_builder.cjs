"use strict";

const native = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { applyPolicy } = require("./ui_nine_slice_policy.cjs");
const { applyProgressPolicy } = require("./ui_progress_policy.cjs");
const { applySolidStripPolicy } = require("./ui_solid_strip_policy.cjs");
const { applyItemGradeFrames } = require("./item_grade_frame_policy.cjs");
const { applyWarehouseDetailLayout } = require("./warehouse_detail_layout.cjs");
const { applyHomeEnergyButton, applyLeagueRechargeButton } = require("./home_energy_button.cjs");
const { applyModalFilmPolicy } = require("./ui_modal_film_policy.cjs");

class UIBuilder extends native.UIBuilder {
  static load(filepath) {
    const builder = native.UIBuilder.load(filepath);
    Object.setPrototypeOf(builder, UIBuilder.prototype);
    return builder;
  }
  static read(filepath) { return UIBuilder.load(filepath); }
  write(filepath, options) {
    applyModalFilmPolicy(this);
    applyPolicy(this);
    applyProgressPolicy(this);
    applySolidStripPolicy(this);
    applyItemGradeFrames(this);
    applyWarehouseDetailLayout(this);
    applyHomeEnergyButton(this);
    applyLeagueRechargeButton(this);
    return super.write(filepath, options);
  }
}

module.exports = { ...native, UIBuilder };
