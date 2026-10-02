"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const select = require("../../lib/audit_release_select.cjs");
const review = require("../../lib/incremental_review.cjs");

function rootFixture(t, checks = []) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), "de-release-select-"));
  t.after(() => fs.rmSync(root, { recursive: true, force: true }));
  fs.mkdirSync(path.join(root, "RootDesk/MyDesk/Test"), { recursive: true });
  fs.mkdirSync(path.join(root, "tools/msw"), { recursive: true });
  const state = path.join(root, "state.json");
  fs.writeFileSync(state, JSON.stringify({
    schemaVersion: 1, scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE", checks,
  }));
  return { root, state };
}

test("selected role audit uses source literals and preserves aliases across constructor keys", t => {
  const f = rootFixture(t);
  fs.writeFileSync(path.join(f.root, "RootDesk/MyDesk/Test/AppearancePresetPolicyLogic.mlua"),
    "@Logic\nscript AppearancePresetPolicyLogic extends Logic\nend\n");
  const source = path.join(f.root, "RootDesk/MyDesk/Test/ManualExplorationUILogic.mlua");
  const subject = "AppearancePresetPolicyLogic->ManualExplorationUILogic";
  fs.writeFileSync(source, `@Logic
script ManualExplorationUILogic extends Logic
  method void Begin()
    local owner = self
    local options = {owner = nil}
    _AppearancePresetPolicyLogic:Install("(", owner)
  end
end`);
  let result = select.evaluateStatic(f.root, "ROLE_DEPENDENCY", subject);
  assert.equal(result.edgePresent, true);
  assert.equal(result.violates, true);
  fs.writeFileSync(source, `@Logic
script ManualExplorationUILogic extends Logic
  method void Begin()
    local owner = {}
    owner, options.value = self, nil
    owner = _AppearancePresetPolicyLogic:Replace(owner)
  end
end`);
  result = select.evaluateStatic(f.root, "ROLE_DEPENDENCY", subject);
  assert.equal(result.edgePresent, true);
  assert.equal(result.violates, true);
  fs.writeFileSync(source, `@Logic
script ManualExplorationUILogic extends Logic
  method void Begin()
    local presenter = ""
    _AppearancePresetPolicyLogic:Install({})
    presenter:Install(self)
  end
end`);
  result = select.evaluateStatic(f.root, "ROLE_DEPENDENCY", subject);
  assert.equal(result.edgePresent, false);
  assert.equal(result.violates, false);
});

test("selected tuning fingerprints scanner helper and dynamic source membership", t => {
  for (const mutation of ["none", "source", "add", "delete", "helper", "retainedHelper", "roles"]) {
    const f = rootFixture(t);
    const source = path.join(f.root, "RootDesk/MyDesk/Test/Example.mlua");
    const helper = path.join(f.root, "tools/msw/lib/codec_algorithm_numbers.cjs");
    const retainedHelper = path.join(f.root, "tools/msw/lib/retained_number_patterns.cjs");
    const roles = path.join(f.root, "tools/msw/class_roles.csv");
    fs.mkdirSync(path.dirname(helper), { recursive: true });
    fs.mkdirSync(path.join(f.root, "tools/msw/inventory"), { recursive: true });
    fs.writeFileSync(source, "source before");
    fs.writeFileSync(helper, "helper before");
    fs.writeFileSync(retainedHelper, "retained before");
    fs.writeFileSync(roles, "className,role,owner,note\n");
    fs.writeFileSync(path.join(f.root, "tools/msw/inventory/hardcode_inventory.cjs"), "scanner");
    fs.writeFileSync(path.join(f.root, "tools/msw/audit_baseline.json"), JSON.stringify({ tuningNumberCandidatesExFixture: 143 }));
    let calls = 0;
    const result = select.main(["--check", "TUNING_CANDIDATE_REGRESSION", "--subject", "<global>", "--state", f.state], {
      rootDir: f.root,
      spawn: (_command, argv) => {
        calls++;
        assert.deepEqual(argv, [path.join(f.root, "tools/msw/inventory/hardcode_inventory.cjs"), "--summary"]);
        if (mutation === "source") fs.writeFileSync(source, "source changed");
        if (mutation === "add") fs.writeFileSync(path.join(f.root, "RootDesk/MyDesk/Test/Added.mlua"), "new source");
        if (mutation === "delete") fs.unlinkSync(source);
        if (mutation === "helper") fs.writeFileSync(helper, "helper changed");
        if (mutation === "retainedHelper") fs.writeFileSync(retainedHelper, "retained changed");
        if (mutation === "roles") fs.writeFileSync(roles, "className,role,owner,note\nExample,UI,x,y\n");
        return { status: 0, stdout: JSON.stringify({ summary: { tuningNumberCandidates: 0 } }), stderr: "" };
      },
    });
    assert.equal(calls, 1);
    assert.equal(result.status, mutation === "none" ? "PASS_NEW" : "BLOCKED", mutation);
    if (mutation !== "none") assert.equal(result.blocker, "CONCURRENT_EDIT", mutation);
  }
});

test("list-checks is metadata only and keeps the two exact policy exclusions", () => {
  const result = select.main(["--list-checks"], { rootDir: "Z:/path-that-must-not-be-read" });
  assert.deepEqual(result.executedChecks, []);
  assert.deepEqual(result.spawnedChildren, []);
  assert.equal(result.checks.find(row => row.rule === "METHOD_LINE_BUDGET").excludedByPolicy, true);
  assert.equal(result.checks.find(row => row.rule === "CLASS_LINE_BUDGET").excludedByPolicy, true);
  assert.equal(result.checks.find(row => row.rule === "CLASS_METHOD_BUDGET").excludedByPolicy, false);
});

test("selected Priority1 fingerprints UI source structure helper and input membership", t => {
  for (const mutation of ["none", "ui", "source", "helper", "add"]) {
    const f = rootFixture(t);
    fs.mkdirSync(path.join(f.root, "ui"));
    fs.mkdirSync(path.join(f.root, "tools/msw/lib"));
    const source = path.join(f.root, "RootDesk/MyDesk/Test/Example.mlua");
    const ui = path.join(f.root, "ui/Example.ui");
    const helper = path.join(f.root, "tools/msw/lib/ui_structure_review.cjs");
    fs.writeFileSync(source, "source");
    // Opaque input bytes only: this test never parses or authors a game UI.
    fs.writeFileSync(ui, "opaque UI fingerprint fixture");
    fs.writeFileSync(helper, "helper");
    fs.writeFileSync(path.join(f.root, "tools/msw/audit_priority1_adoption.cjs"), "audit");
    let calls = 0;
    const result = select.main(["--check", "PRIORITY1_ADOPTION_AUDIT_FAILED", "--subject", "<global>", "--state", f.state], {
      rootDir: f.root,
      spawn: (_command, argv) => {
        calls++;
        assert.equal(argv[1], "--skip-integration");
        if (mutation === "ui") fs.writeFileSync(ui, "changed");
        if (mutation === "source") fs.writeFileSync(source, "changed");
        if (mutation === "helper") fs.writeFileSync(helper, "changed");
        if (mutation === "add") fs.writeFileSync(path.join(f.root, "RootDesk/MyDesk/Test/New.mlua"), "new");
        return { status: 0, stdout: "{}", stderr: "" };
      },
    });
    assert.equal(calls, 1);
    assert.equal(result.status, mutation === "none" ? "PASS_NEW" : "BLOCKED", mutation);
    if (mutation !== "none") assert.equal(result.blocker, "CONCURRENT_EDIT");
  }
});

test("one CODE_TEXT_LITERAL subject reads only that class verdict", t => {
  const f = rootFixture(t);
  const source = path.join(f.root, "RootDesk/MyDesk/Test/ExampleLogic.mlua");
  fs.writeFileSync(source, [
    "script ExampleLogic", "", "\tmethod void Run()", "\t\tlocal x = \"한글\"", "\tend", "", "end", "",
  ].join("\n"));
  const args = ["--check","CODE_TEXT_LITERAL","--subject","ExampleLogic","--state",f.state];
  const first = select.main(args, { rootDir: f.root, spawn: () => { throw new Error("no child"); } });
  assert.equal(first.status, "FAIL_OPEN");
  const state = review.loadState(f.state);
  assert.equal(state.value.checks.find(row => row.checkId.includes("CODE_TEXT_LITERAL")).attempts.length, 1);
  assert.throws(() => select.main(args, { rootDir: f.root }), /UNCHANGED_FAILURE_REQUIRES_REPAIR/);
  fs.writeFileSync(source, fs.readFileSync(source, "utf8").replace('local x = "한글"', 'local x = "locale.key"'));
  const fixed = select.main(args, { rootDir: f.root });
  assert.equal(fixed.status, "PASS_NEW");
  assert.equal(fixed.spawnedChildren.length, 0);
});

test("line-budget policy skip starts no child and does not evaluate a subject", t => {
  const f = rootFixture(t);
  let calls = 0;
  const result = select.main([
    "--check","METHOD_LINE_BUDGET","--subject","Anything:Method","--state",f.state,
  ], { rootDir: f.root, spawn: () => { calls += 1; } });
  assert.equal(result.status, "SKIP_POLICY");
  assert.equal(calls, 0);
  assert.deepEqual(result.executedChecks, []);
});

test("selected gate with nested process is blocked before dispatch without explicit review", t => {
  const rule = "COMBAT_REGRESSION_FAILED";
  const id = select.checkId(rule, "<global>");
  const f = rootFixture(t, [{
    checkId: id, kind: "release-audit-incremental", status: "PENDING",
    previousEvidence: { historicalResult: "FAIL" },
  }]);
  const script = path.join(f.root, "tools/msw/combat_regression.cjs");
  fs.writeFileSync(script, 'const {execFileSync}=require("node:child_process"); execFileSync("node",["child.cjs"]);\n');
  let calls = 0;
  const result = select.main([
    "--check",rule,"--subject","<global>","--state",f.state,
  ], { rootDir: f.root, spawn: () => { calls += 1; return { status: 0 }; } });
  assert.equal(result.status, "BLOCKED");
  assert.equal(result.blocker, "NESTED_EXECUTION_REVIEW_REQUIRED");
  assert.equal(calls, 0);
  assert.deepEqual(result.spawnedChildren, []);
});

test("context fingerprint participates in unchanged-failure fence", t => {
  const f = rootFixture(t);
  const input = path.join(f.root, "input.txt"), context = path.join(f.root, "context.txt");
  fs.writeFileSync(input, "same"); fs.writeFileSync(context, "one");
  const state = review.loadState(f.state);
  const contract = { command: "fixture", argv: [], environment: {} };
  const fingerprint = () => fs.readFileSync(context, "utf8");
  const execute = () => ({ status: "FAIL_OPEN", exitCode: 1, stdout: "", stderr: "",
    executedChecks: ["fixture"], spawnedChildren: [] });
  review.recordCheck({ state, checkId: "fixture", kind: "tool", root: f.root,
    files: ["input.txt"], contract, contextFingerprint: fingerprint, execute });
  assert.throws(() => review.recordCheck({ state, checkId: "fixture", kind: "tool", root: f.root,
    files: ["input.txt"], contract, contextFingerprint: fingerprint, execute }),
    /UNCHANGED_FAILURE_REQUIRES_REPAIR/);
  fs.writeFileSync(context, "two");
  const retried = review.recordCheck({ state, checkId: "fixture", kind: "tool", root: f.root,
    files: ["input.txt"], contract, contextFingerprint: fingerprint, execute });
  assert.equal(retried.status, "FAIL_OPEN");
});

test("explicit resume reopens one blocked selected subject and records its exact result", t => {
  const rule = "CODE_TEXT_LITERAL";
  const subject = "ExampleLogic";
  const id = select.checkId(rule, subject);
  const f = rootFixture(t, [{
    checkId: id, kind: "release-audit-incremental", status: "BLOCKED",
    previousEvidence: { blocker: "TOOL_SECURITY_STATUS_UNDETERMINED" },
    blocker: "TOOL_SECURITY_STATUS_UNDETERMINED",
  }]);
  fs.writeFileSync(path.join(f.root, "RootDesk/MyDesk/Test/ExampleLogic.mlua"), [
    "script ExampleLogic", "", "\tmethod void Run()", "\t\tlocal x = \"locale.key\"", "\tend", "", "end", "",
  ].join("\n"));
  assert.throws(() => select.main([
    "--check",rule,"--subject",subject,"--state",f.state,
  ], { rootDir: f.root }), /CHECK_NOT_RUNNABLE/);
  const result = select.main([
    "--check",rule,"--subject",subject,"--state",f.state,"--resume-blocked",
  ], { rootDir: f.root });
  assert.equal(result.status, "PASS_NEW");
  const state = review.loadState(f.state);
  const entry = state.value.checks.find(row => row.checkId === id);
  assert.equal(entry.status, "PASS_NEW");
  assert.equal(entry.blocker, null);
  assert.match(entry.impactReason, /Explicit retry/);
  assert.equal(entry.attempts.length, 1);
});
