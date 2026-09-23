"use strict";

// Legacy command kept for old operator scripts. The live dungeon canonical and
// generate_content_datasets.cjs own these outputs; this entry point never writes.
const { runContentGenerator } = require("./generate_content_datasets.cjs");

function checkHiddenBossData(argv = []) {
  if (argv.length > 0 && (argv.length !== 1 || argv[0] !== "--check")) {
    throw new Error("LEGACY_BUILDER_READ_ONLY: use generate_content_datasets.cjs for dry-run, staging, or publish");
  }
  return runContentGenerator(["--check"]);
}

if (require.main === module) checkHiddenBossData(process.argv.slice(2));
module.exports = { checkHiddenBossData };
