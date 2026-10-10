"use strict";

// Host validation only. Maker snippets are listed, never executed by this runner.
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const root = path.resolve(__dirname, "../../..");
const review = require("../lib/incremental_review.cjs");

function parseArgs(args) {
  const options = { suite: null, list: false, file: null, caseName: null, state: null, reportOnly: false };
  const seen = new Set();
  for (let i = 0; i < args.length; i++) {
    const flag = args[i];
    if (seen.has(flag)) throw new Error("Duplicate argument: " + flag);
    seen.add(flag);
    if (flag === "--list") options.list = true;
    else if (flag === "--report-only") options.reportOnly = true;
    else if (flag === "--help") options.help = true;
    else {
      const key = { "--suite": "suite", "--file": "file", "--case": "caseName", "--state": "state", "--lua-deps": "luaDeps" }[flag];
      if (!key || !args[i + 1] || args[i + 1].startsWith("--")) throw new Error("Invalid argument: " + flag);
      options[key] = args[++i];
    }
  }
  if (options.file && seen.has("--suite")) throw new Error("--file and --suite are mutually exclusive");
  if (options.caseName && !options.file) throw new Error("--case requires --file");
  if (options.state && !options.file && !options.reportOnly) throw new Error("--state requires --file or --report-only");
  if (options.reportOnly && (!options.state || options.file || options.caseName || options.list || options.luaDeps || seen.has("--suite"))) {
    throw new Error("--report-only accepts only --state");
  }
  return options;
}

function selectedCommand(test, caseName, source, env) {
  const python = test.file.endsWith(".py");
  const unittest = python && /\bunittest\.main\s*\(/.test(source);
  if (caseName && (!unittest || !/^[A-Za-z_]\w*\.test_\w+$/.test(caseName))) {
    throw new Error("CASE_SELECTION_UNSUPPORTED: " + test.file);
  }
  if (caseName && /\bunittest\.main\s*\([^)]*\bargv\s*=/.test(source)) {
    throw new Error("CASE_SELECTION_OVERRIDDEN_ARGV: " + test.file);
  }
  return { command: python ? (env.PYTHON || "python") : process.execPath,
    argv: python ? ["-B", test.file, ...(caseName ? [caseName] : []), ...(unittest ? ["-f", "-v"] : [])]
      : (test.file.endsWith(".test.cjs") ? ["--test", test.file] : [test.file]), unittest };
}

function selectedPythonCaseSource(source, caseName) {
  if (!caseName) return source;
  const method = caseName.split(".").at(-1);
  const escaped = method.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const lines = source.split(/\r?\n/);
  const start = lines.findIndex(line => new RegExp("^([ \\t]+)def\\s+" + escaped + "\\s*\\(").test(line));
  if (start < 0) return source;
  const indent = lines[start].match(/^([ \t]*)/)[1];
  let end = lines.length;
  for (let i = start + 1; i < lines.length; i++) {
    if (lines[i].startsWith(indent) && new RegExp("^" + indent.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "def\\s+").test(lines[i])) {
      end = i;
      break;
    }
  }
  return lines.slice(start, end).join("\n");
}

function runSelected({ test, options, rootDir, env, spawn, emit }) {
  if (test.priority === "maker") throw new Error("Maker snippets require Maker MCP");
  const state = review.loadState(options.state);
  const id = test.file + (options.caseName ? "::" + options.caseName : "");
  const reused = review.findReusable(state, id, options.caseName ? test.file : null);
  if (reused) {
    const previousEnvironment = reused.attempts?.at(-1)?.contract?.environment;
    const currentEnvironment = { PYTHONPATH: env.PYTHONPATH || "", PYTHONUTF8: env.PYTHONUTF8, platform: process.platform };
    if (previousEnvironment && JSON.stringify(previousEnvironment) !== JSON.stringify(currentEnvironment) ||
        !previousEnvironment && options.luaDeps) throw new Error("EXECUTION_ENVIRONMENT_REVIEW_REQUIRED: " + id);
    return review.reusedResult(reused, id);
  }
  if (!options.caseName && state?.value.checks.some(e => e.checkId.startsWith(test.file + "::") && review.SUCCESSES.has(e.status))) {
    throw new Error("CASE_SELECTION_REQUIRED: file contains previously successful cases");
  }
  const source = fs.readFileSync(path.join(rootDir, test.file), "utf8");
  const command = selectedCommand(test, options.caseName, source, env);
  // These wrappers execute further checks; never start them implicitly in incremental mode.
  // A selected unittest case is inspected in its own method body so an unrelated sibling
  // wrapper cannot force a safe case to replay or require a false nested-check approval.
  const nestedSource = options.caseName && test.file.endsWith(".py")
    ? selectedPythonCaseSource(source, options.caseName) : source;
  if (/\b(?:execFileSync|spawnSync|subprocess\.(?:run|check_call|check_output|Popen))\s*\(/.test(nestedSource)) {
    const approval = state?.value.checks.find(e => e.checkId === id)?.nestedExecutionReview;
    if (!approval?.reason || !Array.isArray(approval.children)) throw new Error("NESTED_EXECUTION_REVIEW_REQUIRED: " + test.file);
    if (approval.children.length) throw new Error("NESTED_CHECKS_MUST_BE_RUN_SEPARATELY: " + test.file);
  }
  const contract = { command: command.command, argv: command.argv,
    environment: { PYTHONPATH: env.PYTHONPATH || "", PYTHONUTF8: env.PYTHONUTF8, platform: process.platform } };
  const result = review.recordCheck({ state, checkId: id, kind: "host-test", root: rootDir,
    files: [test.file], contract, execute: () => {
      const result = spawn(command.command, command.argv, { cwd: rootDir, env, encoding: "utf8", windowsHide: true,
        timeout: 180000, maxBuffer: 16 * 1024 * 1024 });
      const stdout = result.stdout || "", stderr = result.stderr || "";
      if (stdout) emit(stdout); if (stderr) emit(stderr);
      const report = stdout + "\n" + stderr;
      const match = report.match(/Ran (\d+) tests? in /);
      const cases = match ? Number(match[1]) : null;
      const skipped = Number(report.match(/\bskipped=(\d+)/)?.[1] || 0);
      const zeroCases = command.unittest && (cases === null || cases === 0);
      const status = result.status === 0 && !result.error && !zeroCases ? (skipped ? "NOT_RUN" : "PASS_NEW") : "FAIL_OPEN";
      return { status, exitCode: result.status, stdout, stderr,
        error: zeroCases ? "ZERO_OR_UNREPORTED_UNITTEST_CASES" : (result.error?.message || null),
        timeout: result.error?.code === "ETIMEDOUT", signal: result.signal || null,
        executedCases: cases === null ? null : Math.max(0, cases - skipped), skippedCases: skipped,
        executedChecks: [id], spawnedChildren: [{ command: command.command, argv: command.argv }],
        coverage: options.caseName ? "one unittest case" : "selected file only; not a suite or release" };
    } });
  // A failed file can contain successful cases. Keep those verdicts so a repair
  // never silently replays them through a subsequent whole-file invocation.
  if (state && command.unittest && !options.caseName && ["FAIL_OPEN", "NOT_RUN"].includes(result.status)) {
    for (const match of (result.stdout + "\n" + result.stderr).matchAll(/^(test_\w+)\s+\(([^)]+)\)\s+\.\.\.\s+ok\s*$/gm)) {
      const parts = match[2].split(".");
      if (parts.at(-1) === match[1]) parts.pop();
      const selector = parts.at(-1) + "." + match[1];
      const caseId = test.file + "::" + selector;
      if (!state.value.checks.some(e => e.checkId === caseId)) state.value.checks.push({
        checkId: caseId, kind: "host-test", status: "PASS_NEW", executedCases: 1,
        lastExitCode: null, elapsedMs: null,
        previousEvidence: { parent: id, verdict: "ok", parentExitCode: result.exitCode,
          stdoutPath: result.stdoutPath, stderrPath: result.stderrPath },
      });
    }
    review.saveState(state);
  }
  return result;
}

function main(args, dependencies = {}) {
  const options = parseArgs(args);
  const emit = dependencies.emit || (text => process.stdout.write(text));
  if (options.reportOnly) {
    const summary = review.summarizeState(review.loadState(options.state));
    emit(JSON.stringify(summary, null, 2) + "\n");
    return summary;
  }
  const rootDir = dependencies.rootDir || root;
  const catalog = dependencies.catalog || JSON.parse(fs.readFileSync(path.join(rootDir, "tools/msw/tests/test_catalog.json"), "utf8"));
  const spawn = dependencies.spawn || spawnSync;
  const profiles = catalog.profiles || {};
  const suiteNames = [...new Set(["all", "core", ...Object.keys(profiles), ...Object.keys(catalog.groups)])];
  if (options.help || (!options.suite && !options.file && !options.list)) {
    emit("No checks run without an explicit --suite or --file.\n" +
      "Usage: node tools/msw/tests/run_architecture_review.cjs --suite " + suiteNames.join("|") +
      " [--list] [--lua-deps PATH]\nIncremental: --file REGISTERED_PATH [--case Class.test_name] [--state FILE]\nReport: --report-only --state FILE\n" +
      "live: selected live-service protections; core: legacy broad group; all: every registered check.\n");
    return;
  }
  let { suite, list } = options;
  if (!suite && list && !options.file) suite = "all";
  const env = { ...process.env, PYTHONDONTWRITEBYTECODE: "1", PYTHONUTF8: "1" };
  if (options.luaDeps) {
    const deps = path.resolve(rootDir, options.luaDeps);
    if (!fs.statSync(deps).isDirectory()) throw new Error("--lua-deps must name a directory");
    env.PYTHONPATH = [deps, env.PYTHONPATH].filter(Boolean).join(path.delimiter);
  }
  if (suite && !suiteNames.includes(suite)) throw new Error("Unknown suite: " + suite);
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
    if (path.isAbsolute(test.file) || test.file.split(/[\\/]/).includes("..") || test.file.includes("\\")) throw new Error("Invalid test path: " + test.file);
    if (!fs.statSync(path.join(rootDir, test.file)).isFile()) throw new Error("Missing test: " + test.file);
    if (!/\.(py|cjs|lua)$/.test(test.file) || (test.file.endsWith(".lua") !== (test.priority === "maker"))) {
      throw new Error("Invalid execution type: " + test.file);
    }
  }
  // Import-only ports are catalogued explicitly, never executed or counted as tests.
  const supportFiles = new Set();
  for (const file of catalog.supportFiles || []) {
    if (typeof file !== "string" || !file.startsWith("tools/msw/tests/") || !file.endsWith(".py") ||
        file.split(/[\\/]/).includes("..") || file.includes("\\") || seen.has(file) || supportFiles.has(file)) {
      throw new Error("Invalid support file: " + file);
    }
    const absolute = path.join(rootDir, file);
    if (!fs.statSync(absolute).isFile() || /\bunittest\.main\s*\(|["']__main__["']/.test(fs.readFileSync(absolute, "utf8"))) {
      throw new Error("Support file must be import-only: " + file);
    }
    supportFiles.add(file);
  }
  // New files must be classified explicitly; never silently skip a new regression.
  function checkDirectory(directory) {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const absolute = path.join(directory, entry.name);
      if (entry.isDirectory()) { checkDirectory(absolute); continue; }
      if (!entry.isFile() || !/\.(py|cjs|lua)$/.test(entry.name) || absolute === path.join(rootDir, "tools/msw/tests/run_architecture_review.cjs")) continue;
      const file = path.relative(rootDir, absolute).split(path.sep).join("/");
      if (!seen.has(file) && !supportFiles.has(file)) throw new Error("Unclassified test; update test_catalog.json and README.md: " + file);
    }
  }
  checkDirectory(path.join(rootDir, "tools/msw/tests"));
  const profileFiles = profiles[suite]?.files;
  if (profileFiles && (!Array.isArray(profileFiles) || !profileFiles.length ||
      new Set(profileFiles).size !== profileFiles.length || profileFiles.some(file => !seen.has(file)))) {
    throw new Error("Invalid profile: " + suite);
  }
  const selected = catalog.tests.filter(t => options.file ? t.file === options.file : profileFiles ? profileFiles.includes(t.file)
    : suite === "all" || (suite === "core" ? t.priority === "core" : t.group === suite));
  if (options.file && selected.length !== 1) throw new Error("Exactly one registered file required: " + options.file);
  if (!selected.length) throw new Error("Empty suite: " + suite);
  if (list) {
    const result = { suite: options.file ? "selected-file" : suite, tests: selected };
    emit(JSON.stringify(result, null, 2) + "\n");
    return result;
  }
  if (options.file) {
    const result = runSelected({ test: selected[0], options, rootDir, env, spawn, emit });
    const { stdout, stderr, ...summary } = result;
    emit(JSON.stringify({ ...summary, scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE", fullReleaseVerified: false }, null, 2) + "\n");
    return result;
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
    const result = spawn(command, argv, { cwd: rootDir, env, encoding: "utf8", windowsHide: true,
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
  return { ok };
}

module.exports = { main, parseArgs, selectedCommand, runSelected };
if (require.main === module) {
  try {
    const result = main(process.argv.slice(2));
    if (result?.ok === false || result?.status && !review.SUCCESSES.has(result.status)) process.exitCode = 1;
  } catch (error) { console.error(error.message); process.exitCode = 1; }
}
