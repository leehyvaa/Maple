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

test("catalogued import ports do not run; unknown or executable helpers still fail discovery", t => {
  const f = fixture(t), helper = "tools/msw/tests/native_port.py";
  fs.writeFileSync(path.join(f.rootDir, helper), "def supply(): return {}\n");
  assert.throws(() => runner.main(["--list"], f.dependencies), /Unclassified test/);
  f.catalog.supportFiles = [helper];
  assert.deepEqual(runner.main(["--list"], f.dependencies).tests, f.catalog.tests);
  assert.equal(f.calls.length, 0);
  f.catalog.supportFiles.push(helper);
  assert.throws(() => runner.main(["--list"], f.dependencies), /Invalid support file/);
  f.catalog.supportFiles = [helper];
  fs.writeFileSync(path.join(f.rootDir, helper), "import unittest\nunittest.main()\n");
  assert.throws(() => runner.main(["--list"], f.dependencies), /import-only/);
  f.catalog.supportFiles = [f.file];
  assert.throws(() => runner.main(["--list"], f.dependencies), /Invalid support file/);
});

test("view bindings preserve explicitly indexed cross-screen UUID references", () => {
  const { renderBindings } = require("../../generate_priority1_view_bindings.cjs");
  const id = "11111111-1111-4111-8111-111111111111";
  const source = `@Logic\nscript HomeUILogic extends Logic\n\tproperty ButtonComponent History = "${id}"\n\tmethod void OnBeginPlay()\n\tend\nend\n`;
  const generated = renderBindings(source, new Map([[id, "/ui/Dispatch/History"]]), "Home", "HomeBinding");
  assert.equal(generated.boundCount, 1);
  assert(generated.binder.includes(`GetEntity("${id}")`));
  assert.match(generated.source, /self\.History = bindings\.History/);
  assert.doesNotMatch(generated.binder, /HomeUILogic|DispatchUILogic|GetEntityByPath/);
});

test("view bindings resolve UUID references without reverse view ownership", () => {
  const { renderBindings } = require("../../generate_priority1_view_bindings.cjs");
  const ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"];
  const source = `@Logic\nscript ExampleUILogic extends Logic\n` +
    `\tproperty Entity Root = "${ids[0]}"\n\tproperty ButtonComponent Start = "${ids[1]}"\n` +
    `\tproperty Entity Foreign = "33333333-3333-4333-8333-333333333333"\n` +
    `\t@ExecSpace("ClientOnly")\n\t\tmethod void OnBeginPlay()\n` +
    `\t\t\t_ExampleBinding:Bind(self)\n\t\tself:WireEvents()\n\tend\nend\n`;
  const entries = new Map(ids.map((id, i) => [id, `/ui/Example/Item${i}`]));
  const generated = renderBindings(source, entries, "Example", "ExampleBinding");
  assert.equal(generated.boundCount, 2);
  assert.match(generated.binder, /method table Resolve\(\)/);
  assert.doesNotMatch(generated.binder, /ExampleUILogic|\bview\.|Bind\(/);
  assert.match(generated.binder, /if isvalid\(e\) and e\.ButtonComponent ~= nil then bindings\.Start = e\.ButtonComponent else ok = false end/);
  assert.match(generated.binder, /BINDINGS_INCOMPLETE/);
  assert.match(generated.binder, /return bindings/);
  for (const property of ["Root", "Start"]) {
    assert(generated.source.includes(`if bindings.${property} ~= nil then self.${property} = bindings.${property} end`));
  }
  assert.doesNotMatch(generated.source, /:Bind\(self\)|bindings\.Foreign/);
  assert.match(generated.source, /self:WireEvents\(\)/);
  assert.deepEqual(renderBindings(generated.source, entries, "Example", "ExampleBinding"), generated);
  assert.throws(() => renderBindings(source, new Map(), "Example", "ExampleBinding"), /no UUID-backed bindings/);
  assert.throws(() => renderBindings(source.replace("OnBeginPlay", "NotLifecycle"), entries, "Example", "ExampleBinding"), /missing OnBeginPlay/);
});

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
  assert.equal(directDataStorageViolation("SharedStorageBatchLogic", "_DataStorageService:GetGlobalDataStorage()"), false);
  assert.equal(directDataStorageViolation("SharedStorageBatchUILogic", "_DataStorageService:GetGlobalDataStorage()"), true);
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

test("dismiss audit validates current chrome and same-parent occlusion without global order assumptions", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { auditDismissControl: check } = require("../../audit_ui_qa.cjs");
  const S = 'MOD.Core.SpriteGUIRendererComponent';
  const b = new UIBuilder('DismissFixture');
  b.empty('Window', { rect_size: [800, 600] });
  b.panel('Window/Background', { anchor: 'stretch', alpha: 1 });
  b.button('Window/CloseButton', '', { rect_size: [88, 88], pos: [0, 0], bg_color: '#2B3650' });
  b.patch('Window/Background', { display_order: 1 });
  b.patch('Window/CloseButton', { display_order: 2 });
  b.sprite('Window/CloseButton/Icon', { rect_size: [88, 88], color: '#FFFFFF', alpha: 1 });
  b.patch('Window/CloseButton/Icon', { display_order: 0 });
  const verdict = () => check(b, b.listEntities().find(e => e.name === 'CloseButton'));
  assert.deepEqual(verdict(), []); // child 0, parent 2: unrelated order scopes
  b.patch('Window/CloseButton/Icon', { rect_size: [48, 48] });
  assert(verdict().includes('CLOSE_ICON_SIZE'));
  b.patch('Window/CloseButton/Icon', { rect_size: [88, 88], enable: false });
  assert(verdict().includes('CLOSE_VISIBLE_ICON_COUNT'));
  b.sprite('Window/CloseButton/ThemeIcon', { rect_size: [52, 52], color: '#FFFFFF', alpha: 1 });
  assert.deepEqual(verdict(), []);
  b.patch('Window/CloseButton/Icon', { enable: true });
  assert(verdict().includes('CLOSE_VISIBLE_ICON_COUNT'));
  b.patch('Window/CloseButton/Icon', { enable: false });
  b.patchComponent('Window/CloseButton', S, { Color: { r: 1, g: 1, b: 1, a: 0.5 } });
  assert(verdict().includes('CLOSE_PARENT_NOT_OPAQUE'));
  b.patchComponent('Window/CloseButton', S, { Color: { r: 1, g: 1, b: 1, a: 1 } });
  b.patch('Window/Background', { display_order: 3 });
  assert(verdict().some(x => x.startsWith('CLOSE_Z_ORDER:')));
  b.patch('Window/Background', { anchor: 'middle-center', rect_size: [88, 88], pos: [300, 0] });
  assert.deepEqual(verdict(), []); // later nonoverlapping sibling is harmless
  b.patch('Window/CloseButton', { rect_size: [80, 88] });
  assert(verdict().includes('CLOSE_HIT_TARGET'));
  b.patch('Window/CloseButton', { enable: false });
  assert.deepEqual(verdict(), []); // retired chrome, not a blanket touch exemption
});

test("touch audit resolves stretch and ancestor scaling and distinguishes the default tint", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { effectiveRectSize: size, hasDefaultSpriteTint: tint } = require("../../audit_ui_qa.cjs");
  const b = new UIBuilder('TouchFixture');
  const T = 'MOD.Core.UITransformComponent';
  b.empty('Window', { rect_size: [176, 176] });
  b.button('Window/Button', '', { rect_size: [44, 44] });
  const target = () => b.listEntities().find(e => e.name === 'Button');
  b.patchComponent('Window', T, { UIScale: { x: 2, y: 2, z: 1 } });
  assert.deepEqual(size(b, target()), [88, 88]);
  b.patchComponent('Window', T, { UIScale: { x: 0.5, y: 0.5, z: 1 } });
  b.patch('Window/Button', { rect_size: [88, 88] });
  assert.deepEqual(size(b, target()), [44, 44]);
  b.patchComponent('Window/Button', T, { UIScale: { x: 2, y: 2, z: 1 } });
  assert.deepEqual(size(b, target()), [88, 88]);
  b.patch('Window/Button', { anchor: 'stretch' });
  b.patchComponent('Window/Button', T, {
    OffsetMin: { x: 44, y: 44 }, OffsetMax: { x: -44, y: -44 }, RectSize: { x: 1, y: 1 },
    UIScale: { x: 2, y: 2, z: 1 },
  });
  assert.deepEqual(size(b, target()), [88, 88]); // stale cached RectSize cannot defeat stretch
  assert(tint({ Color: { r: 26 / 255, g: 26 / 255, b: 26 / 255, a: 60 / 255 } }));
  assert(!tint({ Color: { r: 1, g: 1, b: 1, a: 0.25 } })); // deliberate white leaf art
  assert(!tint({ Color: { r: 26 / 255, g: 26 / 255, b: 26 / 255, a: 1 } }));
});

test("manual journal and help touch targets preserve scroll area and adjacent controls", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
  const { patchJournalTouchTargets } = require("../../builders/patch_exploration_journal_ui.cjs");
  const { patchHelpButton } = require("../../builders/patch_help_button_positions.cjs");
  const repo=path.resolve(__dirname,"../../../..");
  const b=UIBuilder.read(path.join(repo,"ui/ManualExplorationUI.ui"));
  const prefix='/ui/ManualExplorationUI/ScreenRoot/Window';
  const allowed=new Set(['Journal/Latest','Journal/Rows','Journal/RowTemplate','RuleCodexButton'].map(p=>prefix+'/'+p));
  const before=new Map(b.listEntities().map(e=>[e.path,structuredClone(b.find(e.path))]));
  patchJournalTouchTargets(b); patchHelpButton(b,'ManualExplorationUI');
  for(const e of b.listEntities()) {
    assert.equal(b.getId(e.path),before.get(e.path).id);
    if(!allowed.has(e.path)) assert.deepEqual(b.find(e.path),before.get(e.path));
  }
  const latest=b.listEntities().find(e=>e.path===prefix+'/Journal/Latest');
  const help=b.listEntities().find(e=>e.path===prefix+'/RuleCodexButton');
  const abandon=b.listEntities().find(e=>e.path===prefix+'/AbandonButton');
  const rows=b.listEntities().find(e=>e.path===prefix+'/Journal/Rows');
  for(const e of [latest,help]) assert(effectiveRectSize(b,e).every(v=>v>=88-0.0001));
  const latestRect=siblingRect(b,latest),rowsRect=siblingRect(b,rows);
  assert(latestRect.x[0]-rowsRect.x[1]>=16);
  assert(siblingRect(b,help).x[0]-siblingRect(b,abandon).x[1]>=16-0.0001);
  const grid=b.getComponent(rows.path,'MOD.Core.GridViewComponent');
  assert.equal(grid.CellSize.x,b.getComponent(prefix+'/Journal/RowTemplate','MOD.Core.UITransformComponent').RectSize.x);
  assert(grid.CellSize.x<rows.size[0] && grid.CellSize.x>400);
  const once=b.build();
  patchJournalTouchTargets(b); patchHelpButton(b,'ManualExplorationUI');
  assert.deepEqual(b.build(),once);
});

test("shop and market authored dismiss chrome stays above the header without other mutations", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { auditDismissControl } = require("../../audit_ui_qa.cjs");
  const { patchHeaderDismissOrder } = require("../../builders/patch_shop_market_layout_v2.cjs");
  const repo = path.resolve(__dirname, "../../../..");
  for (const name of ['ShopUI', 'TransferMarketUI']) {
    const b = UIBuilder.read(path.join(repo, 'ui', name + '.ui'));
    const parent = '/ui/' + name + '/ScreenRoot/Window';
    const controls = [parent + '/CloseButton', parent + '/DismissHomeButton'];
    const before = new Map(b.listEntities().map(e => [e.path, structuredClone(b.find(e.path))]));
    patchHeaderDismissOrder(b);
    assert.equal(b.listEntities().length, before.size);
    for (const e of b.listEntities()) {
      const expected = before.get(e.path), actual = structuredClone(b.find(e.path));
      if (controls.includes(e.path)) actual.jsonString.displayOrder = expected.jsonString.displayOrder;
      assert.deepEqual(actual, expected);
    }
    const close = b.listEntities().find(e => e.path === controls[0]);
    assert.deepEqual(auditDismissControl(b, close), []);
    assert(b.find(controls[0]).jsonString.displayOrder > b.find(parent + '/HeaderBar').jsonString.displayOrder);
    assert(b.find(controls[1]).jsonString.displayOrder > b.find(controls[0]).jsonString.displayOrder);
    const once = b.build();
    patchHeaderDismissOrder(b);
    assert.deepEqual(b.build(), once);
    b.patch(parent + '/HeaderBar', { display_order: b.find(controls[0]).jsonString.displayOrder + 1 });
    assert(auditDismissControl(b, close).some(x => x.startsWith('CLOSE_Z_ORDER:')));
    patchHeaderDismissOrder(b);
    assert.deepEqual(auditDismissControl(b, close), []);
  }
});

test("transaction touch targets preserve text scroll content and nonoverlapping payment rows", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { effectiveRectSize, siblingRect } = require("../../audit_ui_qa.cjs");
  const { patchTransactionTouchTargets } = require("../../builders/patch_shop_market_layout_v2.cjs");
  const repo = path.resolve(__dirname, "../../../..");
  for (const name of ['ShopUI', 'TransferMarketUI']) {
    const b = UIBuilder.read(path.join(repo, 'ui', name + '.ui'));
    const before = new Map(b.listEntities().map(e => [e.path, structuredClone(b.find(e.path))]));
    patchTransactionTouchTargets(b, name);
    assert.equal(before.size, b.listEntities().length);
    for (const e of b.listEntities()) {
      const old = before.get(e.path), actual = structuredClone(b.find(e.path));
      // Layout is the only mutable component; text, IDs, visibility and transaction ports remain exact.
      actual.jsonString['@components'] = actual.jsonString['@components'].map(c => c['@type'] === 'MOD.Core.UITransformComponent'
        ? old.jsonString['@components'].find(o => o['@type'] === c['@type']) : c);
      assert.deepEqual(actual, old);
    }
    const row = p => b.listEntities().find(e => e.path.endsWith('/' + p));
    const rect = p => siblingRect(b, row(p));
    const gap = (above, below) => rect(above).y[0] - rect(below).y[1];
    if (name === 'ShopUI') {
      for (const n of ['Minus','Plus']) assert(effectiveRectSize(b,row('QuantityRow/'+n)).every(v=>v>=88));
      assert(gap('Panel/Desc','Panel/QuantityRow')>=16);
      assert(gap('Panel/QuantityRow','Panel/CostRows')>=16);
      assert(gap('Panel/CostRows','Panel/Prompt')>=16);
      assert(gap('Panel/Prompt','Panel/YesButton')>=16);
      assert(rect('Panel/YesButton').x[0]-rect('Panel/NoButton').x[1]>=16);
      assert(rect('Panel/NoButton').y[0]>=-b.getComponent(row('ConfirmPopup/Panel').path,'MOD.Core.UITransformComponent').RectSize.y+16);
    } else {
      for (const n of ['RefreshButton','DetailPanel/BidButton','DetailPanel/BidAmountInput'])
        assert(effectiveRectSize(b,row(n)).every(v=>v>=88));
      for (const pair of [['InfoScroll','BidText'],['BidText','BidButton'],['BidButton','PolicyText']])
        assert(gap('DetailPanel/'+pair[0],'DetailPanel/'+pair[1])>=16);
      assert(rect('DetailPanel/BidButton').x[0]-rect('DetailPanel/BidAmountInput').x[1]>=16);
      assert.deepEqual(b.find(row('InfoScroll/DetailContent').path),before.get(row('InfoScroll/DetailContent').path));
      assert(rect('DetailPanel/PolicyText').y[0]>=-688+16);
    }
    const once = b.build(); patchTransactionTouchTargets(b,name); assert.deepEqual(b.build(),once);
  }
});

test("market retired rows are removed without touching six live slots or pagination", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { removeRetiredMarketRows, MARKET_ROW_COUNT } = require("../../builders/patch_shop_market_layout_v2.cjs");
  const repo = path.resolve(__dirname, "../../../..");
  const b = UIBuilder.read(path.join(repo,'ui/TransferMarketUI.ui'));
  const parent='ScreenRoot/Window/ListPanel/';
  for (const index of [7,8]) if (!b.find(parent+'ListingRow'+index))
    b.button(parent+'ListingRow'+index,'',{rect_size:[1,1],enable:false});
  const before=new Map(b.listEntities().filter(e=>! /\/ListingRow[78](\/|$)/.test(e.path))
    .map(e=>[e.path,structuredClone(b.find(e.path))]));
  removeRetiredMarketRows(b);
  assert.equal(b.listEntities().length,before.size);
  for(const e of b.listEntities()) assert.deepEqual(b.find(e.path),before.get(e.path));
  assert.equal(MARKET_ROW_COUNT,6);
  for(let index=1;index<=MARKET_ROW_COUNT;index++) assert(b.find(parent+'ListingRow'+index));
  assert(!b.find(parent+'ListingRow7') && !b.find(parent+'ListingRow8'));
  const once=b.build();removeRetiredMarketRows(b);assert.deepEqual(b.build(),once);
  const source=fs.readFileSync(path.join(repo,'RootDesk/MyDesk/Market/UI/TransferMarketUILogic.mlua'),'utf8');
  assert(!/\bListingRow[78]\b/.test(source));
  const generator=fs.readFileSync(path.join(repo,'tools/msw/builders/build_transfer_market_ui.cjs'),'utf8');
  assert.equal((generator.match(/i <= MARKET_ROW_COUNT/g)||[]).length,2);
});

test("global overlays preserve relative priority through normalized ranks and new screens", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const { applyOverlayOrder } = require("../../builders/patch_global_overlay_order.cjs");
  const { auditOverlayOrder } = require("../../audit_ui_qa.cjs");
  const builders=['ScreenA','PopupGroup','ToastGroup','NewScreen'].map(name=>new UIBuilder(name));
  const G='MOD.Core.UIGroupComponent';
  const rows=()=>builders.map(b=>{const r=b.listEntities()[0],g=b.getComponent(r.path,G);
    return {name:r.name,groupOrder:g.GroupOrder,groupType:g.GroupType,displayOrder:b.find(r.path).jsonString.displayOrder};});
  builders[3].patch('NewScreen',{display_order:90}).patchComponent('NewScreen',G,{GroupOrder:90});
  const before=builders.map(b=>structuredClone(b.build()));
  assert(auditOverlayOrder(rows()).length>0);
  applyOverlayOrder(builders);assert.deepEqual(auditOverlayOrder(rows()),[]);
  assert.deepEqual(builders[0].build(),before[0]);assert.deepEqual(builders[3].build(),before[3]);
  const once=builders.map(b=>b.build());applyOverlayOrder(builders);
  assert.deepEqual(builders.map(b=>b.build()),once);
  const normalized=rows().map(r=>({...r,groupOrder:['ScreenA','NewScreen','PopupGroup','ToastGroup'].indexOf(r.name),
    displayOrder:['ScreenA','NewScreen','PopupGroup','ToastGroup'].indexOf(r.name)}));
  assert.deepEqual(auditOverlayOrder(normalized),[]);
  const lowToast=normalized.map(r=>r.name==='ToastGroup'?{...r,groupOrder:1}:r);
  assert(auditOverlayOrder(lowToast).some(x=>x.includes('ToastGroup')));
  const lateScreen=normalized.concat({name:'Later',groupType:2,groupOrder:4,displayOrder:4});
  assert(auditOverlayOrder(lateScreen).some(x=>x.includes('Later')));
  assert(auditOverlayOrder(normalized.filter(r=>r.name!=='PopupGroup')).includes('GLOBAL_OVERLAY_MISSING'));
  const invalid=normalized.map(r=>r.name==='ToastGroup'?{...r,displayOrder:NaN}:r);
  assert(auditOverlayOrder(invalid).length>0);
  assert.deepEqual(auditOverlayOrder(normalized.concat({name:'Editor',groupType:3,groupOrder:999,displayOrder:999})),[]);
});

test("shop tabs and clinic actions retain nonoverlapping minimum touch targets", () => {
  const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
  const repo = path.resolve(__dirname, "../../../..");
  const shop = UIBuilder.read(path.join(repo, "ui/ShopUI.ui"));
  for (const name of ["PackageTabButton", "CashTabButton", "SupplyTabButton", "ChargeTabButton"]) {
    const t = shop.getComponent("ScreenRoot/Window/TopBar/" + name, "MOD.Core.UITransformComponent");
    assert(t.RectSize.x >= 88 && t.RectSize.y >= 88);
  }
  const clinic = UIBuilder.read(path.join(repo, "ui/FacilityManagementUI.ui"));
  for (let slot = 1; slot <= 5; slot++) {
    const base = `ScreenRoot/Window/Clinic/Slot${slot}`;
    const parent = clinic.getComponent(base, "MOD.Core.UITransformComponent");
    const buttons = ["Action", "Cancel"].map(name => clinic.getComponent(base + "/" + name, "MOD.Core.UITransformComponent"));
    for (const t of buttons) {
      assert(t.RectSize.x >= 88 && t.RectSize.y >= 88);
      assert(Math.abs(t.anchoredPosition.x) + t.RectSize.x / 2 <= parent.RectSize.x / 2);
      assert(Math.abs(t.anchoredPosition.y) + t.RectSize.y / 2 <= parent.RectSize.y / 2);
    }
    assert(buttons[1].anchoredPosition.x - buttons[0].anchoredPosition.x
      - (buttons[0].RectSize.x + buttons[1].RectSize.x) / 2 >= 16);
  }
  const packageBuilder = fs.readFileSync(path.join(repo, "tools/msw/builders/patch_shop_package_tab.cjs"), "utf8");
  assert(packageBuilder.includes("buildTarget(...TARGETS.find"));
  assert(!packageBuilder.includes("view.PackageTabButton"));
});
