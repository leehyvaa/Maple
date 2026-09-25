"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function apply(builder) {
  const window = "ScreenRoot/SafeArea/Window";
  const grid = `${window}/PageHost/GridPage`;

  if (!builder.find(`${grid}/RowTemplate`) && builder.find(`${grid}/Row1`)) {
    builder.rename(`${grid}/Row1`, "RowTemplate");
  }
  if (builder.find(`${grid}/RowTemplate`)) builder.patch(`${grid}/RowTemplate`, { enable: false });
  for (let row = 2; row <= 5; row += 1) {
    const path = `${grid}/Row${row}`;
    if (builder.find(path)) builder.remove(path);
  }

  // Workspace selection is painted directly on the nav button. These old underlines are
  // not read by runtime code and duplicate the button selection state.
  for (const name of ["NavAccounts", "NavCases", "NavEvents", "NavMail", "NavAudit", "NavTools"]) {
    const path = `${window}/${name}/Selected`;
    if (builder.find(path)) builder.remove(path);
  }

  // Both surfaces are explicitly disabled on workspace entry; keep the real shell/panels only.
  for (const path of [`${window}/OpsCanvas`, `${window}/LargeScreenSurface`]) {
    if (builder.find(path)) builder.remove(path);
  }
  for (const suffix of ["BackArrow", "Icon", "ThemeIcon"]) {
    const path = `${window}/CloseButton/${suffix}`;
    if (builder.find(path)) builder.remove(path);
  }
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/OperationsAdminUI.ui");
  apply(builder);
  builder.write("ui/OperationsAdminUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
