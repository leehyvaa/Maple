"use strict";

const path = require("node:path");
const { collectMethodBlocks, stripMluaForScan, scanMluaTokens } = require("./audit_mlua_extract.cjs");

const directWriterWhitelist = new Set([
  "tools/msw/builders/dataset_generation_support.cjs",
  "tools/msw/builders/generate_class_roles.cjs",
  "tools/msw/builders/generate_domain_fixtures.cjs",
  "tools/msw/generate_priority1_view_bindings.cjs",
]);

const forbiddenStorageDomains = new Set([
  "TransferMarketLogic", "AllianceLogic", "ChampionsLeagueLogic", "CommerceEntitlementLogic",
  "FacilityLogic", "GrowthLogic", "ManualExplorationLogic", "AutoExplorationLogic", "SettlementLogic",
  "CharacterDomainLogic", "CharacterMetaDomainLogic",
]);

const classBudgets = Object.freeze({
  UI:{lines:900,methods:80},BRIDGE:{lines:1000,methods:90},APPLICATION:{lines:750,methods:45},
  DOMAIN:{lines:600,methods:35},POLICY:{lines:750,methods:65},CATALOG:{lines:850,methods:45},
  REPOSITORY:{lines:550,methods:60},REGISTRY:{lines:350,methods:25},STORAGE:{lines:500,methods:30},
  PRESENTATION:{lines:450,methods:35},AGGREGATE:{lines:500,methods:30},COMPONENT:{lines:900,methods:50},
  FACADE_OR_SERVICE:{lines:750,methods:50},SUPPORT:{lines:650,methods:40},LOADER:{lines:700,methods:20},
  FIXTURE:{lines:900,methods:60},VALIDATOR:{lines:700,methods:40},FACADE:{lines:750,methods:70},
  CODEC:{lines:450,methods:20},UTIL:{lines:250,methods:20},UISHELL:{lines:250,methods:20},
  // Composition roots (dependency-cycle plan 2026-09-27) keep the shell budget; the role must not become a budget escape.
  UI_COMPOSITION:{lines:250,methods:20},BRIDGE_COMPOSITION:{lines:250,methods:20},
  SERVER_COMPOSITION:{lines:250,methods:20},
});

const classBudgetOverrides = Object.freeze({
  ManualExplorationLogic:{lines:450,methods:70},
  AutoExplorationLogic:{lines:500,methods:75},
  SkillCatalogLogic:{lines:60,methods:6},
});

const regressionScripts = Object.freeze([
  ["architecture_contract_regression.cjs","ARCHITECTURE_CONTRACT_REGRESSION_FAILED"],
  ["audit_security_hardening.cjs","SECURITY_HARDENING_AUDIT_FAILED"],
  ["dataset_generation_regression.cjs","DATASET_GENERATION_REGRESSION_FAILED"],
  ["locale_catalog_regression.cjs","LOCALE_CATALOG_REGRESSION_FAILED"],
  ["combat_regression.cjs","COMBAT_REGRESSION_FAILED"],
  ["combat_defeat_regression.cjs","COMBAT_DEFEAT_REGRESSION_FAILED"],
  ["character_generation_fingerprint.cjs","CHARACTER_GENERATION_FINGERPRINT_FAILED"],
  ["personality_catalog_regression.cjs","PERSONALITY_CATALOG_REGRESSION_FAILED"],
  ["codec_sunset_status.cjs","CODEC_SUNSET_STATUS_FAILED"],
  ["codec_rewrite_completion.cjs","CODEC_REWRITE_COMPLETION_FAILED"],
  ["weapon_reach_alignment.cjs","WEAPON_REACH_ALIGNMENT_FAILED"],
  ["audit_phase10_data.cjs","PHASE10_DATA_AUDIT_FAILED"],
  ["audit_avatar_motion_contract.cjs","AVATAR_MOTION_CONTRACT_AUDIT_FAILED"],
  ["audit_worldshop_entitlement_adapter.cjs","WORLDSHOP_ENTITLEMENT_ADAPTER_AUDIT_FAILED"],
  ["audit_canonical_dungeon_content.cjs","CANONICAL_DUNGEON_CONTENT_AUDIT_FAILED"],
  ["audit_weapon_sources.cjs","WEAPON_SOURCE_AUDIT_FAILED"],
  ["weapon_launch_regression.cjs","WEAPON_LAUNCH_REGRESSION_FAILED"],
  ["audit_skill_sources.cjs","SKILL_SOURCE_AUDIT_FAILED"],
  ["audit_skill_presentation_coverage.cjs","SKILL_PRESENTATION_COVERAGE_AUDIT_FAILED"],
  ["audit_builder_header_drift.cjs","BUILDER_HEADER_DRIFT_AUDIT_FAILED"],
  ["audit_self_call_resolution.cjs","SELF_CALL_RESOLUTION_AUDIT_FAILED"],
  ["exploration_node_layout_regression.cjs","EXPLORATION_NODE_LAYOUT_REGRESSION_FAILED"],
  ["dimensional_invasion_regression.cjs","DIMENSIONAL_INVASION_REGRESSION_FAILED"],
  ["rival_symmetry_ai_regression.cjs","RIVAL_SYMMETRY_AI_REGRESSION_FAILED"],
  ["audit_ui_qa.cjs","UI_QA_AUDIT_FAILED"],
  ["audit_ui_motion_input.cjs","UI_MOTION_INPUT_AUDIT_FAILED"],
  ["audit_localization.cjs","LOCALIZATION_AUDIT_FAILED"],
  ["audit_priority1_adoption.cjs","PRIORITY1_ADOPTION_AUDIT_FAILED"],
  ["audit_priority2_adoption.cjs","PRIORITY2_ADOPTION_AUDIT_FAILED"],
  ["audit_magic_engraving.cjs","MAGIC_ENGRAVING_AUDIT_FAILED"],
]);

const facadeLowerLayerRules = Object.freeze([
  ["MasterDataRepositoryLogic", (name) => new Set([
    "CalendarRuleCatalogLogic","CharacterProgressionRepositoryLogic","CharacterLifecycleCatalogLogic",
    "SkillGrowthRuleCatalogLogic","AutoExplorationPolicyCatalogLogic","CombatDefinitionRepositoryLogic",
    "DungeonContentRepositoryLogic","DungeonCombatCatalogLogic","MasterDataValueLogic",
  ]).has(name)],
  ["AllianceLogic", (name) => /^Alliance.*(?:Domain|Policy|Catalog)Logic$/.test(name)],
  ["ChampionsLeagueLogic", (_name,file) => file.includes("RootDesk/MyDesk/Champions/")],
  ["FacilityLogic", (_name,file) => file.includes("RootDesk/MyDesk/Facility/")],
  ["HeadlessCombatLogic", (name) => /^HeadlessCombat.+Logic$/.test(name)&&name!=="HeadlessCombatLogic"],
  ["AutoExplorationLogic", (_name,file) => file.includes("RootDesk/MyDesk/Exploration/Auto/")],
  ["ManualExplorationLogic", (_name,file) => /RootDesk\/MyDesk\/Exploration\/(?:Application|Domain|Presentation)\//.test(file)],
  ["SkillCatalogLogic", (_name,file) => file.includes("RootDesk/MyDesk/Skill/")],
  ["ExpeditionPresentationUILogic", (_name,file) => file.includes("RootDesk/MyDesk/Replay/Expedition")],
  ["ExpeditionMaintenanceUILogic", (name) => new Set([
    "ExpeditionMaintenanceRosterPolicyLogic","ExpeditionMaintenanceGrowthItemPolicyLogic",
    "ExpeditionMaintenanceGrowthPolicyLogic","ExpeditionMaintenancePresenterLogic",
    "ExpeditionMaintenanceActionControllerLogic","ExpeditionMaintenanceSpecialFormationViewLogic",
  ]).has(name)],
  ["ExpeditionDispatchUILogic", (name) => new Set([
    "ExpeditionDispatchSelectionPolicyLogic","ExpeditionDispatchRosterPresenterLogic",
  ]).has(name)],
  ["ManualExplorationUILogic", (name) => new Set([
    "ManualExplorationMapViewPolicyLogic","ManualExplorationMapPresenterLogic",
    "ManualExplorationActivityPresenterLogic","ManualExplorationRequestViewPolicyLogic",
  ]).has(name)],
]);

function generatorDirectWriteOperations(relative, text) {
  if (relative.startsWith("tools/msw/tests/") && /\.test\.cjs$/.test(relative)) return [];
  if (!/(?:generate|generation|sync)/i.test(path.basename(relative)) || directWriterWhitelist.has(relative)) return [];
  return [...new Set([...text.matchAll(/\b(?:fs\s*\.\s*)?(writeFileSync|renameSync)\s*\(/g)].map(match=>match[1]))];
}

function hasRuidLiteral(relativeFile, text, packageRuidLiteralFiles) {
  return /["'](?:thumbnail:\/\/)?[0-9a-f]{32}["']/i.test(text) && !packageRuidLiteralFiles.has(relativeFile);
}

function hasLegacyContentLiteral(text) {
  return /["']char-(?:guardian|scout|mage)["']|리온|로빈|루미|EQ_STARTER_/i.test(text);
}

function directDataServiceViolation(name, text) {
  return text.includes("_DataService") && !/(?:CatalogLogic|RepositoryLogic|RegistryLogic|ValidatorLogic|PolicyLogic)$/.test(name);
}

function directDataStorageViolation(name, text) {
  return text.includes("_DataStorageService") && !/(?:Storage(?:Batch)?Logic|DBManagerComponent|SaveCoordinatorComponent)$/.test(name);
}

function codeTextLiteralViolation(line) {
  return !/^\s*--/.test(line) && /"(?:\\.|[^"\\])*[가-힣](?:\\.|[^"\\])*"/.test(line);
}

function uiExecSpaceViolationLines(text) {
  const violations = [];
  const syntax = stripMluaForScan(text);
  const declaration = /^\s*script\s+\w+\s+extends\s+(\w+)/m.exec(syntax);
  const logic = declaration?.[1] === "Logic"
    && /^\s*@Logic\s*$/m.test(syntax.slice(0, declaration.index));
  // Comments cannot impersonate an annotation; keep strings only where the real annotation needs them.
  let cursor = 0;
  const chunks = [];
  for (const token of scanMluaTokens(text).filter(token => token.kind === "comment")) {
    chunks.push(text.slice(cursor, token.start), text.slice(token.start, token.end).replace(/[^\r\n]/g, " "));
    cursor = token.end;
  }
  chunks.push(text.slice(cursor));
  const lines = chunks.join("").split(/\r?\n/);
  const lifecycle = new Set(["OnInitialize", "OnBeginPlay", "OnUpdate", "OnEndPlay", "OnDestroy",
    "OnMapEnter", "OnMapLeave", "OnSyncProperty"]);
  for (const block of collectMethodBlocks(syntax)) {
    const index = block.declarationLine - 1;
    let previous=index-1;
    const spaces = [];
    while (previous>=0) {
      const annotation=lines[previous].trim();
      if (annotation==="") { previous-=1; continue; }
      if (!annotation.startsWith("@")) break;
      const space = /^@ExecSpace\("([^"]+)"\)$/.exec(annotation);
      if (space) spaces.push(space[1]);
      previous-=1;
    }
    const clientOnly = spaces.length === 1 && spaces[0] === "ClientOnly";
    const clientRpc = spaces.length === 1 && spaces[0] === "Client" && logic
      && /^\s*method\b/.test(lines[index]) && !lifecycle.has(block.name);
    if (!clientOnly && !clientRpc) violations.push(index+1);
  }
  return violations;
}

function uiSessionResetMissing(name, text) {
  return /UILogic$/.test(name) && !/\bmethod\s+void\s+ResetSession\s*\(/.test(text);
}

function roleFolderMismatch({ registryLoaded, registered, role, actualLeaf, allowedFolders,
  isSharedImplementation, exempt }) {
  return registryLoaded && registered && !isSharedImplementation && !exempt
    && allowedFolders != null && !allowedFolders.has(actualLeaf)
    ? { role, actualLeaf } : null;
}

function presentationReferencesFromMlua(text, localizedKeys) {
  const references = new Set();
  const directKeys = [];
  for (const match of text.matchAll(/_PresentationCopyCatalogLogic:Text\("([^"]+)"\)/g)) {
    directKeys.push(match[1]);
    references.add(match[1]);
  }
  for (const match of text.matchAll(/["'](ui\.[a-z0-9_.-]+)["']/gi)) {
    if (localizedKeys.has(match[1])) references.add(match[1]);
  }
  // Generated preview data stores explicit locale:<key> values and the recursive resolver
  // consumes that prefix. Credit encoded references only when the matching resolver exists.
  const code = stripMluaForScan(text);
  const resolver = collectMethodBlocks(code).find(block => block.name === "ResolveLocaleReferences"
    && /^table\s+values$/.test(block.params.trim()));
  const rawBody = resolver ? text.split(/\r?\n/).slice(resolver.bodyStart, resolver.end).join("\n") : "";
  const codeBody = resolver ? code.split(/\r?\n/).slice(resolver.bodyStart, resolver.end).join("\n") : "";
  const realPrefixTest = [...rawBody.matchAll(/string\.sub\(value,\s*1,\s*7\)\s*==\s*"locale:"/g)]
    .some(match => codeBody.slice(match.index, match.index + "string.sub".length) === "string.sub");
  if (resolver && realPrefixTest
      && /_PresentationCopyCatalogLogic:Text\(string\.sub\(value,\s*8\)\)/.test(codeBody)) {
    for (const match of text.matchAll(/"locale:(ui\.[a-z0-9_.-]+)"/gi)) {
      if (localizedKeys.has(match[1])) references.add(match[1]);
    }
  }
  // Screen-local copy helpers such as `method string T(string key) return _PresentationCopyCatalogLogic:Text("ui.facility.clinic." .. key)`
  // are the project's standard way to address a key family. A literal call `self:T("available")` is a
  // static reference to "ui.facility.clinic.available"; only calls with a literal argument count, so a
  // computed argument (`self:T("grade_" .. n)`) never hides an unused key.
  for (const helper of text.matchAll(/method\s+string\s+([A-Za-z0-9_]+)\s*\(\s*string\s+([A-Za-z0-9_]+)\s*\)([\s\S]*?)\n\s*end\b/g)) {
    const [, name, parameter, body] = helper;
    const prefix = body.match(new RegExp(`_PresentationCopyCatalogLogic:Text\\("(ui\\.[a-z0-9_.-]+\\.)"\\s*\\.\\.\\s*${parameter}\\s*\\)`, "i"));
    if (!prefix) continue;
    for (const call of text.matchAll(new RegExp(`[:.]${name}\\(`, "g"))) {
      // Take the balanced argument text; a literal or a literal choice (`cond and "a" or "b"`) is static,
      // any concatenation is computed and adds nothing.
      let depth = 1, index = call.index + call[0].length, argument = "";
      while (index < text.length && depth > 0) {
        const c = text[index];
        if (c === "(") depth += 1;
        else if (c === ")") depth -= 1;
        if (depth > 0) argument += c;
        index += 1;
      }
      if (argument.includes("..")) continue;
      for (const literal of argument.matchAll(/"([A-Za-z0-9_.-]+)"/g)) {
        const key = prefix[1] + literal[1];
        if (localizedKeys.has(key)) references.add(key);
      }
    }
  }
  return { references, directKeys };
}

function presentationLocaleKeyColumns(header) {
  const columns = [];
  for (let index=0; index<header.length; index+=1) {
    if (/^(?:labelKey|localeKey|titleKey|descriptionKey|textKey|title|description)$/i.test(header[index]||"")) columns.push(index);
  }
  return columns;
}

function applicationPeerViolation(name, dep) {
  return /ApplicationLogic$/.test(name) && /ApplicationLogic$/.test(dep);
}

function layerDirectionViolation(name, dep) {
  if (/UILogic$/.test(name)&&/(?:ApplicationLogic|DomainLogic|StorageLogic)$/.test(dep)) return true;
  if (/BridgeComponent$/.test(name)&&/(?:DomainLogic|StorageLogic)$/.test(dep)) return true;
  if (/(?:CatalogLogic|RepositoryLogic|RegistryLogic)$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent|StorageLogic)$/.test(dep)) return true;
  if (/(?:DomainLogic|PolicyLogic|RulesLogic)$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent|StorageLogic)$/.test(dep)) return true;
  if (/StorageLogic$/.test(name)&&(/(?:ApplicationLogic|UILogic|BridgeComponent)$/.test(dep)||forbiddenStorageDomains.has(dep))) return true;
  if (/Component$/.test(name)&&!/BridgeComponent$/.test(name)&&/(?:ApplicationLogic|UILogic|BridgeComponent)$/.test(dep)) return true;
  return false;
}

function facadeBackReferenceViolation(name, relativeFile, dep) {
  return facadeLowerLayerRules.some(([facade,matches]) => dep===facade && matches(name,relativeFile));
}

function classBudget(name, role) {
  return classBudgetOverrides[name] || classBudgets[role] || null;
}

function classMethodBudgetFailure(name, role, text) {
  const budget=classBudget(name,role);
  if (!budget) return null;
  const methods=[...text.matchAll(/^\s*method\s+/gm)].length;
  return methods>budget.methods ? {actual:methods,limit:budget.methods} : null;
}

function supportContractStale(name, classes, roleOf, supportContracts) {
  return supportContracts.map.has(name) && (!classes.has(name) || roleOf(name)!=="SUPPORT");
}

function roleAllows(roleDependencyMap, fromRole, toRole) {
  if (!roleDependencyMap.has(fromRole)) return true;
  const allowed=roleDependencyMap.get(fromRole);
  return allowed===null || allowed.has(toRole);
}

function collectAuthorizingDispatchHelpers(supportLogicText) {
  return [...supportLogicText.matchAll(/method void (Dispatch[A-Za-z0-9_]+)\(/g)]
    .filter(([,name])=>{
      const start=supportLogicText.indexOf(`method void ${name}(`);
      const next=supportLogicText.indexOf("@ExecSpace",start);
      const body=supportLogicText.slice(start,next>0?next:supportLogicText.length);
      return /self:Authorize(Mutation|Read|Bootstrap)\(/.test(body);
    })
    .map(([,name])=>`_GameRequestBridgeSupportLogic:${name}(`);
}

function methodBody(text, methodName) {
  const marker=`method void ${methodName}(`;
  const start=text.indexOf(marker);
  if (start<0) return "";
  const next=text.indexOf("@ExecSpace",start);
  return text.slice(start,next>0?next:text.length);
}

function hasAuthorizedLeafDelegation(body, bridgeTexts, authorizingDispatchHelpers) {
  if (!body.includes("senderUserId")) return false;
  for (const match of body.matchAll(/_GameRequestBridge([A-Za-z0-9_]+)Logic:([A-Za-z0-9_]+)\(/g)) {
    const leafText=bridgeTexts.get(`GameRequestBridge${match[1]}Logic.mlua`) || "";
    const leafBody=methodBody(leafText,match[2]);
    if (leafBody && authorizingDispatchHelpers.some(call=>leafBody.includes(call))) return true;
    if (leafBody && /Authorize(?:Mutation|Read|Bootstrap)\(/.test(leafBody)) return true;
  }
  return false;
}

function rpcAuthorizationStatus(text, methodName, supportLogicText, bridgeTexts) {
  const body=methodBody(text,methodName);
  if (!body) return {found:false,authorized:false,direct:false,dispatch:false,delegated:false};
  const direct=/Authorize(?:Mutation|Read|Bootstrap)\(/.test(body);
  const helpers=collectAuthorizingDispatchHelpers(supportLogicText);
  const dispatch=helpers.some(call=>body.includes(call));
  const delegated=hasAuthorizedLeafDelegation(body,bridgeTexts,helpers);
  return {found:true,authorized:direct||dispatch||delegated,direct,dispatch,delegated};
}

function methodLineCount(text, methodName) {
  return collectMethodBlocks(text).find(block=>block.name===methodName) || null;
}

module.exports = {
  directWriterWhitelist,
  generatorDirectWriteOperations,
  hasRuidLiteral,
  hasLegacyContentLiteral,
  directDataServiceViolation,
  directDataStorageViolation,
  codeTextLiteralViolation,
  uiExecSpaceViolationLines,
  uiSessionResetMissing,
  roleFolderMismatch,
  presentationReferencesFromMlua,
  presentationLocaleKeyColumns,
  applicationPeerViolation,
  layerDirectionViolation,
  facadeBackReferenceViolation,
  classBudget,
  classMethodBudgetFailure,
  supportContractStale,
  roleAllows,
  collectAuthorizingDispatchHelpers,
  rpcAuthorizationStatus,
  methodBody,
  methodLineCount,
  regressionScripts,
};
