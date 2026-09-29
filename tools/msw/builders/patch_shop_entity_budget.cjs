"use strict";

const { UIBuilder } = require("./lib/project_ui_builder.cjs");

function apply(builder) {
  // Preserve authored visuals: these shapes carry gameplay cues and grade information.
  // Kept as a compatibility entry point for existing build chains.
  return builder;
}

if (require.main === module) {
  const builder = UIBuilder.read("ui/ShopUI.ui");
  apply(builder);
  builder.write("ui/ShopUI.ui", { lint: true, strict: true, lint_verbose: false });
  process.stdout.write(JSON.stringify({ entities: builder.listEntities().length }) + "\n");
}

module.exports = { apply };
