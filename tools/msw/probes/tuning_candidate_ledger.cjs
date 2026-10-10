#!/usr/bin/env node
"use strict";

// Hardcode tuning cleanup H0/H1 ledger (Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md §2, §6).
//
// Records every number that the pre-H2 classifier counted as a tuning candidate and assigns each one
// a J1..J8 judgement. The judgement is written independently of tools/msw/lib/retained_number_patterns.cjs:
// it uses the reviewed per-file findings below and a wider game-meaning vocabulary, and it resolves
// doubtful values to J6/J7 ("an operator could want to change this").
//
//   node tools/msw/probes/tuning_candidate_ledger.cjs --write   regenerate the fixture
//   node tools/msw/probes/tuning_candidate_ledger.cjs --check   compare the current classifier with it
//
// --check fails when a number the classifier now keeps in code is judged J6..J8 in the ledger.
// Rows that are not in the ledger (code changed since it was written) are reported, not judged.

const fs = require("node:fs");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { callArgumentSpans, stripStrings } = require("../lib/retained_number_patterns.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const FIXTURE = path.join(ROOT, "tools", "msw", "fixtures", "tuning_candidate_ledger.json");
const RETAINED_BUCKETS = ["presentationNumbers", "platformContractNumbers", "encodingNumbers", "engineeringLimitNumbers", "registeredExceptionNumbers"];
const CODE_KEPT = new Set(["J1", "J2", "J3", "J4", "J5"]);

// Wider than the classifier on purpose: when either list sees game meaning the ledger does not say J1.
// Entity words (boss, item, character) and layout words (count, max, min) are left out: they describe
// what a layout line draws, not whether its number is a game value.
const GAME_WORDS = new Set([
  "price", "cost", "costs", "reward", "rewards", "gold", "meso", "exp", "experience", "level", "levels", "lv",
  "energy", "currency", "wallet", "crystal", "crystals", "fragment", "fragments", "shard", "shards", "stone",
  "stones", "damage", "heal", "healing", "hp", "probability", "prob", "chance", "drop", "drops", "power", "stat",
  "stats", "score", "grade", "grades", "promotion", "bundle", "bundles", "rank", "ranks", "supply", "limit",
  "limits", "quota", "refund", "bonus", "multiplier", "percent", "pct", "bp", "rate", "cooldown", "purchase",
  "amount", "quantity", "attack", "defense", "armor", "resist", "dodge", "critical", "mana", "mp", "loyalty",
  "tier", "rule", "rules", "snapshot", "registration", "request", "requests", "payload", "server", "bridge",
  "rpc", "send", "match", "matches", "random", "timeout", "page", "pages", "ms", "retention", "expire",
  "expires", "ttl", "interval", "poll", "prune", "byte", "bytes", "slot", "slots", "token", "tokens",
  "recipient", "recipients", "mail", "attachment", "upload", "submission", "filter", "filters", "threshold",
  "party", "member", "members", "squad", "roster", "socket", "sockets", "selected", "monster", "atk", "def",
  "minimum", "capacity", "cap", "budget", "fee", "tax", "shop", "market", "sale", "prelim", "streak", "buff",
  "reason", "draft", "retry", "attempt", "attempts", "recovery",
]);

function words(text) {
  const out = [];
  for (const match of text.matchAll(/[A-Za-z_][A-Za-z0-9_]*/g)) {
    for (const part of match[0].split("_")) {
      for (const word of part.split(/(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])/)) if (word) out.push(word.toLowerCase());
    }
  }
  return out;
}

function gameMeaning(text) {
  // math.max/math.min are arithmetic helpers, not the game words "max"/"min".
  return words(text.replace(/\b(?:math|string|table)\s*\.\s*\w+/g, "")).some((word) => GAME_WORDS.has(word));
}

function occurrenceIndex(text, value, ordinal) {
  const pattern = /(?<![A-Za-z0-9_])\d+(?:\.\d+)?(?![A-Za-z0-9_])/g;
  let seen = 0;
  let match;
  while ((match = pattern.exec(text)) !== null) {
    if (match[0] === value && ++seen === ordinal) return match.index;
  }
  return -1;
}

const inside = (index, spans) => spans.some(([start, end]) => index >= start && index < end);
const has = (re, text) => re.test(text);

// Per-file review findings (H1 sample review). Each entry is checked before the generic rules.
// A finding names the file and, when only part of the file is meant, a source pattern.
const FINDINGS = [
  { file: /PromotionPersonalityUILogic\.mlua$/, method: /^OnUpdate$/, value: /^3$/, source: /^if self\.ResponseTimeout <= 0 and self\.ResolveId ~= "" and self\.DismissRetries < 3 then$/, j: "J4", why: "Bounded automatic dismiss retry loop; exhausted attempts stop recovery rather than changing a game rule." },
  { file: /CombatSpatialCatalogLogic\.mlua$/, method: /^BuildDeploymentRules$/, value: /^56$/, source: /^if value == nil or value < 1 or value > 56 or value ~= math\.floor\(value\) then return nil end$/, j: "J3", why: "Serialized 56-cell board has eight columns split into two four-column halves; cell IDs and team masks require a versioned schema change." },
  { file: /CombatSpatialCatalogLogic\.mlua$/, method: /^BuildDeploymentRules$/, value: /^8$/, source: /^if seen\[cell\] or \(\(cell - 1\) % 8 >= 4\) ~= \(team == "MONSTER"\) then return nil end$/, j: "J3", why: "Serialized 56-cell board has eight columns split into two four-column halves; cell IDs and team masks require a versioned schema change." },
  { file: /CombatSpatialCatalogLogic\.mlua$/, method: /^BuildDeploymentRules$/, value: /^4$/, source: /^if seen\[cell\] or \(\(cell - 1\) % 8 >= 4\) ~= \(team == "MONSTER"\) then return nil end$/, j: "J3", why: "Serialized 56-cell board has eight columns split into two four-column halves; cell IDs and team masks require a versioned schema change." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^GetCoordinateRules$/, value: /^56$/, source: /^property integer CellCount = 56$/, j: "J3", why: "Fixed persisted board-cell topology; tunable coordinate projection is separately data owned." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^GetCoordinateRules$/, value: /^8$/, source: /^property integer Columns = 8$/, j: "J3", why: "Fixed persisted board-cell topology; tunable coordinate projection is separately data owned." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^GetCoordinateRules$/, value: /^4$/, source: /^property integer TeamColumns = 4$/, j: "J3", why: "Fixed persisted board-cell topology; tunable coordinate projection is separately data owned." },
  { file: /DungeonCombatCatalogLogic\.mlua$/, method: /^ApplyTierBossDungeonScale$/, value: /^5$/, source: /^5 \* _CombatRuntimeCatalogLogic:GetInteger\("BASIS_POINTS"\)\)$/, j: "J4", why: "Five-times maximum is the authored per-dungeon JSON validation ceiling, not the live boss multiplier." },
  { file: /MonsterSkillPassiveLogic\.mlua$/, method: /^BeforeHit$/, value: /^100$/, source: /^or source\.cell == nil and math\.abs\(source\.positionMilli - target\.positionMilli\) <= 100$/, j: "J3", why: "Pre-grid continuous-position compatibility branch only; current grid actors use adjacency and preserve old interpretation for actors lacking cells." },
  { file: /PlacementCombatManaLogic\.mlua$/, method: /^GetTuning$/, value: /^3$/, source: /^property number MaxMp = 3$/, j: "J3", why: "Legacy replay cues missing maxMp retain the original display default; authoritative initialization reads MANA_MAX_MP." },
  { file: /PlacementCombatManaLogic\.mlua$/, method: /^Initialize$/, value: /^100$/, source: /^unit\.criticalDamageBp = \(unit\.criticalDamageBp or _CombatRuntimeCatalogLogic:GetInteger\("DEFAULT_CRITICAL_DAMAGE_BP"\)\) \+ rule\.criticalDamage \* 100$/, j: "J2", why: "Percentage point to basis-point unit conversion." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^TryCastState$/, value: /^56$/, source: /^local candidates=self:Enemies\(localCtx,unit\.cell,unit\.rangeCells or 1,56\)$/, j: "J4", why: "Maximum enumeration is the finite board capacity, not a skill target count; authored targets are separate parameters." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^Lightning$/, value: /^56$/, source: /^for _, candidate in ipairs\(self:Enemies\(ctx,target\.cell,p\.radius,56\)\) do$/, j: "J4", why: "Maximum enumeration is the finite board capacity, not a skill target count; authored targets are separate parameters." },
  { file: /BossSkillLoadoutPolicyLogic\.mlua$/, method: /^ExtraSkillGrade$/, value: /^4$/, source: /^if \(gradeOrder or 0\) >= 4 then return "ULTIMATE" end$/, j: "J3", why: "HIGHEST is the fourth dungeon-grade discriminator in the fixed grade vocabulary; skill/drop quantities and odds are data owned." },
  { file: /BossSkillLoadoutPolicyLogic\.mlua$/, method: /^BaseCandidates$/, value: /^4$/, source: /^if gradeOrder >= 4 then$/, j: "J3", why: "HIGHEST is the fourth dungeon-grade discriminator in the fixed grade vocabulary; skill/drop quantities and odds are data owned." },
  { file: /BossSkillLoadoutPolicyLogic\.mlua$/, method: /^BuildTierSkillStoneEntries$/, value: /^4$/, source: /^local byGrade = \(rateTable\[role or ""\] or \{\}\)\[tostring\(math\.max\(1, math\.min\(4, dungeonGradeOrder or 1\)\)\)\] or \{\}$/, j: "J3", why: "HIGHEST is the fourth dungeon-grade discriminator in the fixed grade vocabulary; skill/drop quantities and odds are data owned." },
  { file: /EndgameApplicationLogic\.mlua$/, method: /^BuildInstantPartySnapshot$/, value: /^3$/, source: /^if required ~= 3 or #ids ~= required then$/, j: "J3", why: "Fixed three-member instant-party transport/schema contract; the authored required count must match this supported protocol." },
  { file: /EngravingInheritanceLogic\.mlua$/, method: /^ApplyState$/, value: /^3$/, source: /^for i = 1, 3 do$/, j: "J3", why: "Three serialized engraving socket positions are moved as one item format." },
  { file: /MagicEngravingActionControllerLogic\.mlua$/, method: /^ExecuteOptionChange$/, value: /^3$/, source: /^if bridge == nil or snapshot == nil or \(selectedItemId or ""\) == "" or socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Validate the three serialized engraving socket indexes, not a content pool size." },
  { file: /MagicEngravingActionControllerLogic\.mlua$/, method: /^ExecuteRefine$/, value: /^3$/, source: /^if bridge == nil or snapshot == nil or \(selectedItemId or ""\) == "" or socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Validate the three serialized engraving socket indexes, not a content pool size." },
  { file: /ExpeditionMaintenanceGrowthItemPolicyLogic\.mlua$/, method: /^FindEngravingSocketIndex$/, value: /^3$/, source: /^for socketIndex = 1, 3 do$/, j: "J3", why: "Traverse the three serialized engraving socket positions." },
  { file: /ExpeditionMaintenanceGrowthItemPolicyLogic\.mlua$/, method: /^FindEngravingSocketIndex$/, value: /^3$/, source: /^for socketIndex = 1, 3 do$/, j: "J3", why: "Traverse the three serialized engraving socket positions." },
  { file: /ExpeditionDispatchRosterPresenterLogic\.mlua$/, method: /^ApplyRosterCard$/, value: /^5$/, source: /^local promotion = math\.min\(5, math\.max\(0, entry\.promotion or 0\)\)$/, j: "J1", why: "Clamp promotion badge presentation to the five authored badge appearances." },
  { file: /ExpeditionMaintenanceActionControllerLogic\.mlua$/, method: /^DispatchEngravingMutation$/, value: /^3$/, source: /^if targetItemId == "" or socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Reject indexes outside the three serialized engraving socket positions." },
  { file: /ExpeditionMaintenancePresenterLogic\.mlua$/, method: /^ShowSkillTooltip$/, value: /^5$/, source: /^grade = grades\[math\.max\(1, math\.min\(5, math\.floor\(entry\.level\)\)\)\]$/, j: "J3", why: "Five-grade name lookup indexes the fixed skill grade vocabulary." },
  { file: /ExpeditionMaintenancePresenterLogic\.mlua$/, method: /^ApplyPromotionPlan$/, value: /^10$/, source: /^view\.levelAmountText\.Text = string\.format\("%d \/ %d", plan\.currentLevel or 1, plan\.requiredLevel or 10\)$/, j: "J1", why: "Display-only denominator fallback while promotion plan has no requiredLevel; eligibility is server-owned." },
  { file: /HeadquartersChampionsPresenterLogic\.mlua$/, method: /^CycleRosterSlot$/, value: /^9$/, source: /^if #candidates < 1 or slotIndex < 1 or slotIndex > 9 then$/, j: "J3", why: "Nine-slot frozen roster schema has three active slots; catalog itself validates ROSTER_SIZE exactly nine." },
  { file: /HeadquartersChampionsPresenterLogic\.mlua$/, method: /^CycleRosterSlot$/, value: /^3$/, source: /^local targetActiveOk = not \(slotIndex <= 3 and heavy\[characterId\] == true\)$/, j: "J3", why: "Nine-slot frozen roster schema has three active slots; catalog itself validates ROSTER_SIZE exactly nine." },
  { file: /HeadquartersChampionsPresenterLogic\.mlua$/, method: /^CaptureSeasonPayload$/, value: /^9$/, source: /^if registration ~= nil and registration\.registered == true and type\(restoredIds\) == "table" and #restoredIds == 9 then$/, j: "J3", why: "Nine-slot frozen roster schema has three active slots; catalog itself validates ROSTER_SIZE exactly nine." },
  { file: /HeadquartersChampionsPresenterLogic\.mlua$/, method: /^BuildSeasonLines$/, value: /^3$/, source: /^\.\. tostring\(registration\.prelimMatchesPlayed or 0\) \.\. "\/" \.\. tostring\(registration\.prelimMatchLimit or 3\)$/, j: "J1", why: "Display-only stage-counter denominator when the projected registration is incomplete; does not authorize a match." },
  { file: /HeadquartersChampionsPresenterLogic\.mlua$/, method: /^BuildSeasonLines$/, value: /^3$/, source: /^\.\. tostring\(registration\.mainMatchesPlayed or 0\) \.\. "\/" \.\. tostring\(registration\.mainMatchLimit or 3\)$/, j: "J1", why: "Display-only stage-counter denominator when the projected registration is incomplete; does not authorize a match." },
  { file: /ExpeditionDispatchLifecycleSupportLogic\.mlua$/, method: /^SupportApplySetSquadSuccess$/, value: /^3$/, source: /^if bridge == nil or #context\.GetSelectedMemberIds\(\) < 3 then$/, j: "J3", why: "Regular squad RPC carries exactly three member parameters." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^RecommendMembers$/, value: /^3$/, source: /^local required = snapshot\.squadRules\.regularMemberRequired or 3$/, j: "J3", why: "Fixed three-member regular squad RPC/preset schema; RecommendMembers normally reads the authored regularMemberRequired projection." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^RenderPresets$/, value: /^3$/, source: /^save\.ButtonComponent\.Enable = context\.GetRequestPhase\(\) == "IDLE" and #context\.GetSelectedMemberIds\(\) == 3$/, j: "J3", why: "Fixed three-member regular squad RPC/preset schema; RecommendMembers normally reads the authored regularMemberRequired projection." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^SelectPreset$/, value: /^3$/, source: /^if #selectedMemberIds == 3 then _UIPresentationEventBusLogic:Publish\("TUTORIAL", "SIGNAL", "DISPATCH_MEMBERS_READY"\) end$/, j: "J3", why: "Fixed three-member regular squad RPC/preset schema; RecommendMembers normally reads the authored regularMemberRequired projection." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^SavePreset$/, value: /^3$/, source: /^if context\.GetCurrentStep\(\) ~= "MEMBERS" or context\.GetRequestPhase\(\) ~= "IDLE" or #context\.GetSelectedMemberIds\(\) ~= 3 then return end$/, j: "J3", why: "Fixed three-member regular squad RPC/preset schema; RecommendMembers normally reads the authored regularMemberRequired projection." },
  { file: /HeadquartersUILogic\.mlua$/, method: /^HandleHeadquartersSeasonResult$/, value: /^3$/, source: /^local prelimLimit = registration\.prelimMatchLimit or 3$/, j: "J1", why: "Display-only stage match counter fallback; authoritative match limits come from registration rules." },
  { file: /HeadquartersUILogic\.mlua$/, method: /^HandleHeadquartersSeasonResult$/, value: /^3$/, source: /^local mainLimit = registration\.mainMatchLimit or 3$/, j: "J1", why: "Display-only stage match counter fallback; authoritative match limits come from registration rules." },
  { file: /AutoExplorationCombatLogic\.mlua$/, method: /^ResolveSharedAutoBoss$/, value: /^2400$/, source: /^while guard < 2400 do$/, j: "J4", why: "Termination guard for repeated clock draining; authoritative combat duration is separately catalog-owned." },
  { file: /AutoExplorationCombatLogic\.mlua$/, method: /^ResolveSharedAutoBoss$/, value: /^1000$/, source: /^_SharedBossClockSupportLogic:AdvanceAuthority\(run, 1000\)$/, j: "J2", why: "Advance the shared authority by one simulated second in milliseconds." },
  { file: /AutoExplorationEncounterLogic\.mlua$/, method: /^ResolveNpcRivalProxy$/, value: /^100$/, source: /^endTick = 100,$/, j: "J3", why: "NPC_PROXY result-format synthetic end tick; winner and rewards were already computed before this DTO field." },
  { file: /AutoExplorationPathfindingLogic\.mlua$/, method: /^ChooseVacantRetreatNeighbor$/, value: /^4$/, source: /^local preferredRank = 4$/, j: "J3", why: "Ordinal lexicographic preference classes for retreat: unknown, discovered, visited, mandated previous node. Distances/weights are not scaled." },
  { file: /AutoExplorationPathfindingLogic\.mlua$/, method: /^ChooseVacantRetreatNeighbor$/, value: /^3$/, source: /^rank = 3$/, j: "J3", why: "Ordinal lexicographic preference classes for retreat: unknown, discovered, visited, mandated previous node. Distances/weights are not scaled." },
  { file: /AutoExplorationSimulationLogic\.mlua$/, method: /^SimulateWithFrozenSnapshot$/, value: /^16$/, source: /^if \(actionIndex == 1 or actionIndex % 16 == 0\)$/, j: "J5", why: "Only controls non-published diagnostic log sampling." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^BuildClosureStates$/, value: /^4$/, source: /^if #closureStates ~= 4 then$/, j: "J3", why: "Four named closure-state vocabulary entries form a complete state enum, not authored content cardinality." },
  { file: /ExplorationCombatDefeatDomainLogic\.mlua$/, method: /^EnsureCombatDefeatPolicy$/, value: /^5000$/, source: /^run\.combatDefeatPolicy\.baseRiskBp\.BOSS_FAILURE = 5000$/, j: "J3", why: "Backfill missing cause fields in already frozen v2/v3 runs; new runs freeze catalog injury outcomes in CreateCombatDefeatPolicy." },
  { file: /ExplorationCombatDefeatDomainLogic\.mlua$/, method: /^EnsureCombatDefeatPolicy$/, value: /^5000$/, source: /^run\.combatDefeatPolicy\.baseRiskBp\.HIDDEN_BOSS_FAILURE = 5000$/, j: "J3", why: "Backfill missing cause fields in already frozen v2/v3 runs; new runs freeze catalog injury outcomes in CreateCombatDefeatPolicy." },
  { file: /ExplorationFrozenLayoutSupportLogic\.mlua$/, method: /^ApplyFrozenDispatchMetadata$/, value: /^180$/, source: /^run\.environment\.collapseTurn = environmentSnapshot\.collapseTurn or 180$/, j: "J3", why: "Only closureClockVersion=1 frozen turn-based snapshots use these legacy constants; v2 uses tick catalog rules." },
  { file: /ExplorationFrozenLayoutSupportLogic\.mlua$/, method: /^ApplyFrozenDispatchMetadata$/, value: /^30$/, source: /^run\.environment\.collapseTurn = math\.max\(30,$/, j: "J3", why: "Only closureClockVersion=1 frozen turn-based snapshots use these legacy constants; v2 uses tick catalog rules." },
  { file: /ExplorationFrozenLayoutSupportLogic\.mlua$/, method: /^ApplyFrozenDispatchMetadata$/, value: /^15$/, source: /^run\.environment\.collapseTurn - 15\)$/, j: "J3", why: "Only closureClockVersion=1 frozen turn-based snapshots use these legacy constants; v2 uses tick catalog rules." },
  { file: /ManualExplorationRunEnvironmentSchemaSupportLogic\.mlua$/, method: /^SupportEnsureRunEnvironmentCoreSchema$/, value: /^180$/, source: /^run\.environment\.collapseTurn = 180$/, j: "J3", why: "Only legacy turn-based closure schema uses these values; contemporary tick-based pacing is data owned." },
  { file: /ManualExplorationRunEnvironmentSchemaSupportLogic\.mlua$/, method: /^SupportEnsureClosurePacingSchema$/, value: /^30$/, source: /^run\.environment\.closureWarningTurns = legacyPacing and 10 or 30$/, j: "J3", why: "Only legacy turn-based closure schema uses these values; contemporary tick-based pacing is data owned." },
  { file: /ManualExplorationRunEnvironmentSchemaSupportLogic\.mlua$/, method: /^SupportEnsureClosurePacingSchema$/, value: /^15$/, source: /^run\.environment\.closureUnstableTurns = legacyPacing and 5 or 15$/, j: "J3", why: "Only legacy turn-based closure schema uses these values; contemporary tick-based pacing is data owned." },
  { file: /ManualRewardSummaryDomainLogic\.mlua$/, method: /^BuildMiningResourceBundleWithDungeon$/, value: /^4$/, source: /^local gradeOrder = math\.max\(1, math\.min\(4, dungeonGradeOrder\)\)$/, j: "J3", why: "Four dungeon-grade enum identities; probabilities and quantities in each branch are data owned." },
  { file: /ManualRewardSummaryDomainLogic\.mlua$/, method: /^BuildMiningResourceBundleWithDungeon$/, value: /^3$/, source: /^elseif gradeOrder == 3 then$/, j: "J3", why: "Four dungeon-grade enum identities; probabilities and quantities in each branch are data owned." },
  { file: /DungeonExplorationRulesLogic\.mlua$/, method: /^SupportApplyHiddenBossGradeDebuff$/, value: /^4$/, source: /^local gradeOrder = math\.floor\(dungeonGradeOrder or 4\)$/, j: "J3", why: "Four grade row suffixes and three stat-debuff opcodes are fixed schema vocabulary; stack counts and coefficients are authored per row." },
  { file: /DungeonExplorationRulesLogic\.mlua$/, method: /^SupportApplyHiddenBossGradeDebuff$/, value: /^4$/, source: /^if gradeOrder < 1 or gradeOrder > 4 then$/, j: "J3", why: "Four grade row suffixes and three stat-debuff opcodes are fixed schema vocabulary; stack counts and coefficients are authored per row." },
  { file: /DungeonExplorationRulesLogic\.mlua$/, method: /^SupportApplyHiddenBossGradeDebuff$/, value: /^4$/, source: /^gradeOrder = 4$/, j: "J3", why: "Four grade row suffixes and three stat-debuff opcodes are fixed schema vocabulary; stack counts and coefficients are authored per row." },
  { file: /DungeonExplorationRulesLogic\.mlua$/, method: /^SupportApplyHiddenBossGradeDebuff$/, value: /^3$/, source: /^if stacks >= 3 then$/, j: "J3", why: "Four grade row suffixes and three stat-debuff opcodes are fixed schema vocabulary; stack counts and coefficients are authored per row." },
  { file: /ManaStoneGradeUpDropPolicyLogic\.mlua$/, method: /^RollForDefeatedMonster$/, value: /^3$/, source: /^elseif dungeonGradeOrder == 3 then$/, j: "J3", why: "UPPER dungeon grade discriminator; per-grade drop odds and quantities are authored separately." },
  { file: /ManaStoneGradeUpDropPolicyLogic\.mlua$/, method: /^RollForDefeatedMonster$/, value: /^3$/, source: /^elseif dungeonGradeOrder == 3 then$/, j: "J3", why: "UPPER dungeon grade discriminator; per-grade drop odds and quantities are authored separately." },
  { file: /MutationDifficultyPolicyLogic\.mlua$/, method: /^ResolveEncounterGradeOrder$/, value: /^4$/, source: /^if monsterTier == "HIGHEST" then return 4 end$/, j: "J3", why: "HIGHEST/UPPER enum ordinals, not tunable grade probability or scaling." },
  { file: /MutationDifficultyPolicyLogic\.mlua$/, method: /^ResolveEncounterGradeOrder$/, value: /^3$/, source: /^return 3$/, j: "J3", why: "HIGHEST/UPPER enum ordinals, not tunable grade probability or scaling." },
  { file: /PlayerRunStateClientProjectionSupportLogic\.mlua$/, method: /^ProjectClientEnvironment$/, value: /^10$/, source: /^durationTicks = session\.durationTicks or 10,$/, j: "J1", why: "Client presentation fallback for old/missing timing or max-HP projection; never applied to authority." },
  { file: /PlayerRunStateClientProjectionSupportLogic\.mlua$/, method: /^ProjectClientEnvironment$/, value: /^100$/, source: /^\/ math\.max\(1, source\.dimensionalBoss\.maxHp or 100\)\) \} or nil,$/, j: "J1", why: "Client presentation fallback for old/missing timing or max-HP projection; never applied to authority." },
  { file: /PlayerRunStateClientProjectionSupportLogic\.mlua$/, method: /^ProjectClientEnvironment$/, value: /^100$/, source: /^hpPercent = math\.floor\(math\.max\(0, source\.dimensionalBoss\.hp or 0\) \* 100$/, j: "J2", why: "HP fraction to percentage unit conversion." },
  { file: /PlayerRunStateSupportLogic\.mlua$/, method: /^SupportHandleManualCombatReplay$/, value: /^0\.05$/, source: /^local stepSeconds = 0\.05$/, j: "J1", why: "Client replay presentation scheduler cadence; server combat uses STEP_MS." },
  { file: /PlayerRunStateSupportLogic\.mlua$/, method: /^SupportStartPreparedCombat$/, value: /^3$/, source: /^if not decoded or type\(cells\) ~= "table" or not _CoreSchemaLogic:IsDenseArray\(cells, 3\)$/, j: "J3", why: "Three-cell formation RPC schema bound." },
  { file: /FacilityJobApplicationLogic\.mlua$/, method: /^StartLifecycleJob$/, value: /^5$/, source: /^if lifecycle\.appliedOps\[clientActionId\] ~= true and \(requestedSlot > 5$/, j: "J3", why: "Five indexed clinic positions are the current clinic-slot serialization/UI contract." },
  { file: /FacilityScoutPolicyLogic\.mlua$/, method: /^BuildClientScoutRuleSnapshot$/, value: /^5$/, source: /^facilityUpgrades = facilityUpgrades, clinicRules = clinicRules, clinicSlots = 5,$/, j: "J3", why: "Expose the five indexed clinic positions supported by ClinicSlotPolicy and the fixed clinic UI." },
  { file: /FacilityJobDomainLogic\.mlua$/, method: /^PrepareClinicInstantCompletion$/, value: /^50000$/, source: /^if not _CoreSchemaLogic:IsFiniteInteger\(price, 0, 50000\) or \(severity == "HEAVY" and price < 100\) then$/, j: "J3", why: "Validate the frozen price on an already-created job using its historical supported range; new quotes use authored price rules." },
  { file: /FacilityJobDomainLogic\.mlua$/, method: /^PrepareClinicInstantCompletion$/, value: /^100$/, source: /^if not _CoreSchemaLogic:IsFiniteInteger\(price, 0, 50000\) or \(severity == "HEAVY" and price < 100\) then$/, j: "J3", why: "Validate the frozen price on an already-created job using its historical supported range; new quotes use authored price rules." },
  { file: /EquipmentOptionContractLogic\.mlua$/, method: /^ValidateOption$/, value: /^10000$/, source: /^if option\.op == "MAX_HP_FLAT" and \(option\.value < 0 or option\.value > 10000\) then$/, j: "J4", why: "Authored equipment-option field range validator; actual HP bonuses come from option data." },
  { file: /PlayerInventorySupportLogic\.mlua$/, method: /^EnsureItemEngravingSockets$/, value: /^3$/, source: /^for socketIndex = 1, 3 do$/, j: "J3", why: "Fixed three-position engraving item schema; reroll tier/option pools are separately data owned." },
  { file: /PlayerInventorySupportLogic\.mlua$/, method: /^BuildApplyChaosEngraving$/, value: /^3$/, source: /^if socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Fixed three-position engraving item schema; reroll tier/option pools are separately data owned." },
  { file: /PlayerInventorySupportLogic\.mlua$/, method: /^BuildApplyTargetedEngraving$/, value: /^3$/, source: /^if socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Fixed three-position engraving item schema; reroll tier/option pools are separately data owned." },
  { file: /PlayerInventorySupportLogic\.mlua$/, method: /^BuildApplyEngravingRefine$/, value: /^3$/, source: /^if socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Fixed three-position engraving item schema; reroll tier/option pools are separately data owned." },
  { file: /PlayerInventorySupportLogic\.mlua$/, method: /^BuildPrepareChaosEngraving$/, value: /^3$/, source: /^if socketIndex < 1 or socketIndex > 3 then$/, j: "J3", why: "Fixed three-position engraving item schema; reroll tier/option pools are separately data owned." },
  { file: /LeagueRewardChestDomainLogic\.mlua$/, method: /^$/, value: /^3$/, source: /^property integer MaxSlotCount = 3$/, j: "J4", why: "Physical three-button chest UI capacity; actual chest count is data owned and validated against this supported capacity." },
  { file: /LeagueEntryUILogic\.mlua$/, method: /^RenderRival$/, value: /^3$/, source: /^for memberIndex = 1, 3 do$/, j: "J1", why: "Render three fixed rival-member labels; submitted selection uses the projected roster size." },
  { file: /TransferMarketUILogic\.mlua$/, method: /^ListingPower$/, value: /^10$/, source: /^return character\.powerScore or character\.power or \(\(character\.level or 1\) \* 10$/, j: "J1", why: "Display-only fallback for legacy listings without a projected power score; no price or eligibility calculation." },
  { file: /ObjectiveCatalogLogic\.mlua$/, method: /^BuildCandidate$/, value: /^10$/, source: /^or item\.activityPoints < 10 or item\.activityPoints > 20\) then$/, j: "J4", why: "Schema validation bounds on authored objective activity points." },
  { file: /ObjectiveCatalogLogic\.mlua$/, method: /^BuildCandidate$/, value: /^20$/, source: /^or item\.activityPoints < 10 or item\.activityPoints > 20\) then$/, j: "J4", why: "Schema validation bounds on authored objective activity points." },
  { file: /PlacementCombatPresenterLogic\.mlua$/, method: /^RefreshPlacementHighlights$/, value: /^3$/, source: /^local show = self\.Preparing and not self\.StartPending and selected >= 1 and selected <= 3$/, j: "J1", why: "Highlight only the three fixed player-placement widgets." },
  { file: /ResourceEconomyCatalogSupportLogic\.mlua$/, method: /^SupportParseSettlementGradeRow$/, value: /^2000$/, source: /^if entry\.miningExpMax < entry\.miningExpMin or entry\.miningExpMaxBonusBp > 2000 then$/, j: "J4", why: "Validation ceiling for authored mining bonus; the live bonus is loaded per grade." },
  { file: /SettlementLogic\.mlua$/, method: /^BuildRewardCargo$/, value: /^15000$/, source: /^and convenience ~= nil and convenience\.mesoMultiplierBp == 15000 and 15000 or 10000$/, j: "J3", why: "Interpret legacy frozen monthly-pass snapshots with their original 1.5 multiplier; current commerce projects identity 10000." },
  { file: /SettlementLogic\.mlua$/, method: /^BuildRewardCargo$/, value: /^15000$/, source: /^and convenience ~= nil and convenience\.mesoMultiplierBp == 15000 and 15000 or 10000$/, j: "J3", why: "Interpret legacy frozen monthly-pass snapshots with their original 1.5 multiplier; current commerce projects identity 10000." },
  { file: /SettlementLogic\.mlua$/, method: /^BuildRewardCargo$/, value: /^10000$/, source: /^and convenience ~= nil and convenience\.mesoMultiplierBp == 15000 and 15000 or 10000$/, j: "J3", why: "Interpret legacy frozen monthly-pass snapshots with their original 1.5 multiplier; current commerce projects identity 10000." },
  { file: /CombatSkillCatalogLogic\.mlua$/, method: /^BuildPierceTargetParams$/, value: /^100$/, source: /^if milliPerWorldUnit <= 0 then milliPerWorldUnit = 100 end$/, j: "J2", why: "Legacy unit conversion fallback in pierce-target authoring; current runtime provides its conversion rule." },
  { file: /SkillInheritanceCatalogLogic\.mlua$/, method: /^$/, value: /^3$/, source: /^property table GradeLevels = \{ COMMON = 1, RARE = 2, EPIC = 3, LEGENDARY = 4, ULTIMATE = 5 \}$/, j: "J3", why: "Fixed skill-grade name to ordinal identity mapping; inheritance eligibility comes from authored retirementLegacyLevel." },
  { file: /SkillInheritanceCatalogLogic\.mlua$/, method: /^$/, value: /^4$/, source: /^property table GradeLevels = \{ COMMON = 1, RARE = 2, EPIC = 3, LEGENDARY = 4, ULTIMATE = 5 \}$/, j: "J3", why: "Fixed skill-grade name to ordinal identity mapping; inheritance eligibility comes from authored retirementLegacyLevel." },
  { file: /SkillInheritanceCatalogLogic\.mlua$/, method: /^$/, value: /^5$/, source: /^property table GradeLevels = \{ COMMON = 1, RARE = 2, EPIC = 3, LEGENDARY = 4, ULTIMATE = 5 \}$/, j: "J3", why: "Fixed skill-grade name to ordinal identity mapping; inheritance eligibility comes from authored retirementLegacyLevel." },
  { file: /SquadApplicationLogic\.mlua$/, method: /^SaveDispatchPreset$/, value: /^3$/, source: /^if #memberIds ~= 3 or not squads:ValidateRegularMemberIds\(memberIds\) then$/, j: "J3", why: "Persisted regular squad preset uses the three-parameter member RPC schema." },
  { file: /SquadDataComponent\.mlua$/, method: /^ValidatePayload$/, value: /^3$/, source: /^or #preset\.memberIds ~= 3 or not self:ValidateRegularMemberIds\(preset\.memberIds\) then return false end$/, j: "J3", why: "Validate existing three-member preset wire/storage format." },
  { file: /TutorialFlowLogic\.mlua$/, method: /^ScheduleTargetRetry$/, value: /^0\.2$/, source: /^if retrySeconds <= 0 then retrySeconds = 0\.2 end$/, j: "J1", why: "Client tutorial target discovery retry and warning timing; no gameplay progression or server requests are retried." },
  { file: /TutorialFlowLogic\.mlua$/, method: /^ScheduleTargetRetry$/, value: /^10$/, source: /^if timeoutSeconds <= 0 then timeoutSeconds = 10 end$/, j: "J1", why: "Client tutorial target discovery retry and warning timing; no gameplay progression or server requests are retried." },
  { file: /UniqueSkillEvolutionCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^5$/, source: /^for stage = 1, 5 do if family\[stage\] == nil then log_error\("DE-DATA UNIQUESKILLEVOLUTIONDATA_INVALID dataSet=UniqueSkillEvolutionData row=" \.\. tostring\(0\) \.\. " column=stage reason=STAGE_MISSING"\) return false end end$/, j: "J3", why: "The unique_v2 schema supports five fixed stage identities per family; authored stage payload and inheritance eligibility are separately data owned. Additional stages require a versioned schema/behavior change." },
  { file: /UniqueSkillEvolutionCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^5$/, source: /^for stage = 2, 5 do$/, j: "J3", why: "The unique_v2 schema supports five fixed stage identities per family; authored stage payload and inheritance eligibility are separately data owned. Additional stages require a versioned schema/behavior change." },
  { file: /UniqueSkillEvolutionCatalogLogic\.mlua$/, method: /^Get$/, value: /^5$/, source: /^return _MasterDataValueLogic:CopyValue\(family\[math\.max\(1, math\.min\(5, math\.floor\(level or 1\)\)\)\]\)$/, j: "J3", why: "The unique_v2 schema supports five fixed stage identities per family; authored stage payload and inheritance eligibility are separately data owned. Additional stages require a versioned schema/behavior change." },
  { file: /UniqueSkillEvolutionCatalogLogic\.mlua$/, method: /^GetUnlockedLevel$/, value: /^5$/, source: /^return math\.max\(1, math\.min\(5, math\.floor\(math\.max\(tonumber\(character\.uniqueSkillLevel\) or 1,$/, j: "J3", why: "The unique_v2 schema supports five fixed stage identities per family; authored stage payload and inheritance eligibility are separately data owned. Additional stages require a versioned schema/behavior change." },
  { file: /CharacterGenerationCatalogLogic\.mlua$/, method: /^IsValidRuid$/, value: /^32$/, source: /^if value == nil or #value ~= 32 then$/, j: "J2", why: "RUID is a fixed 32-hex resource identifier." },
  { file: /CharacterMetaApplicationLogic\.mlua$/, method: /^DecodeAppearanceSelection$/, value: /^11$/, source: /^if #values ~= 11 then$/, j: "J3", why: "Appearance selection wire format contains eleven fields." },
  { file: /CharacterMetaApplicationLogic\.mlua$/, method: /^HandleAppearancePage$/, value: /^10000$/, source: /^if allowed\[category\]~=true or page<1 or page>10000 then code="INVALID_PAYLOAD" end$/, j: "J4", why: "Reject malformed page indexes before bounded catalog pagination." },
  { file: /CharacterMetaApplicationLogic\.mlua$/, method: /^HandleAppearancePage$/, value: /^12$/, source: /^payload\.page=math\.min\(page,math\.max\(1,math\.ceil\(payload\.totalCount\/12\)\)\)$/, j: "J1", why: "Appearance picker renders twelve cards per page; no gameplay or acquisition quota." },
  { file: /CharacterMetaApplicationLogic\.mlua$/, method: /^HandleAppearancePage$/, value: /^12$/, source: /^for ordinal=\(payload\.page-1\)\*12\+1,math\.min\(payload\.page\*12,payload\.totalCount\) do$/, j: "J1", why: "Appearance picker renders twelve cards per page; no gameplay or acquisition quota." },
  { file: /CharacterMetaApplicationLogic\.mlua$/, method: /^HandleAppearancePage$/, value: /^12$/, source: /^for ordinal=\(payload\.page-1\)\*12\+1,math\.min\(payload\.page\*12,payload\.totalCount\) do$/, j: "J1", why: "Appearance picker renders twelve cards per page; no gameplay or acquisition quota." },
  { file: /CombatManaStateLogic\.mlua$/, method: /^PushPassiveCue$/, value: /^0\.75$/, source: /^if previous ~= nil and tick - previous < self:SecondsToTicks\(0\.75\) then return end$/, j: "J1", why: "Throttle repeated passive presentation cues only; mana and authoritative combat state are unaffected." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^Distance$/, value: /^1000$/, source: /^return \(self\.Distances\[first\] or \{\}\)\[second\] or 1000$/, j: "J2", why: "Unreachable distance sentinel, greater than any valid board distance." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^NearestEnemy$/, value: /^1000$/, source: /^local nearest, best = nil, 1000$/, j: "J2", why: "Unreachable distance sentinel, greater than any valid board distance." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^Candidates$/, value: /^1000$/, source: /^and \(team == source\.team or \(distances ~= nil and \(distances\[candidate\.cell\] or 1000\) <= \(source\.rangeCells or 1\)\)\) then$/, j: "J2", why: "Unreachable distance sentinel, greater than any valid board distance." },
  { file: /ChampionsMatchRosterDomainLogic\.mlua$/, method: /^GenerateProceduralRoster$/, value: /^3$/, source: /^agi = math\.max\(tuning\.statMin, math\.floor\(baseStat \* \(\(roleIdx == 3 or roleIdx == 4\) and tuning\.primaryRate or tuning\.secondaryRate\)\)\),$/, j: "J3", why: "Role indexes identify archer/thief/mage branches; multipliers are separately catalog owned." },
  { file: /ChampionsMatchRosterDomainLogic\.mlua$/, method: /^GenerateProceduralRoster$/, value: /^4$/, source: /^agi = math\.max\(tuning\.statMin, math\.floor\(baseStat \* \(\(roleIdx == 3 or roleIdx == 4\) and tuning\.primaryRate or tuning\.secondaryRate\)\)\),$/, j: "J3", why: "Role indexes identify archer/thief/mage branches; multipliers are separately catalog owned." },
  { file: /ChampionsMatchRosterDomainLogic\.mlua$/, method: /^GenerateProceduralRoster$/, value: /^5$/, source: /^int = math\.max\(tuning\.statMin, math\.floor\(baseStat \* \(\(roleIdx == 2 or roleIdx == 5\) and tuning\.primaryRate or tuning\.secondaryRate\)\)\),$/, j: "J3", why: "Role indexes identify archer/thief/mage branches; multipliers are separately catalog owned." },
  { file: /ChampionsMatchRosterDomainLogic\.mlua$/, method: /^GenerateProceduralRoster$/, value: /^1\.0$/, source: /^vit = math\.max\(tuning\.statMin, math\.floor\(baseStat \* \(roleIdx == 1 and tuning\.warriorVitalityRate or 1\.0\)\)\),$/, j: "J2", why: "Identity multiplier for non-warrior vitality." },
  { file: /ChampionsSimulationDomainLogic\.mlua$/, method: /^BuildScrubbedReplayParties$/, value: /^100$/, source: /^hpPercent = 100,$/, j: "J2", why: "Full HP percentage used to scrub replay presentation." },
  { file: /ChampionsLeaguePolicyLogic\.mlua$/, method: /^BuildSchedule$/, value: /^9$/, source: /^if string\.sub\(rawSeason, 1, 2\) == "C_" and string\.len\(rawSeason\) >= 9 then$/, j: "J3", why: "Minimum encoded season identifier length before parsing." },
  { file: /UniqueSkillEffectPolicyLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 \+ p\.ambushBp\) \/ 10000\)$/, j: "J2", why: "Basis-point identity multiplier, not an authored damage bonus." },
  { file: /UniqueSkillEffectPolicyLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 \+ action\.evolutionBoostBp\) \/ 10000\)$/, j: "J2", why: "Basis-point identity multiplier, not an authored damage bonus." },
  { file: /UniqueSkillEffectPolicyLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 - \(source\.evolutionWeakenBp or 0\)\) \/ 10000\)$/, j: "J2", why: "Basis-point identity multiplier, not an authored damage bonus." },
  { file: /SharedBossCombatPolicyLogic\.mlua$/, method: /^PlaceUnit$/, value: /^10$/, source: /^unit\.positionMilli = math\.floor\(\(point\.x or 0\) \* 10\)$/, j: "J2", why: "Pixel coordinate to positionMilli unit conversion." },
  { file: /FacilityScoutPolicyLogic\.mlua$/, method: /^SecondsPerMinute$/, value: /^60$/, source: /^return 60$/, j: "J2", why: "Minute/hour and percent/basis-point unit definitions." },
  { file: /FacilityScoutPolicyLogic\.mlua$/, method: /^MinutesPerHour$/, value: /^60$/, source: /^return 60$/, j: "J2", why: "Minute/hour and percent/basis-point unit definitions." },
  { file: /FacilityScoutPolicyLogic\.mlua$/, method: /^BasisPointsPerPercent$/, value: /^100$/, source: /^return 100$/, j: "J2", why: "Minute/hour and percent/basis-point unit definitions." },
  { file: /LeagueSeasonDomainLogic\.mlua$/, method: /^ApplyPlayoffMatch$/, value: /^1000$/, source: /^roundIndex = 1000 \+ roundIndex \}\)$/, j: "J3", why: "Persisted playoff round namespace offset separates regular round identifiers." },
  { file: /LeagueSeasonRewardDomainLogic\.mlua$/, method: /^BuildItemViews$/, value: /^1000000$/, source: /^sortOrder = 1000000 \}$/, j: "J1", why: "Fallback display sort rank for unrecognized reward items." },
  { file: /LeagueProjectionSupportLogic\.mlua$/, method: /^DecodeRosterIds$/, value: /^64$/, source: /^if not _CoreSchemaLogic:IsDenseArray\(source, 64\) then return nil end$/, j: "J4", why: "Input dense-array cap before roster validation." },
  { file: /LeagueSettlementProjectionSupportLogic\.mlua$/, method: /^BuildPlayoffBoard$/, value: /^99$/, source: /^seedRank\[tostring\(row\.teamIndex\)\] = row\.rank or 99$/, j: "J2", why: "Missing seed-rank sentinel for bracket sorting." },
  { file: /LeagueSettlementProjectionSupportLogic\.mlua$/, method: /^BuildPlayoffBoard$/, value: /^99$/, source: /^view\.seedRank = seedRank\[key\] or 99$/, j: "J2", why: "Missing seed-rank sentinel for bracket sorting." },
  { file: /LiveOpsAnalyticsLogic\.mlua$/, method: /^RecordCommitted$/, value: /^128$/, source: /^if type\(value\) == "string" and #value > 128 then value = string\.sub\(value, 1, 128\) end$/, j: "J4", why: "Physical event token, memory queue byte/count, and transport document caps; unrelated to configurable flush quotas." },
  { file: /LiveOpsAnalyticsLogic\.mlua$/, method: /^RecordCommitted$/, value: /^4096$/, source: /^if #self\._T\.queue >= 4096 or self\._T\.bytes \+ #encoded > 4194304 then$/, j: "J4", why: "Physical event token, memory queue byte/count, and transport document caps; unrelated to configurable flush quotas." },
  { file: /LiveOpsAnalyticsLogic\.mlua$/, method: /^RecordCommitted$/, value: /^4194304$/, source: /^if #self\._T\.queue >= 4096 or self\._T\.bytes \+ #encoded > 4194304 then$/, j: "J4", why: "Physical event token, memory queue byte/count, and transport document caps; unrelated to configurable flush quotas." },
  { file: /LiveOpsAnalyticsLogic\.mlua$/, method: /^Flush$/, value: /^65536$/, source: /^while #batch > 1 and #_HttpService:JSONEncode\(document\) > 65536 do$/, j: "J4", why: "Physical event token, memory queue byte/count, and transport document caps; unrelated to configurable flush quotas." },
  { file: /LiveOpsObservationLogic\.mlua$/, method: /^Snapshot$/, value: /^25000$/, source: /^while #_HttpService:JSONEncode\(_MasterDataValueLogic:CopyJsonSafe\(result\)\)>25000 do$/, j: "J4", why: "Physical encoded observation document cap." },
  { file: /LiveOpsOverrideSupportLogic\.mlua$/, method: /^Mutate$/, value: /^3$/, source: /^if attempt == 3 and not saved\.conflict then return saved end$/, j: "J4", why: "Bounded CAS attempt guard." },
  { file: /GeneralMailLogic\.mlua$/, method: /^GrantAttachment$/, value: /^512$/, source: /^if #summary>512 then summary="ITEM_LIST_OMITTED" end$/, j: "J4", why: "Audit summary bytes and bounded atomic audit receipt capacity, not mailbox retention." },
  { file: /GeneralMailLogic\.mlua$/, method: /^ClaimAll$/, value: /^12$/, source: /^if operatorCount > 12 then _PersistenceUnitOfWorkLogic:Rollback\(unit\) return \{ ok = false, code = "AUDIT_CAPACITY_EXCEEDED" \} end$/, j: "J4", why: "Audit summary bytes and bounded atomic audit receipt capacity, not mailbox retention." },
  { file: /PersonalMailDeliveryLogic\.mlua$/, method: /^HandleDeliveryHint$/, value: /^128$/, source: /^if not _OperationalFlagLogic:IsFeatureEnabled\("GENERAL_MAIL_ENABLED"\) or userId == "" or #userId > 128 or revision < 1 then return end$/, j: "J4", why: "Reject oversized external user identifier." },
  { file: /MailCatalogLogic\.mlua$/, method: /^BuildCandidate$/, value: /^365$/, source: /^if id == "" or templates\[id\] ~= nil or item\.title == "" or item\.sender == "" or item\.retentionDays <= 0 or item\.retentionDays > 365$/, j: "J4", why: "Catalog schema permits at most one year retention; authored retention is loaded per template." },
  { file: /TransferMarketLogic\.mlua$/, method: /^ApplyRecordedBid$/, value: /^8$/, source: /^if type\(args\.operationId\) ~= "string" or #args\.operationId < 8 or #args\.operationId > 80$/, j: "J4", why: "Operation identifier length validation before shared mutation." },
  { file: /TransferMarketLogic\.mlua$/, method: /^ApplyRecordedBid$/, value: /^80$/, source: /^if type\(args\.operationId\) ~= "string" or #args\.operationId < 8 or #args\.operationId > 80$/, j: "J4", why: "Operation identifier length validation before shared mutation." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^Scalar$/, value: /^120$/, source: /^local limit=\(key=="id" or key=="requestId" or key=="operationId" or key=="purchaseId"\) and 120 or \(key=="items" and 512 or 96\)$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^Scalar$/, value: /^512$/, source: /^local limit=\(key=="id" or key=="requestId" or key=="operationId" or key=="purchaseId"\) and 120 or \(key=="items" and 512 or 96\)$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^Scalar$/, value: /^96$/, source: /^local limit=\(key=="id" or key=="requestId" or key=="operationId" or key=="purchaseId"\) and 120 or \(key=="items" and 512 or 96\)$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^ReadPaymentReceipt$/, value: /^4000$/, source: /^if type\(read\.raw\)~="string" or #read\.raw>4000 then return \{status="INVALID_RECEIPT"\} end$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^CaseCaptureSubmission$/, value: /^4000$/, source: /^while #self:CaseEncode\(result\)>4000 and #result\.records>0 do$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorAccountInspectionLogic\.mlua$/, method: /^CaseCaptureSubmission$/, value: /^4000$/, source: /^if #self:CaseEncode\(result\)>4000 then return \{status="CAPTURE_LIMIT",source="SERVER_PERSISTED",observedAtUtcMs=result\.observedAtUtcMs\} end$/, j: "J4", why: "Sanitized diagnostic scalar and encoded receipt/capture byte caps." },
  { file: /OperatorBulkMailLogic\.mlua$/, method: /^Execute$/, value: /^7$/, source: /^attachmentJson = graded\.ok and graded\.attachmentJson or \(frozen\.attachmentJson or "\{\}"\), retentionDays = frozen\.retentionDays or 7,$/, j: "J3", why: "Legacy frozen delivery payload missing retention field retains its original seven-day interpretation." },
  { file: /OperatorCaseManagementLogic\.mlua$/, method: /^ValidId$/, value: /^8$/, source: /^return #value>=8 and #value<=64 and string\.match\(value,"\^\[%w%-\]\+\$"\)~=nil$/, j: "J4", why: "Case identifier and encoded case document bounds." },
  { file: /OperatorCaseManagementLogic\.mlua$/, method: /^ValidId$/, value: /^64$/, source: /^return #value>=8 and #value<=64 and string\.match\(value,"\^\[%w%-\]\+\$"\)~=nil$/, j: "J4", why: "Case identifier and encoded case document bounds." },
  { file: /OperatorCaseManagementLogic\.mlua$/, method: /^Dispatch$/, value: /^26000$/, source: /^while #raw>26000 and #data\.history>0 do$/, j: "J4", why: "Case identifier and encoded case document bounds." },
  { file: /OperatorCommandLogic\.mlua$/, method: /^ExecuteAnnouncementUpsert$/, value: /^6$/, source: /^math\.floor\(tonumber\(parts\[5\]\) or 0\), table\.concat\(parts, "\|", 6\)\)$/, j: "J3", why: "Announcement wire-format message starts at the sixth field." },
  { file: /OperatorCompensationMailLogic\.mlua$/, method: /^QueueFrozen$/, value: /^8$/, source: /^if recipientUserId == "" or type\(deliveryId\) ~= "string" or #deliveryId < 8 or #deliveryId > 80$/, j: "J4", why: "Delivery and case identifier input bounds." },
  { file: /OperatorCompensationMailLogic\.mlua$/, method: /^QueueFrozen$/, value: /^80$/, source: /^if recipientUserId == "" or type\(deliveryId\) ~= "string" or #deliveryId < 8 or #deliveryId > 80$/, j: "J4", why: "Delivery and case identifier input bounds." },
  { file: /OperatorCompensationMailLogic\.mlua$/, method: /^PreviewForProfile$/, value: /^80$/, source: /^payload\.caseId = _OperatorAccountFieldCatalogLogic:SanitizeText\(request\.caseId or "", 80\)$/, j: "J4", why: "Delivery and case identifier input bounds." },
  { file: /OperatorCompensationMailLogic\.mlua$/, method: /^StageFrozen$/, value: /^7$/, source: /^local retention = math\.max\(1, math\.floor\(tonumber\(payload\.retentionDays\) or 7\)\)$/, j: "J3", why: "Legacy frozen compensation payload missing retention retains seven-day interpretation." },
  { file: /OperatorDataExplorerLogic\.mlua$/, method: /^ExportAccount$/, value: /^4500$/, source: /^for offset=1,#raw,4500 do$/, j: "J4", why: "Physical RPC export chunk size." },
  { file: /OperatorOperationLogic\.mlua$/, method: /^Preview$/, value: /^80$/, source: /^caseId = _OperatorAccountFieldCatalogLogic:SanitizeText\(request\.caseId or "", 80\), allowEquipped = true,$/, j: "J4", why: "Case identifier input bound." },
  { file: /OperatorPlayerDirectoryLogic\.mlua$/, method: /^ScanBudget$/, value: /^40$/, source: /^while consumed < budget and steps < 40 do$/, j: "J4", why: "Guard against excessive cursor iterations independently of configured read budget." },
  { file: /OperatorAccountFieldCatalogLogic\.mlua$/, method: /^AuditEventBytes$/, value: /^24576$/, source: /^return 24576$/, j: "J4", why: "Audit serialized byte ceiling and operation identifier validation." },
  { file: /OperatorAccountFieldCatalogLogic\.mlua$/, method: /^IsOperationId$/, value: /^8$/, source: /^return type\(value\) == "string" and #value >= 8 and #value <= 64 and string\.match\(value, "\^\[%w%-\]\+\$"\) ~= nil$/, j: "J4", why: "Audit serialized byte ceiling and operation identifier validation." },
  { file: /OperatorAccountFieldCatalogLogic\.mlua$/, method: /^IsOperationId$/, value: /^64$/, source: /^return type\(value\) == "string" and #value >= 8 and #value <= 64 and string\.match\(value, "\^\[%w%-\]\+\$"\) ~= nil$/, j: "J4", why: "Audit serialized byte ceiling and operation identifier validation." },
  { file: /OperatorProfileCodeLogic\.mlua$/, method: /^IsValid$/, value: /^64$/, source: /^return value ~= nil and #value > 0 and #value <= 64 and string\.match\(value, "\^\[%w_%-\]\+\$"\) ~= nil$/, j: "J4", why: "Profile code identifier validation." },
  { file: /OperatorOperationStorageLogic\.mlua$/, method: /^UnlinkInbox$/, value: /^3$/, source: /^for _ = 1, 3 do$/, j: "J4", why: "Bounded CAS retry guard; no new retry policy or storage call." },
  { file: /OperatorOperationStorageLogic\.mlua$/, method: /^LinkInbox$/, value: /^3$/, source: /^for _ = 1, 3 do$/, j: "J4", why: "Bounded CAS retry guard; no new retry policy or storage call." },
  { file: /PlayerResourceMarketDomainLogic\.mlua$/, method: /^ValidateMarketBid$/, value: /^80$/, source: /^if type\(entry\) ~= "table" or type\(entry\.operationId\) ~= "string" or #entry\.operationId > 80$/, j: "J4", why: "Operation and listing identifier length validation." },
  { file: /PlayerResourceMarketDomainLogic\.mlua$/, method: /^ValidateMarketBid$/, value: /^8$/, source: /^or #entry\.operationId < 8 or type\(entry\.profileCode\) ~= "string" or entry\.profileCode == ""$/, j: "J4", why: "Operation and listing identifier length validation." },
  { file: /PlayerResourceMarketDomainLogic\.mlua$/, method: /^ValidateMarketBid$/, value: /^64$/, source: /^or type\(entry\.listingId\) ~= "string" or #entry\.listingId == 0 or #entry\.listingId > 64$/, j: "J4", why: "Operation and listing identifier length validation." },
  { file: /PlayerResourceSupportLogic\.mlua$/, method: /^SupportAppendReceipt$/, value: /^512$/, source: /^elseif type\(value\)=="string" and #value<=512 then clean\[key\]=value end$/, j: "J4", why: "Receipt scalar/encoded-byte caps and trimming termination guard." },
  { file: /PlayerResourceSupportLogic\.mlua$/, method: /^SupportAppendReceipt$/, value: /^3500$/, source: /^while #rows>0 and #_HttpService:JSONEncode\(rows\)>3500 do table\.remove\(rows,1\) end$/, j: "J4", why: "Receipt scalar/encoded-byte caps and trimming termination guard." },
  { file: /PlayerResourceSupportLogic\.mlua$/, method: /^SupportEnforceByteWatermark$/, value: /^5000$/, source: /^while guard < 5000 do$/, j: "J4", why: "Receipt scalar/encoded-byte caps and trimming termination guard." },
  { file: /CommerceApplicationLogic\.mlua$/, method: /^BuildClientSnapshot$/, value: /^10000$/, source: /^mesoMultiplierBp = tonumber\(tostring\(\(snapshot\.monthlyPass or \{\}\)\.mesoMultiplierBp or 10000\)\) or 10000,$/, j: "J2", why: "Identity basis-point projection for no monthly-pass bonus." },
  { file: /CommerceApplicationLogic\.mlua$/, method: /^BuildClientSnapshot$/, value: /^10000$/, source: /^mesoMultiplierBp = tonumber\(tostring\(\(snapshot\.monthlyPass or \{\}\)\.mesoMultiplierBp or 10000\)\) or 10000,$/, j: "J2", why: "Identity basis-point projection for no monthly-pass bonus." },
  { file: /CommerceEntitlementDomainLogic\.mlua$/, method: /^GetDungeonModifiers$/, value: /^10000$/, source: /^return \{ mesoMultiplierBp = 10000 \}$/, j: "J2", why: "Identity basis-point multiplier; current commerce adds no dungeon reward modifier." },
  { file: /PaidCrystalLedgerLogic\.mlua$/, method: /^ReceiptKey$/, value: /^8923$/, source: /^return self\.ReceiptPrefix \.\. string\.format\("%\.0f", _DeterministicRandomLogic:HashV1\(8923, purchaseId\)\)$/, j: "J3", why: "Persisted receipt-key hash salts; changing them loses deduplication compatibility." },
  { file: /PaidCrystalLedgerLogic\.mlua$/, method: /^ReceiptKey$/, value: /^12911$/, source: /^\.\. ":" \.\. string\.format\("%\.0f", _DeterministicRandomLogic:HashV1\(12911, purchaseId\)\)$/, j: "J3", why: "Persisted receipt-key hash salts; changing them loses deduplication compatibility." },
  { file: /PaidCrystalLedgerLogic\.mlua$/, method: /^ValidateReceipt$/, value: /^120$/, source: /^and type\(receipt\.purchaseId\) == "string" and #receipt\.purchaseId > 0 and #receipt\.purchaseId <= 120$/, j: "J4", why: "Purchase identifier length bounds." },
  { file: /PaidCrystalLedgerLogic\.mlua$/, method: /^ValidateReceipt$/, value: /^120$/, source: /^and type\(receipt\.purchaseId\) == "string" and #receipt\.purchaseId > 0 and #receipt\.purchaseId <= 120$/, j: "J4", why: "Purchase identifier length bounds." },
  { file: /ResourceEconomyCatalogSupportLogic\.mlua$/, method: /^SupportLoadSettlementRules$/, value: /^10000$/, source: /^local invalidColumn = self:ValidateSettlementJsonShapes\(jsonRules, numberRules\.BASIS_POINTS or 10000\)$/, j: "J2", why: "Basis-point unit fallback in schema validation." },
  { file: /ResourceEconomyCatalogSupportLogic\.mlua$/, method: /^SupportLoadPlayerResourceRules$/, value: /^1000$/, source: /^or numberRules\.ENERGY_RECHARGE_INTERVAL_MS < 1000$/, j: "J4", why: "Minimum one-second recharge interval protects timer frequency; actual interval is data owned." },
  { file: /SettlementLogic\.mlua$/, method: /^BuildRewardCargo$/, value: /^10000$/, source: /^retainedBp = 10000$/, j: "J2", why: "Full retention identity and percentage to basis-point conversion." },
  { file: /SettlementLogic\.mlua$/, method: /^BuildRewardCargo$/, value: /^100$/, source: /^multiplierBp = multiplierBp \+ \(mesoBonusPercent \* 100\)$/, j: "J2", why: "Full retention identity and percentage to basis-point conversion." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^BeginStorageObservation$/, value: /^40$/, source: /^if category == "OTHER" and type\(reason\) == "string" and #reason <= 40 and string\.match\(reason, "\^\[A-Z\]\[A-Z0-9_\]\*\$"\) ~= nil then$/, j: "J4", why: "Diagnostic category token length bound." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^10$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^50$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^100$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^250$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^1000$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^10000$/, source: /^for position, boundary in ipairs\(\{ 10, 50, 100, 250, 1000, 10000 \}\) do$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^FinishStorageObservation$/, value: /^10$/, source: /^local errorIndex = 10$/, j: "J3", why: "Stable histogram bucket boundaries and error bucket index, not request quotas." },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^StorageMetricsSnapshot$/, value: /^7351$/, source: /^result\.instanceToken = _DeterministicRandomLogic:HashV1\(7351, instanceId\)$/, j: "J3", why: "Anonymized instance metric hash salt." },
  { file: /StorageRetryBackoffLogic\.mlua$/, method: /^SpreadDelaySeconds$/, value: /^1000$/, source: /^return safeFloor \+ self:NextDelayMs\(attempt, spreadMs, maxMs\) \/ 1000$/, j: "J2", why: "Milliseconds to seconds conversion." },
  { file: /StorageRetryBackoffLogic\.mlua$/, method: /^WaitBeforeRetry$/, value: /^1000$/, source: /^wait\(delayMs \/ 1000\)$/, j: "J2", why: "Milliseconds to seconds conversion." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^GetCycleStartUtcMs$/, value: /^604800000$/, source: /^local span = cycle == "WEEK" and 604800000 or 86400000$/, j: "J2", why: "UTC week/day durations in milliseconds." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^GetCycleStartUtcMs$/, value: /^86400000$/, source: /^local span = cycle == "WEEK" and 604800000 or 86400000$/, j: "J2", why: "UTC week/day durations in milliseconds." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^GetNextBoundaryUtcMs$/, value: /^604800000$/, source: /^local span = cycle == "WEEK" and 604800000 or 86400000$/, j: "J2", why: "UTC week/day durations in milliseconds." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^GetNextBoundaryUtcMs$/, value: /^86400000$/, source: /^local span = cycle == "WEEK" and 604800000 or 86400000$/, j: "J2", why: "UTC week/day durations in milliseconds." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^ResolveStatus$/, value: /^5$/, source: /^if now >= closeUtcMs then return 5 end$/, j: "J3", why: "Serialized schedule state enum discriminators." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^ResolveStatus$/, value: /^4$/, source: /^if now >= endUtcMs then return 4 end$/, j: "J3", why: "Serialized schedule state enum discriminators." },
  { file: /UtcSchedulePolicyLogic\.mlua$/, method: /^ResolveStatus$/, value: /^3$/, source: /^if now >= startUtcMs then return 3 end$/, j: "J3", why: "Serialized schedule state enum discriminators." },
  { file: /GameRequestBridgeSessionLogic\.mlua$/, method: /^RequestCalculateMiniGameTest$/, value: /^9999$/, source: /^if requestId < 1 or requestId > 2147483647 or primary < 1 or primary > 9999 or sense < 1 or sense > 9999 then return end$/, j: "J5", why: "Maker minigame test input bounds, not production stats." },
  { file: /GameRequestBridgeSessionLogic\.mlua$/, method: /^RequestCalculateMiniGameTest$/, value: /^9999$/, source: /^if requestId < 1 or requestId > 2147483647 or primary < 1 or primary > 9999 or sense < 1 or sense > 9999 then return end$/, j: "J5", why: "Maker minigame test input bounds, not production stats." },
  { file: /GameRequestBridgeSupportInquiryLogic\.mlua$/, method: /^Process$/, value: /^1024$/, source: /^elseif action=="READ" and #input<=1024 and string\.sub\(input,1,1\)=="\{" then$/, j: "J4", why: "Input JSON and ticket identifier byte bounds." },
  { file: /GameRequestBridgeSupportInquiryLogic\.mlua$/, method: /^Process$/, value: /^100$/, source: /^elseif #input <= 100 then return _SupportInquiryApplicationLogic:ReadForOperator\(bridge\.Entity,bridge\._T,action,input\)$/, j: "J4", why: "Input JSON and ticket identifier byte bounds." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^10000$/, source: /^for key, limit in pairs\(\{storeRateBp=10000,storeCapBp=10000,curseBp=5000,curseSec=6,chaseSec=10\}\) do$/, j: "J4", why: "Authored skill parameter schema range validation." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^10000$/, source: /^for key, limit in pairs\(\{storeRateBp=10000,storeCapBp=10000,curseBp=5000,curseSec=6,chaseSec=10\}\) do$/, j: "J4", why: "Authored skill parameter schema range validation." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^5000$/, source: /^for key, limit in pairs\(\{storeRateBp=10000,storeCapBp=10000,curseBp=5000,curseSec=6,chaseSec=10\}\) do$/, j: "J4", why: "Authored skill parameter schema range validation." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^6$/, source: /^for key, limit in pairs\(\{storeRateBp=10000,storeCapBp=10000,curseBp=5000,curseSec=6,chaseSec=10\}\) do$/, j: "J4", why: "Authored skill parameter schema range validation." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^EnsureLoaded$/, value: /^10$/, source: /^for key, limit in pairs\(\{storeRateBp=10000,storeCapBp=10000,curseBp=5000,curseSec=6,chaseSec=10\}\) do$/, j: "J4", why: "Authored skill parameter schema range validation." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^GetBossTierSkillIds$/, value: /^3$/, source: /^local gradeOrders = \{COMMON=1,RARE=2,EPIC=3,LEGENDARY=4,ULTIMATE=5\}$/, j: "J3", why: "Grade name to serialized ordinal enum mapping." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^GetBossTierSkillIds$/, value: /^4$/, source: /^local gradeOrders = \{COMMON=1,RARE=2,EPIC=3,LEGENDARY=4,ULTIMATE=5\}$/, j: "J3", why: "Grade name to serialized ordinal enum mapping." },
  { file: /MonsterSkillCatalogLogic\.mlua$/, method: /^GetBossTierSkillIds$/, value: /^5$/, source: /^local gradeOrders = \{COMMON=1,RARE=2,EPIC=3,LEGENDARY=4,ULTIMATE=5\}$/, j: "J3", why: "Grade name to serialized ordinal enum mapping." },
  { file: /SkillSourceCatalogLogic\.mlua$/, method: /^GetSourcePresentation$/, value: /^80$/, source: /^visual\.casterOriginX = 80$/, j: "J1", why: "Caster sprite origin, scale, and forward presentation ratio." },
  { file: /SkillSourceCatalogLogic\.mlua$/, method: /^GetSourcePresentation$/, value: /^1\.6$/, source: /^visual\.casterScale = 1\.6$/, j: "J1", why: "Caster sprite origin, scale, and forward presentation ratio." },
  { file: /SkillSourceCatalogLogic\.mlua$/, method: /^GetSourcePresentation$/, value: /^0\.4$/, source: /^visual\.casterForwardRatio = 0\.4$/, j: "J1", why: "Caster sprite origin, scale, and forward presentation ratio." },
  { file: /SkillProjectionDomainLogic\.mlua$/, method: /^BuildClientRuleSnapshot$/, value: /^10000$/, source: /^probabilityBpScale = 10000,$/, j: "J2", why: "Probability basis-point unit communicated to UI." },
  { file: /SupportCaseEvidenceLogic\.mlua$/, method: /^Read$/, value: /^4000000$/, source: /^if #raw>4000000 then$/, j: "J4", why: "Reassembled evidence document physical byte limit." },
  { file: /SupportCaseMarketLogic\.mlua$/, method: /^Read$/, value: /^92$/, source: /^if type\(value\)=="string" and _SupportInquiryPolicyLogic:IsReference\(value\) and #value<=92 then$/, j: "J4", why: "Shared-market storage-key identifier bound." },
  { file: /SupportCaseReplayLogic\.mlua$/, method: /^Select$/, value: /^100$/, source: /^if fact\.replayStorageKey==manual and #manual<=100 then return \{key=manual,id=runId,kind="MANUAL",evidenceId=record\.evidenceId\} end$/, j: "J4", why: "Storage key length, recursive depth, and archive encoded byte bounds." },
  { file: /SupportCaseReplayLogic\.mlua$/, method: /^Select$/, value: /^100$/, source: /^if fact\.snapshotStorageKey==auto and #auto<=100 then return \{key=auto,id=runId,kind="AUTO",evidenceId=record\.evidenceId\} end$/, j: "J4", why: "Storage key length, recursive depth, and archive encoded byte bounds." },
  { file: /SupportCaseReplayLogic\.mlua$/, method: /^Scrub$/, value: /^40$/, source: /^if depth>40 then return \{omitted="DEPTH_LIMIT"\} end$/, j: "J4", why: "Storage key length, recursive depth, and archive encoded byte bounds." },
  { file: /SupportCaseReplayLogic\.mlua$/, method: /^Read$/, value: /^300000$/, source: /^if type\(raw\)~="string" or #raw>300000 then out\.status="ARCHIVE_INVALID" return out end$/, j: "J4", why: "Storage key length, recursive depth, and archive encoded byte bounds." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Upload$/, value: /^16$/, source: /^if #requestId<16 or #requestId>64 or string\.match\(requestId,"\^\[%w%-\]\+\$"\)==nil$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Upload$/, value: /^64$/, source: /^if #requestId<16 or #requestId>64 or string\.match\(requestId,"\^\[%w%-\]\+\$"\)==nil$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^16$/, source: /^if #requestId < 16 or #requestId > 64 or string\.match\(requestId,"\^\[%w%-\]\+\$"\)==nil$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^64$/, source: /^if #requestId < 16 or #requestId > 64 or string\.match\(requestId,"\^\[%w%-\]\+\$"\)==nil$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^999999$/, source: /^summary=\{omittedEvents=math\.min\(999999,attachment\.omittedEvents\+policy:BoundedCount\(supplied,"omittedEvents",0,999999\)\),$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^999999$/, source: /^summary=\{omittedEvents=math\.min\(999999,attachment\.omittedEvents\+policy:BoundedCount\(supplied,"omittedEvents",0,999999\)\),$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^999999$/, source: /^evictedEvents=policy:BoundedCount\(supplied,"evictedEvents",0,999999\),$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryApplicationLogic\.mlua$/, method: /^Submit$/, value: /^999999$/, source: /^expiredEvents=policy:BoundedCount\(supplied,"expiredEvents",0,999999\)\}$/, j: "J4", why: "Request identifier and diagnostic counter overflow protection." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^CleanDetail$/, value: /^120$/, source: /^local value=self:SafeToken\(source,key,\(key=="requestId" or key=="subjectId"\) and 120 or 64\)$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^CleanDetail$/, value: /^64$/, source: /^local value=self:SafeToken\(source,key,\(key=="requestId" or key=="subjectId"\) and 120 or 64\)$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^SanitizeDiagnostics$/, value: /^120$/, source: /^local maximum=\(key=="requestId" or key=="subjectId"\) and 120 or 64$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^SanitizeDiagnostics$/, value: /^64$/, source: /^local maximum=\(key=="requestId" or key=="subjectId"\) and 120 or 64$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^IsTicketKey$/, value: /^100$/, source: /^return type\(key\) == "string" and #key <= 100 and string\.match\(key, "\^ticket:\[%w_%-\]\+:\[%w%-\]\+\$"\) ~= nil$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^IsReference$/, value: /^120$/, source: /^return #value>0 and #value<=120 and string\.match\(value,"\^\[%w_:%-%\.\]\+\$"\)~=nil$/, j: "J4", why: "Diagnostic identifier and storage-key validation bounds." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^Priority$/, value: /^3$/, source: /^if status == "FAILED" or status == "TIMEOUT" then return 3 end$/, j: "J3", why: "Diagnostic severity priority enum." },
  { file: /SupportInquiryPolicyLogic\.mlua$/, method: /^DecodeCompact$/, value: /^11$/, source: /^if #values==11 then$/, j: "J3", why: "Compact diagnostic wire format has eleven positional fields." },
  { file: /TutorialFlowLogic\.mlua$/, method: /^ResolveOverlaySize$/, value: /^4$/, source: /^if corners ~= nil and #corners >= 4 then$/, j: "J3", why: "Rectangle geometry has four corners." },
  { file: /TutorialFlowLogic\.mlua$/, method: /^PositionMask$/, value: /^4$/, source: /^if corners == nil or #corners < 4 then return false end$/, j: "J3", why: "Rectangle geometry has four corners." },
  { file: /DungeonCatalogLoaderLogic\.mlua$/, method: /^SupportIngestNodeDataRow$/, value: /^1000000000$/, source: /^0, 1000000000\)$/, j: "J4", why: "Numeric catalog field validation bound." },
  { file: /DungeonCatalogParseLogic\.mlua$/, method: /^ParseDungeons$/, value: /^100000000$/, source: /^100000000\)$/, j: "J4", why: "Numeric catalog field validation bounds." },
  { file: /DungeonCatalogParseLogic\.mlua$/, method: /^ParseEncounters$/, value: /^1000000$/, source: /^1000000\)$/, j: "J4", why: "Numeric catalog field validation bounds." },
  { file: /DungeonCatalogParseLogic\.mlua$/, method: /^ParseEncounters$/, value: /^1000000$/, source: /^1000000\)$/, j: "J4", why: "Numeric catalog field validation bounds." },
  { file: /DungeonContentRepositoryLoaderLogic\.mlua$/, method: /^BuildDungeonHiddenBossPools$/, value: /^1000000$/, source: /^hiddenBossPoolData, row, "weight", 1, 1000000\)$/, j: "J4", why: "Authored pool weight and mobility schema validation bounds." },
  { file: /DungeonContentRepositoryLoaderLogic\.mlua$/, method: /^BuildDungeonHiddenBossPools$/, value: /^25$/, source: /^hiddenBossPoolData, row, "mobility", 1, 25\)$/, j: "J4", why: "Authored pool weight and mobility schema validation bounds." },
  { file: /DungeonContentRepositoryLoaderLogic\.mlua$/, method: /^BuildDungeonDimensionalBossPools$/, value: /^1000000$/, source: /^dimensionalBossPoolData, row, "weight", 1, 1000000\)$/, j: "J4", why: "Authored pool weight and mobility schema validation bounds." },
  { file: /DungeonContentRepositoryLoaderLogic\.mlua$/, method: /^BuildDungeonDimensionalBossPools$/, value: /^25$/, source: /^dimensionalBossPoolData, row, "mobility", 1, 25\)$/, j: "J4", why: "Authored pool weight and mobility schema validation bounds." },
  { file: /DungeonContentRepositoryParseLogic\.mlua$/, method: /^BuildContentThemes$/, value: /^10000$/, source: /^if dodgeBonusBp == nil or dodgeBonusBp < 0 or dodgeBonusBp > 10000$/, j: "J2", why: "Dodge probability must not exceed full basis-point scale." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^ValidateNumberRulesConstraints$/, value: /^10000$/, source: /^if numberRules\.BASIS_POINTS_FULL ~= 10000 or numberRules\.PERCENT_FULL ~= 100$/, j: "J2", why: "Basis-point/percentage unit identities and full probability validation." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^ValidateNumberRulesConstraints$/, value: /^100$/, source: /^if numberRules\.BASIS_POINTS_FULL ~= 10000 or numberRules\.PERCENT_FULL ~= 100$/, j: "J2", why: "Basis-point/percentage unit identities and full probability validation." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^BuildExhaustionBands$/, value: /^10000$/, source: /^or exhaustionThresholds\[minimumCount\] or powerBp == nil or powerBp < 0 or powerBp > 10000$/, j: "J2", why: "Basis-point/percentage unit identities and full probability validation." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^BuildExhaustionBands$/, value: /^10000$/, source: /^or healingBp == nil or healingBp < 0 or healingBp > 10000$/, j: "J2", why: "Basis-point/percentage unit identities and full probability validation." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^BuildClosureStates$/, value: /^50000$/, source: /^or moveSupplyBp < 0 or moveSupplyBp > 50000 then$/, j: "J4", why: "Authored multiplier schema validation bound." },
  { file: /ExplorationRuleCatalogLoaderLogic\.mlua$/, method: /^BuildWeeklyModifiers$/, value: /^50000$/, source: /^if trapDamageBp ~= nil and \(trapDamageBp < 0 or trapDamageBp > 50000\) then$/, j: "J4", why: "Authored multiplier schema validation bound." },
  { file: /ExplorationRuleCatalogParseLogic\.mlua$/, method: /^ParseThemeRules$/, value: /^50000$/, source: /^if value == nil or value ~= math\.floor\(value\) or value < 0 or value > 50000 then$/, j: "J4", why: "Authored multiplier schema validation bound." },
  { file: /MutationCatalogLogic\.mlua$/, method: /^EnsurePublicLoaded$/, value: /^7$/, source: /^for day = 1, 7 do rotation\[day\] = \{\} end$/, j: "J2", why: "Seven days in the weekly calendar." },
  { file: /MutationCatalogLogic\.mlua$/, method: /^EnsurePublicLoaded$/, value: /^7$/, source: /^for day = 1, 7 do$/, j: "J2", why: "Seven days in the weekly calendar." },
  { file: /DungeonExperienceLogic\.mlua$/, method: /^RecordBoss$/, value: /^5000$/, source: /^return self:Accumulate\(run, party, "boss", key, math\.floor\(\(rule\[field\] \* rate \+ 5000\) \/ 10000\)\)$/, j: "J3", why: "Half-scale offset for nearest-integer basis-point rounding." },
  { file: /ManualExplorationActivityDomainLogic\.mlua$/, method: /^BuildTrapDamageScaledOperations$/, value: /^10000$/, source: /^and \(run\.environment\.weeklyMutation\.trapDamageBp or 10000\) or 10000$/, j: "J2", why: "Identity basis-point multiplier for absent environmental modifiers." },
  { file: /ManualExplorationActivityDomainLogic\.mlua$/, method: /^BuildTrapDamageScaledOperations$/, value: /^10000$/, source: /^and \(run\.environment\.weeklyMutation\.trapDamageBp or 10000\) or 10000$/, j: "J2", why: "Identity basis-point multiplier for absent environmental modifiers." },
  { file: /ManualExplorationActivityDomainLogic\.mlua$/, method: /^SupportResolveMiniGameTrapFailure$/, value: /^10000$/, source: /^and \(run\.environment\.weeklyMutation\.trapDamageBp or 10000\) or 10000$/, j: "J2", why: "Identity basis-point multiplier for absent environmental modifiers." },
  { file: /ManualExplorationActivityDomainLogic\.mlua$/, method: /^SupportResolveMiniGameTrapFailure$/, value: /^10000$/, source: /^and \(run\.environment\.weeklyMutation\.trapDamageBp or 10000\) or 10000$/, j: "J2", why: "Identity basis-point multiplier for absent environmental modifiers." },
  { file: /ManualExplorationBossDomainLogic\.mlua$/, method: /^ResolveDimensionalBossBattle$/, value: /^10000$/, source: /^_DungeonExperienceLogic:RecordBoss\(run, party, "DIMENSIONAL", 10000\)$/, j: "J2", why: "Full basis-point reward rate argument." },
  { file: /ManualExplorationEncounterDomainLogic\.mlua$/, method: /^ResolveNpcSquadCollision$/, value: /^10000$/, source: /^local hpResult = _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp\(loser, -10000\)$/, j: "J2", why: "Full HP percentage removal after defeat." },
  { file: /ManualExplorationNodeDomainLogic\.mlua$/, method: /^SupportHandleFarmingNode$/, value: /^100$/, source: /^"RUINS_ENCOUNTER:" \.\. node\.nodeId \.\. ":" \.\. party\.partyId \.\. ":" \.\. tostring\(run\.turn\) \.\. ":" \.\. tostring\(party\.commandIndex or 0\)\) % 100$/, j: "J2", why: "Percent random-roll modulus and full HP removal scale." },
  { file: /ManualExplorationNodeDomainLogic\.mlua$/, method: /^ResolveNodeBattle$/, value: /^10000$/, source: /^local hpResult = _ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp\(party, -10000\)$/, j: "J2", why: "Percent random-roll modulus and full HP removal scale." },
  { file: /ManaStoneGradeUpDropPolicyLogic\.mlua$/, method: /^RollForDefeatedMonster$/, value: /^10000$/, source: /^local basisPoints = _ResourceEconomyCatalogLogic:GetSettlementNumber\("BASIS_POINTS"\) or 10000$/, j: "J2", why: "Basis-point unit identity, separately authored drop thresholds." },
  { file: /MutationSchedulePolicyLogic\.mlua$/, method: /^GetDayOfWeek$/, value: /^3$/, source: /^return \(dayNum \+ 3\) % 7 \+ 1$/, j: "J2", why: "Unix epoch weekday alignment offset." },
  { file: /AutoExplorationEncounterLogic\.mlua$/, method: /^SupportResolveAutoRivalReplay$/, value: /^10000$/, source: /^_ExplorationPartyHpDomainLogic:ApplyPartyHpDeltaBp\(txLoser, -10000\)$/, j: "J2", why: "Full basis-point HP removal after defeat." },
  { file: /AutoExplorationPathfindingLogic\.mlua$/, method: /^QuantizeCoarseBossBearing$/, value: /^0\.01$/, source: /^if absX < 0\.01 and absY < 0\.01 then$/, j: "J4", why: "Near-zero vector epsilon prevents unstable direction classification." },
  { file: /AutoExplorationPathfindingLogic\.mlua$/, method: /^QuantizeCoarseBossBearing$/, value: /^0\.01$/, source: /^if absX < 0\.01 and absY < 0\.01 then$/, j: "J4", why: "Near-zero vector epsilon prevents unstable direction classification." },
  { file: /SharedBossClockSupportLogic\.mlua$/, method: /^AdvanceAuthority$/, value: /^20000$/, source: /^while clock\.combatDebtMs >= stepMs and guard < 20000 and run\.state ~= "TIMEOUT" do$/, j: "J4", why: "Termination guard on draining accumulated combat clock debt." },
  { file: /ExplorationBattleReplayPersistenceLogic\.mlua$/, method: /^Prepare$/, value: /^290000$/, source: /^if #_HttpService:JSONEncode\(record\) > 290000 then$/, j: "J4", why: "Encoded archive safety margin below native 300KB Set limit; no matching policy rule." },
  { file: /ExplorationSettlementApplicationLogic\.mlua$/, method: /^SaveManualReplayArchive$/, value: /^4000$/, source: /^if byteCount > 4000 then$/, j: "J2", why: "Native storage credit byte boundary for archive diagnostic logging." },
  // Storage review: compare domain/shared policies before preserving physical/legacy safety limits.
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^$/, value: /^2097152$/, source: /^property integer ReplayCacheByteLimit = 2097152$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^$/, value: /^19$/, source: /^property integer ReplayChunkCountMax = 19$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^$/, value: /^3$/, source: /^property integer ReplayReadAttemptMax = 3$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^ComputeArchiveChecksum$/, value: /^7919$/, source: /^local result = 7919$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^ComputeArchiveChecksum$/, value: /^3$/, source: /^local complete = #encoded - \(#encoded % 3\)$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^BuildChampionshipReplayWrite$/, value: /^32768$/, source: /^local chunkBytes = math\.min\(32768, self\.ArchiveChunkBytes\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^BuildChampionshipReplayWrite$/, value: /^4$/, source: /^if #key > 100 or chunkBytes < 4 then return \{ ok = false, code = "CHAMPIONSHIP_REPLAY_POLICY_INVALID" \} end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^SaveChampionshipReplay$/, value: /^100$/, source: /^if #partKey <= 100 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ChampionsReplayArchiveStorageLogic\.mlua$/, method: /^DeleteChampionshipReplay$/, value: /^100$/, source: /^if #partKey <= 100 then table\.insert\(keys, partKey\) end$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /LiveOpsJournalStorageLogic\.mlua$/, method: /^ArchivePage$/, value: /^1800000$/, source: /^if #documents>=self:GetPolicy\(\)\.JOURNAL_ARCHIVE_BATCH_MAX or bytes\+#item\.Value>1800000 then allIncluded=false break end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /TransferMarketStorageLogic\.mlua$/, method: /^RetiredReleaseKey$/, value: /^100$/, source: /^return #key <= 100 and key or ""$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /TransferMarketStorageLogic\.mlua$/, method: /^CanStoreBidState$/, value: /^49968$/, source: /^return #_HttpService:JSONEncode\(state\) <= 49968$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /TransferMarketStorageLogic\.mlua$/, method: /^CompareAndSwap$/, value: /^49968$/, source: /^return self:CompareAndSwapWithinLimit\(expectedToken, nextState, 49968\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /TransferMarketStorageLogic\.mlua$/, method: /^CompareAndSwapRecovery$/, value: /^50000$/, source: /^return self:CompareAndSwapWithinLimit\(expectedToken, nextState, 50000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /OperatorOperationReceiptLogic\.mlua$/, method: /^ValidKey$/, value: /^100$/, source: /^return type\(key\) == "string" and string\.match\(key, "\^opsreceipt:v1:\[%w%-\]\+:\[%w_\]\+\$"\) ~= nil and #key <= 100$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /OperatorOperationReceiptLogic\.mlua$/, method: /^BuildBatch$/, value: /^48000$/, source: /^if total > 48000 then return \{ ok = false, code = "AUDIT_CAPACITY_EXCEEDED" \} end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^SameTableValue$/, value: /^200000$/, source: /^local remaining = 200000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^DenseRecordRows$/, value: /^16384$/, source: /^if type\(rows\) ~= "table" or expected < 0 or expected > 16384 or #rows ~= expected then return false end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^ValidateRunRecordManifest$/, value: /^16384$/, source: /^or manifest\.traceCount < 0 or manifest\.traceCount > 16384 or manifest\.traceCount % 1 ~= 0$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^ValidateRunRecordManifest$/, value: /^8$/, source: /^or type\(manifest\.segments\) ~= "table" or #manifest\.segments < 1 or #manifest\.segments > 8$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^IsInlineCheckpoint$/, value: /^49152$/, source: /^or type\(reference\.body\) ~= "string" or #reference\.body < 1 or #reference\.body > 49152 then return false end$/, j: "J3", why: "Retired LIVE_INLINE_V1/V2/V3 restore contract; current code has no inline checkpoint writer, so current domain limits must not reinterpret historical bodies." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^DecodeInlineCheckpoint$/, value: /^196608$/, source: /^if #result\.logicalJson > 196608 then return failure\(\) end$/, j: "J3", why: "Retired LIVE_INLINE_V1/V2/V3 restore contract; current code has no inline checkpoint writer, so current domain limits must not reinterpret historical bodies." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^ValidateJournalReference$/, value: /^4000$/, source: /^and type\(tail\.packet\) == "string" and #tail\.packet > 0 and #tail\.packet <= 4000$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ExplorationCheckpointCodecLogic\.mlua$/, method: /^ValidateJournalReference$/, value: /^4000$/, source: /^and #_HttpService:JSONEncode\(tail\) <= 4000$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Diff$/, value: /^64$/, source: /^if visits > 1000000 or level > 64 then error\("JOURNAL_DIFF_LIMIT"\) end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Diff$/, value: /^64$/, source: /^if visits > 1000000 or level \+ 1 > 64 then error\("JOURNAL_DIFF_LIMIT"\) end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Apply$/, value: /^250000$/, source: /^dense\(change\[2\], 250000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Apply$/, value: /^250000$/, source: /^dense\(change\[3\], 250000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Apply$/, value: /^250000$/, source: /^dense\(old, 250000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Apply$/, value: /^250000$/, source: /^dense\(change\[3\], 250000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Pack$/, value: /^8192$/, source: /^if id == nil and #state\.strings < 8192 and #item <= 16384 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Pack$/, value: /^16384$/, source: /^if id == nil and #state\.strings < 8192 and #item <= 16384 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Pack$/, value: /^8192$/, source: /^local intern = #canonical >= 256 and #state\.nodes < 8192 and state\.nodeBytes \+ #canonical <= 16777216$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Pack$/, value: /^16777216$/, source: /^local intern = #canonical >= 256 and #state\.nodes < 8192 and state\.nodeBytes \+ #canonical <= 16777216$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Unpack$/, value: /^8192$/, source: /^or packet\.nodeBase ~= #state\.nodes or not integer\(packet\.nodeCount, 8192 - #state\.nodes\) then error\("JOURNAL_DICTIONARY_BASE"\) end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Unpack$/, value: /^8192$/, source: /^dense\(strings, 8192 - #state\.strings\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Unpack$/, value: /^16384$/, source: /^if type\(item\) ~= "string" or #item > 16384 then error\("JOURNAL_STRING"\) end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalCodecLogic\.mlua$/, method: /^Unpack$/, value: /^16777216$/, source: /^if state\.nodeBytes > 16777216 then return \{ ok = false, code = "JOURNAL_DICTIONARY_LIMIT" \} end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceAccountLayoutLogic\.mlua$/, method: /^Prepare$/, value: /^4000$/, source: /^if #raw > 4000 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PersistenceDomainRegistrySupportLogic\.mlua$/, method: /^BuildLoadedRegistry$/, value: /^30720$/, source: /^if platformSetMaxBytes < 30720 or platformSetMaxBytes > 300000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceDomainRegistrySupportLogic\.mlua$/, method: /^BuildLoadedRegistry$/, value: /^300000$/, source: /^if platformSetMaxBytes < 30720 or platformSetMaxBytes > 300000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceDomainRegistrySupportLogic\.mlua$/, method: /^IsDomainKey$/, value: /^64$/, source: /^return value ~= nil and value ~= "" and string\.len\(value\) <= 64$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceDomainRegistrySupportLogic\.mlua$/, method: /^IsComponentType$/, value: /^128$/, source: /^return value ~= nil and value ~= "" and string\.len\(value\) <= 128$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistencePayloadCodecLogic\.mlua$/, method: /^PackAccountPayload$/, value: /^4000$/, source: /^if encoded\.ok and self\.EnableAccountPacked8191Writes and codec ~= "" and #encoded\.storedJson > 4000 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PersistencePayloadCodecLogic\.mlua$/, method: /^EncodePayload$/, value: /^4000$/, source: /^and self\.EnableActiveRunPacked8191Writes == true and #encoded\.storedJson > 4000 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PersistencePayloadCodecLogic\.mlua$/, method: /^EncodePayload$/, value: /^4000$/, source: /^and #encoded\.storedJson > 4000 and _PersistenceRecordShapeCodecLogic:IsRecord\(parsed\) then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PersistencePayloadCodecLogic\.mlua$/, method: /^DecodePayload$/, value: /^280000$/, source: /^if #raw > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistencePayloadCodecLogic\.mlua$/, method: /^DecodePayload$/, value: /^280000$/, source: /^if #raw > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecordShapeCodecLogic\.mlua$/, method: /^Encode$/, value: /^256$/, source: /^if #node\.items > 256 then return false end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecordShapeCodecLogic\.mlua$/, method: /^Decode$/, value: /^512$/, source: /^or shapes == nil or shapes\.kind ~= 1 or #shapes\.items > 512$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecordShapeCodecLogic\.mlua$/, method: /^Decode$/, value: /^4096$/, source: /^or strings == nil or strings\.kind ~= 1 or #strings\.items > 4096 or root == nil then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecordShapeCodecLogic\.mlua$/, method: /^Decode$/, value: /^256$/, source: /^if shape\.kind ~= 1 or #shape\.items > 256 then return \{ ok = false, code = "SHAPE" \} end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecoveryLogic\.mlua$/, method: /^Fingerprint$/, value: /^17$/, source: /^local hash = 17$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /PersistenceRecoveryLogic\.mlua$/, method: /^ReadSnapshot$/, value: /^512$/, source: /^or #manifest\.entries < 1 or #manifest\.entries > 512 or type\(manifest\.roots\) ~= "table"$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceRecoveryLogic\.mlua$/, method: /^CollectReferences$/, value: /^49152$/, source: /^if type\(value\.body\) ~= "string" or value\.body == "" or #value\.body > 49152 then return \{ ok = false, code = "BACKUP_INLINE_INVALID" \} end$/, j: "J3", why: "Retired LIVE_INLINE_V1/V2/V3 restore contract; current code has no inline checkpoint writer, so current domain limits must not reinterpret historical bodies." },
  { file: /PersistenceRecoveryLogic\.mlua$/, method: /^CollectReferences$/, value: /^196608$/, source: /^if not decoded\.ok or #decoded\.logicalJson > 196608 then return \{ ok = false, code = "BACKUP_INLINE_INVALID" \} end$/, j: "J3", why: "Retired LIVE_INLINE_V1/V2/V3 restore contract; current code has no inline checkpoint writer, so current domain limits must not reinterpret historical bodies." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^$/, value: /^1048576$/, source: /^property integer MaxHistoryLogicalBytes = 1048576$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Base64Encode$/, value: /^280000$/, source: /^local maxBase64 = 280000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Base64Decode$/, value: /^280000$/, source: /^local maxBase64 = 280000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^280000$/, source: /^local maxDecoded = 280000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^8191$/, source: /^local window = 8191$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^3$/, source: /^local minMatch = 3$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^265$/, source: /^local maxMatch = 265$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^4$/, source: /^local maxCandidates = 4$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^1000000$/, source: /^local maxComparisons = 1000000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^4096$/, source: /^local bucketLimit = 4096$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Compress$/, value: /^210000$/, source: /^local maxStreamBytes = 210000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Decompress$/, value: /^280000$/, source: /^local maxDecoded = 280000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Decompress$/, value: /^8191$/, source: /^local window = 8191$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^Packed8191Decompress$/, value: /^512$/, source: /^if #chunk >= 512 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^TryEncodePacked8191$/, value: /^280000$/, source: /^if rawBytes > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^TryEncodePacked8191$/, value: /^280000$/, source: /^if #envelope > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^DecodePacked8191$/, value: /^280000$/, source: /^or envelope\.rawBytes < 1 or envelope\.rawBytes > 280000 then return \{ ok = false, code = "DECODE_LIMIT" \} end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PersistenceTextKeyCodecLogic\.mlua$/, method: /^DecodePacked8191$/, value: /^280000$/, source: /^if type\(envelope\.data\) ~= "string" or #envelope\.data < 1 or #envelope\.data > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /PlayerDBManagerComponent\.mlua$/, method: /^CommitBootstrapWrites$/, value: /^20$/, source: /^if batch\.invalid == true or batch\.validated ~= true or #batch\.keys > 20 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^RunAccountOperation$/, value: /^30$/, source: /^if self\.Closing or not waitForTurn or elapsed >= 30 then$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^RunAccountOperation$/, value: /^0\.05$/, source: /^wait\(0\.05\)$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^RunAccountOperation$/, value: /^0\.05$/, source: /^elapsed \+= 0\.05$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^FlushOnLeave$/, value: /^30$/, source: /^if elapsed >= 30 then$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^FlushOnLeave$/, value: /^0\.05$/, source: /^wait\(0\.05\)$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^FlushOnLeave$/, value: /^0\.05$/, source: /^elapsed \+= 0\.05$/, j: "J4", why: "Bounded in-memory serialization wait and polling step, not the authored autosave/checkpoint cadence; no DataStorage call frequency change." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^WriteAtomicKeysAndWait$/, value: /^20$/, source: /^if #committedKeys > 20 then return false end$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /PlayerSaveCoordinatorComponent\.mlua$/, method: /^WriteAtomicKeysAndWait$/, value: /^19$/, source: /^if #committedKeys>19 then return false end$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^BuildScrubbedReplayParties$/, value: /^100$/, source: /^hpPercent = party\.hpPercent or 100,$/, j: "J2", why: "Full-percent fallback while reconstructing archived replay parties." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^SaveArchive$/, value: /^290000$/, source: /^local useChunks = physicalBytes > 290000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^SaveArchive$/, value: /^4000$/, source: /^if self\.CompressArchiveWritesEnabled and physicalBytes > 4000 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^SaveArchive$/, value: /^4000$/, source: /^if self\.TaggedArchiveWritesEnabled and #encoded\.storedJson > 4000 then$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^RetainAcknowledgedDetail$/, value: /^86$/, source: /^if type\(jobId\) ~= "string" or jobId == "" or #jobId > 86$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /AutoSnapshotRetentionLogic\.mlua$/, method: /^Cleanup$/, value: /^86$/, source: /^local valid = type\(jobId\) == "string" and jobId ~= "" and #jobId <= 86$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^PackFixedRun$/, value: /^200000$/, source: /^local remaining = 200000$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^PackRunRecords$/, value: /^8$/, source: /^local remaining = 8$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^PackRunRecords$/, value: /^280000$/, source: /^if #encoded\.storedJson > remaining \* 280000 - math\.max\(0, remaining - 1\) \* 3 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^PackRunRecords$/, value: /^3$/, source: /^if #encoded\.storedJson > remaining \* 280000 - math\.max\(0, remaining - 1\) \* 3 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^SavePreparedEncoded$/, value: /^279999$/, source: /^local last = math\.min\(first \+ 279999, #raw\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^LoadTagged$/, value: /^64$/, source: /^if not collected\.ok or #collected\.keys == 0 or #reference\.prefix > 64 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^LoadTagged$/, value: /^280000$/, source: /^if values\[info\.Key\] ~= nil or type\(item\.Value\) ~= "string" or #item\.Value > 280000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationCheckpointStorageLogic\.mlua$/, method: /^Delete$/, value: /^98$/, source: /^or #reference\.prefix > 98$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^PrepareInlineTail$/, value: /^4000$/, source: /^maxBytes = math\.min\(maxBytes or 4000, 4000\)$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^PrepareInlineTail$/, value: /^4000$/, source: /^maxBytes = math\.min\(maxBytes or 4000, 4000\)$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^PrepareInlineTail$/, value: /^7$/, source: /^if not physical\.ok or #physical\.keys > 7 or reference\.sequence >= 2147483647 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^PrepareInlineTail$/, value: /^2240000$/, source: /^if not _ExplorationJournalCodecLogic:WithinLogicalLimits\(state\) or #_HttpService:JSONEncode\(state\) > 2240000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^2240000$/, source: /^if not _ExplorationJournalCodecLogic:WithinLogicalLimits\(state\) or #_HttpService:JSONEncode\(state\) > 2240000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^8$/, source: /^local base = context == nil or #parts >= 8 or \(reference ~= nil and reference\.kind == self\.InlineTailReferenceKind\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^279997$/, source: /^local chunks = math\.ceil\(#prepared\.wire \/ 279997\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^8$/, source: /^if chunks > 8 then base = true; prepared = prepare\(true\) end$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^2240000$/, source: /^if #prepared\.wire > 2240000 or math\.ceil\(#prepared\.wire \/ 279997\) > 8 or sequence > 2147483647 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^279997$/, source: /^if #prepared\.wire > 2240000 or math\.ceil\(#prepared\.wire \/ 279997\) > 8 or sequence > 2147483647 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /ExplorationJournalStorageLogic\.mlua$/, method: /^Save$/, value: /^8$/, source: /^if #prepared\.wire > 2240000 or math\.ceil\(#prepared\.wire \/ 279997\) > 8 or sequence > 2147483647 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SharedEndgameStorageSupportLogic\.mlua$/, method: /^SupportQueryDurableSnapshots$/, value: /^3$/, source: /^math\.floor\(targetPower \* highMaxPercent \/ scale\), targetCount \* 3, keys, seen\)$/, j: "J3", why: "Third disjoint power band appends up to three cumulative target-count blocks; this is band-index arithmetic, not oversampling balance." },
  { file: /SharedStorageLogic\.mlua$/, method: /^GetOperationsPolicy$/, value: /^256$/, source: /^property integer LastKnownGoodEntryLimit = 256$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SharedStorageLogic\.mlua$/, method: /^GetOperationsPolicy$/, value: /^2097152$/, source: /^property integer LastKnownGoodByteLimit = 2097152$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SharedStorageLogic\.mlua$/, method: /^ConflictCode$/, value: /^2000000$/, source: /^return 2000000$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /SharedStorageLogic\.mlua$/, method: /^RecordCorrupt$/, value: /^64$/, source: /^while #self\.QuarantineOrder > 64 do$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportCaseDiscordStorageLogic\.mlua$/, method: /^Base64$/, value: /^3$/, source: /^for i=1,#raw,3 do$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /SupportCaseDiscordStorageLogic\.mlua$/, method: /^Base64$/, value: /^65536$/, source: /^local n=a\*65536\+b\*256\+c$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /SupportCaseDiscordStorageLogic\.mlua$/, method: /^Base64$/, value: /^256$/, source: /^local n=a\*65536\+b\*256\+c$/, j: "J3", why: "Versioned checksum, Base64 or packed8191 format coefficient; changing it alters stored-data interpretation." },
  { file: /SupportDiscordStorageLogic\.mlua$/, method: /^ValidWebhook$/, value: /^300$/, source: /^return type\(url\)=="string" and #url<=300$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportDiscordStorageLogic\.mlua$/, method: /^Deliver$/, value: /^10015$/, source: /^blocked=data\.code==10015 or data\.code==50027 or data\.code==50035\}$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /SupportDiscordStorageLogic\.mlua$/, method: /^Deliver$/, value: /^50027$/, source: /^blocked=data\.code==10015 or data\.code==50027 or data\.code==50035\}$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /SupportDiscordStorageLogic\.mlua$/, method: /^Deliver$/, value: /^50035$/, source: /^blocked=data\.code==10015 or data\.code==50027 or data\.code==50035\}$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^ValidManifest$/, value: /^16$/, source: /^return type\(manifest\)=="table" and type\(manifest\.id\)=="string" and #manifest\.id>=16 and #manifest\.id<=64$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^ValidManifest$/, value: /^64$/, source: /^return type\(manifest\)=="table" and type\(manifest\.id\)=="string" and #manifest\.id>=16 and #manifest\.id<=64$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^ValidManifest$/, value: /^18$/, source: /^and _CoreSchemaLogic:IsFiniteInteger\(manifest\.total,1,18\)$/, j: "J2", why: "Native storage key/transaction capacity, fixed credit quantum or external result-code contract; not a live quota." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^ValidManifest$/, value: /^650000$/, source: /^and _CoreSchemaLogic:IsFiniteInteger\(manifest\.bytes,1,650000\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^Write$/, value: /^18000$/, source: /^if #raw>18000 then$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  { file: /SupportInquiryStorageLogic\.mlua$/, method: /^Write$/, value: /^39999$/, source: /^local finish=math\.min\(#raw,offset\+39999\)$/, j: "J4", why: "Reviewed bounded encoding, payload, cache or native-I/O safety limit; no same-purpose row in PersistenceDomainData/SharedStoragePolicyData. Values remain unchanged." },
  // Reviewed UI rows keep format/layout separate from request quotas and game validation.
  { file: /ExpeditionPresentationRuleCatalogLogic\.mlua$/, method: /^GetNextReplaySpeed$/, value: /^0\.000001$/, source: /^if math\.abs\(current - value\) < 0\.000001 then$/, j: "J4", why: "Replay speed equality epsilon." },
  { file: /PowerChangeFeedbackSupportLogic\.mlua$/, method: /^CollectReasonKeys$/, value: /^3$/, source: /^if #keys >= 3 then$/, j: "J1", why: "Visible reason summary length only." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^WireExplorationPreview$/, value: /^0\.2$/, source: /^end, 0\.2\)$/, j: "J1", why: "Hover preview delay." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^WireExplorationPreview$/, value: /^0\.2$/, source: /^end, 0\.2\)$/, j: "J1", why: "Hover preview delay." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^RenderSquadPower$/, value: /^40$/, source: /^local maximum = 40$/, j: "J1", why: "Radar display scale and tick spacing only." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^RenderSquadPower$/, value: /^20$/, source: /^for _, value in pairs\(stats\) do maximum = math\.max\(maximum, math\.ceil\(value \/ 20\) \* 20\) end$/, j: "J1", why: "Radar display scale and tick spacing only." },
  { file: /ExpeditionDispatchRosterViewSupportLogic\.mlua$/, method: /^RenderSquadPower$/, value: /^20$/, source: /^for _, value in pairs\(stats\) do maximum = math\.max\(maximum, math\.ceil\(value \/ 20\) \* 20\) end$/, j: "J1", why: "Radar display scale and tick spacing only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^150$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^50$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^50$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^150$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^250$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireCharacterSkillTooltips$/, value: /^250$/, source: /^local xPositions = \{ -150, -50, 50, 150, 250, -250 \}$/, j: "J1", why: "Tooltip x coordinates only." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^3$/, source: /^3\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^4$/, source: /^4\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^3$/, source: /^3\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^4$/, source: /^4\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^3$/, source: /^3\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /ExpeditionMaintenanceLifecycleSupportLogic\.mlua$/, method: /^SupportWireSpecialFormationSlots$/, value: /^4$/, source: /^4\) end\)$/, j: "J3", why: "Explicit UI slot identifiers wired to existing formation buttons." },
  { file: /HeadquartersLifecycleSupportLogic\.mlua$/, method: /^ScheduleEntryWarmup$/, value: /^0\.35$/, source: /^end, 0\.35\)$/, j: "J1", why: "Deferred presentation warmup delay." },
  { file: /MaintenanceInstructorLayoutLogic\.mlua$/, method: /^BuildEntries$/, value: /^3$/, source: /^local grades=\{NORMAL=1,SKILLED=2,MASTER=3,LEGEND=4\}$/, j: "J3", why: "Grade enum ordering for display sorting." },
  { file: /MaintenanceInstructorLayoutLogic\.mlua$/, method: /^BuildEntries$/, value: /^4$/, source: /^local grades=\{NORMAL=1,SKILLED=2,MASTER=3,LEGEND=4\}$/, j: "J3", why: "Grade enum ordering for display sorting." },
  { file: /LiveAutoExplorationUILogic\.mlua$/, method: /^ScheduleRecovery$/, value: /^3$/, source: /^self\.RecoveryAt = self\.RecoveryAttempts <= 3 and \(_UtilLogic\.ElapsedSeconds \+ 2 \^ self\.RecoveryAttempts\) or 0$/, j: "J4", why: "Bounded recovery retry count; no game reward or progression coefficient." },
  { file: /ManualExplorationActivityPresenterLogic\.mlua$/, method: /^CollectOrderedMemberAppearances$/, value: /^3$/, source: /^local slotCount = math\.min\(3, maxIndex\)$/, j: "J1", why: "Visible actor slots in the activity presentation only." },
  { file: /ManualExplorationMiniGameMotionLogic\.mlua$/, method: /^SweptArrowHit$/, value: /^0\.00001$/, source: /^if math\.abs\(motion\[axis\]\) < 0\.00001 then$/, j: "J4", why: "Near-zero motion denominator tolerance in swept intersection." },
  { file: /ManualExplorationRequestPollSupportLogic\.mlua$/, method: /^BuildAutoReplayRivalParties$/, value: /^100$/, source: /^visited = \{\}, discoveredNodeTypes = \{\}, hpPercent = 100,$/, j: "J2", why: "Full-percent state for client replay reconstruction." },
  { file: /ManualExplorationRequestPollSupportLogic\.mlua$/, method: /^SupportInstallReplayPlayerParty$/, value: /^100$/, source: /^visited = \{ \[startNodeId\] = true \}, discoveredNodeTypes = \{\}, hpPercent = 100,$/, j: "J2", why: "Full-percent state for client replay reconstruction." },
  { file: /ManualExplorationRequestPollSupportLogic\.mlua$/, method: /^SupportInstallReplayPlayerParty$/, value: /^100$/, source: /^averageMemberHpPercent = 100,$/, j: "J2", why: "Full-percent state for client replay reconstruction." },
  { file: /ManualExplorationUILogic\.mlua$/, method: /^UpdateExplorationHudLayout$/, value: /^1\.0$/, source: /^local ratio = math\.max\(0, math\.min\(1, \(header\.supply or 0\) \* 1\.0 \/ maximum\)\)$/, j: "J1", why: "Floating ratio coercion for visual supply bar." },
  { file: /ManualExplorationUILogic\.mlua$/, method: /^EnsureTacticalMenu$/, value: /^3$/, source: /^if self\.TacticalEntities ~= nil and #self\.TacticalEntities == 3 then$/, j: "J3", why: "Exact number of predefined tactical menu entries." },
  { file: /MutationDifficultyEditUILogic\.mlua$/, method: /^WireEvents$/, value: /^3$/, source: /^self\.Handlers\.def3 = _UIScreenStateLogic:BindClick\(self\.Handlers, self\.DefBtn3\.Entity, function\(\) self:SelectStat\("physicalDef", 3\) end\)$/, j: "J3", why: "Explicit third option button index; option coefficients come from the catalog." },
  { file: /MutationDifficultyEditUILogic\.mlua$/, method: /^WireEvents$/, value: /^3$/, source: /^self\.Handlers\.res3 = _UIScreenStateLogic:BindClick\(self\.Handlers, self\.ResBtn3\.Entity, function\(\) self:SelectStat\("magicRes", 3\) end\)$/, j: "J3", why: "Explicit third option button index; option coefficients come from the catalog." },
  { file: /MutationDifficultyEditUILogic\.mlua$/, method: /^WireEvents$/, value: /^3$/, source: /^self\.Handlers\.atk3 = _UIScreenStateLogic:BindClick\(self\.Handlers, self\.AtkBtn3\.Entity, function\(\) self:SelectStat\("monsterAtk", 3\) end\)$/, j: "J3", why: "Explicit third option button index; option coefficients come from the catalog." },
  { file: /MutationDifficultyEditUILogic\.mlua$/, method: /^RefreshVisuals$/, value: /^3$/, source: /^self:SetButtonState\(self\.DefBtn3, cfg\.physicalDef == 3\)$/, j: "J3", why: "Explicit third option button selection index." },
  { file: /MutationDifficultyEditUILogic\.mlua$/, method: /^RefreshVisuals$/, value: /^3$/, source: /^self:SetButtonState\(self\.AtkBtn3, cfg\.monsterAtk == 3\)$/, j: "J3", why: "Explicit third option button selection index." },
  { file: /FacilityClinicUILogic\.mlua$/, method: /^Benefits$/, value: /^100$/, source: /^local scale = \(units or \{\}\)\.basisPointsPerPercent or 100$/, j: "J2", why: "Basis-point/percent unit display conversion." },
  { file: /FacilityClinicUILogic\.mlua$/, method: /^Benefits$/, value: /^100$/, source: /^local fullBp = scale \* 100$/, j: "J2", why: "Basis-point/percent unit display conversion." },
  { file: /FacilityManagementLifecycleSupportLogic\.mlua$/, method: /^SupportPresentScoutReveal$/, value: /^0\.01$/, source: /^end, math\.max\(0\.01, settleSeconds\)\)\)$/, j: "J1", why: "Minimum defer interval for reveal animation." },
  { file: /LeagueStandingsTransitionUILogic\.mlua$/, method: /^CollectRewardItems$/, value: /^3$/, source: /^if #items < 3 then$/, j: "J1", why: "Compact reward preview length only." },
  { file: /MailboxUILogic\.mlua$/, method: /^BuildAttachmentRows$/, value: /^6$/, source: /^while #rows > 6 do table\.remove\(rows\) end$/, j: "J1", why: "Visible attachment summary rows only, no grant truncation." },
  { file: /OperatorAccountPresenterLogic\.mlua$/, method: /^GroupDigits$/, value: /^3$/, source: /^while #digits > 3 do$/, j: "J3", why: "Thousands grouping format." },
  { file: /OperationsAdminUILogic\.mlua$/, method: /^FormatDate$/, value: /^1970$/, source: /^return DateTime\(math\.floor\(utcMs \+ DateTime\(1970, 1, 1\)\.Elapsed \+ 32400000\)\):ToFormattedString\("yyyy-MM-dd HH:mm"\)$/, j: "J2", why: "Unix epoch representation." },
  { file: /OperationsAdminUILogic\.mlua$/, method: /^ConfigureForm$/, value: /^120$/, source: /^self:Field\(1\)\.CharacterLimit = tab == "ACCOUNT" and 120 or 80$/, j: "J4", why: "Input identifier width constrained by existing request format." },
  { file: /OperationsAdminUILogic\.mlua$/, method: /^ConfigureForm$/, value: /^80$/, source: /^self:Field\(1\)\.CharacterLimit = tab == "ACCOUNT" and 120 or 80$/, j: "J4", why: "Input identifier width constrained by existing request format." },
  { file: /OperationsAdminUILogic\.mlua$/, method: /^RequestAccount$/, value: /^64$/, source: /^if #target == 0 or #target > 64 or string\.match\(target, "\^\[%w_%-\]\+\$"\) == nil then$/, j: "J4", why: "Bounded profile/purchase identifiers, not request quotas." },
  { file: /OperationsAdminUILogic\.mlua$/, method: /^RequestAccount$/, value: /^120$/, source: /^if #purchaseId>120 or \(purchaseId~="" and string\.match\(purchaseId,"\^\[%w_:%-%\.\]\+\$"\)==nil\) then$/, j: "J4", why: "Bounded profile/purchase identifiers, not request quotas." },
  { file: /OperatorCommandConsoleUILogic\.mlua$/, method: /^ShowReport$/, value: /^38000$/, source: /^self\.CollectNeedsCopy=#self\.CollectBuffer>38000 or self\.CollectNext==""$/, j: "J4", why: "Text widget safe buffer threshold; export content remains complete." },
  { file: /OperatorPlayerManagementUILogic\.mlua$/, method: /^GroupDigits$/, value: /^3$/, source: /^while #digits > 3 do$/, j: "J3", why: "Thousands grouping format." },
  { file: /OperatorWorkspaceUILogic\.mlua$/, method: /^ApplyCategories$/, value: /^3$/, source: /^local selected = \{ CASE_LIST = 2, CASE_FIELDS = 2, CASE_EDIT = 2, CASE_CREATE = 3, ACCOUNTS = 1, EVENTS = 1, ANNOUNCEMENTS = 2, NOTICE_EDIT = 3, GLOBAL_MAIL = 1,$/, j: "J3", why: "Category control indices, not live policy values." },
  { file: /OperatorWorkspaceUILogic\.mlua$/, method: /^ApplyCategories$/, value: /^3$/, source: /^local selected = \{ CASE_LIST = 2, CASE_FIELDS = 2, CASE_EDIT = 2, CASE_CREATE = 3, ACCOUNTS = 1, EVENTS = 1, ANNOUNCEMENTS = 2, NOTICE_EDIT = 3, GLOBAL_MAIL = 1,$/, j: "J3", why: "Category control indices, not live policy values." },
  { file: /ExpeditionProfileUILogic\.mlua$/, method: /^$/, value: /^22$/, source: /^property integer SlotCount = 22$/, j: "J1", why: "Profile picker page slot layout or selected opacity only." },
  { file: /ExpeditionProfileUILogic\.mlua$/, method: /^$/, value: /^1\.0$/, source: /^property number SelectedAlpha = 1\.0$/, j: "J1", why: "Profile picker page slot layout or selected opacity only." },
  { file: /RunHistoryPresenterLogic\.mlua$/, method: /^Render$/, value: /^1970$/, source: /^date = DateTime\(math\.floor\(summary\.recordedAtUtcMs \+ DateTime\(1970, 1, 1\)\.Elapsed \+ 32400000\)\):ToFormattedString\("yyyy-MM-dd HH:mm"\) \.\. " KST"$/, j: "J2", why: "Unix epoch representation." },
  { file: /AudioCueLogic\.mlua$/, method: /^PlayDynamicScaled$/, value: /^2000000000$/, source: /^untilMs = 2000000000, token = 2000000000, ruid = loop\.ruid, ownerKey = loopOwner \}\)$/, j: "J2", why: "Non-expiring loop sentinel; not timed playback policy." },
  { file: /AudioCueLogic\.mlua$/, method: /^PlayDynamicScaled$/, value: /^2000000000$/, source: /^untilMs = 2000000000, token = 2000000000, ruid = loop\.ruid, ownerKey = loopOwner \}\)$/, j: "J2", why: "Non-expiring loop sentinel; not timed playback policy." },
  { file: /AudioCueLogic\.mlua$/, method: /^StartLoop$/, value: /^2000000000$/, source: /^untilMs = 2000000000, token = 2000000000, ruid = loop\.ruid, ownerKey = loopOwner \}\)$/, j: "J2", why: "Non-expiring loop sentinel; not timed playback policy." },
  { file: /AudioCueLogic\.mlua$/, method: /^StartLoop$/, value: /^2000000000$/, source: /^untilMs = 2000000000, token = 2000000000, ruid = loop\.ruid, ownerKey = loopOwner \}\)$/, j: "J2", why: "Non-expiring loop sentinel; not timed playback policy." },
  { file: /BGMStateLogic\.mlua$/, method: /^LoadTracks$/, value: /^32$/, source: /^local preloadLimit = 32$/, j: "J4", why: "Bounded local preload resource work." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^BuildDispatchDungeonPreviews$/, value: /^3$/, source: /^local gradeOrders = \{ LOWER = 1, INTERMEDIATE = 2, UPPER = 3, HIGHEST = 4, MUTATION = 5 \}$/, j: "J3", why: "Stable grade enum ordering for display." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^BuildDispatchDungeonPreviews$/, value: /^4$/, source: /^local gradeOrders = \{ LOWER = 1, INTERMEDIATE = 2, UPPER = 3, HIGHEST = 4, MUTATION = 5 \}$/, j: "J3", why: "Stable grade enum ordering for display." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^BuildDispatchDungeonPreviews$/, value: /^5$/, source: /^local gradeOrders = \{ LOWER = 1, INTERMEDIATE = 2, UPPER = 3, HIGHEST = 4, MUTATION = 5 \}$/, j: "J3", why: "Stable grade enum ordering for display." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^ResolveDisplayPower$/, value: /^0\.5$/, source: /^\+ \(breakdown\.uniqueSkillScore or 0\) \+ \(breakdown\.equipmentScore or 0\) \+ 0\.5\)\)$/, j: "J3", why: "Nearest-integer rounding before display." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^ResolveDisplayPower$/, value: /^0\.5$/, source: /^return math\.max\(0, math\.floor\(\(tonumber\(snapshot\.uninjuredPower\) or tonumber\(snapshot\.power\) or 0\) \+ 0\.5\)\)$/, j: "J3", why: "Nearest-integer rounding before display." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^SupportProjectCharacterRoster$/, value: /^20$/, source: /^combatDetails\.radarScaleMax = math\.max\(combatDetails\.radarScaleMax or 20,$/, j: "J1", why: "Radar display scale and tick spacing." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^SupportProjectCharacterRoster$/, value: /^10$/, source: /^math\.ceil\(value \/ 10\) \* 10\)$/, j: "J1", why: "Radar display scale and tick spacing." },
  { file: /PlayerClientSnapshotProjectorLogic\.mlua$/, method: /^SupportProjectCharacterRoster$/, value: /^10$/, source: /^math\.ceil\(value \/ 10\) \* 10\)$/, j: "J1", why: "Radar display scale and tick spacing." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^ResolvePortraitDestination$/, value: /^24$/, source: /^destX = rest\.position\.x \+ facingSign \* 24$/, j: "J1", why: "Portrait animation offsets and scale." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^ResolvePortraitDestination$/, value: /^1\.02$/, source: /^destScaleMul = 1\.02$/, j: "J1", why: "Portrait animation offsets and scale." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^ResolvePortraitDestination$/, value: /^16$/, source: /^destX = rest\.position\.x - facingSign \* 16$/, j: "J1", why: "Portrait animation offsets and scale." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^ResolvePortraitDestination$/, value: /^0\.95$/, source: /^destScaleMul = 0\.95$/, j: "J1", why: "Portrait animation offsets and scale." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^PlayPortraitRole$/, value: /^0\.16$/, source: /^duration = 0\.16$/, j: "J1", why: "Portrait animation duration." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^PlayLocalShake$/, value: /^8$/, source: /^local amplitude = 8 \* intensity$/, j: "J1", why: "UI shake amplitude and oscillation." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^PlayLocalShake$/, value: /^48$/, source: /^rest\.x \+ amplitude \* falloff \* math\.sin\(elapsed \* 48\),$/, j: "J1", why: "UI shake amplitude and oscillation." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^PlayLocalShake$/, value: /^0\.4$/, source: /^rest\.y \+ amplitude \* 0\.4 \* falloff \* math\.cos\(elapsed \* 36\)\)$/, j: "J1", why: "UI shake amplitude and oscillation." },
  { file: /UIPresentationWidgetMotionLogic\.mlua$/, method: /^PlayLocalShake$/, value: /^36$/, source: /^rest\.y \+ amplitude \* 0\.4 \* falloff \* math\.cos\(elapsed \* 36\)\)$/, j: "J1", why: "UI shake amplitude and oscillation." },
  { file: /UITransitionLogic\.mlua$/, method: /^RequestPopup$/, value: /^0\.16$/, source: /^fade\.duration = preset ~= nil and preset\.durationSeconds or 0\.16$/, j: "J1", why: "Default fade duration." },
  { file: /UITransitionLogic\.mlua$/, method: /^Tick$/, value: /^5$/, source: /^local timeout = self:Rule\("UI_TRANSITION_TIMEOUT_SECONDS", 5\)$/, j: "J4", why: "Transition watchdog fallback to an already authored timeout rule." },
  { file: /PartyStatusHudUILogic\.mlua$/, method: /^PresentRivalReplaySpawn$/, value: /^3$/, source: /^if memberIndex < 1 or memberIndex > 3 then$/, j: "J1", why: "Fixed visible rival HUD slot capacity." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^FormatAmount$/, value: /^100$/, source: /^return self:Signed\(amount \* 100\) \.\. "%"$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeDamage$/, value: /^100$/, source: /^self:Num\(\(effect\.multiplier or 0\) \* 100\), ""\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeDamage$/, value: /^100$/, source: /^self:Num\(\(effect\.target_evasion_ignore_rate or 0\) \* 100\), "", ""\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeHealOrShield$/, value: /^100$/, source: /^self:Num\(\(effect\.max_hp_rate or 0\) \* 100\), "", ""\), effect\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeHealOrShield$/, value: /^100$/, source: /^self:Num\(\(effect\.multiplier or 1\) \* 100\), "", ""\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeStrike$/, value: /^100$/, source: /^self:Num\(\(effect\.total_multiplier or 0\) \* 100\), self:Num\(effect\.hits or 1\)\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeSpecial$/, value: /^100$/, source: /^self:Num\(\(effect\.rate or 0\) \* 100\), "", ""\)$/, j: "J2", why: "Fraction to percent display conversion." },
  { file: /SkillDescriptionPresenterLogic\.mlua$/, method: /^DescribeUniqueCombat$/, value: /^5$/, source: /^tostring\(math\.max\(1, math\.min\(5, level\)\)\), _PresentationCopyCatalogLogic:Text\(passive$/, j: "J3", why: "Retired skill rank display interpretation for legacy snapshots." },
  { file: /SkillChoiceUILogic\.mlua$/, method: /^BindRetirementButtons$/, value: /^10$/, source: /^if selected <= 10 then self:SelectRetirementCandidate\(selected\)$/, j: "J1", why: "Existing rendered retirement candidate button capacity." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^$/, value: /^6$/, source: /^property integer SelectedSlot = 6$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^OpenRoute$/, value: /^6$/, source: /^self\.SelectedSlot, self\.Page = 6, 1$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^AcceptSnapshot$/, value: /^4$/, source: /^self\.Page = math\.max\(1, math\.min\(self\.Page, math\.max\(1, math\.ceil\(#self\.Candidates \/ 4\)\)\)\)$/, j: "J1", why: "Four rendered candidate cards per local page." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^BuildCandidates$/, value: /^6$/, source: /^if self\.SelectedSlot == 6 then$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^TurnPage$/, value: /^4$/, source: /^self\.Page = math\.max\(1, math\.min\(math\.max\(1, math\.ceil\(#self\.Candidates \/ 4\)\), self\.Page \+ direction\)\)$/, j: "J1", why: "Four rendered candidate cards per local page." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^if self\.SelectedSlot == 6 then detail \.\.= "\\n" \.\. _PresentationCopyCatalogLogic:Text\("ui\.skillchoice\.loadout\.unique_detail"\)$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^if self\.SelectedSlot == 6 and self\.SelectedSkillId ~= "" then$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^if self\.SelectedSlot == 6 and \(not self:IsHeadquartersSkillEditParent\(\) or self:HasActiveJob\(\)\) then$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^\.\. \(self\.SelectedSlot == 6 and \(" · " \.\. string\.format\(_PresentationCopyCatalogLogic:Text\("ui\.skillchoice\.loadout\.grade"\), tostring\(candidate\.rule\.stage\)\)$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^self:Find\("StoneHeading"\)\.TextGUIRendererComponent\.Text = _PresentationCopyCatalogLogic:Text\(self\.SelectedSlot == 6$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^4$/, source: /^self:Find\("Page"\)\.TextGUIRendererComponent\.Text = tostring\(self\.Page\) \.\. " \/ " \.\. tostring\(math\.max\(1, math\.ceil\(#self\.Candidates \/ 4\)\)\)$/, j: "J1", why: "Four rendered candidate cards per local page." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Render$/, value: /^6$/, source: /^and \(self\.SelectedSlot == 6 and "ui\.skillchoice\.loadout\.confirm_unique" or "ui\.skillchoice\.loadout\.confirm_stone"\)$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Apply$/, value: /^6$/, source: /^self:Status\(\(self\.SelectedSlot == 6 and _PresentationCopyCatalogLogic:Text\("ui\.skillchoice\.loadout\.unique_slot_short"\)$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Apply$/, value: /^6$/, source: /^\.\. "\\n" \.\. _PresentationCopyCatalogLogic:Text\(self\.SelectedSlot == 6$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^Apply$/, value: /^6$/, source: /^if self\.SelectedSlot == 6 then$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SkillLoadoutUILogic\.mlua$/, method: /^ResetSession$/, value: /^6$/, source: /^self\.SelectedSlot = 6$/, j: "J3", why: "Unique-skill slot discriminator in the saved loadout protocol." },
  { file: /SupportDiagnosticLogic\.mlua$/, method: /^RecordDetail$/, value: /^4$/, source: /^local drop, priority = 1, 4$/, j: "J3", why: "Priority sentinel above all defined priority classes." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^Submit$/, value: /^440000$/, source: /^if #self\.SubmissionJson>440000 then self\.SubmissionJson="" self\.SubmissionId="" self:Status\("invalid"\) return end$/, j: "J4", why: "Outer serialized request envelope safety limit." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^SendSubmissionPart$/, value: /^16384$/, source: /^if #self\.SubmissionJson<=16384 then self:Request\("SUBMIT",self\.SubmissionJson\) return end$/, j: "J4", why: "RPC frame byte limit; content uses separate authored attachment/chunk policy." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^SendSubmissionPart$/, value: /^16384$/, source: /^if #raw>16384 then self:Status\("invalid"\) return end$/, j: "J4", why: "RPC frame byte limit; content uses separate authored attachment/chunk policy." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^Request$/, value: /^16384$/, source: /^if action=="SUBMIT" and #self\.SubmissionJson<=16384 then requestId=self\.SubmissionId end$/, j: "J4", why: "RPC frame byte limit." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^CollectCasePage$/, value: /^100$/, source: /^local valid=type\(page\.text\)=="string" and type\(page\.total\)=="number" and page\.total>=1 and page\.total<=100$/, j: "J4", why: "Bounded reconstruction and text widget capacity for received export pages." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^CollectCasePage$/, value: /^600000$/, source: /^if not valid or \(parts\.bytes or 0\)\+#page\.text>600000 then$/, j: "J4", why: "Bounded reconstruction and text widget capacity for received export pages." },
  { file: /SupportInquiryUILogic\.mlua$/, method: /^CollectCasePage$/, value: /^600000$/, source: /^field\.CharacterLimit=600000 field\.Text=raw$/, j: "J4", why: "Bounded reconstruction and text widget capacity for received export pages." },
  // Individually reviewed unit/rounding/visual rows; runtime exemptions remain full-source matches.
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Buff$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyHealKindEffect\(unit, unit, effect, units, cues, tick, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Buff$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyBuffKindEffects\(unit, unit, effect, units, cues, tick, \{\}, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Status$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect\(source,target,\{statusId=p\.status,magnitudeBp=p\.statusBp,durationTicks=duration\},cues,tick,10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Strike$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyBuffKindEffects\(source,source,buff,units,cues,tick,rng or \{\},10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Strike$/, value: /^10000$/, source: /^if not primary then coefficient=math\.floor\(coefficient\*\(p\.secondaryBp or 10000\)\/10000\) end$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Strike$/, value: /^10000$/, source: /^damageType=p\.damageType,element=p\.element,elementShareBp=p\.element ~= "" and 10000 or 0,$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Strike$/, value: /^10000$/, source: /^_HeadlessCombatHitPipelineLogic:ApplyDirectHit\(source,victim,strikeEffect,units,\{\},cues,tick,rng,10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Push$/, value: /^10$/, source: /^target\.cell=cell target\.gridQ=point\.q target\.gridR=point\.r target\.positionMilli=math\.floor\(point\.x\*10\)$/, j: "J2", why: "Fixed cell-screen x to positionMilli representation conversion shared by replay and combat." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Tick$/, value: /^10000$/, source: /^damageType="MAGICAL",element="FIRE",elementShareBp=10000,ignoreHitIFrame=true,evolutionDerived=true,$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillCombatLogic\.mlua$/, method: /^Tick$/, value: /^10000$/, source: /^_HeadlessCombatHitPipelineLogic:ApplyDerivedDamage\(source,unit,dotEffect,units,\{\},cues,tick,rng,10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillPassiveLogic\.mlua$/, method: /^Buff$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyHealKindEffect\(unit, unit, effect, units, cues, tick, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillPassiveLogic\.mlua$/, method: /^Buff$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyBuffKindEffects\(unit, unit, effect, units, cues, tick, \{\}, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillPassiveLogic\.mlua$/, method: /^Status$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyStatusKindEffect\(source, target, \{ statusId = p\.status, magnitudeBp = p\.statusBp, durationTicks = duration \}, cues, tick, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /MonsterSkillPassiveLogic\.mlua$/, method: /^AfterHit$/, value: /^10000$/, source: /^_HeadlessCombatDamageResolutionLogic:ApplyDerivedDamage\(source, target, derivedEffect, units, \{\}, cues, tick, rng, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^InitializeUnits$/, value: /^10$/, source: /^unit\.positionMilli = math\.floor\(point\.x \* 10\)$/, j: "J2", why: "Fixed cell-screen x to positionMilli representation conversion shared by replay and combat." },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^Approach$/, value: /^10$/, source: /^unit\.positionMilli = math\.floor\(point\.x \* 10\)$/, j: "J2", why: "Fixed cell-screen x to positionMilli representation conversion shared by replay and combat." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^Damage$/, value: /^10000$/, source: /^_HeadlessCombatDamageResolutionLogic:ApplyDerivedDamage\(source,target,effect,ctx\.units,\{\},ctx\.cues,ctx\.tick,ctx\.rng,10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^Heal$/, value: /^10000$/, source: /^local effect = \{kind="HEAL",baseHeal=math\.floor\(amount\),intScale=0,coefficientBp=10000,evolutionHeal=true\}$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^Heal$/, value: /^10000$/, source: /^_HeadlessCombatVitalEffectLogic:ApplyHealKindEffect\(unit, unit, effect, ctx\.units, ctx\.cues, ctx\.tick, 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^Pull$/, value: /^10$/, source: /^target\.positionMilli=math\.floor\(point\.x\*10\)$/, j: "J2", why: "Fixed cell-screen x to positionMilli representation conversion shared by replay and combat." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 \+ p\.ambushBp\) \/ 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 \+ action\.evolutionBoostBp\) \/ 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^ModifyDamage$/, value: /^10000$/, source: /^effect\.coefficientBp = math\.floor\(\(effect\.coefficientBp or 10000\) \* \(10000 - \(source\.evolutionWeakenBp or 0\)\) \/ 10000\)$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /UniqueSkillEvolutionCombatLogic\.mlua$/, method: /^AfterStateHit$/, value: /^10000$/, source: /^self:Schedule\(ctx,target,p\.replayDelaySec,math\.floor\(\(effect\.coefficientBp or 10000\)\*p\.replayBp\/10000\),$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ClaimSharedDropItems$/, value: /^10000$/, source: /^chanceBp = type\(arg2\) == "number" and arg2 or 10000$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ClaimSharedDropItems$/, value: /^10000$/, source: /^chanceBp = 10000$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ClaimSharedDropItems$/, value: /^10000$/, source: /^local roll = _SettlementRewardPolicyLogic ~= nil and _SettlementRewardPolicyLogic:StableRewardRoll\(encounter, dropSalt, 10000\) or 0$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ClaimSharedDropItems$/, value: /^10000$/, source: /^if weighted >= 10000 or roll < weighted then$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ScoreLedger$/, value: /^9$/, source: /^row\.eligible = weightSum > 0 and score \+ 1e-9 >= self:GetTuning\(\)\.minimumShare$/, j: "J3", why: "Deterministic eligibility floating-point epsilon or score-to-integer rounding in proportional allocation." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^ScoreLedger$/, value: /^10000$/, source: /^local left = 10000 - assigned$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^AllocateIntegerPool$/, value: /^1000000$/, source: /^local weight = math\.max\(1, math\.floor\(\(\(row\.score or 0\) \* 1000000\) \+ 0\.5\)\)$/, j: "J3", why: "Deterministic eligibility floating-point epsilon or score-to-integer rounding in proportional allocation." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^AllocateIntegerPool$/, value: /^0\.5$/, source: /^local weight = math\.max\(1, math\.floor\(\(\(row\.score or 0\) \* 1000000\) \+ 0\.5\)\)$/, j: "J3", why: "Deterministic eligibility floating-point epsilon or score-to-integer rounding in proportional allocation." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^WeightedChanceBp$/, value: /^1000000$/, source: /^local weight = math\.max\(0, math\.floor\(\(\(row\.score or 0\) \* 1000000\) \+ 0\.5\)\)$/, j: "J3", why: "Deterministic eligibility floating-point epsilon or score-to-integer rounding in proportional allocation." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^WeightedChanceBp$/, value: /^0\.5$/, source: /^local weight = math\.max\(0, math\.floor\(\(\(row\.score or 0\) \* 1000000\) \+ 0\.5\)\)$/, j: "J3", why: "Deterministic eligibility floating-point epsilon or score-to-integer rounding in proportional allocation." },
  { file: /SharedBossEncounterDomainLogic\.mlua$/, method: /^FinalizeDefeat$/, value: /^10000$/, source: /^resourceRewardBp = 10000,$/, j: "J2", why: "Full basis-point scale and neutral full-strength effect, not an authored partial effect coefficient." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^InitializeSpike$/, value: /^60$/, source: /^end, 1\/60, 0\)$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^OnSpikeDrag$/, value: /^0\.28$/, source: /^state\.flashRemaining = 0\.28$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^RunArrowTimer$/, value: /^16$/, source: /^state\.hitFlash\.Enable = state\.elapsed < state\.invulnerableUntil and math\.floor\(state\.elapsed \* 16\) % 2 == 0$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^RunArrowTimer$/, value: /^0\.8$/, source: /^if state\.elapsed >= state\.feedbackUntil and state\.elapsed > 0\.8 then$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^RunArrowTimer$/, value: /^60$/, source: /^end, 1\/60, 0\)$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^UpdateArrowWarning$/, value: /^10$/, source: /^arrow\.warning\.Enable = arrow\.delay > 0 and arrow\.delay <= self:GetTuning\(\)\.telegraph and math\.floor\(elapsed \* 10\) % 3 ~= 2$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^UpdateArrowWarning$/, value: /^3$/, source: /^arrow\.warning\.Enable = arrow\.delay > 0 and arrow\.delay <= self:GetTuning\(\)\.telegraph and math\.floor\(elapsed \* 10\) % 3 ~= 2$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^ApplyArrowHit$/, value: /^0\.8$/, source: /^state\.feedbackUntil = state\.elapsed \+ 0\.8$/, j: "J1", why: "Client rendering cadence, blink/flash or feedback hold; collision windows and scoring parameters use validated catalog values." },
  { file: /ManualExplorationMiniGameHazardLogic\.mlua$/, method: /^UpdateArrowHud$/, value: /^0\.1$/, source: /^_ManualExplorationMiniGameTimingLogic:SetProgress\(state\.elapsed \/ math\.max\(0\.1, state\.round\.duration\)\)$/, j: "J4", why: "Nonzero denominator guard for progress display." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^SetProgress$/, value: /^0\.01$/, source: /^fill\.UITransformComponent\.RectSize = Vector2\(math\.max\(0\.01,$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^DrawArc$/, value: /^146$/, source: /^points:Add\(LinePoint\(Vector2\(math\.sin\(radians\) \* 146, math\.cos\(radians\) \* 146\), colorValue, width\)\)$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^DrawArc$/, value: /^146$/, source: /^points:Add\(LinePoint\(Vector2\(math\.sin\(radians\) \* 146, math\.cos\(radians\) \* 146\), colorValue, width\)\)$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^ScoreLock$/, value: /^180$/, source: /^local distance = math\.abs\(\(angle - target \+ 180\) % 360 - 180\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^ScoreLock$/, value: /^360$/, source: /^local distance = math\.abs\(\(angle - target \+ 180\) % 360 - 180\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^ScoreLock$/, value: /^180$/, source: /^local distance = math\.abs\(\(angle - target \+ 180\) % 360 - 180\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^ScoreLock$/, value: /^0\.01$/, source: /^local accuracy = 1 - \(distance - perfectWidth\) \/ math\.max\(0\.01, normalWidth - perfectWidth\)$/, j: "J4", why: "Nonzero denominator guard; authored nondegenerate timing widths exceed this numerical safety floor." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^MiningValue$/, value: /^4$/, source: /^local phase = \(math\.max\(0, elapsed\) \* speed\) % \(bound \* 4\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^MiningValue$/, value: /^3$/, source: /^return phase <= bound \* 2 and \(phase - bound\) or \(bound \* 3 - phase\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^PrepareCheck$/, value: /^18$/, source: /^self:DrawArc\("LockPanel\/Track\/TargetArc", round\.target, round\.normalWidth, Color\(0\.25, 0\.77, 1, 1\), 18\)$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^PrepareCheck$/, value: /^20$/, source: /^self:DrawArc\("LockPanel\/Track\/PerfectArc", round\.target, round\.perfectWidth, Color\(1, 0\.84, 0\.4, 1\), 20\)$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^IsExpired$/, value: /^360$/, source: /^if round\.kind == "LOCKPICK" then return round\.value >= 360 end$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^Sample$/, value: /^360$/, source: /^round\.value = math\.min\(360, elapsed \* _ManualExplorationPresentationCatalogLogic:GetNumber\("LOCK_DEGREES_PER_SECOND"\)\)$/, j: "J3", why: "Circular degree distance or reflected triangle-wave arithmetic, not the separately authored speed/width/score policy." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^AnimateImpact$/, value: /^0\.25$/, source: /^local pulse = math\.sin\(math\.min\(1, elapsed \/ 0\.25\) \* math\.pi\) \* 0\.09$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  { file: /ManualExplorationMiniGameTimingLogic\.mlua$/, method: /^AnimateImpact$/, value: /^0\.09$/, source: /^local pulse = math\.sin\(math\.min\(1, elapsed \/ 0\.25\) \* math\.pi\) \* 0\.09$/, j: "J1", why: "Arc stroke radius/width, fill epsilon or feedback pulse scale only." },
  // Mixed lines must not classify live probability/retention values as hash or format constants.
  { file: /ChampionsMatchDomainLogic\.mlua$/, method: /^ScoreParty$/, source: /local bossWin =/, j: "J6", why: "live boss win probability denominators" },
  { file: /(?:ManualRewardSummaryDomainLogic|ManaStoneGradeUpDropPolicyLogic)\.mlua$/, source: /StableRewardRoll.*<.*math\.floor/, j: "J6", why: "live reward chance threshold rather than seed arithmetic" },
  { file: /SupportInquiryApplicationLogic\.mlua$/, value: /^2592000000$/, j: "J7", why: "support evidence retention duration" },
  { file: /SupportDiscordStorageLogic\.mlua$/, method: /^Process$/, value: /^60$/, source: /nextAttemptAtUtcMs/, j: "J7", why: "retry backoff base seconds rather than unit conversion" },
  { file: /SkillInheritancePolicyLogic\.mlua$/, method: /^BuildCandidates$/, value: /^[45]$/, j: "J6", why: "inheritance eligibility level boundary" },
  { file: /SkillGrowthRuleCatalogLogic\.mlua$/, method: /^GetEquipmentSlotLevelScore$/, value: /^10$/, j: "J6", why: "equipment level eligibility boundary" },
  { file: /DiagnosticLogLogic\.mlua$/, method: /^$/, j: "J7", why: "diagnostic collection budget" },
  { file: /PlacementCombatGridLogic\.mlua$/, method: /^GetTuning$/, value: /^10000$/, j: "J2", why: "basis point divisor of cached chase speed" },

  { file: /Skill\/Catalog\/SkillEconomyCatalogLogic\.mlua$/, value: /^10000$/, source: /totalProbabilityBp|math\.random/, j: "J2", why: "basis-point probability scale, not authored content cardinality" },
  { file: /Skill\/Catalog\/SkillSourceCatalogLogic\.mlua$/, method: /^GetCombatRule$/, j: "J3", why: "retired unique_first_job saved snapshot combat contract; new acquisition uses UniqueSkillEvolutionCatalogLogic" },
  // Content definitions embedded in code (J8).
  { file: /Exploration\/Policy\/MutationSchedulePolicyLogic\.mlua$/, source: /dungeonId\s*=|nodeCount\s*=|recommendedPower\s*=/, j: "J8", why: "mutation dungeon list defined in code" },
  { file: /Skill\/Catalog\/SkillSourceCatalogLogic\.mlua$/, source: /sourceId\s*\/\s*10000/, j: "J3", why: "skill id encodes the first-job code" },
  { file: /Skill\/Catalog\/SkillSourceCatalogLogic\.mlua$/, source: /firstJobCode/, j: "J3", why: "retired first-job identity decoding; new unique acquisition excludes these ids" },
  { file: /Skill\/Catalog\/SkillEconomyCatalogLogic\.mlua$/, source: /enabledCount\s*~=|#poolBySlot/, j: "J8", why: "content count check belongs in DataSetManifestData" },
  { file: /Combat\/Policy\/SharedBossCombatPolicyLogic\.mlua$/, source: /^\{\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\},?$|return 21$/, j: "J8", why: "shared boss deployment cell table" },
  { file: /Combat\/Domain\/PlacementCombatGridLogic\.mlua$/, source: /cells\s*=\s*team/, j: "J8", why: "default deployment cells" },
  // Gameplay coordinates: the grid cell x feeds unit.positionMilli, which combat range checks read.
  { file: /Combat\/Domain\/PlacementCombatGridLogic\.mlua$/, j: "J6", why: "board geometry feeds positionMilli used by combat distance checks" },
  { file: /Combat\/Policy\/SharedBossCombatPolicyLogic\.mlua$/, method: /^PresentationAnchor$/, j: "J1", why: "normalized UI anchors only; judgment positionMilli comes from cellResolver" },
  // Mini-game mechanics decide the score the server clamps and rewards (clientScore).
  { file: /Exploration\/Presentation\/ManualExplorationMiniGame(?:Timing|Hazard|Motion|Controller)Logic\.mlua$/, j: "J6", why: "mini-game mechanics decide the reported score", unlessVisual: true },
  // Old-run compatibility branch keeps its legacy pacing (plan §2 exception).
  { file: /ManualExplorationRunEnvironmentSchemaSupportLogic\.mlua$/, source: /legacyPacing\s*=/, j: "J3", why: "legacy pacing detection for stored runs" },
  { file: /ManualExplorationRunEnvironmentSchemaSupportLogic\.mlua$/, source: /legacyPacing\s+and/, j: "J6", why: "current pacing value (legacy literal is the first operand)", legacyFirst: true },
  // Hash / seed arithmetic.
  { source: /(?:hash|seed|salt|fingerprint|Hash\w*\(|%\s*2147483647|appearanceSeed|slotSeed)/i, j: "J3", why: "deterministic hash or seed arithmetic", requireArithmetic: true },
  // Schema / wire format versions.
  { source: /(?:identityVersion|growthDataVersion|reportVersion|noticeVersion|diagnosticFormat|marketVersion)\b/, j: "J3", why: "persisted format version" },
  // Login hook ordering is a registration-order contract.
  { source: /RegisterOrdered\s*\(/, j: "J3", why: "login hook order" },
];

function findingFor(row, text) {
  for (const finding of FINDINGS) {
    if (finding.file && !finding.file.test(row.file)) continue;
    if (finding.method && !finding.method.test(row.method)) continue;
    if (finding.value && !finding.value.test(row.value)) continue;
    if (finding.source && !finding.source.test(row.source)) continue;
    if (finding.requireArithmetic) {
      const index = occurrenceIndex(text, row.value, row.occurrence);
      const around = text.slice(Math.max(0, index - 3), index + row.value.length + 3);
      if (!/[*%+]/.test(around)) continue;
    }
    if (finding.unlessVisual && visualReason(text, row) !== "") return null;
    if (finding.legacyFirst) {
      const legacy = /legacyPacing\s+and\s+(\d+)/.exec(text);
      if (legacy && legacy[1] === row.value) return { j: "J3", rule: "F:legacy-run-pacing" };
    }
    return { j: finding.j, rule: "F:" + finding.why };
  }
  return null;
}

function visualReason(text, row) {
  const index = occurrenceIndex(text, row.value, row.occurrence);
  if (index < 0) return "";
  if (inside(index, callArgumentSpans(text, /\bColor\s*\(/))) return "color";
  const prefix = text.slice(0, index);
  if (/(?:FontSize|GroupAlpha|playRate|scaleX|scaleY|offsetX|offsetY)\s*=\s*-?$/.test(prefix)) return "visual-property";
  // A literal argument of a Vector passed to a UI transform property (not a value inside an expression).
  if (/(?:anchoredPosition|RectSize|UIScale|AnchorsMin|AnchorsMax|Pivot|OffsetMin|OffsetMax)\s*[=,]/.test(text)
    && inside(index, callArgumentSpans(text, /\bVector[234]\s*\(/))
    && /[(,]\s*-?$/.test(prefix) && /^\s*[,)]/.test(text.slice(index + row.value.length))) return "ui-vector-literal";
  return "";
}

function platformReason(text, row) {
  const v = row.value;
  const index = occurrenceIndex(text, v, row.occurrence);
  const prefix = text.slice(0, index);
  const suffix = text.slice(index + v.length);
  const op = (prefix.match(/(\S)\s*$/) || [])[1] || "";
  const next = (suffix.match(/^\s*(\S)/) || [])[1] || "";
  if (/^100000[1-6]$/.test(v) || (/^(?:1000000|2000000)$/.test(v) && (/[Cc]ode\s*(?:==|~=)\s*$/.test(prefix) || /\b1000001\b/.test(text)))) return "datastorage-code";
  if (/^(?:9007199254740991|9007199254740990|2147483647|2147483646|4294967295|253402300799999)$/.test(v)) return "integer-limit";
  if (v === "1000000" && (op === "-" || /(?:best\w*|distance|age|rank|cost)\s*=\s*$/.test(prefix))) return "sentinel";
  if (v === "1000000000" && op === "-") return "sentinel";
  if (v === "100000" && /(?:minimum|maximum)[XY]\s*=\s*-?$/.test(prefix)) return "sentinel";
  if (/^(?:1000|60|3600|86400|3600000|86400000|604800000)$/.test(v) && (op === "*" || op === "/" || next === "*" || next === "/")) return "time-unit";
  if (/^(?:32400000|62135596800000|259200000|18000000)$/.test(v)) return "calendar-offset";
  if (v === "4000" && /math\.ceil/.test(text) && op === "/") return "credit-unit";
  const rounding = new RegExp(`/\\s*${v}\\s*\\)\\s*\\*\\s*${v}(?![\\d.])`).test(text);
  if ((v === "10000" || v === "100") && !rounding) {
    if (op === "/" || (op === "(" && (next === "+" || next === "-")) || (v === "10000" && op === "*")) return "bp-scale";
    if (v === "100" && op === "*" && (next === "/" || /percent\s*\*\s*$/.test(prefix))) return "bp-scale";
    if (/math\.min\s*\(\s*$/.test(prefix) && next === ",") return "bp-scale";
  }
  if (v === "12" && /month/i.test(text)) return "calendar";
  if (v === "7" && /weekday|% 7|\bw = 1, 7|min\(7/.test(text)) return "calendar";
  if (v === "10" && /<\s*10\s+and\s*\(\s*"0"/.test(row.source)) return "zero-pad";
  if (v === "1000000" && /SetSiblingIndex/.test(text)) return "sibling-top";
  return "";
}

function encodingReason(text, row) {
  const index = occurrenceIndex(text, row.value, row.occurrence);
  if (inside(index, callArgumentSpans(text, /\bstring\s*\.\s*(?:sub|byte|char|rep)\s*\(/))) return "string-position";
  if (/^(?:128|192|224|240)$/.test(row.value) && /byte/i.test(text)) return "utf8-range";
  if (row.value === "32" && /ruid|Ruid|RUID|0-9a-f|token/.test(row.source)) return "fixed-length-id";
  if (/^(?:92|34|123|91|125|93)$/.test(row.value) && /token\s*==/.test(text)) return "json-token-byte";
  if (/^(?:16|9)$/.test(row.value) && /height\s*\*\s*16\s*\/\s*9/.test(text)) return "aspect-ratio";
  const prefix = text.slice(0, index);
  // Small enum codes compared with a status field, and form-field positions compared with a loop index.
  if (/^[0-9]$/.test(row.value) && /\bstatus\s*(?:[<>]=?|==|~=)\s*$/.test(prefix)) return "status-enum";
  if (/\b(?:i|index|idx)\s*==\s*$/.test(prefix)) return "loop-index";
  return "";
}

function limitReason(text, row) {
  const index = occurrenceIndex(text, row.value, row.occurrence);
  const prefix = text.slice(0, index);
  if (/\bfor\s+attempt\s*=\s*1\s*,\s*$|[Aa]ttempts?\s*[<>]=?\s*$|\bfor\s+_\s*=\s*1\s*,\s*$/.test(prefix)) return "retry-cap";
  if (/\b(?:depth|level|visits|nodes|guard|comparisons|steps|scanned|remaining)\s*(?:[<>]=?|\+\s*1\s*>)\s*$/.test(prefix)
    && !/\bguard\s*<\s*$/.test(prefix)) return "recursion-or-scan-guard";
  if (/\b(?:local\s+)?remaining\s*=\s*$/.test(prefix)) return "comparison-budget";
  if (/#(?:[\w]+[.:])*(?:raw|encoded|storedJson|wire|packet|envelope|chunk|manifestRaw|rawReceipt|headerRaw|stream|body|logicalJson|value|input|key|partKey|receiptKey|listingKey|prefix|id|jobId|requestId|operationId|purchaseId|deliveryId|listingId|userId|recipient|subject|token|url|segments|parts|references|shapes|strings|keys|items|nodes|entries|fields?|summary|chunk)\s*(?:[<>]=?|~=)\s*$/.test(prefix)) return "payload-or-id-bound";
  if (/JSONEncode\s*\([^)]*\)\s*\)?\s*[<>]=?\s*$/.test(prefix)) return "encoded-size-bound";
  if (/\b(?:bytes|expandedBytes|nodeBytes|physicalBytes|rawBytes|byteCount)\s*[<>]=?\s*$/.test(prefix)) return "byte-bound";
  if (/(?:ByteLimit|EntryLimit|ChunkCountMax|ReadAttemptMax|ChunkBytes|BucketLimit|ChannelBudget)\s*=\s*$/.test(prefix)) return "cache-or-chunk-limit";
  if (/(?:maxBase64|maxDecoded|maxStreamBytes|maxComparisons|maxCandidates|bucketLimit|window|minMatch|maxMatch|maxBytes)\s*=\s*$/.test(prefix)) return "codec-limit";
  if (/string\.sub\s*\([^)]*$/.test(prefix)) return "truncation";
  if (/math\.min\s*\(\s*$/.test(prefix) && /(?:chunkBytes|maxBytes|remaining)/.test(text)) return "chunk-bound";
  return "";
}

const OPS_FOLDER = /RootDesk\/MyDesk\/(?:Operator|Support|LiveOps|Mail)\//;
const STORAGE_ROLE = new Set(["STORAGE", "CODEC", "REPOSITORY"]);

function targetFor(row) {
  const f = row.file;
  if (/\/Combat\//.test(f)) return /UniqueSkill|MonsterSkill/.test(f) ? "SkillSystemRuleData / UniqueSkillEvolutionData" : "CombatRuntimeRuleData";
  if (/SharedBoss/.test(f)) return "ExplorationNumericRuleData (shared boss rows)";
  if (/Mutation/.test(f)) return "mutation schedule / difficulty catalog (new table candidate)";
  if (/\/Exploration\//.test(f)) return "ExplorationNumericRuleData";
  if (/\/(?:Champions|League)\//.test(f)) return "Champions*Data / LeagueRuleData";
  if (/\/Skill\//.test(f)) return "SkillSystemRuleData / skill source catalog";
  if (OPS_FOLDER.test(f)) return "RequestRateLimitData / SharedStoragePolicyData / ops policy table (new candidate)";
  if (/\/Shared\/(?:Storage|Persistence)\/|PlayerSaveCoordinator|PendingJob/.test(f)) return "PersistenceDomainData / SharedStoragePolicyData (compare only)";
  if (/\/Market\//.test(f)) return "market policy (SharedStoragePolicyData / new candidate)";
  if (/\/(?:Settlement|Economy|Season|Player|Inventory|Facility|Character|Squad|Engraving|Alliance)\//.test(f)) return "ResourceEconomy / domain rule table";
  return "domain rule table (decide in H4)";
}

// Reviewed presentation methods are ledger findings only. The inventory exemption still
// requires the separately registered exact source, value and both occurrence indices.
const REVIEWED_PRESENTATION_METHODS = {
  "WarehousePresentationLogic": [
    "RenderEquipmentDetail",
    "EquipmentStatLines"
  ],
  "MaintenanceAppearanceLayoutLogic": [
    "ChangePage",
    "RenderCards"
  ],
  "DungeonDialogUILogic": [
    "StartTypewriter"
  ],
  "MagicEngravingUILogic": [
    ""
  ],
  "ExpeditionMaintenanceRosterPolicyLogic": [
    "BuildMainView"
  ],
  "ExpeditionMaintenancePresenterLogic": [
    "ApplyCharacterProfile"
  ],
  "MaintenanceDetailLayoutLogic": [
    "RenderDetail",
    "RenderGrowthControls"
  ],
  "MaintenanceInstructorLayoutLogic": [
    "Render"
  ],
  "WarehouseItemDialogLogic": [
    "ShowPicker",
    "Select",
    "ApplyEquipmentLayout"
  ],
  "ExplorationJournalPresenterLogic": [
    "AppendJournalLine"
  ],
  "ExplorationResourceDeltaPresenterLogic": [
    "OnUpdate"
  ],
  "ManualExplorationEncounterScenePresenterLogic": [
    "SupportComputeSquadApproachLayout"
  ],
  "RewardSummaryUILogic": [
    "OpenPrepared",
    "OpenFinalSettlement",
    "StepConsumeNextManaStone",
    "StartMonthlyMesoBonus",
    "StartHudGoldTicker"
  ],
  "FacilityProgressPresentationLogic": [
    "Draw"
  ],
  "LeagueStandingsTransitionAnimatorLogic": [
    "SlotY",
    "StartRowSlideAnimation"
  ],
  "LeagueStandingsTransitionUILogic": [
    "ShowSeasonRewardPopup"
  ],
  "CombatReplayDirectorLogic": [
    "BuildIntro",
    "OnUpdate"
  ],
  "PlacementCombatPresenterLogic": [
    "RenderHealthTrail",
    "UpdateHealthTrail",
    "WriteActorPosition",
    "OnUpdate",
    "Spawn"
  ],
  "DamageNumberPresenterLogic": [
    "PlayAt",
    "PlayFloatingText"
  ],
  "PlacementCombatEffectsPresenterLogic": [
    "UpdateMotion",
    "PlayPassiveEffect",
    "PresentHit"
  ],
  "CombatReportUILogic": [
    "SetBarSegment"
  ],
  "PartyStatusHudPresenterLogic": [
    "ApplyPortraitFraming",
    "ApplyStatuses"
  ],
  "UIFloatingIconFxLogic": [
    "",
    "Play",
    "PlayDrop"
  ],
  "UIFlyingProjectileEmitterLogic": [
    "Emit"
  ],
  "UIRollingNumberTickerLogic": [
    "Play"
  ],
  "UISequentialItemConsumerLogic": [
    "Play",
    "SlideOut",
    "SlideUp"
  ],
  "IllustratedLoadingLogic": [
    "ResolveArtworkTier",
    "TickArtworkResolution",
    "SetProgress",
    "AdvanceStartupProgress"
  ],
  "UILargeScreenLayoutLogic": [
    "OnUpdate",
    "PrepareHomeChrome"
  ],
  "UIScreenDismissLogic": [
    "DismissEntry",
    "GoHome"
  ],
  "UIViewportLayoutLogic": [
    "OnUpdate"
  ],
  "PartyStatusHudUILogic": [
    "ApplyExplorationLayout"
  ],
  "CharacterGrowthPresentationLogic": [
    "RollNumber",
    "Draw"
  ],
  "SkillChoiceUILogic": [
    "ConfigureGrowthLayout"
  ]
};

function judge(row) {
  const reviewedMethods = REVIEWED_PRESENTATION_METHODS[path.basename(row.file, ".mlua")] || [];
  if (reviewedMethods.includes(row.method)) return { j: "J1", rule: "reviewed-client-presentation-only" };
  const text = stripStrings(row.source);
  if (row.role === "FIXTURE" || /\/Testing\//.test(row.file) || /MakerTesting/.test(row.file)) return { j: "J5", rule: "fixture-or-maker-test" };
  const finding = findingFor(row, text);
  if (finding) return finding;
  const visual = visualReason(text, row);
  if (visual) return { j: "J1", rule: "visual:" + visual };
  const platform = platformReason(text, row);
  if (platform) return { j: "J2", rule: "platform:" + platform };
  const encoding = encodingReason(text, row);
  if (encoding) return { j: "J3", rule: "format:" + encoding };
  const limit = limitReason(text, row);
  // Operator-tunable caps are J7 even when they look like a bound (plan §3.2 last bullet). The
  // collection words only mean an operator cap inside operations, mail and market code; elsewhere
  // `#rows` is a data-structure check.
  const opsLike = OPS_FOLDER.test(row.file) || /RootDesk\/MyDesk\/(?:Market|Objectives)\//.test(row.file);
  const capPrefix = text.slice(0, occurrenceIndex(text, row.value, row.occurrence));
  const operatorCap = (opsLike && /(?:#(?:[\w]+[.:])*(?:recipients|targets|ids|refs|rows|records|matches|documents|campaigns|changes|batch|lines|history|queue|pending|body|reason|text|incidentTime)|#\(tokens\[\d\][^)]*\))\s*(?:[<>]=?|~=)\s*$/.test(capPrefix))
    || /#bundleKeys\b/.test(text)
    || /\b(?:recipients|retention|Retention|MaxMailbox|MaxDeliver|MaxOperators|MaxPending|Days|Hours|hours)\b/.test(row.source);
  if (limit && !operatorCap) return { j: "J4", rule: "limit:" + limit };
  const presentationRole = /^(?:UI|UISHELL|PRESENTATION)$/.test(row.role) || (row.role === "" && /UI(?:Logic)?\.mlua$|Presenter/.test(row.file));
  const index = occurrenceIndex(text, row.value, row.occurrence);
  const fieldDefault = /[\w\])]\s*\.\s*[A-Za-z_]\w*\s*\)?\s+or\s+-?$/.test(text.slice(0, index));
  if (presentationRole && !gameMeaning(text) && !/#[\w.:]+\s*(?:[<>]=?|~=|==)/.test(text) && !fieldDefault) {
    return { j: "J1", rule: "presentation-role" };
  }
  if (OPS_FOLDER.test(row.file) || operatorCap) return { j: "J7", rule: "operations-policy" };
  // Compression/packing internals (LZ match lengths, checksum weights) define the stored format.
  if (row.role === "CODEC" || /Codec\w*Logic\.mlua$/.test(row.file)) return { j: "J3", rule: "codec-internal-format" };
  if (STORAGE_ROLE.has(row.role) || /\/Shared\/(?:Storage|Persistence)\//.test(row.file)) {
    return { j: "J7", rule: "storage-limit-compare-with-policy-table" };
  }
  // Presentation code whose line also names a game value: kept as a candidate until H4 triage.
  if (presentationRole) return { j: "J6", rule: "presentation-role-with-game-word" };
  return { j: "J6", rule: "balance-or-game-rule" };
}

function inventory() {
  const out = execFileSync(process.execPath, [path.join(ROOT, "tools", "msw", "inventory", "hardcode_inventory.cjs"), "--all", "--tuning-details"],
    { cwd: ROOT, encoding: "utf8", maxBuffer: 1 << 30 });
  return JSON.parse(out);
}

function preH2Rows(report) {
  const rows = [];
  for (const file of report.files) {
    for (const bucket of ["tuningNumbers", ...RETAINED_BUCKETS]) {
      for (const row of file[bucket] || []) rows.push({ file: file.file, role: file.role || "", bucket, ...row });
    }
  }
  return rows.sort((a, b) => a.file.localeCompare(b.file) || a.line - b.line || a.occurrence - b.occurrence || a.value.localeCompare(b.value));
}

const normalize = (source) => source.replace(/\s+/g, " ").trim();
const keyOf = (row) => [row.file, row.method, row.value, row.occurrence, normalize(row.source)].join("\u0001");

function write() {
  const report = inventory();
  const rows = preH2Rows(report);
  const byFile = new Map();
  const distribution = {};
  for (const row of rows) {
    const verdict = judge(row);
    distribution[verdict.j] = (distribution[verdict.j] || 0) + 1;
    if (!byFile.has(row.file)) {
      byFile.set(row.file, { file: row.file, role: row.role, target: targetFor(row), rows: [] });
    }
    byFile.get(row.file).rows.push([row.line, row.method, row.value, row.occurrence, verdict.j, verdict.rule, normalize(row.source).slice(0, 160)]);
  }
  const ledger = {
    schema: "tuning-candidate-ledger/v1",
    generatedAt: new Date().toISOString().slice(0, 10),
    plan: "Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md",
    note: "Pre-H2 tuning candidates with a J1..J8 judgement. Row = [line, method, value, occurrence, judgement, rule, source]. Matching uses file+method+value+occurrence+source, not the line number.",
    total: rows.length,
    distribution,
    files: [...byFile.values()],
  };
  fs.writeFileSync(FIXTURE, JSON.stringify(ledger, null, 1) + "\n");
  console.log(JSON.stringify({ written: path.relative(ROOT, FIXTURE), total: rows.length, distribution }, null, 2));
}

function check() {
  const ledger = JSON.parse(fs.readFileSync(FIXTURE, "utf8"));
  const judged = new Map();
  for (const file of ledger.files) {
    for (const [line, method, value, occurrence, j, rule, source] of file.rows) {
      judged.set([file.file, method, value, occurrence, source].join("\u0001"), { line, j, rule });
    }
  }
  const report = inventory();
  const violations = [];
  let matched = 0;
  let unmatched = 0;
  const byBucket = {};
  for (const file of report.files) {
    for (const bucket of RETAINED_BUCKETS) {
      for (const row of file[bucket] || []) {
        const key = [file.file, row.method, row.value, row.occurrence, normalize(row.source).slice(0, 160)].join("\u0001");
        const verdict = judged.get(key);
        if (!verdict) { unmatched += 1; continue; }
        matched += 1;
        byBucket[bucket + ":" + verdict.j] = (byBucket[bucket + ":" + verdict.j] || 0) + 1;
        if (!CODE_KEPT.has(verdict.j)) {
          violations.push({ file: file.file, line: row.line, value: row.value, bucket, reason: row.reason, ledger: verdict.j, ledgerRule: verdict.rule, source: row.source.slice(0, 140) });
        }
      }
    }
  }
  const result = { ok: violations.length === 0, matched, unmatched, byBucket, violations };
  console.log(JSON.stringify(result, null, 2));
  return result;
}

if (require.main === module) {
  if (process.argv.includes("--write")) write();
  else process.exitCode = check().ok ? 0 : 1;
}

module.exports = { judge, check, keyOf, normalize, FIXTURE };
