"use strict";

// Canonical production-UI build entry point after the official Priority-1 adoption.
// Base builders own screen-specific structure; the finalizer applies the shared
// SimpleFantasy tokens and package-backed structural substitutions deterministically.
const { spawnSync } = require("node:child_process");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const registry = require("./canonical_ui_registry.json");

const root = path.resolve(__dirname, "..", "..", "..");
const uiDirectory = path.join(root, "ui");

function snapshotEntityIds(fileName) {
  const builder = UIBuilder.read(`ui/${fileName}`);
  return new Map(builder.listEntities().map((entity) => [entity.path, builder.getId(entity.path)]));
}

function hashFile(fileName) {
  return crypto.createHash("sha256").update(fs.readFileSync(path.join(uiDirectory, fileName))).digest("hex");
}

const productionBefore = new Map(registry.productionUi.map((file) => [file, snapshotEntityIds(file)]));
const referenceBefore = new Map(registry.referenceOnlyUi.map((file) => [file, hashFile(file)]));
const builders = [
  "build_auto_exploration_ui.cjs",
  "build_character_detail_ui.cjs",
  "build_expedition_dispatch_ui.cjs",
  "build_expedition_maintenance_ui.cjs",
  "build_expedition_presentation_ui.cjs",
  "build_facility_management_ui.cjs",
  "build_headquarters_ui.cjs",
  "patch_home_league_panel.cjs",
  "build_league_entry_ui.cjs",
  "build_mailbox_ui.cjs",
  "build_manual_exploration_ui.cjs",
  "build_party_status_hud_ui.cjs",
  "build_reward_summary_ui.cjs",
  "build_season_pass_ui.cjs",
  "build_shop_ui.cjs",
  "build_skill_choice_ui.cjs",
  "build_transfer_market_ui.cjs",
  "build_shared_overlay_ui.cjs",
  "refactor_priority1_ui.cjs",
];

let failure = null;
for (const file of builders) {
  const result = spawnSync(process.execPath, [path.join(__dirname, file)], {
    cwd: root,
    encoding: "utf8",
  });
  if (result.stdout) process.stdout.write(result.stdout);
  if (result.stderr) process.stderr.write(result.stderr);
  if (result.status !== 0) { failure = file; break; }
}

// A failed legacy base builder must never leave half-regenerated screens behind.
// Reapply the deterministic package/theme finalizer before surfacing the failure.
if (failure && failure !== "refactor_priority1_ui.cjs") {
  spawnSync(process.execPath, [path.join(__dirname, "refactor_priority1_ui.cjs")], {
    cwd: root, encoding: "utf8", stdio: "inherit",
  });
}
if (failure) throw new Error(`Priority-1 canonical UI build failed: ${failure}`);

const recovery = spawnSync(process.execPath, [path.join(root, "tools/msw/generate_priority1_view_bindings.cjs")], {
  cwd: root,
  encoding: "utf8",
});
if (recovery.stdout) process.stdout.write(recovery.stdout);
if (recovery.stderr) process.stderr.write(recovery.stderr);
if (recovery.status !== 0) throw new Error("Priority-1 canonical ViewBinding generation failed");

for (const file of registry.productionUi) {
  const before = productionBefore.get(file);
  const after = snapshotEntityIds(file);
  for (const [entityPath, entityId] of before) {
    if (after.has(entityPath) && after.get(entityPath) !== entityId) {
      throw new Error(`${file}: canonical builder changed UUID for ${entityPath}`);
    }
  }
}

for (const file of registry.referenceOnlyUi) {
  if (hashFile(file) !== referenceBefore.get(file)) {
    throw new Error(`${file}: reference-only UI was modified by the production suite`);
  }
}

console.log(JSON.stringify({
  ok: true,
  canonicalBuilders: builders.length,
  uuidIdentityGuard: true,
  referenceBoundaryGuard: true,
}));
