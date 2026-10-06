"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function renameTemplate(builder, parent, source, template, lastIndex) {
  const sourcePath = `${parent}/${source}1`;
  const templatePath = `${parent}/${template}`;
  if (!builder.find(templatePath) && builder.find(sourcePath)) builder.rename(sourcePath, template);
  if (builder.find(templatePath)) builder.patch(templatePath, { enable: false });
  for (let index = 2; index <= lastIndex; index += 1) {
    const path = `${parent}/${source}${index}`;
    if (builder.find(path)) builder.remove(path);
  }
}

function apply(builder) {
  const surface = "SafeArea/NodeScreen/BattlePanel/PlacementBoardRoot/BoardFrame/GridSurface";

  // The grid geometry is authoritative in PlacementCombatGridLogic. Keep one visual/click
  // template and let PlacementCombatPresenterLogic clone Cell1..Cell56 at runtime.
  if (!builder.find(`${surface}/CellTemplate`) && builder.find(`${surface}/Cell1`)) {
    builder.rename(`${surface}/Cell1`, "CellTemplate");
  }
  if (builder.find(`${surface}/CellTemplate`)) builder.patch(`${surface}/CellTemplate`, { enable: false });
  for (let index = 2; index <= 56; index += 1) {
    const path = `${surface}/Cell${index}`;
    if (builder.find(path)) builder.remove(path);
  }

  // Replay labels/bars and the extra actor pools are also fixed-capacity runtime pools.
  // One authored template per shape preserves the exact child/component structure.
  renameTemplate(builder, surface, "PartyHP", "PartyHPTemplate", 5);
  renameTemplate(builder, surface, "MonsterHP", "MonsterHPTemplate", 5);
  renameTemplate(builder, surface, "PartyCue", "PartyCueTemplate", 5);
  renameTemplate(builder, surface, "MonsterCue", "MonsterCueTemplate", 5);

  if (!builder.find(`${surface}/PartyAvatarTemplate`) && builder.find(`${surface}/PartyAvatar4`)) {
    builder.rename(`${surface}/PartyAvatar4`, "PartyAvatarTemplate");
  }
  if (builder.find(`${surface}/PartyAvatarTemplate`)) builder.patch(`${surface}/PartyAvatarTemplate`, { enable: false });
  if (builder.find(`${surface}/PartyAvatar5`)) builder.remove(`${surface}/PartyAvatar5`);

  renameTemplate(builder, surface, "RivalAvatar", "RivalAvatarTemplate", 5);
  if (builder.find(`${surface}/RivalAvatarTemplate`))
    builder.patchComponent(`${surface}/RivalAvatarTemplate`, "MOD.Core.AvatarGUIRendererComponent", { PreserveAvatar: 1 });
  renameTemplate(builder, surface, "EnemySlime", "EnemySlimeTemplate", 5);
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ExpeditionPresentationUI.ui");
  apply(builder);
  builder.write("ui/ExpeditionPresentationUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
