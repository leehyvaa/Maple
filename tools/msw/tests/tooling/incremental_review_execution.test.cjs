"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const runner = require("../run_architecture_review.cjs");
const review = require("../../lib/incremental_review.cjs");

function fixture(t, checks = []) {
  const rootDir = fs.mkdtempSync(path.join(os.tmpdir(), "de-incremental-test-"));
  t.after(() => fs.rmSync(rootDir, { recursive: true, force: true }));
  const file = "tools/msw/tests/economy/example.py";
  fs.mkdirSync(path.dirname(path.join(rootDir, file)), { recursive: true });
  fs.writeFileSync(path.join(rootDir, file), "import unittest\nif __name__ == '__main__': unittest.main()\n");
  const statePath = path.join(rootDir, "state.json");
  fs.writeFileSync(statePath, JSON.stringify({ schemaVersion: 1,
    scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE", checks }));
  const catalog = { groups: { economy: "test" }, tests: [{ file, group: "economy", priority: "core" }] };
  const calls = [], emitted = [];
  const dependencies = { rootDir, catalog, emit: s => emitted.push(s), spawn: (...args) => {
    calls.push(args); return { status: 0, stdout: "", stderr: "Ran 1 test in 0.001s\nOK\n" };
  } };
  return { rootDir, file, statePath, catalog, calls, emitted, dependencies,
    args: ["--file", file, "--state", statePath] };
}
const passed = id => ({ checkId: id, status: "PASS_REUSED_HISTORY", previousEvidence: "named historical result" });

test("select one pending file; historical successes start no children", t => {
  const f = fixture(t, [passed("unrelated-a.py"), passed("unrelated-b.py")]);
  const result = runner.main(f.args, f.dependencies);
  assert.equal(result.status, "PASS_NEW");
  assert.equal(f.calls.length, 1);
  assert.deepEqual(f.calls[0][1], ["-B", f.file, "-f", "-v"]);
  const reused = runner.main(f.args, f.dependencies);
  assert.equal(reused.status, "PASS_REUSED");
  assert.equal(f.calls.length, 1);
});

test("failed file reports output and stops; unchanged failure cannot retry", t => {
  const f = fixture(t);
  f.dependencies.spawn = (...args) => { f.calls.push(args); return { status: 1, stdout: "diagnostic", stderr: "Ran 1 test in 0.001s\nFAILED (failures=1)\n" }; };
  const result = runner.main(f.args, f.dependencies);
  assert.equal(result.status, "FAIL_OPEN");
  assert.equal(fs.readFileSync(result.stdoutPath, "utf8"), "diagnostic");
  assert.equal(f.calls.length, 1);
  assert.throws(() => runner.main(f.args, f.dependencies), /UNCHANGED_FAILURE_REQUIRES_REPAIR/);
  assert.equal(f.calls.length, 1);
});

test("partial success is reused only for that case and blocks whole-file replay", t => {
  const f = fixture(t);
  fs.writeFileSync(f.statePath, JSON.stringify({ schemaVersion: 1, scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE",
    checks: [passed(f.file + "::Example.test_old")] }));
  assert.equal(runner.main([...f.args, "--case", "Example.test_old"], f.dependencies).status, "PASS_REUSED_HISTORY");
  assert.equal(f.calls.length, 0);
  assert.throws(() => runner.main(f.args, f.dependencies), /CASE_SELECTION_REQUIRED/);
  assert.equal(runner.main([...f.args, "--case", "Example.test_new"], f.dependencies).status, "PASS_NEW");
  assert.equal(f.calls.length, 1);
});

test("successful cases inside a failed file are retained", t => {
  const f = fixture(t);
  f.dependencies.spawn = () => ({ status: 1, stdout: "", stderr:
    "test_good (__main__.Example.test_good) ... ok\ntest_bad (__main__.Example.test_bad) ... FAIL\nRan 2 tests in 0.01s\nFAILED (failures=1)" });
  runner.main(f.args, f.dependencies);
  const state = review.loadState(f.statePath);
  assert.equal(state.value.checks.find(e => e.checkId.endsWith("::Example.test_good")).status, "PASS_NEW");
  assert.equal(state.value.checks.find(e => e.checkId === f.file).status, "FAIL_OPEN");
});

test("zero cases and skipped selection cannot be a successful file", t => {
  const f = fixture(t);
  f.dependencies.spawn = () => ({ status: 0, stdout: "", stderr: "Ran 0 tests in 0.01s\nOK" });
  assert.equal(runner.main(f.args, f.dependencies).status, "FAIL_OPEN");
  const g = fixture(t);
  g.dependencies.spawn = () => ({ status: 0, stdout: "", stderr: "Ran 1 test in 0.01s\nOK (skipped=1)" });
  assert.equal(runner.main(g.args, g.dependencies).status, "NOT_RUN");
});

test("timeout keeps null exit, signal and native error", t => {
  const f = fixture(t);
  f.dependencies.spawn = () => ({ status: null, signal: "SIGTERM", error: Object.assign(new Error("timeout"), { code: "ETIMEDOUT" }), stderr: "partial", stdout: "" });
  const result = runner.main(f.args, f.dependencies);
  assert.equal(result.status, "FAIL_OPEN");
  assert.equal(result.exitCode, null);
  assert.equal(result.timeout, true);
  assert.equal(result.signal, "SIGTERM");
});

test("report-only never reads catalog or starts a child", t => {
  const f = fixture(t, [passed("a.py"), { checkId: "b.py", status: "PENDING" }]);
  const result = runner.main(["--report-only", "--state", f.statePath], {
    rootDir: path.join(f.rootDir, "does-not-exist"), emit: () => {},
    spawn: () => { throw new Error("must not execute"); }
  });
  assert.equal(result.byStatus.PASS_REUSED_HISTORY, 1);
  assert.equal(result.byStatus.PENDING, 1);
  assert.deepEqual(result.spawnedChildren, []);
  assert.equal(result.fullReleaseVerified, false);
});

test("unknown or conflicting options and targets never fall back to all", t => {
  const f = fixture(t);
  for (const args of [["--unknown"], ["--state", f.statePath], ["--file", f.file, "--suite", "core"],
    ["--case", "X.test_a"], ["--file", f.file, "--file", f.file], ["--file", "missing.py"]]) {
    assert.throws(() => runner.main(args, f.dependencies));
  }
  assert.equal(f.calls.length, 0);
});

test("case selection is refused for scripts without unittest CLI", t => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.rootDir, f.file), "assert True\n");
  assert.throws(() => runner.main([...f.args, "--case", "Example.test_a"], f.dependencies), /CASE_SELECTION_UNSUPPORTED/);
  assert.equal(f.calls.length, 0);
});

test("recorded recheck requires a concrete impact reason", t => {
  const f = fixture(t);
  fs.writeFileSync(f.statePath, JSON.stringify({ schemaVersion: 1, scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE",
    checks: [{ checkId: f.file, status: "NEEDS_RECHECK" }] }));
  assert.throws(() => runner.main(f.args, f.dependencies), /IMPACT_REASON_REQUIRED/);
  assert.equal(f.calls.length, 0);
});

test("nested test wrappers cannot silently replay children", t => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.rootDir, f.file), "import subprocess\nsubprocess.run(['python', 'other.py'])\n");
  assert.throws(() => runner.main(f.args, f.dependencies), /NESTED_EXECUTION_REVIEW_REQUIRED/);
  assert.equal(f.calls.length, 0);
});

test("selected unittest case scopes nested execution review to that method", t => {
  const f = fixture(t);
  fs.writeFileSync(path.join(f.rootDir, f.file), [
    "import subprocess", "import unittest", "class Example(unittest.TestCase):",
    "    def test_safe(self):", "        self.assertTrue(True)",
    "    def test_nested(self):", "        subprocess.run(['python', 'other.py'])",
    "if __name__ == '__main__': unittest.main()", ""
  ].join("\n"));
  const safe = runner.main([...f.args, "--case", "Example.test_safe"], f.dependencies);
  assert.equal(safe.status, "PASS_NEW");
  assert.equal(f.calls.length, 1);
  assert.throws(() => runner.main([...f.args, "--case", "Example.test_nested"], f.dependencies),
    /NESTED_EXECUTION_REVIEW_REQUIRED/);
  assert.equal(f.calls.length, 1);
});

test("tracked input changing during execution cannot be a pass", t => {
  const f = fixture(t);
  f.dependencies.spawn = () => { fs.appendFileSync(path.join(f.rootDir, f.file), "# concurrent edit\n");
    return { status: 0, stdout: "", stderr: "Ran 1 test in 0.01s\nOK" }; };
  const result = runner.main(f.args, f.dependencies);
  assert.equal(result.status, "BLOCKED");
  assert.equal(result.blocker, "CONCURRENT_EDIT");
});

test("success state needs evidence and duplicate IDs are rejected", t => {
  const f = fixture(t, [{ checkId: "no-evidence", status: "PASS_NEW" }]);
  assert.throws(() => review.loadState(f.statePath), /SUCCESS_EVIDENCE_REQUIRED/);
  const g = fixture(t, [passed("same"), passed("same")]);
  assert.throws(() => review.loadState(g.statePath), /INVALID_REVIEW_ENTRY/);
});

test("reused repaired result cites the new success rather than its historical failure", () => {
  const successful = { status: "PASS_NEW", exitCode: 0, stdoutPath: "new-success.log" };
  const result = review.reusedResult({ checkId: "repaired.py", status: "PASS_NEW",
    previousEvidence: { historicalResult: "FAIL" },
    attempts: [{ status: "FAIL_OPEN", exitCode: 1 }, successful] }, "repaired.py");
  assert.deepEqual(result.previousEvidence, successful);
  assert.equal(result.exitCode, null);
  assert.deepEqual(result.executedChecks, []);
});

test("priority2 storage owners and split mail commit guards remain strict", () => {
  const { directDataStorageViolation } = require("../../lib/audit_release_rules.cjs");
  const { personalMailDurabilityViolation } = require("../../lib/personal_mail_durability_contract.cjs");
  assert.equal(directDataStorageViolation("OperatorOperationStorageLogic", "_DataStorageService:GetGlobalDataStorage()"), false);
  assert.equal(directDataStorageViolation("OperatorCommandLogic", "_DataStorageService:GetGlobalDataStorage()"), true);
  const root = path.resolve(__dirname, "../../../..");
  const delivery = fs.readFileSync(path.join(root, "RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua"), "utf8");
  const queue = fs.readFileSync(path.join(root, "RootDesk/MyDesk/Mail/Storage/PersonalMailQueueStorageLogic.mlua"), "utf8");
  assert.equal(personalMailDurabilityViolation(delivery, queue), false);
  assert.equal(personalMailDurabilityViolation(delivery.replace('reason = "PERSONAL_MAIL_INGEST"', 'reason = "BROKEN"'), queue), true);
  assert.equal(personalMailDurabilityViolation(delivery.replace("if frozen.ok then deliveredIds", "if true then deliveredIds"), queue), true);
  assert.equal(personalMailDurabilityViolation(delivery.replace("if not committed.ok then return { ok = false", "if false then return { ok = false"), queue), true);
  assert.equal(personalMailDurabilityViolation(delivery, queue.replaceAll("schemaVersion = 2", "schemaVersion = 0")), true);
});

test("engraving coverage distinguishes invasion rewards and catches equal-count substitutions", () => {
  const { engravingDropCoverageFailures: check } = require("../../lib/engraving_drop_contract.cjs");
  const monsters = [
    { monsterId: "ordinary", monsterKind: "NORMAL" },
    { monsterId: "elite", monsterKind: "ELITE" },
    { monsterId: "invasion", monsterKind: "ELITE", dropTableId: "dt_dimensional_invasion" },
    { monsterId: "boss_dimensional_retired", monsterKind: "BOSS" },
  ];
  const drops = ["ordinary", "elite"].flatMap(monsterId => ["engraving_targeted", "engraving_chaos"]
    .map(entryId => ({ monsterId, entryId })));
  drops.push({ monsterId: "elite", entryId: "engraving_refine" });
  assert.deepEqual(check(monsters, drops), []);
  assert(check(monsters, [...drops, { monsterId: "invasion", entryId: "engraving_chaos" }]).some(x => x.startsWith("ENGRAVING_DROP_UNEXPECTED:")));
  const corrupt = drops.map(row => row.monsterId === "ordinary" && row.entryId === "engraving_targeted"
    ? { ...row, monsterId: "elite" } : row);
  assert(check(monsters, corrupt).includes("ENGRAVING_DROP_MISSING:engraving_targeted:ordinary"));
  assert(check(monsters, corrupt).includes("ENGRAVING_DROP_DUPLICATE:engraving_targeted:elite"));
});
