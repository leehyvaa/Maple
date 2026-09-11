"use strict";

// Runs actual authored mLua behavior plus the existing security/UI/optimization suites.
// This is host validation, not a replacement for Maker compilation or real play tests.
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname,"../../..");
const args = process.argv.slice(2);
const env = {...process.env, PYTHONDONTWRITEBYTECODE:"1"};
if (args.length) {
  if (args.length !== 2 || args[0] !== "--lua-deps") throw new Error("Usage: node tools/msw/tests/run_architecture_review.cjs [--lua-deps PATH]");
  const deps = path.resolve(root,args[1]);
  if (!fs.statSync(deps).isDirectory()) throw new Error("--lua-deps must name a directory");
  env.PYTHONPATH = [deps,env.PYTHONPATH].filter(Boolean).join(path.delimiter);
}
const python = process.env.PYTHON || "python";
const suites = [
  ["catalog integer boundaries", python, ["tools/msw/tests/catalog_integer_boundary_regression.py"]],
  ["active run integer boundaries", python, ["tools/msw/tests/active_run_integer_boundary_regression.py"]],
  ["gameplay/common", python, ["tools/msw/tests/gameplay_architecture_regression.py"]],
  ["exploration journal", python, ["tools/msw/tests/exploration_journal_regression.py"]],
  ["character loyalty", python, ["tools/msw/tests/character_loyalty_regression.py"]],
  ["persistence", python, ["tools/msw/tests/persistence_architecture_regression.py"]],
  ["server request teardown", python, ["tools/msw/tests/review2_request_lifecycle_regression.py"]],
  ["collapse activity exclusion", python, ["tools/msw/tests/review2_relocation_activity_regression.py"]],
  ["league match integrity", python, ["tools/msw/tests/review2_league_match_integrity.py"]],
  ["league transactions and history", python, ["tools/msw/tests/league_transaction_review.py"]],
  ["champions replay map metadata", python, ["tools/msw/tests/champions_replay_review_regression.py"]],
  ["growth and squad review", python, ["tools/msw/tests/growth_settlement_review_regression.py"]],
  ["combat equipped range", python, ["tools/msw/tests/gameplay_domain_review_combat_range_regression.py"]],
  ["exploration boss health projection", python, ["tools/msw/tests/gameplay_domain_review_exploration_projection_regression.py"]],
  ["UI lifecycle", python, ["tools/msw/tests/ui_architecture_regression.py"]],
  ["UI request ownership", python, ["tools/msw/tests/ui_request_ownership_regression.py"]],
  ["UI entry loading", python, ["tools/msw/tests/ui_entry_loading_regression.py"]],
  ["existing security", python, ["tools/msw/security_hardening_regression.py"]],
  ["existing UI", python, ["tools/msw/ui_review_regression.py"]],
  ["existing optimization", python, ["tools/msw/optimization_regression.py"]],
  ["workspace and loading tools", process.execPath, ["--test","tools/msw/tests/audit_workspace.test.cjs",
    "tools/msw/tests/loading_catalog_generation.test.cjs","tools/msw/tests/loading_artwork_integrity.test.cjs"]],
  ["architecture contracts", process.execPath, ["tools/msw/architecture_contract_regression.cjs"]],
];
const results = [];
for (const [name,command,argv] of suites) {
  console.log(`\n=== ${name} ===`);
  const result = spawnSync(command,argv,{cwd:root,env,encoding:"utf8",windowsHide:true,
    timeout:180000,maxBuffer:16*1024*1024});
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.error) console.error(result.error.message);
  results.push({name,ok:result.status===0 && !result.error,exitCode:result.status});
}
const ok = results.every(result=>result.ok);
console.log(JSON.stringify({ok,scope:"host-only; Maker verification is separate",suites:results},null,2));
process.exitCode = ok ? 0 : 1;
