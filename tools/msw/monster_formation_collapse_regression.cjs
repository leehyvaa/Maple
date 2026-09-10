"use strict";

const fs = require("fs");
const path = require("path");

const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8").replace(/\r\n/g, "\n");
const failures = [];
const assertThat = (condition, id) => { if (!condition) failures.push(id); };
const marker = (text, value, id) => assertThat(text.includes(value.replace(/\r\n/g, "\n")), id);

const runtimeRuleData = read("RootDesk/MyDesk/Data/Catalogs/CombatRuntimeRuleData.csv");
const manifestData = read("RootDesk/MyDesk/Data/Catalogs/DataSetManifestData.csv");
const runtimeCatalogLogic = read("RootDesk/MyDesk/Combat/Catalog/CombatRuntimeCatalogLogic.mlua");
const combatCatalogLogic = read("RootDesk/MyDesk/Combat/Catalog/DungeonCombatCatalogLogic.mlua");
const playerRunStateLogic = read("RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua");
const autoCombatLogic = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua");
const masterDataLogic = read("RootDesk/MyDesk/Shared/Compat/MasterDataRepositoryLogic.mlua");
const gdd10 = read("Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md");
const gdd14 = read("Docs/GDD_Appendices/14_Monster_Event_Master_Data.md");

// 1. Data rules and manifest check
marker(runtimeRuleData, "DUNGEON_ELITE_MINION_COUNT_MIN,INTEGER,2", "DATA_NORMAL_ELITE_MIN_2");
marker(runtimeRuleData, "DUNGEON_ELITE_MINION_COUNT_MAX,INTEGER,2", "DATA_NORMAL_ELITE_MAX_2");
marker(runtimeRuleData, "DUNGEON_NORMAL_MONSTER_COUNT_MIN,INTEGER,3", "DATA_NORMAL_COUNT_MIN_3");
marker(runtimeRuleData, "DUNGEON_NORMAL_MONSTER_COUNT_MAX,INTEGER,4", "DATA_NORMAL_COUNT_MAX_4");
marker(runtimeRuleData, "DUNGEON_COLLAPSE_ELITE_MINION_COUNT_MIN,INTEGER,4", "DATA_COLLAPSE_ELITE_MIN_4");
marker(runtimeRuleData, "DUNGEON_COLLAPSE_ELITE_MINION_COUNT_MAX,INTEGER,4", "DATA_COLLAPSE_ELITE_MAX_4");
marker(runtimeRuleData, "DUNGEON_COLLAPSE_NORMAL_MONSTER_COUNT_MIN,INTEGER,5", "DATA_COLLAPSE_NORMAL_MIN_5");
marker(runtimeRuleData, "DUNGEON_COLLAPSE_NORMAL_MONSTER_COUNT_MAX,INTEGER,5", "DATA_COLLAPSE_NORMAL_MAX_5");
const runtimeRows = runtimeRuleData.trim().split(/\r?\n/).length - 1;
marker(manifestData, `CombatRuntimeRuleData,BALANCE,ruleId,${runtimeRows},EXACT`, "MANIFEST_COMBAT_RUNTIME_MATCHES_DATA");

// 2. Catalog logic verification
marker(runtimeCatalogLogic, "\"DUNGEON_COLLAPSE_ELITE_MINION_COUNT_MIN\"", "CATALOG_COLLAPSE_ELITE_MIN_KEY");
marker(runtimeCatalogLogic, "\"DUNGEON_COLLAPSE_NORMAL_MONSTER_COUNT_MIN\"", "CATALOG_COLLAPSE_NORMAL_MIN_KEY");

// 3. DungeonCombatCatalogLogic signature and algorithm
marker(combatCatalogLogic, "SelectDungeonEncounterMonsters(string dungeonId, string encounterKind, integer seed, string role,\n\t\ttable primaryPool, table normalPool, boolean collapseActive)", "SELECTION_COLLAPSE_ACTIVE_SIG");
marker(combatCatalogLogic, "BuildDungeonCombatEncounter(string dungeonId, string encounterKind, integer seed, integer gradeOrder, string themeId, string explicitMonsterId, boolean collapseActive)", "BUILD_ENCOUNTER_COLLAPSE_ACTIVE_SIG");
assertThat(/method table BuildDungeonFallbackEncounter\([^)]*boolean collapseActive[^)]*\)/.test(combatCatalogLogic), "BUILD_FALLBACK_COLLAPSE_ACTIVE_CONTRACT");
marker(combatCatalogLogic, "DUNGEON_COLLAPSE_NORMAL_MONSTER_COUNT_MIN", "LOGIC_USES_COLLAPSE_NORMAL_MIN");
marker(combatCatalogLogic, "DUNGEON_COLLAPSE_ELITE_MINION_COUNT_MIN", "LOGIC_USES_COLLAPSE_ELITE_MIN");
marker(combatCatalogLogic, "for index = 1, normalCount do\n\t\t\t\t\t\ttable.insert(selections, { monsterId = picked.monsterId", "NORMAL_SINGLE_SPECIES_DUPLICATION");

// 4. Call sites
marker(playerRunStateLogic, "local collapseActive = data.run.manual ~= nil and data.run.manual.environment ~= nil\n\t\t\tand data.run.manual.environment.collapseActive == true", "MANUAL_CALL_SITE_COLLAPSE_ACTIVE");
marker(playerRunStateLogic, "_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(\n\t\t\tdungeonId, repositoryKind, data.run.seed + data.run.manual.turn,\n\t\t\tdungeon ~= nil and dungeon.gradeOrder or 0,\n\t\t\tdungeon ~= nil and dungeon.themeId or \"\",\n\t\t\thiddenMonsterId,\n\t\t\tcollapseActive)", "MANUAL_CALL_SITE_PASSES_COLLAPSE_ACTIVE");
marker(autoCombatLogic, "local collapseActive = run.environment ~= nil and run.environment.collapseActive == true", "AUTO_CALL_SITE_COLLAPSE_ACTIVE");
marker(autoCombatLogic, "_DungeonCombatCatalogLogic:BuildDungeonCombatEncounter(\n\t\t\tresolvedDungeonId, repositoryKind, battleSeed,\n\t\t\tresolvedGradeOrder, resolvedTheme, hiddenMonsterId,\n\t\t\tcollapseActive)", "AUTO_CALL_SITE_PASSES_COLLAPSE_ACTIVE");
marker(masterDataLogic, "BuildDungeonCombatEncounter(string dungeonId, string encounterKind, integer seed, integer gradeOrder, string themeId, string explicitMonsterId, boolean collapseActive)", "COMPAT_WRAPPER_SIGNATURE");

// 5. GDD documentation
marker(gdd10, "편성 기본 규칙 (평상시)", "GDD10_NORMAL_PACK_DOCUMENTED");
marker(gdd14, "동일한 단일 종류(Single-species Pack) 3~4마리", "GDD14_NORMAL_PACK_SINGLE_SPECIES_DOCUMENTED");
marker(gdd14, "엘리트 1마리 + 일반 미니언 2마리", "GDD14_NORMAL_ELITE_PACK_DOCUMENTED");
marker(gdd14, "총 5마리의 다품종 혼합 팩(Mixed Multi-species Pack)", "GDD14_COLLAPSE_PACK_MIXED_DOCUMENTED");
marker(gdd14, "엘리트 1마리 + 일반 미니언 4마리", "GDD14_COLLAPSE_ELITE_PACK_DOCUMENTED");

if (failures.length > 0) {
  console.error("MONSTER_FORMATION_COLLAPSE_REGRESSION_FAIL:", failures);
  process.exit(1);
} else {
  console.log("MONSTER_FORMATION_COLLAPSE_REGRESSION_PASS");
  process.exit(0);
}
