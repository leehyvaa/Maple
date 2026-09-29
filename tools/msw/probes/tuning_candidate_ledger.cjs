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
  const out = execFileSync(process.execPath, [path.join(ROOT, "tools", "msw", "inventory", "hardcode_inventory.cjs"), "--all"],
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
