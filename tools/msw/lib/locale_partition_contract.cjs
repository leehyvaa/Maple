"use strict";

const DATASETS = Object.freeze([
  Object.freeze({ name: "LocaleGeneratedUIData", owner: "PresentationAsset", id: "415beed1-987a-4c9a-b533-876af055e059" }),
  Object.freeze({ name: "LocaleAdventureData", owner: "Adventure", id: "ca0b3540-430b-4b2f-b522-009c838dec57" }),
  Object.freeze({ name: "LocaleHeadquartersData", owner: "Headquarters", id: "6abd58ee-e186-493c-b63d-f1d50cedde0e" }),
  Object.freeze({ name: "LocaleCharacterData", owner: "Character", id: "cb4c42a9-986e-4113-af81-afe5e1052854" }),
  Object.freeze({ name: "LocaleEconomyData", owner: "Economy", id: "b14f2f05-4446-4e02-a627-ad98b5ae68fc" }),
  Object.freeze({ name: "LocaleLiveServiceData", owner: "LiveService", id: "c649a8a9-b6dd-4690-9b46-2d4fa157a9ea" }),
  Object.freeze({ name: "LocaleOperationsData", owner: "Operations", id: "93bca11a-6c26-4544-b30f-49f1cd852239" }),
  Object.freeze({ name: "LocaleCoreExperienceData", owner: "CoreExperience", id: "dd47ef78-cedb-4267-b179-8b6e583c0dff" }),
]);

const CONTRACT = Object.freeze({
  version: 2,
  layout: "partitioned",
  singleDataset: "LocaleData",
  retiredDatasets: Object.freeze([]),
  datasets: DATASETS,
  targets: Object.freeze(DATASETS.map((dataset) => dataset.name)),
  rules: Object.freeze([
    Object.freeze({
      id: "generated-ui",
      owner: "PresentationAsset",
      target: "LocaleGeneratedUIData",
      prefixes: Object.freeze(["ui.asset.", "ui.sound."]),
    }),
    Object.freeze({
      id: "adventure",
      owner: "Adventure",
      target: "LocaleAdventureData",
      prefixes: Object.freeze([
        "ui.manual.", "ui.minigame.", "ui.auto.", "ui.autobattler.", "ui.expedition.", "ui.dispatch.", "ui.loading.",
        "ui.coordinator.", "ui.report.", "ui.reward_summary.", "ui.boss_victory.", "ui.runhistory.", "ui.warehouse.",
        "ui.partyhud.", "ui.combat.", "ui.equipment.", "ui.monster_info.",
        "dungeon.", "monster.", "trap.", "modifier.", "event.", "report.",
        "exploration.", "expedition.", "combat.", "replay.", "settlement.",
      ]),
    }),
    Object.freeze({
      id: "headquarters",
      owner: "Headquarters",
      target: "LocaleHeadquartersData",
      prefixes: Object.freeze([
        "ui.headquarters.", "ui.facility.", "ui.maintenance.", "ui.growthqueue.",
        "ui.engraving.",
        // Soul stones (2026-10-22) replace equipment engraving and share its maintenance/warehouse screens.
        "ui.soulstone.",
        "ui.p2.home.",
        "headquarters.", "facility.", "alliance.", "ui.alliance.",
        // Expedition league is the product-home core loop, so its copy lives with headquarters.
        "ui.league.", "league_tier.", "league_tier_short.", "league_theme.", "league_team.",
        // The expedition identity (name + mark) is set from the product-home first-play gate,
        // and league_emblem.* names the crests the picker shows.
        "ui.profile.", "ui.expeditionheader.", "league_emblem.",
      ]),
    }),
    Object.freeze({
      id: "character",
      owner: "Character",
      target: "LocaleCharacterData",
      prefixes: Object.freeze([
        "ui.character.", "ui.recruit.", "ui.skillchoice.", "ui.skillmastery.", "ui.skillstone.", "ui.growthitem.",
        "skill.", "equipment.", "status.", "role.",
        "character.", "inventory.", "growth.", "personality.",
      ]),
    }),
    Object.freeze({
      id: "economy",
      owner: "Economy",
      target: "LocaleEconomyData",
      prefixes: Object.freeze([
        "ui.shop.", "ui.market.", "ui.mailbox.", "ui.p2.mail.", "ui.crystal.", "ui.scout.", "ui.random.",
        "shop.", "entitlement.", "market.", "mail.", "currency.",
      ]),
    }),
    Object.freeze({
      id: "live-service",
      owner: "LiveService",
      target: "LocaleLiveServiceData",
      prefixes: Object.freeze([
        "ui.season.", "ui.p2.objectives.", "ui.p2.liveops.",
        "liveops.", "champions.", "champions_slot.",
        "season.", "objective.", "achievement.",
      ]),
    }),
    Object.freeze({
      id: "operations",
      owner: "Operations",
      target: "LocaleOperationsData",
      prefixes: Object.freeze([
        "ui.p2.admin.", "ui.p2.admin2.", "ui.p2.command.", "ui.ops.tour.", "ui.background_showcase.", "command.", "operator.", "admin.", "support.discord.",
      ]),
    }),
    Object.freeze({
      id: "core-experience",
      owner: "CoreExperience",
      target: "LocaleCoreExperienceData",
      prefixes: Object.freeze([
        "ui.settings.", "ui.support.", "ui.p2.common.", "ui.p2.dialog.",
        "dialog.", "error.", "foundation.", "settings.", "common.",
      ]),
    }),
  ]),
});

function matchesRule(key, rule) {
  return (rule.exactKeys || []).includes(key) || (rule.prefixes || []).some((prefix) => key.startsWith(prefix));
}

function evaluateLocaleRoutes(entries, contract = CONTRACT, options = {}) {
  const diagnostics = [];
  const assignments = new Map();
  const plannedTargets = Object.fromEntries(contract.targets.map((target) => [target, 0]));
  const ruleIds = new Set();
  const enforceLayout = options.enforceLayout !== false;
  for (const rule of contract.rules) {
    if (ruleIds.has(rule.id)) diagnostics.push(`LOCALE_ROUTE_RULE_ID_DUPLICATE:${rule.id}`);
    ruleIds.add(rule.id);
    if (!contract.targets.includes(rule.target)) diagnostics.push(`LOCALE_ROUTE_TARGET_UNKNOWN:${rule.id}:${rule.target}`);
  }
  for (const entry of entries) {
    const matches = contract.rules.filter((rule) => matchesRule(entry.key, rule));
    if (matches.length === 0) {
      diagnostics.push(`LOCALE_ROUTE_UNOWNED:${entry.key}:${entry.csvLabel}:${entry.rowNumber}`);
      continue;
    }
    if (matches.length > 1) {
      diagnostics.push(`LOCALE_ROUTE_AMBIGUOUS:${entry.key}:rules=${matches.map((rule) => rule.id).join(",")}`);
      continue;
    }
    const rule = matches[0];
    const assignment = { key: entry.key, ruleId: rule.id, owner: rule.owner, target: rule.target };
    assignments.set(entry.key, assignment);
    plannedTargets[rule.target] += 1;
    if (enforceLayout && contract.layout === "partitioned" && entry.datasetName !== rule.target) {
      diagnostics.push(`LOCALE_ROUTE_WRONG_FILE:${entry.key}:expected=${rule.target}:actual=${entry.datasetName}`);
    }
    if (enforceLayout && contract.layout === "single" && entry.datasetName !== contract.singleDataset) {
      diagnostics.push(`LOCALE_ROUTE_WRONG_FILE:${entry.key}:expected=${contract.singleDataset}:actual=${entry.datasetName}`);
    }
  }
  if (enforceLayout && Array.isArray(options.datasetNames)) {
    const actual = new Set(options.datasetNames);
    if (contract.layout === "single" && !actual.has(contract.singleDataset)) {
      diagnostics.push(`LOCALE_LAYOUT_DATASET_MISSING:${contract.singleDataset}`);
    }
    if (contract.layout === "partitioned") {
      for (const target of contract.targets) {
        if (!actual.has(target)) diagnostics.push(`LOCALE_LAYOUT_DATASET_MISSING:${target}`);
      }
      const allowed = new Set([...contract.targets, ...(contract.retiredDatasets || [])]);
      for (const name of actual) {
        if (!allowed.has(name)) diagnostics.push(`LOCALE_LAYOUT_DATASET_UNEXPECTED:${name}`);
      }
    }
  }
  return {
    layout: contract.layout,
    totalKeys: entries.length,
    assigned: assignments.size,
    unowned: diagnostics.filter((item) => item.startsWith("LOCALE_ROUTE_UNOWNED:")).length,
    ambiguous: diagnostics.filter((item) => item.startsWith("LOCALE_ROUTE_AMBIGUOUS:")).length,
    plannedTargets,
    assignments,
    diagnostics,
  };
}

module.exports = { DATASETS, CONTRACT, matchesRule, evaluateLocaleRoutes };
