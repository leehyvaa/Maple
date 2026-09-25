"use strict";

// One-off recovery helper for the 2026-09-26 incremental-review state truncation.
// It writes only a preview file; canonical replacement is a separate explicit step.
const fs = require("node:fs");
const path = require("node:path");
const os = require("node:os");
const crypto = require("node:crypto");
const select = require("./lib/audit_release_select.cjs");

const root = process.cwd();
const evidence = path.join(root, "Docs/Operations/ReviewEvidence/2026-09-25/de-incremental-review-20260925");
const logsDir = path.join(evidence, "logs");
const previewPath = path.join(evidence, "incremental-review-state.recovery-preview.json");
const planPath = "Docs/plan/DungeonExplorers_Incremental_Audit_Repair_Plan_20260925.md";
const sha16 = value => crypto.createHash("sha256").update(value).digest("hex").slice(0, 16);

function readHistoricalAudit() {
  const filename = path.join(os.tmpdir(), "de-live-content-20260924", "audit-release.log");
  const bytes = fs.readFileSync(filename);
  const text = bytes[0] === 0xff && bytes[1] === 0xfe
    ? bytes.subarray(2).toString("utf16le") : bytes.toString("utf8").replace(/^\ufeff/, "");
  return JSON.parse(text).failures;
}

function testCandidates() {
  const catalog = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/tests/test_catalog.json"), "utf8"));
  const ids = new Set();
  for (const test of catalog.tests) {
    ids.add(test.file);
    if (!test.file.endsWith(".py")) continue;
    const source = fs.readFileSync(path.join(root, test.file), "utf8");
    let className = null;
    for (const line of source.split(/\r?\n/)) {
      const cls = line.match(/^class\s+([A-Za-z_]\w*)\b/);
      if (cls) { className = cls[1]; continue; }
      const method = line.match(/^\s+def\s+(test_\w+)\s*\(/);
      if (className && method) ids.add(test.file + "::" + className + "." + method[1]);
    }
  }
  // Historical stale selectors are deliberately preserved as NOT_RUN evidence.
  ids.add("tools/msw/tests/storage/storage_credit_exhaustion_regression.py::StorageCreditExhaustionRegression.test_set_timeout_then_exhaustion_stops_on_second_attempt");
  ids.add("tools/msw/tests/storage/storage_credit_observation_regression.py::StorageCreditObservationRegression.test_retired_ownership_has_no_session_api_or_phantom_credit");
  return ids;
}

function parseAuditLog(text) {
  const trimmed = text.trim();
  if (!trimmed.startsWith("{")) return null;
  try {
    const value = JSON.parse(trimmed);
    if (typeof value.selectedCheck === "string" && typeof value.subject === "string" &&
        typeof value.violates === "boolean") return value;
  } catch (_) {}
  return null;
}

function inferHostStatus(stdout, stderr) {
  const report = stdout + "\n" + stderr;
  const ran = report.match(/Ran (\d+) tests? in /);
  if (ran && /\nOK(?:\s|$)/m.test(report) && !/FAILED/.test(report)) {
    return { status: "PASS_NEW", executedCases: Number(ran[1]) };
  }
  const tapPass = report.match(/# pass (\d+)/), tapFail = report.match(/# fail (\d+)/);
  if (tapPass && tapFail && Number(tapFail[1]) === 0) {
    return { status: "PASS_NEW", executedCases: Number(tapPass[1]) };
  }
  if (/FAILED|Traceback \(most recent call last\)/.test(report)) {
    return { status: "FAIL_OPEN", executedCases: ran ? Number(ran[1]) : null };
  }
  return null;
}

const historical = readHistoricalAudit();
const normalizedAudit = new Map();
for (const raw of historical) {
  const normalized = select.normalizeHistoricalFailure(raw);
  if (!normalized) continue;
  const id = select.checkId(normalized.rule, normalized.subject);
  if (!normalizedAudit.has(id)) normalizedAudit.set(id, normalized);
}
const hostIds = testCandidates();
const hostByPrefix = new Map([...hostIds].map(id => [sha16(id), id]));
const recovered = new Map();
const planText = fs.readFileSync(path.join(root, planPath), "utf8");

function put(entry, timestampMs = 0) {
  const prior = recovered.get(entry.checkId);
  if (!prior || timestampMs >= (prior._timestampMs || 0)) recovered.set(entry.checkId, { ...entry, _timestampMs: timestampMs });
}

for (const name of fs.readdirSync(logsDir).filter(name => name.endsWith(".stdout.log"))) {
  const stdoutPath = path.join(logsDir, name);
  const stderrPath = stdoutPath.replace(/\.stdout\.log$/, ".stderr.log");
  const stdout = fs.readFileSync(stdoutPath, "utf8"), stderr = fs.existsSync(stderrPath) ? fs.readFileSync(stderrPath, "utf8") : "";
  const stamp = fs.statSync(stdoutPath).mtimeMs;
  const audit = parseAuditLog(stdout);
  if (audit) {
    const checkId = select.checkId(audit.selectedCheck, audit.subject);
    put({ checkId, kind: "release-audit-incremental", status: audit.violates ? "FAIL_OPEN" : "PASS_NEW",
      selectedCheck: audit.selectedCheck, subject: audit.subject,
      previousEvidence: { kind: "RECOVERED_RAW_SELECTED_AUDIT_LOG", stdoutPath, stderrPath,
        verdict: audit.violates ? "violates" : "clear" }, lastExitCode: audit.violates ? 1 : 0,
      executedCases: null, elapsedMs: null, stdoutPath, stderrPath, blocker: null }, stamp);
    continue;
  }
  const hostId = hostByPrefix.get(name.slice(0, 16));
  if (!hostId) continue;
  const verdict = inferHostStatus(stdout, stderr);
  if (!verdict) continue;
  put({ checkId: hostId, kind: "host-test", status: verdict.status,
    previousEvidence: { kind: "RECOVERED_RAW_HOST_LOG", stdoutPath, stderrPath,
      note: "Status inferred from preserved unittest/TAP report after state truncation." },
    lastExitCode: verdict.status === "PASS_NEW" ? 0 : 1, executedCases: verdict.executedCases,
    elapsedMs: null, stdoutPath, stderrPath, blocker: null }, stamp);
}

// All historical subjects for the two explicitly excluded line-budget rules remain policy skips.
for (const [checkId, normalized] of normalizedAudit) {
  if (!select.EXCLUDED.has(normalized.rule)) continue;
  put({ checkId, kind: "release-audit-incremental", status: "SKIP_POLICY",
    selectedCheck: normalized.rule, subject: normalized.subject,
    previousEvidence: { policy: "approved line-budget exclusion", document: planPath, section: "2/17.4" },
    lastExitCode: null, executedCases: null, elapsedMs: null, blocker: null }, 1);
}

// The original state also carried two policy-summary sentinels in addition to the
// 221 normalized historical subjects. Their exact ids were recovered from the preserved session assets.
for (const checkId of ["audit-rule:METHOD_LINE_BUDGET", "audit-rule:CLASS_LINE_BUDGET"]) {
  put({ checkId, kind: "policy-summary", status: "SKIP_POLICY",
    previousEvidence: { policy: "approved line-budget exclusion", document: planPath, section: "2" },
    lastExitCode: null, executedCases: null, elapsedMs: null, blocker: null }, 1);
}

// Named historical successes from plan §4. These were never to be rerun in this session.
const historyOnly = [
  "tools/msw/tests/storage/content_identity_compatibility_regression.py",
  "tools/msw/tests/tooling/content_generation_extensibility.test.cjs",
  "tools/msw/tests/economy/equipment_option_contract_regression.py",
  "tools/msw/tests/economy/consumable_use_catalog_regression.py",
  "tools/msw/tests/exploration/content_extensibility_acceptance_regression.py",
  "tools/msw/tests/exploration/monster_book_effect_delivery_regression.py",
  "tools/msw/tests/exploration/dungeon_catalog_extension_regression.py",
  "tools/msw/tests/exploration/unique_behavior_extension_regression.py",
  "tools/msw/tests/exploration/gimmick_extension_contract_regression.py",
  "tools/msw/tests/exploration/content_patch_resume_regression.py",
  "tools/msw/tests/ui/owned_item_catalog_visibility_regression.py",
  "tools/msw/tests/exploration/frozen_session_schema_regression.py",
  "tools/msw/tests/exploration/live_auto_checkpoint_regression.py",
  "tools/msw/builders/generate_content_datasets.cjs --check",
  "tools/msw/builders/generate_monster_skills.cjs --check",
  "tools/msw/audit_canonical_dungeon_content.cjs",
  "tools/msw/tests/storage/login_hook_failure_regression.py",
  "tools/msw/tests/exploration/gameplay_architecture_regression.py::GameplayArchitectureTests.test_grid_initialization_reuses_each_computed_point",
];
for (const checkId of historyOnly) {
  if (recovered.has(checkId)) continue;
  put({ checkId, kind: "historical-success", status: "PASS_REUSED_HISTORY",
    previousEvidence: { document: planPath, section: "4", note: "Named pre-session success; not rerun." },
    lastExitCode: null, executedCases: null, elapsedMs: null, blocker: null }, 2);
}

// Recover host-test terminal verdicts recorded in §17. Raw logs include earlier failures,
// so the latest documented PASS/BLOCKED row must win for those same selectors.
function resolveHostSelector(selector) {
  const exact = [...hostIds].filter(id => id === selector || id.endsWith("::" + selector));
  if (exact.length === 1) return exact[0];
  if (/\.(?:py|cjs)$/.test(selector)) {
    const files = [...hostIds].filter(id => !id.includes("::") && id.endsWith("/" + selector));
    if (files.length === 1) return files[0];
  }
  return null;
}
for (const line of planText.split(/\r?\n/)) {
  if (!line.startsWith("|") || !line.includes("`")) continue;
  const cells = line.split("|").map(value => value.trim());
  const selector = cells[2]?.match(/^`([^`]+)`/)?.[1];
  const statusCell = cells[3] || "";
  if (!selector) continue;
  const checkId = resolveHostSelector(selector);
  if (!checkId) continue;
  if (/\bPASS_NEW\b/.test(statusCell)) {
    const prior = recovered.get(checkId);
    if (prior?.status === "PASS_NEW") continue;
    put({ checkId, kind: "host-test", status: "PASS_NEW",
      previousEvidence: { document: planPath, section: "17", record: line,
        note: "Terminal PASS restored from the incremental plan after state truncation; no rerun during recovery." },
      lastExitCode: 0, executedCases: prior?.executedCases ?? null, elapsedMs: null, blocker: null },
      Number.MAX_SAFE_INTEGER - 40);
  } else if (/\bBLOCKED\b/.test(statusCell)) {
    const blocker = /CONCURRENT_EDIT/.test(line) ? "CONCURRENT_EDIT" : "TOOL_SECURITY_STATUS_UNDETERMINED";
    put({ ...(recovered.get(checkId) || {}), checkId, kind: "host-test", status: "BLOCKED", blocker,
      previousEvidence: { document: planPath, section: "17", record: line,
        note: "Terminal blocker restored from the incremental plan after state truncation." },
      causeClass: blocker === "CONCURRENT_EDIT" ? "CONCURRENT_INPUT" : "EXTERNAL_OR_RECHECK_BLOCKER",
      lastExitCode: null, executedCases: recovered.get(checkId)?.executedCases ?? null, elapsedMs: null },
      Number.MAX_SAFE_INTEGER - 39);
  }
}

// Parent-level aggregate reuse ids recovered verbatim from the preserved state-dump assets.
for (const checkId of [
  "tools/msw/tests/economy/alliance_donation_regression.py",
  "tools/msw/tests/storage/storage_credit_exhaustion_regression.py",
  "tools/msw/tests/tooling/incremental_review_execution.test.cjs",
  "audit_release::MUTUAL_DEPENDENCY::FacilityJobDomainLogic<->FacilityScoutPolicyLogic",
]) {
  const prior = recovered.get(checkId);
  put({ ...(prior || {}), checkId, kind: prior?.kind || (checkId.startsWith("audit_release::") ? "release-audit-incremental" : "host-test"),
    status: "PASS_REUSED", previousEvidence: prior?.previousEvidence || { document: planPath, section: "17",
      note: "PASS_REUSED id recovered verbatim from preserved state-dump session assets." },
    lastExitCode: null, elapsedMs: null, blocker: null }, Number.MAX_SAFE_INTEGER - 30);
}

// Explicit stale selectors from §17 stay NOT_RUN even when a failed loader log exists.
for (const checkId of [
  "tools/msw/tests/storage/storage_credit_exhaustion_regression.py::StorageCreditExhaustionRegression.test_set_timeout_then_exhaustion_stops_on_second_attempt",
  "tools/msw/tests/storage/storage_credit_observation_regression.py::StorageCreditObservationRegression.test_retired_ownership_has_no_session_api_or_phantom_credit",
]) {
  put({ checkId, kind: "host-test", status: "NOT_RUN", blocker: "TEST_SELECTOR_STALE",
    previousEvidence: { document: planPath, section: "17", note: "Stale/wrong unittest selector; not a product-test verdict." },
    lastExitCode: null, executedCases: 0, elapsedMs: null }, Number.MAX_SAFE_INTEGER - 20);
}

// Architecture debt that the plan explicitly groups instead of edge-by-edge rewrites.
// Reuse the already computed current graph classification; never rescan the graph once per edge here.
const mutualSnapshotPath = path.join(os.tmpdir(), "de-incremental-review-20260925", "current-mutual-direct.json");
const liveMutual = new Set(fs.existsSync(mutualSnapshotPath)
  ? JSON.parse(fs.readFileSync(mutualSnapshotPath, "utf8").replace(/^\ufeff/, "")).live || [] : []);
for (const [checkId, normalized] of normalizedAudit) {
  if (normalized.rule === "MUTUAL_DEPENDENCY" && liveMutual.has(normalized.subject)) {
    put({ checkId, kind: "release-audit-incremental", status: "BLOCKED",
      selectedCheck: normalized.rule, subject: normalized.subject,
      previousEvidence: { document: planPath, section: "17.3 row 41-a", currentGraphSnapshot: mutualSnapshotPath },
      blocker: "LARGE_SCC_ARCHITECTURE_MIGRATION_SCOPE", causeClass: "CURRENT_282_CLASS_SCC",
      reviewDisposition: "Current direct mutual edge remains inside the single 282-class SCC; coordinated migration required.",
      lastExitCode: null, executedCases: null, elapsedMs: null }, Number.MAX_SAFE_INTEGER - 10);
  }
}

// Preserve the known large SCC as blocked even though its historical exact membership drifted.
for (const [checkId, normalized] of normalizedAudit) {
  if (normalized.rule !== "DEPENDENCY_SCC") continue;
  const members = normalized.subject.split("->");
  if (members.length > 10) put({ checkId, kind: "release-audit-incremental", status: "BLOCKED",
    selectedCheck: normalized.rule, subject: normalized.subject,
    previousEvidence: { document: planPath, section: "17.3 row 41-b" },
    blocker: "LARGE_SCC_ARCHITECTURE_MIGRATION_SCOPE", causeClass: "CURRENT_282_CLASS_SCC",
    reviewDisposition: "Historical 279-member SCC changed membership but current token graph still has one 282-member SCC.",
    lastExitCode: null, executedCases: null, elapsedMs: null }, Number.MAX_SAFE_INTEGER - 9);
}

// Known audit statuses at the §17.4 checkpoint that may have no successful raw log.
const manualAudit = [
  ["audit_release::APPLICATION_PEER::LiveAutoExplorationApplicationLogic->LeagueApplicationLogic", "FAIL_OPEN", null,
    "Current selected audit failure at the §17.4 checkpoint; not re-run during recovery."],
  ["audit_release::RUID_LITERAL::RootDesk/MyDesk/Skill/Catalog/SkillSourceCatalogLogic.mlua", "BLOCKED", "TOOL_SECURITY_STATUS_UNDETERMINED",
    "Inline fallback RUID table was later moved to data and impacted regressions passed, but exact RUID selected recheck remained dispatch-blocked."],
  ["audit_release::DIRECT_DATA_SERVICE::IllustratedLoadingLogic", "BLOCKED", "TOOL_SECURITY_STATUS_UNDETERMINED",
    "Product boundary was repaired through LoadingPresentationCatalogLogic; exact selected recheck remained dispatch-blocked."],
  ["audit_release::DIRECT_DATA_STORAGE::OperatorPlayerDirectoryLogic", "BLOCKED", "TOOL_SECURITY_STATUS_UNDETERMINED",
    "Product boundary was repaired through OperatorPlayerSummaryStorageLogic; exact selected recheck remained dispatch-blocked."],
  ["audit_release::ROLE_FOLDER_MISMATCH::SharedBossCombatPolicyLogic", "BLOCKED", "CONCURRENT_EDIT",
    "SharedBossCombatPolicyLogic was a concurrent dirty input at the checkpoint; old raw failure is not promoted to a current verdict."],
  ["audit_release::CODE_TEXT_LITERAL::OperatorOperationPresenterLogic", "BLOCKED", "TOOL_SECURITY_STATUS_UNDETERMINED",
    "Operation presenter copy was migrated to ui.p2.admin2.operation_presenter.*; exact selected recheck remained dispatch-blocked."],
];
for (const [checkId, status, blocker, note] of manualAudit) {
  const parts = checkId.split("::");
  put({ checkId, kind: "release-audit-incremental", status, selectedCheck: parts[1], subject: parts.slice(2).join("::"),
    previousEvidence: { document: planPath, section: "17.4", note }, blocker,
    lastExitCode: status === "FAIL_OPEN" ? 1 : null, executedCases: null, elapsedMs: null }, Number.MAX_SAFE_INTEGER - 8);
}

// Parent/file blockers and exact no-dispatch blockers retained from §17. They prevent accidental whole-file replays.
const blockedFiles = {
  "tools/msw/tests/storage/live_release_safety_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/storage/live_inline_checkpoint_credit_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/storage/replay_segment_credit_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/storage/active_run_codec_credit_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/storage/storage_credit_observation_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/storage/storage_credit_integration_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/economy/alliance_war_claim_regression.py": "TOOL_SECURITY_STATUS_UNDETERMINED",
  "tools/msw/tests/economy/personal_mail_ack_regression.py": "TOOL_SECURITY_STATUS_UNDETERMINED",
  "tools/msw/tests/lifecycle/character_meta_wallet_receipt_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/lifecycle/lifecycle_start_cost_binding_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/lifecycle/promotion_auto_occupancy_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/lifecycle/promotion_close_recovery_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/exploration/mutation_gameplay_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/exploration/gameplay_architecture_regression.py": "PARTIAL_CASES_BLOCKED",
  "tools/msw/tests/ui/live_auto_bag_ui_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_dispatch_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_account_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_settlement_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_takeover_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_retention_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_connected_lifecycle_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_full_flow_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_authored_exploration_flow_regression.py": "CONCURRENT_EDIT",
  "tools/msw/tests/tooling/credit_mature_account_regression.py": "CONCURRENT_EDIT",
};
for (const [checkId, blocker] of Object.entries(blockedFiles)) {
  put({ ...(recovered.get(checkId) || {}), checkId, kind: "host-test", status: "BLOCKED", blocker,
    previousEvidence: recovered.get(checkId)?.previousEvidence || { document: planPath, section: "17", note: "Parent/file blocker restored from plan checkpoint." },
    causeClass: blocker === "CONCURRENT_EDIT" ? "CONCURRENT_INPUT" : "PARTIAL_OR_EXTERNAL_BLOCKER",
    lastExitCode: recovered.get(checkId)?.lastExitCode ?? null, executedCases: recovered.get(checkId)?.executedCases ?? null,
    elapsedMs: null }, Number.MAX_SAFE_INTEGER - 7);
}

// These exact host attempts have preserved early FAIL logs, but §17 records the repaired/diagnostic
// versions as not dispatched. They remain blockers rather than current test failures.
for (const checkId of [
  "tools/msw/tests/economy/alliance_war_claim_regression.py::AllianceWarClaimRegression.test_current_war_survives_count_trim_and_reload",
  "tools/msw/tests/lifecycle/character_meta_wallet_receipt_regression.py::CharacterMetaWalletReceiptRegression.test_cosmetic_changes_never_generate_apply_or_resolve_personality",
  "tools/msw/tests/lifecycle/character_meta_wallet_receipt_regression.py::CharacterMetaWalletReceiptRegression.test_wallet_receipt_survives_meta_fifo_and_blocks_old_or_changed_payload",
]) {
  const prior = recovered.get(checkId);
  put({ ...(prior || {}), checkId, kind: "host-test", status: "BLOCKED",
    blocker: "TOOL_SECURITY_STATUS_UNDETERMINED", causeClass: "REPAIRED_OR_DIAGNOSTIC_RECHECK_BLOCKED",
    previousEvidence: { document: planPath, section: "17",
      note: "Early FAIL log preserved; current repaired/diagnostic recheck was rejected before dispatch." },
    lastExitCode: null, elapsedMs: null }, Number.MAX_SAFE_INTEGER - 6);
}

// Current conversation after the §17.4 checkpoint: these four CODE_TEXT subjects were repaired and selected-audit passed.
// Their raw selected audit logs are normally recovered above; this list only documents expected recovery and adds no success by itself.
const expectedPostCheckpointAudit = [
  "MagicEngravingUILogic","ExpeditionMaintenanceRosterPolicyLogic","PostSettlementGrowthQueueLogic",
  "ManualCombatOutcomePresenterLogic","OperatorAccountPresenterLogic","SkillChoiceUILogic","OperatorWorkspaceUILogic",
  "MutationSchedulePolicyLogic","FacilityManagementUILogic","OperatorOperationLogic",
];

const checks = [...recovered.values()].map(({ _timestampMs, ...entry }) => entry)
  .sort((a, b) => a.checkId.localeCompare(b.checkId));
const byStatus = {};
for (const entry of checks) byStatus[entry.status] = (byStatus[entry.status] || 0) + 1;
const postCheckpointRecovered = expectedPostCheckpointAudit.filter(subject =>
  checks.some(e => e.checkId === select.checkId("CODE_TEXT_LITERAL", subject) && e.status === "PASS_NEW"));

const preview = {
  schemaVersion: 1,
  scope: "INCREMENTAL_REPAIR_NOT_FULL_RELEASE",
  excludedRuleIds: ["METHOD_LINE_BUDGET", "CLASS_LINE_BUDGET"],
  historicalAuditSource: { source: "%TEMP%/de-live-content-20260924/audit-release.log",
    note: "historical complete release audit; selected subjects are normalized from this failure set" },
  recovery: { reason: "canonical state truncated to 2 bytes at 2026-09-26T00:24:08+09:00",
    corruptCopy: "Docs/Operations/ReviewEvidence/2026-09-25/de-incremental-review-20260925/incremental-review-state.corrupt-20260926T002408.json",
    sources: ["preserved raw stdout/stderr logs", planPath, "historical audit log"],
    checkpointExpected: { totalEntries: 1012, PASS_NEW: 609, PASS_REUSED: 3, PASS_REUSED_HISTORY: 18,
      SKIP_POLICY: 223, NOT_RUN: 2, BLOCKED: 155, PENDING: 1, FAIL_OPEN: 1 },
    recoveredPreview: { totalEntries: checks.length, byStatus, postCheckpointRecovered } },
  checks,
};
fs.writeFileSync(previewPath, JSON.stringify(preview, null, 2) + "\n", "utf8");
console.log(JSON.stringify(preview.recovery, null, 2));
