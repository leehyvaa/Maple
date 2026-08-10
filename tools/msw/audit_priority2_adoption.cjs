"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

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
for (const required of ["ScreenRoot/Window/GeneralTab", "ScreenRoot/Window/MarketTab", "ScreenRoot/Window/DetailPanel/ClaimButton"]) {
  if (![...mailboxPaths].some((entityPath) => entityPath.endsWith(`/${required}`))) failures.push(`MAILBOX_SHELL_MISSING:${required}`);
}

const persistenceRows = rows("RootDesk/MyDesk/Data/Catalogs/PersistenceDomainData.csv");
for (const key of ["QuestProgress", "AchievementProgress", "GeneralMail", "GameplayFactOutbox"]) {
  if (!persistenceRows.some((row) => row.split(",")[1] === key)) failures.push(`PERSISTENCE_DOMAIN_MISSING:${key}`);
}

const rateRows = rows("RootDesk/MyDesk/Data/Catalogs/RequestRateLimitData.csv");
const rateNames = rateRows.map((row) => row.split(",")[0]);
const requestNames = [];
for (const file of walk(path.join(ROOT, "RootDesk/MyDesk")).filter((file) => file.endsWith(".mlua"))) {
  const text = fs.readFileSync(file, "utf8");
  for (const match of text.matchAll(/@ExecSpace\("Server"\)[\s\S]{0,100}?method\s+\w+\s+(Request\w+)\s*\(/g)) requestNames.push(match[1]);
}
for (const request of requestNames) if (!rateNames.includes(request)) failures.push(`RATE_LIMIT_MISSING:${request}`);
for (const rate of rateNames) if (!requestNames.includes(rate)) failures.push(`RATE_LIMIT_ORPHAN:${rate}`);
if (new Set(rateNames).size !== rateNames.length) failures.push("RATE_LIMIT_DUPLICATE");

const priority2Roots = ["Dialog", "LiveOps", "Mail", "Objectives", "Operator", "Priority2"];
for (const rootName of priority2Roots) {
  for (const file of walk(path.join(ROOT, "RootDesk/MyDesk", rootName)).filter((file) => file.endsWith(".mlua"))) {
    const text = fs.readFileSync(file, "utf8");
    if (text.includes("_AdminLogic")) failures.push(`PACKAGE_ADMIN_LEAK:${path.relative(ROOT, file)}`);
    if (text.includes("_DataStorageService")) failures.push(`DIRECT_STORAGE_LEAK:${path.relative(ROOT, file)}`);
  }
}
const adapter = read("RootDesk/MyDesk/Shared/Storage/Priority2SharedStorageLogic.mlua");
if (!adapter.includes("_DataStorageService")) failures.push("SHARED_STORAGE_ADAPTER_MISSING");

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
const generalMail = read("RootDesk/MyDesk/Mail/Application/GeneralMailLogic.mlua");
if (!generalMail.includes("data.mails[mailId]") || generalMail.includes("ipairs(data.mails)")) failures.push("GENERAL_MAIL_NOT_VERSIONED_MAP");
const p2Bridge = read("RootDesk/MyDesk/Shared/Networking/GameRequestBridgePriority2Logic.mlua");
if (!p2Bridge.includes("method string EncodeListPayload") || !p2Bridge.includes("preserve [] explicitly")) {
  failures.push("EMPTY_LIST_JSON_ADAPTER_MISSING");
}
const p2Catalog = read("RootDesk/MyDesk/Priority2/Catalog/Priority2CatalogLogic.mlua");
if (!/@ExecSpace\("ServerOnly"\)\s*method boolean EnsureLoaded\(\)/.test(p2Catalog)
  || !/@ExecSpace\("ServerOnly"\)\s*method void OnBeginPlay\(\)/.test(p2Catalog)) {
  failures.push("PRIORITY2_CATALOG_EXECSPACE_INVALID");
}

const coordinator = read("RootDesk/MyDesk/Shared/UIShell/UIScreenCoordinatorLogic.mlua");
for (const action of ["OPEN_LIVEOPS", "OPEN_OBJECTIVES", "OPEN_DIALOG", "OPEN_OPERATIONS_ADMIN", "OPEN_OPERATOR_COMMAND"]) {
  if (!coordinator.includes(`handlers.${action}`)) failures.push(`NAVIGATION_ROUTE_MISSING:${action}`);
}

const result = { ok: failures.length === 0, packageCount: expectedPackages.length, packageHashesVerified: expectedPackages.length - failures.filter((failure) => failure.includes("HASH") || failure.includes("ARCHIVE")).length, uiCounts, persistenceDomains: persistenceRows.length, rateLimits: rateRows.length, serverRequests: requestNames.length, failures };
console.log(JSON.stringify(result, null, 2));
if (!result.ok) process.exitCode = 1;
