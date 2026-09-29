"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8").replace(/\r\n/g, "\n");
const failures = [];
const assertThat = (condition, id) => { if (!condition) failures.push(id); };
const marker = (text, value, id) => assertThat(text.includes(value.replace(/\r\n/g, "\n")), id);

const versionLogic = read("RootDesk/MyDesk/Exploration/Util/ExplorationRunVersionLogic.mlua");
const defeatDomain = read("RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua");
const manualState = read("RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua");
const autoEncounter = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua");
const manualEncounter = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationEncounterDomainLogic.mlua");
const manualSim = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationSimulationDomainLogic.mlua");
const autoDecision = read("RootDesk/MyDesk/Exploration/Auto/Policy/AutoExplorationDecisionLogic.mlua");
const manualNode = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationNodeDomainLogic.mlua");
const gdd06 = read("Docs/GDD_Appendices/06_Auto_Exploration_AI.md");
const gdd10 = read("Docs/GDD_Appendices/10_Dungeon_Exploration_Details.md");

// 1. Version bumps
marker(versionLogic, "manual-dungeon-v13-rival-symmetry-ai", "RUN_RULE_V13_BUMP");
marker(versionLogic, "auto-node-simulation-v6", "AUTO_SNAPSHOT_V6_BUMP");
marker(versionLogic, "IsRivalSymmetryEnabled", "RIVAL_SYMMETRY_HELPER");
marker(versionLogic, "IsAutoRivalSymmetryEnabled", "AUTO_RIVAL_SYMMETRY_HELPER");

// 2. Generic defeat domain
marker(defeatDomain, "BuildRegularCombatDefeatPlan", "GENERIC_DEFEAT_BUILD_PLAN");
marker(defeatDomain, "CommitRegularCombatDefeatPlan", "GENERIC_DEFEAT_COMMIT_PLAN");
marker(defeatDomain, "ApplyRegularCombatDefeat", "GENERIC_DEFEAT_APPLY");
marker(defeatDomain, "BuildPlayerRegularCombatDefeatPlan", "PLAYER_DEFEAT_FACADE_BUILD");
marker(defeatDomain, "CommitPlayerRegularCombatDefeatPlan", "PLAYER_DEFEAT_FACADE_COMMIT");
marker(defeatDomain, "ApplyPlayerRegularCombatDefeat", "PLAYER_DEFEAT_FACADE_APPLY");
marker(defeatDomain, "isPlayer then", "PLAYER_SCOPED_PUBLICATION_GUARD");
const playerDefeatMethodMatches = (defeatDomain.match(/method\s+table\s+ApplyPlayerRegularCombatDefeat/g) || []).length;
assertThat(playerDefeatMethodMatches === 1, "APPLY_PLAYER_DEFEAT_DECLARED_EXACTLY_ONCE");

// 3. Player vs Rival defeat symmetry
marker(manualState, "ApplyRegularCombatDefeat(\n\t\t\t\tmanual, rivalParty, keyResult.battleKey, \"RIVAL\", \"RIVAL_DEFEAT\", plunderSummary)", "MANUAL_PLAYER_WIN_RIVAL_DEFEAT_SYMMETRY");
marker(autoEncounter, "ApplyRegularCombatDefeat(\n\t\t\t\t\t\t\trun, rivalParty, battleKey, \"RIVAL\", \"RIVAL_DEFEAT\", plunderSummary)", "AUTO_ACTOR_WIN_RIVAL_DEFEAT_SYMMETRY");
marker(autoEncounter, "ApplyRegularCombatDefeat(\n\t\t\t\trun, party, battleKey, \"RIVAL\", \"RIVAL_DEFEAT\", plunderSummary)", "AUTO_ACTOR_LOSS_SYMMETRY");

// 4. NPC vs NPC proxy
marker(manualEncounter, "npc-rival-proxy:v1:", "MANUAL_NPC_CANONICAL_PROXY_KEY");
marker(manualEncounter, "ApplyPartyHpDeltaBp(loser, -10000)", "MANUAL_NPC_PROXY_LOSER_SYNTHETIC_HP");
marker(manualEncounter, "ApplyRegularCombatDefeat(\n\t\t\t\t\ttransaction, loser, battleKey, \"RIVAL\", \"RIVAL_DEFEAT\"", "MANUAL_NPC_PROXY_LOSER_DEFEAT");
marker(autoEncounter, "ResolveNpcRivalProxy", "AUTO_NPC_PROXY_METHOD");
marker(autoEncounter, "resolutionMode = \"NPC_PROXY\"", "AUTO_NPC_PROXY_RESOLUTION_MODE");

// 5. Goal AI for manual simulation
marker(manualSim, "TickStrategyPlan(run, npc)", "MANUAL_NPC_GOAL_AI_DISPATCH");
marker(manualSim, "ChooseNpcNextNode(run, npc)", "MANUAL_NPC_LEGACY_FALLBACK");
marker(manualSim, "SupportResolveNpcMoveStep", "MANUAL_NPC_MOVE_FIRST_STEP_GUARD");
marker(manualSim, "DijkstraFirstStepForRun(run, npc.nodeId, requestedNodeId)", "MANUAL_NPC_MULTI_HOP_TRANSLATION");
marker(manualSim, "MOVE_RECOVER_WAIT", "MANUAL_NPC_EDGE_FAILURE_RECOVERY");
marker(manualSim, "SupportTryReuseNpcStrategyObjective", "MANUAL_NPC_OBJECTIVE_CACHE");
marker(autoDecision, "currentObjectiveNodeId = choice.targetNodeId", "AUTO_BT_OBJECTIVE_PERSISTENCE");
assertThat(!manualSim.includes("argument = decision.nodeId"), "MANUAL_NPC_UNSAFE_GOAL_AS_MOVE_REMOVED");
marker(manualNode, "isRegularMonsterBattle", "MANUAL_NPC_REGULAR_MONSTER_BATTLE_GUARD");
marker(manualNode, "ApplyRegularCombatDefeat(\n\t\t\t\t\trun, party, battleKey, \"MONSTER\", \"MONSTER_DEFEAT\"", "MANUAL_NPC_MONSTER_DEFEAT_SYMMETRY");

// 6. Boss defeat symmetry
const bossDomain = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua");
marker(bossDomain, "ApplyRegularCombatDefeat(\n\t\t\t\t\t\t\t\trun, participant, bKey, \"BOSS\", \"BOSS_FAILURE\"", "MANUAL_BOSS_NPC_DEFEAT_SYMMETRY");

// 7. GDD Documentation
marker(gdd06, "PartyPower", "GDD06_PROXY_DOCUMENTED");
marker(gdd10, "세션 내 모든 탐험 파티(플레이어 및 라이벌/NPC)에 공통으로 대칭 적용", "GDD10_SYMMETRY_DOCUMENTED");

if (failures.length > 0) {
  console.error("RIVAL_SYMMETRY_AI_REGRESSION_FAIL:", failures);
  process.exit(1);
} else {
  console.log("RIVAL_SYMMETRY_AI_REGRESSION_PASS");
  process.exit(0);
}
