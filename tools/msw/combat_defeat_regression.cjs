"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8");
const failures = [];
const assertThat = (condition, id) => { if (!condition) failures.push(id); };
const marker = (text, value, id) => assertThat(text.includes(value), id);

const domain = read("RootDesk/MyDesk/Exploration/Domain/ExplorationCombatDefeatDomainLogic.mlua");
const manual = read("RootDesk/MyDesk/Exploration/State/PlayerRunStateSupportLogic.mlua");
const autoRival = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationEncounterLogic.mlua");
const autoCombat = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua");
const activity = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationActivityDomainLogic.mlua");
const plunder = read("RootDesk/MyDesk/Exploration/Policy/ManualExplorationRivalPlunderPolicyLogic.mlua");
const migration = read("RootDesk/MyDesk/Exploration/State/PlayerRunStateComponent.mlua");
const injury = read("RootDesk/MyDesk/Settlement/SettlementRewardSupportLogic.mlua");
const numericRules = read("RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv");
const autoRules = read("RootDesk/MyDesk/Data/Catalogs/AutoExplorationScalarRuleData.csv");
const injuryRules = read("RootDesk/MyDesk/Data/Catalogs/InjuryOutcomeData.csv");

marker(domain, "algorithm = \"player-combat-defeat-v1\"", "FROZEN_POLICY_ALGORITHM");
marker(domain, "party.partyId ~= run.playerPartyId", "PLAYER_ONLY_GUARD");
marker(domain, "ChooseEncounterRetreatNode", "SHARED_PUSHBACK_SELECTOR");
marker(domain, "pushbackBlocked = destination == defeatNodeId", "NO_NEIGHBOR_BLOCKED");
marker(domain, "party.lastNodeId = defeatNodeId", "LAST_NODE_DEFEAT_ORIGIN");
marker(domain, "party.state = \"FORCED_RETIRED\"", "SECOND_DEFEAT_RETIREMENT");
marker(domain, "GetProcessedCombatDefeat", "DEFEAT_IDEMPOTENCY");
marker(plunder, "IsRivalPlunderApplied", "PLUNDER_QUERY");
marker(activity, "MarkRivalPlunderApplied", "PLUNDER_ATOMIC_MARK");
marker(manual, "\"RIVAL\", \"RIVAL_DEFEAT\"", "MANUAL_RIVAL_COMMON_DEFEAT");
marker(domain, "battleKey, \"MONSTER\", \"MONSTER_DEFEAT\"", "MANUAL_MONSTER_COMMON_DEFEAT");
marker(autoRival, "ApplyPlayerRegularCombatDefeat", "AUTO_RIVAL_COMMON_DEFEAT");
marker(autoCombat, "ApplyPlayerRegularCombatDefeat", "AUTO_MONSTER_COMMON_DEFEAT");
marker(domain, "MigrateLegacyCombatDefeatState", "MIGRATION_INJURY_LEDGER");
marker(injury, "for _, causeRule in ipairs(causeRules)", "MULTI_CAUSE_INJURY");
marker(numericRules, "MANUAL_COMBAT_DEFEAT_LIMIT,2,", "LIMIT_RULE");
marker(numericRules, "MANUAL_COMBAT_DEFEAT_RECOVERY_HP_BP,3000,", "RECOVERY_RULE");
assertThat(!numericRules.includes("MANUAL_RIVAL_LOSS_HP_PERCENT"), "LEGACY_MANUAL_HP_RULE_REMOVED");
marker(autoRules, "RIVAL_LOSS_SUPPLY_DAMAGE,12,", "LEGACY_AUTO_SUPPLY_RULE_RESTORED");
marker(autoRules, "RIVAL_LOSS_HP_DELTA_BP,-3000,", "LEGACY_AUTO_HP_RULE_RESTORED");
marker(injuryRules, "MONSTER_DEFEAT,2500,2500,true", "MONSTER_INJURY_RULE");

function applyDefeat(state, key, kind, neighbors) {
  if (state.processed.has(key)) return state.processed.get(key);
  const origin = state.node;
  const destination = neighbors.includes(state.lastNode) ? state.lastNode
    : neighbors.slice().sort()[0] || origin;
  state.hp = state.hp.map(value => Math.max(value, 3000));
  state.count += 1;
  state.lastNode = origin;
  state.node = destination;
  state.causes.add(kind === "RIVAL" ? "RIVAL_DEFEAT" : "MONSTER_DEFEAT");
  const outcome = { count: state.count, node: destination, blocked: destination === origin,
    retired: state.count >= 2 };
  state.processed.set(key, outcome);
  return outcome;
}

const firstRival = { count: 0, node: "N2", lastNode: "N1", hp: [0, 2500, 7000],
  causes: new Set(), processed: new Map() };
let outcome = applyDefeat(firstRival, "rival-key", "RIVAL", ["N1", "N3"]);
assertThat(outcome.count === 1 && !outcome.retired && firstRival.node === "N1", "FIRST_RIVAL_CONTINUES");
assertThat(firstRival.hp.join(",") === "3000,3000,7000", "MEMBER_WISE_HP_FLOOR");
assertThat(firstRival.causes.has("RIVAL_DEFEAT"), "RIVAL_CAUSE_PENDING");

outcome = applyDefeat(firstRival, "monster-key", "MONSTER", ["N2"]);
assertThat(outcome.count === 2 && outcome.retired, "MIXED_SECOND_DEFEAT_RETIRES");
assertThat(firstRival.causes.has("MONSTER_DEFEAT") && firstRival.causes.size === 2,
  "MIXED_CAUSE_UNION");

const duplicate = { count: 0, node: "N5", lastNode: "N4", hp: [0], causes: new Set(), processed: new Map() };
const original = applyDefeat(duplicate, "same", "MONSTER", ["N4"]);
const repeated = applyDefeat(duplicate, "same", "MONSTER", ["N4"]);
assertThat(original === repeated && duplicate.count === 1, "DUPLICATE_DEFEAT_KEY");

const blocked = { count: 0, node: "N9", lastNode: "N8", hp: [0], causes: new Set(), processed: new Map() };
outcome = applyDefeat(blocked, "blocked", "RIVAL", []);
assertThat(outcome.blocked && blocked.node === "N9", "NO_NEIGHBOR_STAYS");

function transfer(loserSupply, winnerSupply, winnerMax, itemTotal) {
  return { supply: Math.min(loserSupply, winnerMax - winnerSupply, Math.floor(loserSupply * 10000 / 10000)),
    items: Math.floor(itemTotal * 5000 / 10000) };
}
assertThat(transfer(100, 95, 100, 100).supply === 5, "SUPPLY_CAPACITY_CLAMP");
assertThat(transfer(0, 0, 100, 25).items === 12, "ODD_ITEM_FLOOR_25");
assertThat(transfer(0, 0, 100, 7).items === 3, "ODD_ITEM_FLOOR_7");

if (failures.length > 0) {
  console.error(`COMBAT_DEFEAT_REGRESSION_FAIL ${failures.join(",")}`);
  process.exit(1);
}
console.log("COMBAT_DEFEAT_REGRESSION_PASS");
