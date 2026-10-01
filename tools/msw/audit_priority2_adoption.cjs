"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { directDataStorageViolation } = require("./lib/audit_release_rules.cjs");
const { personalMailDurabilityViolation } = require("./lib/personal_mail_durability_contract.cjs");

const ROOT = path.resolve(__dirname, "../..");
const failures = [];
const read = (relative) => fs.readFileSync(path.join(ROOT, relative), "utf8");
const sha256 = (file) => crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex").toUpperCase();
const rows = (relative) => read(relative).trim().split(/\r?\n/).slice(1);
const walk = (directory) => fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) =>
  entry.isDirectory() ? walk(path.join(directory, entry.name)) : [path.join(directory, entry.name)]);

const manifest = JSON.parse(read("tools/msw/package_adoption_manifest.json"));
const expectedPackages = ["GameEvent", "GlobalConfig", "GMMessage", "QuestAchievement", "Mail", "Dialog", "Command"];
for (const name of expectedPackages) {
  const entry = manifest.packages[name];
  if (!entry) { failures.push(`PACKAGE_MISSING:${name}`); continue; }
  const archive = path.join(manifest.sourceRoot, ...entry.archiveRelativePath.split("/"));
  if (!fs.existsSync(archive)) failures.push(`PACKAGE_ARCHIVE_MISSING:${name}`);
  else if (sha256(archive) !== entry.archiveSha256) failures.push(`PACKAGE_HASH_MISMATCH:${name}`);
  const readme = path.join(path.dirname(archive), "README.md");
  if (!entry.readmeSha256 || !fs.existsSync(readme) || sha256(readme) !== entry.readmeSha256) failures.push(`PACKAGE_README_EVIDENCE_INVALID:${name}`);
  for (const field of ["officialSampleModels", "sampleStructureProfile", "extractedRuidEvidence"]) {
    if (!Array.isArray(entry[field]) || entry[field].length === 0) failures.push(`PACKAGE_SAMPLE_EVIDENCE_INVALID:${name}:${field}`);
  }
  if (!Array.isArray(entry.included) || !Array.isArray(entry.excluded) || !Array.isArray(entry.localPatches)) failures.push(`PACKAGE_DISCLOSURE_INVALID:${name}`);
}

const uiFiles = ["LiveOpsEventBoardUI.ui", "GMMessageBannerUI.ui", "QuestAchievementUI.ui", "DialogUI.ui", "OperationsAdminUI.ui", "OperatorCommandConsoleUI.ui", "MailboxUI.ui"];
const uiCounts = {};
for (const file of uiFiles) {
  const builder = UIBuilder.read(`ui/${file}`);
  const entities = builder.listEntities();
  uiCounts[file] = entities.length;
  for (const entity of entities) {
    if (builder.hasComponent(entity.path, "MOD.Core.TextComponent")) failures.push(`LEGACY_TEXT_COMPONENT:${file}:${entity.path}`);
  }
}
const mailbox = UIBuilder.read("ui/MailboxUI.ui");
const mailboxPaths = new Set(mailbox.listEntities().map((entity) => entity.path));
for (const required of ["ScreenRoot/SafeArea/Window/GeneralTab", "ScreenRoot/SafeArea/Window/MarketTab", "ScreenRoot/SafeArea/Window/DetailPanel/ClaimButton", "ScreenRoot/SafeArea/Window/ClaimAllButton"]) {
  if (![...mailboxPaths].some((entityPath) => entityPath.endsWith(`/${required}`))) failures.push(`MAILBOX_SHELL_MISSING:${required}`);
}
const objectiveUi = UIBuilder.read("ui/QuestAchievementUI.ui");
if (!objectiveUi.hasComponent("ScreenRoot/SafeArea/Window/ObjectiveList", "script.RecycleScrollView")) failures.push("OBJECTIVE_RECYCLER_MISSING");
if (!objectiveUi.hasComponent("ScreenRoot/SafeArea/Window/ObjectiveList/ItemTemplate/Gauge/Fill", "MOD.Core.SpriteGUIRendererComponent")) failures.push("OBJECTIVE_ROW_PROGRESS_GAUGE_MISSING");

const persistenceRows = rows("RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv");
for (const key of ["QuestProgress", "AchievementProgress", "GeneralMail", "GameplayFactOutbox"]) {
  if (!persistenceRows.some((row) => row.split(",")[1] === key)) failures.push(`PERSISTENCE_DOMAIN_MISSING:${key}`);
}

const rateRows = rows("RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv");
const rateNames = rateRows.map((row) => row.split(",")[0]);
const requestNames = [];
const requestOwners = new Map();
for (const file of walk(path.join(ROOT, "RootDesk/MyDesk")).filter((file) => file.endsWith(".mlua"))) {
  const text = fs.readFileSync(file, "utf8");
  for (const match of text.matchAll(/@ExecSpace\("Server"\)[\s\S]{0,100}?method\s+\w+\s+(Request\w+)\s*\(/g)) { requestNames.push(match[1]); requestOwners.set(match[1], path.basename(file, ".mlua")); }
}
for (const request of requestNames) if (!rateNames.includes(request)) failures.push(`RATE_LIMIT_MISSING:${request}`);
for (const rate of rateNames) if (!requestNames.includes(rate)) failures.push(`RATE_LIMIT_ORPHAN:${rate}`);
if (new Set(rateNames).size !== rateNames.length) failures.push("RATE_LIMIT_DUPLICATE");
const runtimePolicy = read("RootDesk/MyDesk/Shared/Persistence/PersistenceRuntimePolicyCatalogLogic.mlua");
const ownerColumn = read("RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv").split(/\r?\n/)[0].split(",").indexOf("logicName");
if (ownerColumn < 0 || !runtimePolicy.includes("spec.logicName")) failures.push("RATE_LIMIT_OWNER_SCHEMA_MISSING");
for (const row of rateRows) {
  const cells = row.split(",");
  if (cells[ownerColumn] !== requestOwners.get(cells[0])) failures.push(`RATE_LIMIT_OWNER_MISMATCH:${cells[0]}`);
}

// The milestone-named `Priority2/` folder was removed in P2-4; its six catalog classes moved into
// the domain roots below except the feature catalog facade, which now lives in `Shared/Catalog`.
// `Shared/` as a whole is not a leak-scan root - `Shared/Storage/SharedStorageLogic` owns the only
// sanctioned `_DataStorageService` access - so the relocated file is listed explicitly instead.
const packageLeakRoots = ["Dialog", "LiveOps", "Mail", "Objectives", "Operator"];
const packageLeakFiles = [
  ...packageLeakRoots.flatMap((rootName) => walk(path.join(ROOT, "RootDesk/MyDesk", rootName)).filter((file) => file.endsWith(".mlua"))),
  path.join(ROOT, "RootDesk/MyDesk/Shared/Catalog/FeatureCatalogLogic.mlua"),
];
for (const file of packageLeakFiles) {
  const text = fs.readFileSync(file, "utf8");
  if (text.includes("_AdminLogic")) failures.push(`PACKAGE_ADMIN_LEAK:${path.relative(ROOT, file)}`);
  if (directDataStorageViolation(path.basename(file, ".mlua"), text)) failures.push(`DIRECT_STORAGE_LEAK:${path.relative(ROOT, file)}`);
}
const adapter = read("RootDesk/MyDesk/Shared/Storage/SharedStorageLogic.mlua");
if (!adapter.includes("_DataStorageService")) failures.push("SHARED_STORAGE_ADAPTER_MISSING");
if (!adapter.includes("method table CompareAndSwap") || !adapter.includes("UpdateAndWait")) failures.push("SHARED_STORAGE_CAS_MISSING");
if (!adapter.includes("LastKnownGood") || !adapter.includes("RecordCorrupt") || !adapter.includes("MAX_PAYLOAD_BYTES")) failures.push("SHARED_STORAGE_RECOVERY_MISSING");

// Empty Lua tables have no JSON object/array identity in MSW. Guard the durable P2
// defaults and empty-list response adapter that were verified in Maker play.
for (const relative of [
  "RootDesk/MyDesk/Objectives/State/PlayerQuestProgressComponent.mlua",
  "RootDesk/MyDesk/Objectives/State/PlayerAchievementProgressComponent.mlua",
  "RootDesk/MyDesk/Objectives/State/PlayerGameplayFactOutboxComponent.mlua",
  "RootDesk/MyDesk/Mail/State/PlayerGeneralMailComponent.mlua"
]) {
  const text = read(relative);
  const defaultBlock = text.match(/method string BuildDefaultPayload\(\)([\s\S]*?)\n\s*end/);
  if (!defaultBlock || defaultBlock[1].includes("JSONEncode")) failures.push(`UNTYPED_EMPTY_DEFAULT:${relative}`);
  if (!text.includes("schemaVersion")) failures.push(`VERSIONED_COLLECTION_SENTINEL_MISSING:${relative}`);
}
const outbox = read("RootDesk/MyDesk/Objectives/Application/GameplayFactOutboxLogic.mlua");
if (!outbox.includes("data.pending[factId]") || outbox.includes("ipairs(data.pending)")) failures.push("OUTBOX_PENDING_NOT_VERSIONED_MAP");
if (!outbox.includes("method boolean Stage") || !outbox.includes("GameplayFactOutboxKey")
  || !outbox.includes("if _ObjectiveProgressLogic:ApplyFactRecord")) failures.push("OUTBOX_ATOMIC_PROJECTION_MISSING");
for (const relative of [
  "RootDesk/MyDesk/Skill/Application/SkillEquipmentApplicationLogic.mlua",
  "RootDesk/MyDesk/Exploration/Application/ExplorationSettlementServiceLogic.mlua"
]) {
  const text = read(relative);
  if (!text.includes("GameplayFactOutboxComponent") || !text.includes("GameplayFactOutboxLogic:Stage")) failures.push(`OUTBOX_UOW_PARTICIPANT_MISSING:${relative}`);
}
const generalMail = read("RootDesk/MyDesk/Mail/Application/GeneralMailLogic.mlua");
if (!generalMail.includes("data.mails[mailId]") || generalMail.includes("ipairs(data.mails)")) failures.push("GENERAL_MAIL_NOT_VERSIONED_MAP");
const globalMail = read("RootDesk/MyDesk/Mail/Application/GlobalMailCampaignLogic.mlua");
if (!globalMail.includes("CompareAndSwap") || !globalMail.includes("ReconcileCampaigns")) failures.push("GLOBAL_MAIL_CONCURRENCY_GUARD_MISSING");
if (/ipairs\(mailbox\.mails/.test(globalMail) || !globalMail.includes("not mail.claimed")) failures.push("GLOBAL_MAIL_REVOKE_INVALID");
const personalMail = read("RootDesk/MyDesk/Mail/Application/PersonalMailDeliveryLogic.mlua");
const personalMailQueue = read("RootDesk/MyDesk/Mail/Storage/PersonalMailQueueStorageLogic.mlua");
if (personalMailDurabilityViolation(personalMail, personalMailQueue)) failures.push("PERSONAL_MAIL_DURABILITY_ORDER_INVALID");
const p2Bridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeFeatureLogic.mlua");
const liveOpsBridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeLiveOpsLogic.mlua");
const objectiveBridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeObjectiveLogic.mlua");
if (!liveOpsBridge.includes("method string EncodeArray") || !objectiveBridge.includes("method string EncodeArray")
  || liveOpsBridge.includes("_GameRequestBridgeFeatureLogic") || objectiveBridge.includes("_GameRequestBridgeFeatureLogic")) {
  failures.push("EMPTY_LIST_JSON_ADAPTER_MISSING");
}
const p2Catalog = read("RootDesk/MyDesk/Shared/Catalog/FeatureCatalogLogic.mlua");
if (!/@ExecSpace\("ServerOnly"\)\s*method boolean EnsureLoaded\(\)/.test(p2Catalog)
  || !/@ExecSpace\("ServerOnly"\)\s*method void OnBeginPlay\(\)/.test(p2Catalog)) {
  failures.push("PRIORITY2_CATALOG_EXECSPACE_INVALID");
}
const liveOpsCatalog = read("RootDesk/MyDesk/LiveOps/Catalog/LiveOpsCatalogLogic.mlua");
const objectiveCatalog = read("RootDesk/MyDesk/Objectives/Catalog/ObjectiveCatalogLogic.mlua");
const dialogCatalog = read("RootDesk/MyDesk/Dialog/Catalog/DialogCatalogLogic.mlua");
if (!p2Catalog.includes("property integer Revision") || !p2Catalog.includes("method boolean Reload")
  || !dialogCatalog.includes("DIALOG_NEXT_MISSING") || !liveOpsCatalog.includes("MESSAGE_INVALID")
  || !objectiveCatalog.includes("OBJECTIVE_PREREQUISITE_CYCLE")
  || liveOpsCatalog.includes("FeatureCatalogLogic") || objectiveCatalog.includes("FeatureCatalogLogic")
  || dialogCatalog.includes("FeatureCatalogLogic")) {
  failures.push("PRIORITY2_CATALOG_VALIDATION_INCOMPLETE");
}
if (!liveOpsCatalog.includes("UpsertEventSchedule") || !liveOpsCatalog.includes("UpsertAnnouncement")
  || !liveOpsCatalog.includes("OnSharedRevisionChanged") || !liveOpsCatalog.includes("SetTimerRepeat") || !liveOpsCatalog.includes("RefreshSharedOverrides(false)") || !liveOpsCatalog.includes("EventStorageRevision")) failures.push("LIVEOPS_DYNAMIC_OVERRIDE_MISSING");
if (liveOpsCatalog.includes("_SharedStorageLogic")
  || !read("RootDesk/MyDesk/LiveOps/Infrastructure/LiveOpsOverrideSupportLogic.mlua").includes("CompareAndSwap")) failures.push("LIVEOPS_OVERRIDE_REPOSITORY_BOUNDARY_INVALID");

const dialogFlow = read("RootDesk/MyDesk/Dialog/Application/DialogFlowLogic.mlua");
if (!dialogFlow.includes("SessionsByUserId") || !dialogFlow.includes("DIALOG_SESSION_MISMATCH")
  || !dialogFlow.includes("DIALOG_CHOICE_INVALID")) failures.push("DIALOG_SERVER_SESSION_MISSING");
const dialogUi = read("RootDesk/MyDesk/Dialog/UI/DungeonDialogUILogic.mlua");
if (!dialogUi.includes("PendingRequestId") || !dialogUi.includes("payload.requestId ~= self.PendingRequestId")
  || !dialogUi.includes("StartTypewriter") || !dialogUi.includes("RequestCancelDialog") || !dialogUi.includes("ResolveLocalized")
  || !dialogUi.includes("AvatarPortrait") || !dialogUi.includes("DefaultPortraitRuid")) failures.push("DIALOG_CLIENT_CORRELATION_MISSING");

const overlayOwner = read("RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenOverlayOwnerLogic.mlua");
if (!overlayOwner.includes("method void Open") || !overlayOwner.includes("method void Restore")
  || !overlayOwner.includes("AbandonIfInterrupted")) failures.push("OVERLAY_OWNER_RESTORE_MISSING");
const mailboxUi = read("RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua");
if (!mailboxUi.includes("RequestGeneration") || !mailboxUi.includes("STALE_SOURCE_IGNORED")
  || !mailboxUi.includes("STALE_REQUEST_IGNORED")) failures.push("MAILBOX_ASYNC_GUARD_MISSING");
const marketBridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeMarketLogic.mlua");
const requestSupport = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeSupportLogic.mlua");
if (!marketBridge.includes(':DispatchRead(s, "GetMarketMailbox", userId, requestId,')
  || !requestSupport.includes('self:StampMailboxResponse(result, requestId,')
  || !requestSupport.includes('"GetMarketMailbox" or operation == "ReadMarketMail") and "MARKET" or "GENERAL"')
  || !requestSupport.includes('self:JsonString(requestId)') || !requestSupport.includes('self:JsonString(source)')) failures.push("MARKET_MAIL_CORRELATION_MISSING");

const dbManager = read("RootDesk/MyDesk/Shared/Persistence/PlayerDBManagerComponent.mlua");
if (!outbox.includes(":day:") || !outbox.includes("OnAccountLogin")) failures.push("LOGIN_FACT_NOT_DAILY_IDEMPOTENT");
const objectiveProgress = read("RootDesk/MyDesk/Objectives/Application/ObjectiveProgressLogic.mlua");
if (!objectiveProgress.includes("ApplyCycleReset") || !objectiveProgress.includes('"WEEK"')
  || !objectiveProgress.includes("IsAvailable")) failures.push("OBJECTIVE_LIFECYCLE_INCOMPLETE");
if (!objectiveProgress.includes("EnsureConditionValues") || !objectiveProgress.includes("repeatLimit")
  || !objectiveProgress.includes("AddEquipmentOnce") || (!objectiveProgress.includes("_ResourceLedgerSupportLogic:Grant") || !read("RootDesk/MyDesk/Economy/ResourceLedgerSupportLogic.mlua").includes("AddStackableOnce"))) failures.push("OBJECTIVE_MULTI_CONDITION_OR_REWARD_MISSING");

const operatorBridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgeOperatorLogic.mlua");
if (!operatorBridge.includes("GetAuthorizedCandidates") || !operatorBridge.includes("ExecuteForUser")
  || !operatorBridge.includes("AuthorizeMutation") || !operatorBridge.includes("AuthorizeRead")
  || !operatorBridge.includes("SendTrackedResult")) failures.push("OPERATOR_CATALOG_AUTH_MISSING");
const operatorCommand = read("RootDesk/MyDesk/Operator/Application/OperatorCommandLogic.mlua");
if (!operatorCommand.includes("BuildAuditTarget") || !operatorCommand.includes("requiredCapability")) failures.push("OPERATOR_CAPABILITY_OR_REDACTION_MISSING");
if (!operatorCommand.includes("ServerHandlers") || operatorCommand.includes('keyword == "notice"')) failures.push("OPERATOR_HANDLER_REGISTRY_MISSING");
const operatorAudit = read("RootDesk/MyDesk/Operator/Storage/OperatorAuditStorageLogic.mlua");
if (!operatorAudit.includes("OPS_AUDIT_RECORDS_PER_DAY_MAX") || !operatorAudit.includes("ReserveOperatorAuditSequence") || !adapter.includes("IncreaseAndWait") || !operatorAudit.includes("SetOnce")
  || !operatorAudit.includes("method string DayKey") || operatorAudit.includes("table.remove(data.records, 1)")) failures.push("OPERATOR_AUDIT_NOT_DURABLE_PARTITIONED");
const operatorConsole = read("RootDesk/MyDesk/Operator/UI/OperatorCommandConsoleUILogic.mlua");
if (!operatorConsole.includes("CandidateDebounceRemaining") || !operatorConsole.includes("CandidateRequestId")
  || !operatorConsole.includes("envelope.clientActionId ~= self.CandidateRequestId")) failures.push("OPERATOR_AUTOCOMPLETE_CORRELATION_MISSING");
const liveOps = read("RootDesk/MyDesk/LiveOps/Application/LiveOpsEventLogic.mlua");
if (!liveOps.includes("NextBoundaryAtUtcMs") || !liveOps.includes("CatalogRevision")) failures.push("LIVEOPS_BOUNDARY_SCHEDULER_MISSING");

const coordinator = read("RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenCoordinatorLogic.mlua");
const priority2Routes = read("RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenRouteLogic.mlua");
for (const action of ["OPEN_LIVEOPS", "OPEN_OBJECTIVES", "OPEN_DIALOG", "OPEN_OPERATIONS_ADMIN", "OPEN_OPERATOR_COMMAND"]) {
  if (!priority2Routes.includes(`handlers.${action}`)) failures.push(`NAVIGATION_ROUTE_MISSING:${action}`);
}
if (!coordinator.includes("_UIScreenRouteLogic:Register") || !coordinator.includes("_UIScreenSessionResetLogic:TryResetCurrent")) failures.push("UI_COORDINATOR_DELEGATION_MISSING");
const headquarters = UIBuilder.read("ui/HeadquartersUI.ui");
const headquartersLifecycle = read("RootDesk/MyDesk/Expedition/UI/HeadquartersLifecycleSupportLogic.mlua");
for (const entry of ["LiveOpsButton", "ObjectivesButton", "AdminButton"]) {
  if (!headquarters.listEntities().some((entity) => entity.path.endsWith(`/Window/${entry}`))) failures.push(`PRODUCT_ENTRY_MISSING:${entry}`);
}
for (const action of ["OPEN_LIVEOPS", "OPEN_OBJECTIVES", "OPEN_OPERATIONS_ADMIN"]) {
  if (!headquartersLifecycle.includes(action)) failures.push(`PRODUCT_ENTRY_ACTION_MISSING:${action}`);
}
const domainCatalogPaths = {
  LiveOps: "RootDesk/MyDesk/LiveOps/Catalog/LiveOpsCatalogLogic.mlua",
  Objective: "RootDesk/MyDesk/Objectives/Catalog/ObjectiveCatalogLogic.mlua",
  Mail: "RootDesk/MyDesk/Mail/Catalog/MailCatalogLogic.mlua",
  Dialog: "RootDesk/MyDesk/Dialog/Catalog/DialogCatalogLogic.mlua",
  Operator: "RootDesk/MyDesk/Operator/Catalog/OperatorCatalogLogic.mlua",
};
for (const [domain, relativePath] of Object.entries(domainCatalogPaths)) {
  if (!fs.existsSync(path.join(ROOT, relativePath))) failures.push(`DOMAIN_CATALOG_MISSING:${domain}`);
}
for (const file of uiFiles) {
  const builder = UIBuilder.read(`ui/${file}`);
  if (!builder.listEntities().some((entity) => entity.path.endsWith("/SafeArea"))) failures.push(`SAFE_AREA_MISSING:${file}`);
}

const integrationAudits = {};
for (const [script, label] of (process.argv.includes("--skip-integration") ? [] : [
  ["tools/msw/audit_ui_qa.cjs", "UI_QA"],
  ["tools/msw/audit_localization.cjs", "LOCALIZATION"],
])) {
  const result = spawnSync(process.execPath, [path.join(ROOT, script)], { cwd: ROOT, encoding: "utf8" });
  integrationAudits[label] = result.status === 0;
  if (result.status !== 0) failures.push(`INTEGRATION_AUDIT_FAILED:${label}`);
}

const result = { ok: failures.length === 0, packageCount: expectedPackages.length, packageHashesVerified: expectedPackages.length - failures.filter((failure) => failure.includes("HASH") || failure.includes("ARCHIVE")).length, uiCounts, persistenceDomains: persistenceRows.length, rateLimits: rateRows.length, serverRequests: requestNames.length, integrationAudits, failures };
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
