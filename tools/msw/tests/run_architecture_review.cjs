"use strict";

// Host validation only. Maker snippets are listed, never executed by this runner.
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../..");
const catalog = require("./test_catalog.json");

function main(args) {
  let suite = "all", list = false;
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" };
  for (let i = 0; i < args.length; i++) {
    if (args[i] === "--list") list = true;
    else if (args[i] === "--suite" && args[i + 1]) suite = args[++i];
    else if (args[i] === "--lua-deps" && args[i + 1]) {
      const deps = path.resolve(root, args[++i]);
      if (!fs.statSync(deps).isDirectory()) throw new Error("--lua-deps must name a directory");
      env.PYTHONPATH = [deps, env.PYTHONPATH].filter(Boolean).join(path.delimiter);
    } else if (args[i] === "--help") {
      console.log("Usage: node tools/msw/tests/run_architecture_review.cjs [--suite all|core|" +
        Object.keys(catalog.groups).join("|") + "] [--list] [--lua-deps PATH]");
      return;
    } else throw new Error("Invalid argument: " + args[i]);
  }
  if (!["all", "core", ...Object.keys(catalog.groups)].includes(suite)) {
    throw new Error("Unknown suite: " + suite);
  }
  const seen = new Set();
  for (const test of catalog.tests) {
    if (seen.has(test.file)) throw new Error("Duplicate catalog entry: " + test.file);
    seen.add(test.file);
    if (!Object.hasOwn(catalog.groups, test.group) || !["core", "feature", "tool", "maker"].includes(test.priority)) {
      throw new Error("Invalid classification: " + test.file);
    }
    if (test.file.startsWith("tools/msw/tests/") &&
        path.posix.dirname(test.file) !== "tools/msw/tests/" + test.group) {
      throw new Error("Test must be in its declared feature folder: " + test.file);
    }
    if (!fs.statSync(path.join(root, test.file)).isFile()) throw new Error("Missing test: " + test.file);
    if (!/\.(py|cjs|lua)$/.test(test.file) || (test.file.endsWith(".lua") !== (test.priority === "maker"))) {
      throw new Error("Invalid execution type: " + test.file);
    }
  }
  // New files must be classified explicitly; never silently skip a new regression.
  function checkDirectory(directory) {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const absolute = path.join(directory, entry.name);
      if (entry.isDirectory()) { checkDirectory(absolute); continue; }
      if (!entry.isFile() || !/\.(py|cjs|lua)$/.test(entry.name) || absolute === __filename) continue;
      const file = path.relative(root, absolute).split(path.sep).join("/");
      if (!seen.has(file)) throw new Error("Unclassified test; update test_catalog.json and README.md: " + file);
    }
  }
  checkDirectory(__dirname);
  const selected = catalog.tests.filter(t => suite === "all" || (suite === "core" ? t.priority === "core" : t.group === suite));
  if (!selected.length) throw new Error("Empty suite: " + suite);
  if (list) {
    console.log(JSON.stringify({ suite, tests: selected }, null, 2));
    return;
  }
  const manual = selected.filter(t => t.priority === "maker");
  const automated = selected.filter(t => t.priority !== "maker");
  if (!automated.length) throw new Error("Maker snippets require Maker MCP; use --list to inspect them.");
  const results = [];
  for (const test of automated) {
    console.log("\n=== " + test.file + " ===");
    const python = test.file.endsWith(".py");
    const command = python ? (process.env.PYTHON || "python") : process.execPath;
    const argv = python ? ["-B", test.file] : (test.file.endsWith(".test.cjs") ? ["--test", test.file] : [test.file]);
    const started = Date.now();
    const result = spawnSync(command, argv, { cwd: root, env, encoding: "utf8", windowsHide: true,
      timeout: 180000, maxBuffer: 16 * 1024 * 1024 });
    if (result.stdout) process.stdout.write(result.stdout);
    if (result.stderr) process.stderr.write(result.stderr);
    if (result.error) console.error(result.error.message);
    results.push({ file: test.file, ok: result.status === 0 && !result.error,
      exitCode: result.status, elapsedMs: Date.now() - started });
  }
  const ok = results.every(r => r.ok);
  console.log(JSON.stringify({ ok, suite, scope: "host-only; Maker verification is separate",
    passed: results.filter(r => r.ok).length, total: results.length,
    makerNotRun: manual.map(t => t.file), suites: results }, null, 2));
  process.exitCode = ok ? 0 : 1;
}

try { main(process.argv.slice(2)); }
catch (error) { console.error(error.message); process.exitCode = 1; }
