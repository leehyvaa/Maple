"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

const HOME = "ScreenRoot/Window/ContentRoot/HOME";
const LEAGUE = `${HOME}/LeaguePanel`;

function apply(builder) {
  // Twelve standings rows are a fixed-capacity runtime pool. Keep one text-row and one
  // emblem template; HeadquartersLeaguePresenterLogic recreates Row1..Row12 on demand.
  for (const suffix of ["Name", "Played", "Points", "Score"]) {
    const path = `${LEAGUE}/Row1${suffix}`;
    if (builder.find(path)) builder.remove(path);
  }
  if (!builder.find(`${LEAGUE}/RowTemplate`) && builder.find(`${LEAGUE}/Row1`)) {
    builder.rename(`${LEAGUE}/Row1`, "RowTemplate");
  }
  if (!builder.find(`${LEAGUE}/RowEmblemTemplate`) && builder.find(`${LEAGUE}/Row1Emblem`)) {
    builder.rename(`${LEAGUE}/Row1Emblem`, "RowEmblemTemplate");
  }
  for (const template of [`${LEAGUE}/RowTemplate`, `${LEAGUE}/RowEmblemTemplate`]) {
    if (builder.find(template)) builder.patch(template, { enable: false });
  }
  for (let row = 2; row <= 12; row += 1) {
    for (const suffix of ["", "Emblem", "Name", "Played", "Points", "Score"]) {
      const path = `${LEAGUE}/Row${row}${suffix}`;
      if (builder.find(path)) builder.remove(path);
    }
  }

  // HeaderText already carries the complete column caption; these later individual
  // column captions duplicate the same information and are not referenced at runtime.
  for (const name of ["ColumnName", "ColumnPlayed", "ColumnPoints", "ColumnRank", "ColumnScore"]) {
    const path = `${LEAGUE}/${name}`;
    if (builder.find(path)) builder.remove(path);
  }

  // Pure theme-only leaves/dots are safe to drop; button labels, notification badge roots,
  // and all interactive entities remain intact.
  for (const path of [
    `${HOME}/FacilityPanel/ThemeHeader/LeafA`,
    `${HOME}/FacilityPanel/ThemeHeader/LeafB`,
    `${HOME}/FacilityPanel/ThemeHeader/LeafC`,
    `${HOME}/LeagueStartButton/ThemeLeaf`,
    `${HOME}/MailboxButton/NotificationBadge/ThemeDot`,
    `${HOME}/ManagementButton/NotificationBadge/ThemeDot`,
    `${HOME}/ManualButton/NotificationBadge/ThemeDot`,
    "ScreenRoot/Window/HeaderBg/ThemeLeaf",
    "SettingsRoot/Window/ThemeHeader/ThemeLeaf",
    "ScreenRoot/Window/AdminButton/ThemeIcon",
    "ScreenRoot/Window/MiniGameTestButton/ThemeIcon",
    "ScreenRoot/Window/SkillShowcaseButton/ThemeIcon",
    "ScreenRoot/Window/ObjectivesButton/ThemeIcon",
    `${HOME}/LeagueStartButton/ThemeIcon`,
  ]) {
    if (builder.find(path)) builder.remove(path);
  }
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/HeadquartersUI.ui");
  apply(builder);
  builder.write("ui/HeadquartersUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
