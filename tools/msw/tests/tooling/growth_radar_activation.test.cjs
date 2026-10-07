"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { apply } = require("../../builders/patch_skill_choice_entity_budget.cjs");
test("growth radar entities stay active while the actual draw owns renderer visibility", () => {
  const b = UIBuilder.read("ui/SkillChoiceUI.ui");
  const expected = structuredClone(b.build());
  const authoredCount = b.listEntities().length;
  for (const [name,type] of [['ValueFill','Polygon'],['ValueOutline','Line']]) {
    const p=`/ui/SkillChoiceUI/ScreenRoot/Window/GrowthStats/Radar/${name}`;
    const e=expected.ContentProto.Entities.find(e=>e.path===p);
    e.jsonString.enable=true;
    e.jsonString['@components'].find(c=>c['@type']===`MOD.Core.${type}GUIRendererComponent`).Enable=false;
  }
  apply(b); assert.deepEqual(b.build(),expected);
  apply(b); assert.deepEqual(b.build(),expected);
  assert.equal(b.listEntities().length,authoredCount,'Radar activation must preserve the current tooltip and touch-area entities');
});
