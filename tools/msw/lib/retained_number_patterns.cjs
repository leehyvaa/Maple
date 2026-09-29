"use strict";

// Hardcode tuning cleanup H2 (Docs/plan/DungeonExplorers_Hardcode_Tuning_Cleanup_Plan_20260927.md §3).
//
// hardcode_inventory.cjs asks this module only for numbers that every older rule left in the tuning
// bucket. A hit moves the number into a separately reported "stays in code" bucket; it is never
// dropped from the report. Each rule looks at the value and its position inside the expression, or at
// the role registered in class_roles.csv. None of them exempts a whole file or a whole method.
//
//   presentation      J1  colour and UI transform arguments, motion keys, and the numbers of
//                         UI/UISHELL/PRESENTATION classes on lines without a game-meaning token
//                         (2026-09-27 user decision: presentation numbers stay in code)
//   platformContract  J2  MSW DataStorage result codes, integer range limits, sentinels, time and
//                         basis-point unit conversions, the 4000-byte credit unit, calendar fields
//   encoding          J3  string.sub/byte/char/rep positions, UTF-8 byte ranges, RUID length
//   engineeringLimit  J4  depth/node/visit guards, identifier length checks, payload byte caps and
//                         retry counts, only when the same line rejects the input
//
// Operator-tunable limits (recipient caps, attachment sizes, retention counts, request intervals)
// deliberately match none of these and stay tuning candidates (plan §2 J7).

const PRESENTATION_ROLES = new Set(["UI", "UISHELL", "PRESENTATION"]);

// Presentation-role classes whose mini-game score is reported to the server and clamped there
// (ManualExplorationActivityDomainLogic keeps it as clientScore), so their mechanics are gameplay.
// This list only switches OFF the role-wide rule; it never exempts anything.
const GAMEPLAY_PRESENTATION_CLASSES = new Set([
  "ManualExplorationMiniGameTimingLogic",
  "ManualExplorationMiniGameHazardLogic",
  "ManualExplorationMiniGameMotionLogic",
  "ManualExplorationMiniGameControllerLogic",
]);

// Word-level game-meaning tokens. A presentation-role line that contains any of them keeps its
// numbers as tuning candidates (price, reward, probability, experience, level, energy, currency,
// damage, HP ... plus request/payload/server words for values sent to or compared with the server).
const GAME_WORDS = new Set([
  "price", "cost", "costs", "reward", "rewards", "gold", "meso", "exp", "experience", "level", "levels",
  "lv", "energy", "currency", "wallet", "crystal", "crystals", "fragment", "fragments", "shard", "shards",
  "stone", "stones", "damage", "heal", "healing", "hp", "probability", "chance", "drop", "drops", "power",
  "stat", "stats", "score", "grade", "grades", "promotion", "bundle", "bundles", "rank", "supply", "limit",
  "limits", "quota", "refund", "bonus", "multiplier", "percent", "bp", "rate", "cooldown", "purchase",
  "amount", "quantity", "attack", "defense", "resist", "dodge", "critical", "mana", "mp", "loyalty",
  "tier", "rule", "rules", "snapshot", "registration", "request", "requests", "payload", "server",
  "bridge", "rpc", "send", "match", "matches", "random", "timeout", "page", "pages", "ms", "retention",
  "expire", "expires", "ttl", "interval", "poll", "prune", "byte", "bytes", "slot", "slots", "token",
  "tokens", "recipient", "recipients", "mail", "attachment", "upload", "submission", "filter", "filters",
  "threshold",
  // Size words: a UI line that mirrors party size, socket count or a selection count is a game rule.
  "party", "member", "members", "squad", "roster", "socket", "sockets", "selected", "monster", "atk", "def",
  "minimum", "retry", "attempt", "attempts", "recovery",
]);

const UI_TRANSFORM_PROPS = "anchoredPosition|RectSize|UIScale|AnchorsMin|AnchorsMax|Pivot|OffsetMin|OffsetMax|Padding|Spacing|CellSize";
// Visual-only keys: no game rule is expressed in these names, so they count in any role.
const VISUAL_KEYS = "FontSize|GroupAlpha|playRate|scaleX|scaleY|offsetX|offsetY|fromScale|toScale";
// Timing keys also name game rules in domain code (a buff `duration = 10`), so they count only in a
// presentation role or on a line that is visibly a motion table.
const MOTION_TIMING_KEYS = "duration|durationSeconds|delay|delaySeconds|staggerSeconds|rowStaggerSeconds|alphaDurationSeconds|maxStartDelaySeconds|alpha";
const MOTION_CONTEXT = /easeKind|fromScale|toScale|staggerSeconds|alphaDurationSeconds|_UIMotion\w*|Tween/;
const DATASTORAGE_CODES = new Set(["1000001", "1000002", "1000003", "1000004", "1000005", "1000006"]);
const INTEGER_LIMITS = new Set(["9007199254740991", "9007199254740990", "2147483647", "2147483646", "4294967295", "253402300799999"]);
const TIME_UNITS = new Set(["1000", "3600000", "86400000", "604800000"]);
const LIMIT_SUBJECTS = "raw|encoded|storedJson|wire|packet|envelope|chunk|manifestRaw|rawReceipt|headerRaw|stream|key|partKey|receiptKey|listingKey|prefix|id|jobId|requestId|operationId|purchaseId|deliveryId|listingId|userId|recipient|subject|token|url|value|segments|parts|references|shapes|strings|keys|entries";
const REJECTION = /return\s+(?:false|nil|-1|\{\s*\}|failure\(\s*\))|\berror\s*\(|\bok\s*=\s*false|\bfailed\s*=\s*true|\bvalid\s*=\s*false/;

function stripStrings(line) {
  return line.replace(/(["'])((?:\\.|(?!\1).)*)\1/g, "");
}

// Same literal regex as hardcode_inventory.cjs, with the position in the string-stripped line so a
// rule can ask whether this particular occurrence sits inside an argument list.
function numericOccurrences(line) {
  const text = stripStrings(line);
  const pattern = /(?<![A-Za-z0-9_])\d+(?:\.\d+)?(?![A-Za-z0-9_])/g;
  const out = [];
  let match;
  while ((match = pattern.exec(text)) !== null) out.push({ value: match[0], index: match.index });
  return { text, occurrences: out };
}

// [start, end) of the argument text of every call whose opening "(" is matched by `callPattern`.
function callArgumentSpans(text, callPattern) {
  const spans = [];
  const pattern = new RegExp(callPattern.source, "g");
  let match;
  while ((match = pattern.exec(text)) !== null) {
    const open = match.index + match[0].length - 1;
    let depth = 0;
    for (let index = open; index < text.length; index += 1) {
      if (text[index] === "(") depth += 1;
      else if (text[index] === ")") {
        depth -= 1;
        if (depth === 0) {
          spans.push([open + 1, index]);
          break;
        }
      }
    }
  }
  return spans;
}

function inside(index, spans) {
  return spans.some(([start, end]) => index >= start && index < end);
}

function words(text) {
  const out = [];
  for (const match of text.matchAll(/(?<![.:\w])(?:math|string|table)\s*[.:]\s*\w+|[A-Za-z_][A-Za-z0-9_]*/g)) {
    if (/^(?:math|string|table)\s*[.:]/.test(match[0])) continue;
    for (const part of match[0].split("_")) {
      for (const word of part.split(/(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])/)) {
        if (word !== "") out.push(word.toLowerCase());
      }
    }
  }
  return out;
}

function hasGameWord(text) {
  return words(text).some((word) => GAME_WORDS.has(word));
}

function charBefore(text, index) {
  for (let cursor = index - 1; cursor >= 0; cursor -= 1) if (!/\s/.test(text[cursor])) return text[cursor];
  return "";
}

function charAfter(text, index) {
  for (let cursor = index; cursor < text.length; cursor += 1) if (!/\s/.test(text[cursor])) return text[cursor];
  return "";
}

function presentationExpressionReason(context, text, occurrence) {
  if (inside(occurrence.index, callArgumentSpans(text, /\bColor\s*\(/))) return "color-argument";
  const assignment = new RegExp(`\\.(?:${UI_TRANSFORM_PROPS})\\s*[=,](?!=)`);
  const assigned = text.search(assignment);
  if (assigned >= 0 && occurrence.index > assigned && !hasGameWord(text)
    && inside(occurrence.index, callArgumentSpans(text, /\bVector[234]\s*\(/))) {
    return "ui-transform-vector";
  }
  const prefix = text.slice(0, occurrence.index);
  if (new RegExp(`(?:\\.|\\b)(?:${VISUAL_KEYS})\\s*=\\s*-?$`).test(prefix)) return "presentation-property";
  if (((PRESENTATION_ROLES.has(context.role) && !GAMEPLAY_PRESENTATION_CLASSES.has(context.className))
    || MOTION_CONTEXT.test(text))
    && new RegExp(`\\b(?:${MOTION_TIMING_KEYS})\\s*=\\s*-?$`).test(prefix)) {
    return "motion-parameter";
  }
  return "";
}

function platformContractReason(text, raw, occurrence) {
  const { value, index } = occurrence;
  const before = charBefore(text, index);
  const after = charAfter(text, index + value.length);
  if (DATASTORAGE_CODES.has(value)) return "msw-datastorage-result-code";
  // 1000000/2000000 are also sizes (`#raw > 2000000 ... code = "EXPORT_TOO_LARGE"`), so they count as
  // result codes only when compared with a code variable or listed next to the other codes.
  if ((value === "1000000" || value === "2000000")
    && (/[Cc]ode\s*(?:==|~=)\s*$/.test(text.slice(0, index)) || /\b1000001\b/.test(text))) {
    return "msw-datastorage-result-code";
  }
  if (INTEGER_LIMITS.has(value)) return "integer-range-limit";
  if (value === "1000000" && before === "-") return "initial-sentinel";
  if (value === "1000000" && /\b(?:best\w*|distance|age|rank|cost)\s*=\s*$/.test(text.slice(0, index))) {
    return "initial-sentinel";
  }
  // A reward threshold such as 1000 * bpRatio is not a milliseconds conversion.
  // Game-bearing lines need an explicit time/fixed-point unit in their operands or key.
  const unitContext = /seconds?|milliseconds?|milli|elapsed|utc|duration|intervalMs|stepMs|nowMs|delta|days?|hours?|Distance\s*\(/i.test(raw);
  if (TIME_UNITS.has(value) && (!hasGameWord(text) || unitContext)
    && (before === "*" || before === "/" || after === "*" || after === "/")) {
    return "time-unit-conversion";
  }
  if (value === "32400000" || value === "62135596800000" || value === "259200000") return "calendar-offset";
  if (value === "4000" && /math\.ceil\s*\(/.test(text) && before === "/") return "datastorage-credit-unit";
  // `ceil(x / 100) * 100` rounds to a game step (e.g. a price step), not a unit conversion.
  const rounding = new RegExp(`/\\s*${value}\\s*\\)\\s*\\*\\s*${value}(?![\\d.])`).test(text);
  if ((value === "10000" || value === "100") && !rounding) {
    if (before === "/") return "basis-point-scale";
    if (before === "(" && (after === "+" || after === "-")) return "basis-point-scale";
    if (before === "*" && value === "10000") return "basis-point-scale";
    if (value === "100" && before === "*" && /\bpercent\s*\*\s*$/.test(text.slice(0, index))) return "basis-point-scale";
    if (value === "100" && before === "*" && after === "/") return "basis-point-scale";
    if (/math\.min\s*\(\s*$/.test(text.slice(0, index)) && after === ",") return "basis-point-scale";
  }
  if (value === "12" && /\bmonth\b|Month\b/.test(text)) return "calendar-field";
  if (value === "10" && /<\s*10\s+and\s*\(\s*"0"/.test(raw)) return "zero-padding-format";
  if (value === "1000000" && /SetSiblingIndex\s*\(/.test(text)) return "ui-sibling-top-index";
  return "";
}

function encodingReason(text, raw, occurrence) {
  const { value, index } = occurrence;
  if (inside(index, callArgumentSpans(text, /\bstring\s*\.\s*(?:sub|byte|char|rep)\s*\(/))) return "string-position-argument";
  if (["128", "192", "224", "240"].includes(value) && /byte/i.test(text)
    && /[<>=]/.test(charBefore(text, index))) return "utf8-byte-range";
  if (value === "32" && /(?:string\.len\s*\(|#)[\w.]+\s*[~=]=\s*32/.test(text) && /ruid|Ruid|RUID|0-9a-f/.test(raw)) {
    return "ruid-length";
  }
  return "";
}

function engineeringLimitReason(text, occurrence) {
  const prefix = text.slice(0, occurrence.index);
  if (/\bfor\s+attempt\s*=\s*1\s*,\s*$/.test(prefix) || /\battempts?\s*(?:[<>]=?)\s*$/.test(prefix)) {
    return "retry-attempt-cap";
  }
  if (!REJECTION.test(text)) return "";
  const subject = new RegExp(`(?:#(?:[A-Za-z_][\\w]*[.:])*(?:${LIMIT_SUBJECTS})|\\b(?:depth|nodes|visits|bytes|expandedBytes)|JSONEncode\\s*\\([^)]*\\)\\s*\\)?)\\s*(?:[<>]=?|~=)\\s*$`);
  if (subject.test(prefix)) return "input-bound-rejection";
  return "";
}

function presentationLayerReason(context, text, occurrence) {
  if (!PRESENTATION_ROLES.has(context.role) || GAMEPLAY_PRESENTATION_CLASSES.has(context.className)) return "";
  if (hasGameWord(text)) return "";
  // Client-side length checks usually mirror a server policy (inquiry body, attachment bytes).
  if (/#[A-Za-z_][\w.:]*\s*(?:[<>]=?|~=|==)/.test(text)) return "";
  // `x.field or N` is a default for a value that normally arrives from data or the server. The field
  // name must start with a letter so the decimal in `0.3) or 1` is not read as a field access.
  if (/[\w\])]\s*\.\s*[A-Za-z_]\w*\s*\)?\s+or\s+-?$/.test(text.slice(0, occurrence.index))) return "";
  return "presentation-role";
}

// Returns { bucket, reason } for a number that stays in code, or null when it remains a tuning candidate.
function retainedNumberReason(context, rawLine, occurrence) {
  const text = stripStrings(rawLine);
  let reason = presentationExpressionReason(context, text, occurrence);
  if (reason !== "") return { bucket: "presentation", reason };
  reason = platformContractReason(text, rawLine, occurrence);
  if (reason !== "") return { bucket: "platformContract", reason };
  reason = encodingReason(text, rawLine, occurrence);
  if (reason !== "") return { bucket: "encoding", reason };
  reason = engineeringLimitReason(text, occurrence);
  if (reason !== "") return { bucket: "engineeringLimit", reason };
  reason = presentationLayerReason(context, text, occurrence);
  if (reason !== "") return { bucket: "presentation", reason };
  return null;
}

module.exports = {
  GAMEPLAY_PRESENTATION_CLASSES,
  PRESENTATION_ROLES,
  callArgumentSpans,
  hasGameWord,
  numericOccurrences,
  retainedNumberReason,
  stripStrings,
};
