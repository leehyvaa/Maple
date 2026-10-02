"use strict";

const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { spawnSync } = require("node:child_process");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { runPriority1BehaviorAudit } = require("./lib/audit_priority1_behavior.cjs");
const { inspectUiStructure, countObservations } = require("./lib/ui_structure_review.cjs");

const root = path.resolve(__dirname, "..", "..");
const failures = [];
const counts = {};
const structureReviews = [];

function projectPath(relative) { return path.join(root, ...relative.split("/")); }
function read(relative) { return fs.readFileSync(projectPath(relative), "utf8"); }
function requireFile(relative) {
  if (!fs.existsSync(projectPath(relative))) failures.push(`FILE_MISSING:${relative}`);
}
function requireSource(relative, pattern, label) {
  requireFile(relative);
  if (fs.existsSync(projectPath(relative)) && !pattern.test(read(relative))) failures.push(`SOURCE_MISSING:${label}`);
}
function forbidSource(relative, pattern, label) {
  requireFile(relative);
  if (fs.existsSync(projectPath(relative)) && pattern.test(read(relative))) failures.push(`SOURCE_FORBIDDEN:${label}`);
}
function load(name) {
  const builder = UIBuilder.read(projectPath(`ui/${name}`));
  counts[name] = builder.listEntities().length;
  return builder;
}
function requireEntity(builder, uiPath) {
  if (!builder.find(uiPath)) failures.push(`ENTITY_MISSING:${uiPath}`);
}
function requireComponent(builder, uiPath, component) {
  if (!builder.getComponent(uiPath, component)) failures.push(`COMPONENT_MISSING:${uiPath}:${component}`);
}
function requireDisabled(builder, uiPath) {
  const entity = builder.find(uiPath);
  if (!entity || entity.jsonString?.enable !== false) failures.push(`ENTITY_NOT_DISABLED:${uiPath}`);
}
function forbidPattern(builder, pattern, label) {
  const hits = builder.listEntities().map((entity) => entity.path || entity.Path || "").filter((value) => pattern.test(value));
  if (hits.length) failures.push(`LEGACY_STATIC_NODES:${label}:${hits.length}`);
}
function forbidInertVisibleSprites(builder, label, allowedPaths = []) {
  const allowed = new Set(allowedPaths);
  const entities = builder.listEntities();
  const hits = entities.filter((entity) => {
    if (allowed.has(entity.path) || entity.kind !== "SPR" || !entity.enable) return false;
    const sprite = builder.getComponent(entity.path, "MOD.Core.SpriteGUIRendererComponent");
    const ruid = sprite?.ImageRUID?.DataId || "";
    const hasChild = entities.some((candidate) => candidate.path.startsWith(`${entity.path}/`));
    const hasButton = builder.getComponent(entity.path, "MOD.Core.ButtonComponent") != null;
    return ruid === "" && !hasChild && !hasButton;
  });
  if (hits.length) failures.push(`INERT_VISIBLE_SPRITES:${label}:${hits.map((entity) => entity.path).join(",")}`);
}
function sha256(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex").toUpperCase();
}

const dispatch = load("ExpeditionDispatchUI.ui");
const dispatchScroll = "/ui/ExpeditionDispatchUI/ScreenRoot/Window/Content/MembersStep/MemberScroll";
requireEntity(dispatch, `${dispatchScroll}/ItemTemplate`);
requireComponent(dispatch, dispatchScroll, "script.RecycleScrollView");
for (let index = 1; index <= 5; index += 1) requireEntity(dispatch, `${dispatchScroll}/ItemTemplate/Star${index}`);
forbidPattern(dispatch, /\/MemberButton(?:0[1-9]|[12][0-9]|30)$/, "dispatch");

const dispatchView = "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua";
// The roster card painting (including the five authored promotion stars) moved into the dispatch
// roster view support in step 25, so the star-name contract is checked where the code now lives.
const dispatchRosterView = "RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchRosterViewSupportLogic.mlua";
for (let index = 1; index <= 5; index += 1) {
  requireSource(dispatchRosterView, new RegExp(`GetChildByName\\(\"Star${index}\"\\)`), `dispatch-star-${index}`);
}
forbidSource(dispatchView, /PromotionStar/, "dispatch-promotion-star-name");
forbidSource(dispatchRosterView, /PromotionStar/, "dispatch-roster-promotion-star-name");
forbidSource(dispatchView, /MemberButtons|MemberNameEntities|MemberStateEntities|MemberStarEntities|MemberCellHandlers/, "dispatch-recycle-legacy-state");
const dispatchPresenter = "RootDesk/MyDesk/Expedition/Presentation/ExpeditionDispatchRosterPresenterLogic.mlua";
requireSource(dispatchPresenter, /_CharacterAbilityStarPresenterLogic:Render\(/, "dispatch-ability-stars");
requireSource("RootDesk/MyDesk/Character/Presentation/CharacterAbilityStarPresenterLogic.mlua", /for index = 1, 5 do/, "dispatch-five-star-cap");
forbidSource(dispatchPresenter, /(?:for starIndex = 1, 3|math\.min\(3,)/, "dispatch-three-star-cap");

const maintenance = load("ExpeditionMaintenanceUI.ui");
const maintenanceScroll = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterRail/RosterScroll";
const maintenanceAvatar = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterTab/AvatarPanel/CharacterAvatar";
requireEntity(maintenance, `${maintenanceScroll}/ItemTemplate`);
requireComponent(maintenance, maintenanceScroll, "script.RecycleScrollView");
requireComponent(maintenance, maintenanceAvatar, "MOD.Core.AvatarGUIRendererComponent");
requireComponent(maintenance, maintenanceAvatar, "MOD.Core.CostumeManagerComponent");
for (const tab of ["Character", "Instructor", "Equipment", "Growth", "GrowthItems", "Special"]) {
  requireDisabled(maintenance, `/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/${tab}Tab/Content`);
}
forbidPattern(maintenance, /\/RosterButton(?:0[1-9]|[12][0-9]|30)$/, "maintenance");
forbidPattern(maintenance, /\/(?:Guardian|Scout|Mage)(?:Button|Avatar)$/, "maintenance-hidden-compatibility");
forbidSource("RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua",
  /GuardianButton|ScoutButton|MageButton|GuardianAvatar|ScoutAvatar|MageAvatar|CycleCharacter|RosterButtons|RosterCellHandlers/,
  "maintenance-recycle-legacy-state");

const mailbox = load("MailboxUI.ui");
const mailScroll = "/ui/MailboxUI/ScreenRoot/SafeArea/Window/ListPanel";
requireEntity(mailbox, `${mailScroll}/ItemTemplate`);
requireComponent(mailbox, mailScroll, "script.RecycleScrollView");
forbidPattern(mailbox, /\/MailButton[1-8]$/, "mailbox");
forbidSource("RootDesk/MyDesk/Market/UI/MailboxUILogic.mlua", /MailButtons|GetMailButtons|MailCellHandlers/, "mailbox-recycle-legacy-state");

const rewardSummary = load("RewardSummaryUI.ui");
const rewardScroll = "/ui/RewardSummaryUI/ScreenRoot/Window/ScrollViewport/Content";
requireEntity(rewardSummary, `${rewardScroll}/ItemTemplate`);
requireComponent(rewardSummary, rewardScroll, "script.RecycleScrollView");
forbidPattern(rewardSummary, /\/RowTemplate$/, "reward-summary");
forbidSource("RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua",
  /RowPool|AcquireRow|:Clone\(|ScrollLayoutGroupComponent/, "reward-summary-manual-pool");

const shop = load("ShopUI.ui");
requireComponent(shop, "/ui/ShopUI/ScreenRoot/Window/BottomBar/Pagination", "script.UICenteredPagination");
forbidSource("RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", /method void (?:PreviousPage|NextPage)\(/, "shop-legacy-pagination-methods");

const headquarters = load("HeadquartersUI.ui");
const settings = "/ui/HeadquartersUI/SettingsRoot/Window/Content";
for (const [name, component] of [
  ["VolumeSlider", "script.UISlider"],
  ["BGMVolumeSlider", "script.UISlider"],
  ["SFXVolumeSlider", "script.UISlider"],
]) requireComponent(headquarters, `${settings}/${name}`, component);
const languageGuide = headquarters.getComponent(`${settings}/LanguageDropdown/Btn`, "MOD.Core.TextGUIRendererComponent");
if (!languageGuide || languageGuide.Text !== "ui.settings.platform_language"
    || languageGuide.IsLocalizationKey !== true || languageGuide.AllowAutomaticTranslation !== true) {
  failures.push("NATIVE_LANGUAGE_GUIDANCE_MISSING");
}
if (headquarters.hasComponent(`${settings}/LanguageDropdown`, "script.UIDropdown")) {
  failures.push("CUSTOM_LANGUAGE_DROPDOWN_REMAINS");
}
requireComponent(headquarters, "/ui/HeadquartersUI/ScreenRoot/Window/LoadingSpinner", "script.UILoadingSpinner");
forbidSource("RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", /method void ToggleLanguageDropdown\(/, "headquarters-legacy-dropdown-toggle");

const party = load("PartyStatusHudUI.ui");
for (const side of ["PlayerPartyRoot", "RivalPartyRoot"]) {
  for (let index = 1; index <= 3; index += 1) {
    requireComponent(party, `/ui/PartyStatusHudUI/ScreenRoot/${side}/Member${index}/HPBar`, "script.UIFilledProgressBar");
  }
}

const toast = load("ToastGroup.ui");
requireEntity(toast, "/ui/ToastGroup/MaplestoryToast/Middle/InformText");
for (const name of ["LeftDeco", "MiddleDeco", "RightDeco"]) {
  requireSource("RootDesk/MyDesk/Shared/UIShell/Screen/MaplestoryToast.mlua", new RegExp(`self\\.${name}\\.Enable = true`), `toast-preserve-${name}`);
}
forbidSource("RootDesk/MyDesk/Shared/UIShell/Screen/MaplestoryToast.mlua", /self\.(?:LeftDeco|MiddleDeco|RightDeco)\.Enable = false/, "toast-static-decoration-disable");

const priorityQueueFiles = [
  "RootDesk/MyDesk/Shared/Common/PriorityQueue.mlua",
  "RootDesk/MyDesk/Shared/Common/CollectionFactoryLogic.mlua",
];
for (const file of priorityQueueFiles) requireFile(file);
requireSource(priorityQueueFiles[0], /@Struct[\s\S]*script PriorityQueue(?: extends Struct)?/, "priority-queue-annotation");
requireSource(priorityQueueFiles[1], /method PriorityQueue GetPriorityQueue\(\)/, "priority-queue-factory");
const pathfinding = "RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationPathfindingLogic.mlua";
requireSource(pathfinding, /_CollectionFactoryLogic:GetPriorityQueue\(\)/, "pathfinding-official-factory");
forbidSource(pathfinding, /\bPriorityQueue\(\)/, "pathfinding-struct-constructor");
const priorityQueueShadow = "RootDesk/MyDesk/Exploration/Auto/Support/AutoExplorationPriorityQueueShadowLogic.mlua";
requireSource(priorityQueueShadow, /RoutesEqual/, "pathfinding-full-route-shadow");
requireSource(priorityQueueShadow, /fallback=LEGACY[\s\S]*return legacy/, "pathfinding-legacy-fallback");

const uiDependencyFiles = [
  "UICompoundButtonStyleLogic.mlua", "UIStyleCheckBox.mlua", "UIStyleRadioButton.mlua",
  "UIStyleSwitch.mlua", "UIStyleToggle.mlua",
];
for (const file of uiDependencyFiles) requireFile(`RootDesk/MyDesk/Shared/UIShell/Widgets/${file}`);
for (const file of ["UICheckBoxStyleStruct.mlua", "UIRadioButtonStyleStruct.mlua",
  "UISwitchStyleStruct.mlua", "UIToggleStyleStruct.mlua"]) requireFile(`RootDesk/MyDesk/Shared/Common/${file}`);
forbidSource("RootDesk/MyDesk/Shared/UIShell/Widgets/UICompoundButtonStyleLogic.mlua", /_Util:/, "ui-component-util-dependency");

const registry = JSON.parse(read("tools/msw/builders/canonical_ui_registry.json"));
const expectedReferences = [
  "ReferenceUI.ui", "DefaultGroup.ui", "WoodReferenceButtonGroup.ui", "WoodReferenceDefaultGroup.ui",
  "WoodReferenceHUDGroup.ui", "WoodReferencePopupGroup.ui", "WoodReferenceToastGroup.ui",
].sort();
if (JSON.stringify([...(registry.referenceOnlyUi || [])].sort()) !== JSON.stringify(expectedReferences)) {
  failures.push("REFERENCE_REGISTRY_MISMATCH");
}
const overlap = (registry.productionUi || []).filter((file) => (registry.referenceOnlyUi || []).includes(file));
if (overlap.length) failures.push(`REFERENCE_PRODUCTION_OVERLAP:${overlap.join(",")}`);
requireSource("tools/msw/builders/refactor_priority1_ui.cjs", /registry\.productionUi/, "finalizer-production-allowlist");
forbidSource("tools/msw/builders/refactor_priority1_ui.cjs", /readdirSync\(UI_DIR\)/, "finalizer-directory-scan");
requireSource("tools/msw/builders/refactor_priority1_ui.cjs", /requireCanonicalTemplate/, "canonical-template-guard");
forbidSource("tools/msw/builders/refactor_priority1_ui.cjs", /builder\.rename\(/, "legacy-template-rename");
requireSource("tools/msw/builders/build_priority1_ui_suite.cjs", /uuidIdentityGuard/, "canonical-uuid-guard");
requireSource("tools/msw/builders/build_priority1_ui_suite.cjs", /referenceBoundaryGuard/, "canonical-reference-guard");
for (const uiName of registry.productionUi || []) {
  const builder = UIBuilder.read(projectPath(`ui/${uiName}`));
  const structure = inspectUiStructure(builder, uiName);
  failures.push(...structure.failures);
  structureReviews.push(structure);
  forbidInertVisibleSprites(builder, uiName,
    uiName === "ExpeditionMaintenanceUI.ui"
      ? ["/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid/EquipmentGridSlot1/MotionContent/Icon"]
      : []);
}

const { SAMPLE_BY_SCREEN, sampleStructureProfile } = require("./builders/lib/simplefantasy_catalog.cjs");
for (const screen of [
  "HeadquartersUI", "ExpeditionDispatchUI", "ExpeditionMaintenanceUI", "CharacterDetailUI",
  "ShopUI", "MailboxUI", "SkillChoiceUI", "RewardSummaryUI",
  "ExpeditionPresentationUI", "PartyStatusHudUI", "ManualExplorationUI", "AutoExplorationUI",
]) {
  if (!Array.isArray(SAMPLE_BY_SCREEN[screen]) || SAMPLE_BY_SCREEN[screen].length === 0) failures.push(`SIMPLEFANTASY_SAMPLE_PROFILE:${screen}`);
  else {
    const profile = sampleStructureProfile(screen);
    if (profile.structures.length !== SAMPLE_BY_SCREEN[screen].length
        || profile.structures.some((structure) => structure.entityCount <= 0)) {
      failures.push(`SIMPLEFANTASY_SAMPLE_STRUCTURE:${screen}`);
    }
  }
}
requireSource("tools/msw/builders/lib/apply_simplefantasy_theme.cjs", /sampleStructureProfile[\s\S]*sampleProfile/, "simplefantasy-sample-use");

const bindingTargets = [
  ["RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua", "AutoExplorationUIViewBindingLogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua", "ExpeditionDispatchUIViewBindingLogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua", "ExpeditionPresentationUIViewBindingLogic"],
  ["RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", "HeadquartersUIViewBindingLogic"],
  ["RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua", "ManualExplorationUIViewBindingLogic"],
  ["RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", "RewardSummaryUIViewBindingLogic"],
  ["RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", "ShopUIViewBindingLogic"],
];
for (const [view, binder] of bindingTargets) {
  requireSource(view, new RegExp(`local bindings = _${binder}:Resolve\\(\\)`), `view-binding-call-${binder}`);
  requireSource(view, /if bindings\.\w+ ~= nil then self\.\w+ = bindings\.\w+ end/, `view-owned-binding-apply-${binder}`);
  forbidSource(view, new RegExp(`_${binder}:Bind\\(self\\)`), `view-binding-injection-${binder}`);
  forbidSource(view, /PRIORITY1-UI-BINDING-RECOVERY|SupportRecoverPriority1UiBindings/, `legacy-binding-recovery-${binder}`);
  const binderPath = `RootDesk/MyDesk/Shared/UIShell/Bindings/${binder}.mlua`;
  requireFile(binderPath);
  requireSource(binderPath, /_EntityService:GetEntity\("[0-9a-f-]{36}"\)/, `uuid-binding-${binder}`);
  requireSource(binderPath, /method table Resolve\(\)/, `read-only-binding-resolver-${binder}`);
  requireSource(binderPath, /return bindings/, `binding-result-${binder}`);
  forbidSource(binderPath, /method boolean Bind\(|\bview\./, `reverse-view-binding-${binder}`);
  forbidSource(binderPath, /GetEntityByPath/, `path-binding-${binder}`);
}

// Owner-approved policy (2026-09-27): review growth; fail on actual structure defects.
const uiPolicy = JSON.parse(read("tools/msw/audit_baseline.json")).uiReviewPolicy;
const countReview = Object.entries(counts).map(([name, count]) =>
  countObservations(name, count, uiPolicy?.countReviewReferences));

const manifest = JSON.parse(read("tools/msw/package_adoption_manifest.json"));
const priority1PackageNames = new Set(["RecycleScrollView", "MapleStoryToast", "UIComponent", "SimpleFantasy", "Collections"]);
const packageEntries = Object.entries(manifest.packages || {}).filter(([name]) => priority1PackageNames.has(name));
if (packageEntries.length !== 5) failures.push("PACKAGE_MANIFEST:expected=5");
for (const [name, entry] of packageEntries) {
  const archive = path.join(manifest.sourceRoot, ...entry.archiveRelativePath.split("/"));
  if (!fs.existsSync(archive)) failures.push(`PACKAGE_ARCHIVE_MISSING:${name}`);
  else if (sha256(archive) !== entry.archiveSha256.toUpperCase()) failures.push(`PACKAGE_HASH_MISMATCH:${name}`);
  if (!Array.isArray(entry.localPatches)) failures.push(`PACKAGE_PATCH_DISCLOSURE_MISSING:${name}`);
}

for (const excluded of [
  "RootDesk/MyDesk/Shared/UIShell/Widgets/RecycleViewTest.mlua",
  "RootDesk/MyDesk/Shared/UIShell/Widgets/PressToNotify.mlua",
  "RootDesk/MyDesk/Shared/UIShell/Widgets/Util.mlua",
  "RootDesk/MyDesk/Shared/UIShell/Widgets/UINumberPadInput.mlua",
]) {
  if (fs.existsSync(projectPath(excluded))) failures.push(`EXCLUDED_FILE_PRESENT:${excluded}`);
}

const behavior = process.argv.includes("--algorithm-experiment")
  ? runPriority1BehaviorAudit(root)
  : { skipped: true, reason: "JS model experiment; runtime Dijkstra fixtures remain authoritative", failures: [] };
for (const failure of behavior.failures) failures.push(`PRIORITY_QUEUE_GOLDEN:${failure}`);

const integrationAudits = {};
for (const [script, label] of (process.argv.includes("--skip-integration") ? [] : [
  ["tools/msw/audit_ui_qa.cjs", "UI_QA"],
  ["tools/msw/audit_localization.cjs", "LOCALIZATION"],
])) {
  const result = spawnSync(process.execPath, [projectPath(script)], { cwd: root, encoding: "utf8" });
  integrationAudits[label] = result.status === 0;
  if (result.status !== 0) failures.push(`INTEGRATION_AUDIT_FAILED:${label}`);
}

console.log(JSON.stringify({
  ok: failures.length === 0,
  counts,
  countReview,
  structureReviews,
  packageCount: packageEntries.length,
  packageHashesVerified: packageEntries.length - failures.filter((failure) => failure.startsWith("PACKAGE_")).length,
  behavior,
  integrationAudits,
  failures,
}, null, 2));
process.exitCode = failures.length === 0 ? 0 : 1;
