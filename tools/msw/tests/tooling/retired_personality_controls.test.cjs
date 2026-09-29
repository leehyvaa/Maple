"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { removeRetiredPersonalityControls, RETIRED } = require("../../builders/remove_retired_personality_controls.cjs");
test("retired personality controls are removed without touching promotion choice or other controls", () => {
  const b = UIBuilder.read("ui/CharacterDetailUI.ui");
  for (const p of RETIRED) if (!b.find(p)) b.button(p, "retired", { rect_size: [264, 64] });
  const expected = structuredClone(b.build());
  expected.ContentProto.Entities = expected.ContentProto.Entities.filter(e => !RETIRED.some(p => e.path === "/ui/CharacterDetailUI/" + p));
  removeRetiredPersonalityControls(b);
  assert.deepEqual(b.build(), expected);
  removeRetiredPersonalityControls(b);
  assert.deepEqual(b.build(), expected);
  const source = fs.readFileSync("RootDesk/MyDesk/Character/UI/CharacterDetailUILogic.mlua", "utf8");
  assert.doesNotMatch(source, /PersonalityKeepButton|PersonalityApplyButton|personalityKeep|personalityApply|method void ResolvePersonality/);
  assert.match(source, /PersonalityBadge\.Entity:ConnectEvent/);
  assert.match(source, /HidePersonalityTooltip/);
  const generator = fs.readFileSync("tools/msw/builders/build_character_detail_ui.cjs", "utf8");
  assert.doesNotMatch(generator, /PersonalityKeepButton|PersonalityApplyButton/);
  assert.match(generator, /removeRetiredPersonalityControls\(b\)/);
  const promotion = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  for (const name of ["KeepButton", "ApplyButton"]) {
    assert.ok(promotion.listEntities().some(e => e.path.includes("/PromotionPersonalityPopup/") && e.name === name));
  }
});
