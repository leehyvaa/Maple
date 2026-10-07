"use strict";
// Verify the source audit follows real method delegation and still detects broken contracts.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "../../../..");
const tool = path.join(root, "tools/msw/audit_avatar_motion_contract.cjs");
const fixture = fs.mkdtempSync(path.join(os.tmpdir(), "de-avatar-contract-"));
const effects = "RootDesk/MyDesk/Replay/Presentation/PlacementCombatEffectsPresenterLogic.mlua";
const presenter = "RootDesk/MyDesk/Replay/PlacementCombatPresenterLogic.mlua";
const files = [
  "RootDesk/MyDesk/Shared/Presentation/AvatarMotionPresenterLogic.mlua",
  "RootDesk/MyDesk/Replay/Presentation/ExpeditionReplayCueSupportLogic.mlua",
  effects, presenter,
  "RootDesk/MyDesk/Data/Catalogs/EquipmentVisualData.csv",
  "RootDesk/MyDesk/Data/Catalogs/AvatarVisualData.csv",
];
const original = new Map(files.map(file => [file, fs.readFileSync(path.join(root, file))]));
function resetFixture() {
  for (const [file, bytes] of original) {
    const target = path.join(fixture, file);
    fs.mkdirSync(path.dirname(target), { recursive: true });
    fs.writeFileSync(target, bytes);
  }
}
function run() {
  const child = spawnSync(process.execPath, [tool], {
    cwd: root, env: { ...process.env, MSW_AUDIT_ROOT: fixture }, encoding: "utf8", windowsHide: true,
  });
  assert.ifError(child.error);
  assert.equal(child.stderr, "");
  return { exit: child.status, result: JSON.parse(child.stdout) };
}
function rejects(file, from, to, expectedFailure) {
  resetFixture();
  const text = original.get(file).toString("utf8");
  assert.equal(text.split(from).length - 1, 1, "mutation must affect one actual source site");
  fs.writeFileSync(path.join(fixture, file), text.replace(from, to));
  const outcome = run();
  assert.equal(outcome.exit, 1);
  assert.equal(outcome.result.ok, false);
  assert(outcome.result.failures.some(message => message.includes(expectedFailure)),
    "expected contract failure: " + JSON.stringify(outcome.result.failures));
}
try {
  resetFixture();
  const positive = run();
  assert.equal(positive.exit, 0);
  assert.equal(positive.result.ok, true);
  assert.equal(positive.result.weaponCount, 50);
  rejects(effects, 'self:RequestMotionWithCadence(unitId, record, kind, targetId, skillId, impact, 0)',
    'self:MissingMotionOwner(unitId, record, kind, targetId, skillId, impact, 0)', 'legacy motion entry must delegate');
  rejects(effects, '_AvatarMotionPresenterLogic:PlayBasicAttack(record.entity, shotKind, 0,',
    '_AvatarMotionPresenterLogic:PlayCustomAction(record.entity, shotKind, 0,', 'basic attacks must use PlayBasicAttack');
  rejects(effects, 'impact.authoritative == true and (impact.projectileKind or "")',
    'true and (impact.projectileKind or "")', 'projectileKind only for authoritative');
  rejects(presenter, 'self:ResetReplayState(false)', 'self:ResetReplayState(true)', 'stop must delegate a full release');
  // ResetReplayState owns cleanup, even though Stop is now only the entry adapter.
  const text = original.get(presenter).toString("utf8");
  const methodStart = text.indexOf('method void ResetReplayState(');
  const methodEnd = text.indexOf('method void BeginWithCompletion(', methodStart);
  assert(methodStart >= 0 && methodEnd > methodStart);
  const block = text.slice(methodStart, methodEnd);
  const release = '_PlacementCombatEffectsPresenterLogic:ReleaseMotion(record)';
  assert.equal(block.split(release).length - 1, 1);
  resetFixture();
  fs.writeFileSync(path.join(fixture, presenter), text.slice(0, methodStart)
    + block.replace(release, 'log("fixture removed required release")') + text.slice(methodEnd));
  const brokenCleanup = run();
  assert.equal(brokenCleanup.exit, 1);
  assert(brokenCleanup.result.failures.includes('placement replay release must clear actor motion/effects and discard cached unit state'));
  console.log('PASS avatar motion audit: current delegation and 5 negative contract mutations');
} finally {
  // Remove only this freshly created fixture directory under the system temporary root.
  assert.equal(path.dirname(path.resolve(fixture)), path.resolve(os.tmpdir()));
  assert(path.basename(fixture).startsWith('de-avatar-contract-'));
  fs.rmSync(fixture, { recursive: true, force: true });
}
