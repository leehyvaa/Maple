"use strict";

// Restores the translucent film on modal backdrops that skin passes repainted with
// opaque blue-soft button/panel artwork. The rule itself lives in the project write
// policy (lib/ui_modal_film_policy.cjs), so every later builder write keeps it; this
// script only re-saves the affected screens. Pass --check to report without writing.
const path = require("node:path");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { inspect } = require("./lib/ui_modal_film_policy.cjs");

const root = path.resolve(__dirname, "../../..");
const targets = ["ExpeditionMaintenanceUI", "FacilityManagementUI", "MagicEngravingUI", "OperationsAdminUI"];
const check = process.argv.includes("--check");

let pending = 0;
for (const name of targets) {
  const file = path.join(root, "ui", name + ".ui");
  const builder = UIBuilder.read(file);
  const changes = inspect(builder);
  pending += changes.length;
  for (const item of changes) console.log(`${check ? "OPAQUE" : "FILM"} ${item.path} a=${item.film.a}`);
  if (!check && changes.length > 0) builder.write(file);
}
if (check && pending > 0) process.exitCode = 1;
console.log(`modal dim films: ${pending} ${check ? "opaque backdrop(s) found" : "restored"}`);
