"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8");
const failures = [];
const assertThat = (condition, id) => { if (!condition) failures.push(id); };
const marker = (text, value, id) => assertThat(text.includes(value), id);

const hpDomain = read("RootDesk/MyDesk/Exploration/Domain/ExplorationPartyHpDomainLogic.mlua");
const defeat = read("RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua");
const bossDomain = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationBossDomainLogic.mlua");
const runDomain = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua");
const partyDomain = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationPartyDomainLogic.mlua");
const commandDomain = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationCommandDomainLogic.mlua");
const manual = read("RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua");
const autoRival = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua");
const autoCombat = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua");
const activity = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua");
const plunder = read("RootDesk/MyDesk/Exploration/Policy/ManualExplorationRivalPlunderPolicyLogic.mlua");
const settlement = read("RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua");
const numericRules = read("RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv");
const autoRules = read("RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv");
const injuryRules = read("RootDesk/MyDesk/Data/Catalogs/InjuryOutcomeData.csv");

marker(hpDomain, "schemaVersion = 2", "HP_SCHEMA_V2");
marker(hpDomain, "MEMBER_HP_CHARACTER_ID_DUPLICATE", "HP_DUPLICATE_FAIL_CLOSED");
marker(hpDomain, "MEMBER_HP_UNKNOWN_CHARACTER", "HP_UNKNOWN_FAIL_CLOSED");
marker(hpDomain, "MEMBER_HP_MIGRATION_SOURCE_MISSING", "HP_MISSING_SOURCE_FAIL_CLOSED");
marker(hpDomain, "MEMBER_HP_MIGRATION_TOTAL_CONTRADICTION", "HP_CONTRADICTION_FAIL_CLOSED");
marker(hpDomain, "averageMemberHpPercent", "HP_EXPLICIT_AVERAGE");
marker(hpDomain, "BuildBattleResultPlan", "HP_EXACT_RESULT_PLAN");
marker(hpDomain, "ApplyMemberHpFloor", "HP_SHARED_FLOOR");
marker(runDomain, "BuildFullMemberHpMap", "NEW_RUN_HP_INITIALIZATION");
marker(defeat, "player-combat-defeat-v1", "SAVED_V1_DISPATCH");
marker(defeat, "defeatLimit = 2, recoveryHpBp = 3000, retainedRewardBp = 3000, bpFull = 10000",
  "MISSING_POLICY_CODE_FROZEN_V1");
marker(defeat, "player-combat-injury-v2", "NEW_RUN_V2_POLICY");
marker(defeat, "preExistingCount > 0", "V2_PREEXISTING_RETIREMENT");
marker(defeat, "newLightCharacterIds", "V2_NEW_LIGHT_PLAN");
marker(defeat, "vitPointResistBp", "V2_VIT_RESISTANCE");
marker(defeat, "luckPointResistBp", "V2_LUCK_RESISTANCE");
marker(defeat, "totalResistCapBp", "V2_TOTAL_RESISTANCE_CAP");
marker(defeat, "policy.algorithm .. \":\" .. battleKey", "V2_REVIEWED_RNG_NAMESPACE");
marker(defeat, "GetProcessedCombatDefeat", "DEFEAT_IDEMPOTENCY");
// Step 17 (R-1, mutual 1/9): the shared pushback selector moved from
// ManualExplorationEncounterDomainLogic:ChooseEncounterRetreatNode to
// AutoExplorationPathfindingLogic. The invariant is unchanged - the defeat path must reuse the
// shared selector instead of rolling its own neighbor pick - so the owning class is pinned too,
// which also catches a future inline duplication. The pinned selector is now the occupancy-aware
// variant: a pushback may not land on a node another non-allied squad already holds, because
// nothing re-runs the encounter check after a pushback.
marker(defeat, "_AutoExplorationPathfindingLogic:ChooseVacantRetreatNeighbor", "SHARED_PUSHBACK_SELECTOR");
marker(defeat, "BOSS_SESSION_WAITING", "BOSS_SESSION_EXCEPTION");
marker(defeat, "BOSS_FAILURE = boss.injuryRiskBp or 5000", "BOSS_FAILURE_POLICY");
marker(defeat, "HIDDEN_BOSS_FAILURE = hiddenBoss.injuryRiskBp or 5000", "HIDDEN_BOSS_FAILURE_POLICY");
marker(defeat, "BOSS = \"BOSS_FAILURE\", HIDDEN_BOSS = \"HIDDEN_BOSS_FAILURE\"", "BOSS_KINDS_IN_DEFEAT_PLAN");
marker(bossDomain, "ApplyPlayerRegularCombatDefeat", "BOSS_DOMAIN_DELEGATES_DEFEAT");
marker(bossDomain, "settled = false", "HIDDEN_BOSS_DEFEAT_NOT_SETTLED");
// WAIT no longer heals (camping retired 2026-10-24); entering a rest node restores the squad instead.
assertThat(!partyDomain.includes("method table ApplyWaitRecovery"), "WAIT_RECOVERY_RETIRED");
assertThat(!commandDomain.includes("ApplyWaitRecovery"), "WAIT_NO_HEAL");
marker(partyDomain, "MANUAL_REST_NODE_WAIT_HEAL_BP", "WAIT_POLICY_SHAPE_KEPT");
marker(partyDomain, "method table ApplyRestArrivalHeal", "REST_ARRIVAL_HEAL_BOUNDARY");
marker(partyDomain, "ApplyRecoveryAttenuation", "REST_ARRIVAL_SHARED_ATTENUATION");
// The WAIT command itself was retired (2026-10-25); its trace reduction row stays unread for old data.
assertThat(!commandDomain.includes("MANUAL_WAIT_TRACE_REDUCTION"), "WAIT_COMMAND_RETIRED");
marker(commandDomain, "ApplyRestArrivalHeal(run, party)", "REST_ARRIVAL_HEAL_ON_MOVE");
marker(numericRules, "MANUAL_WAIT_HEAL_BP,2000,", "WAIT_20_PERCENT_DATA");
marker(numericRules, "MANUAL_REST_NODE_WAIT_HEAL_BP,3000,", "WAIT_30_PERCENT_DATA");
marker(numericRules, "MANUAL_COMBAT_LOSS_HP_FLOOR_BP,3000,", "V2_FLOOR_DATA");
marker(numericRules, "MANUAL_COMBAT_INJURY_LUCK_BASELINE,10,", "V2_LUCK_BASELINE_DATA");
marker(plunder, "GetRivalPlunderOutcome", "PLUNDER_IMMUTABLE_OUTCOME");
marker(plunder, "ValidateRivalPlunderRetry", "PLUNDER_RETRY_VALIDATION");
marker(plunder, "RIVAL_PLUNDER_RETRY_MISMATCH", "PLUNDER_PAYLOAD_MISMATCH");
marker(activity, "MarkRivalPlunderApplied(run, plan.battleKey, plan)", "PLUNDER_ATOMIC_PLAN_MARK");
marker(manual, "\"RIVAL\", \"RIVAL_DEFEAT\"", "MANUAL_RIVAL_COMMON_DEFEAT");
marker(defeat, "battleKey, \"MONSTER\", \"MONSTER_DEFEAT\"", "MANUAL_MONSTER_COMMON_DEFEAT");
marker(defeat, "battleKey, \"HIDDEN_BOSS\", \"HIDDEN_BOSS_FAILURE\"", "MANUAL_HIDDEN_BOSS_COMMON_DEFEAT");
marker(autoRival, "ApplyPlayerRegularCombatDefeat", "AUTO_RIVAL_COMMON_DEFEAT");
marker(autoCombat, "ApplyPlayerRegularCombatDefeat", "AUTO_MONSTER_COMMON_DEFEAT");
marker(settlement, "SupportApplyResolvedCombatInjuries", "SETTLEMENT_RESOLVED_V2");
marker(settlement, "cause == \"RIVAL_DEFEAT\" or cause == \"MONSTER_DEFEAT\"",
  "SETTLEMENT_NO_V2_DOUBLE_ROLL");
marker(settlement, "run.rewardMode == \"PRACTICE\"", "PRACTICE_ISOLATION");
marker(injuryRules, "RIVAL_DEFEAT,5000,3000,true", "RIVAL_BASE_RISK_PRESERVED");
marker(injuryRules, "MONSTER_DEFEAT,5000,3000,true", "MONSTER_BASE_RISK_PRESERVED");
marker(injuryRules, "BOSS_FAILURE,5000,7000,true", "BOSS_BASE_RISK_PRESERVED");
marker(injuryRules, "HIDDEN_BOSS_FAILURE,5000,7000,true", "HIDDEN_BOSS_BASE_RISK_PRESERVED");
marker(autoRules, "RIVAL_LOSS_SUPPLY_DAMAGE,12,", "LEGACY_AUTO_SUPPLY_RULE_PRESERVED");

// Behavioral coverage executes the actual mLua methods in optimization_regression.py.
assertThat(!autoCombat.includes("BuildRivalPlunderPlan"), "MONSTER_PATH_NO_PLUNDER");
assertThat(!runDomain.includes("hpPercent = initialPartyRequest.percentCap, combatDefeatCount = 0"),
  "NEW_RUN_NO_V2_COUNTER");

if (failures.length > 0) {
  console.error(`COMBAT_DEFEAT_REGRESSION_FAIL ${failures.join(",")}`);
  process.exit(1);
}
console.log("COMBAT_DEFEAT_REGRESSION_PASS");
