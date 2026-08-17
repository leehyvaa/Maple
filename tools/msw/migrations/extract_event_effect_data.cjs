"use strict";

// One-shot migration: explodes the four JSON effect columns of EventChoiceData.csv
// into the row-per-effect table EventEffectData.csv.
// Run once with --publish, then maintain EventEffectData.csv by hand and regenerate
// the JSON columns with tools/msw/builders/build_event_effect_data.cjs.

const fs = require("node:fs");
const path = require("node:path");
const { readCsv, serializeCsv, existingTextFormat, invariant } = require("../builders/dataset_generation_support.cjs");
const { OPS, PHASE_TO_COLUMN, isKnownOp } = require("../builders/lib/event_effect_ops.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");
const HEADERS = ["choiceId", "phase", "seq", "parentSeq", "weight", "op",
  "resourceId", "value", "valueMax", "rate", "count", "grade", "status", "theme", "nodeType", "poolId", "cause", "extraJson"];

// JSON parameter name -> normalized column name, per op.
const RENAMES = {
  ROLL_EQUIPMENT_DROP_KEEP_HIGHEST: { rolls: "count" },
  REVEAL_NODES: { radius: "count" },
  ENVIRONMENT_DAMAGE_IMMUNITY: { action_count: "count" },
  IGNORE_THEME_MOBILITY_PENALTY: { move_count: "count" },
  MOVE_ALONG_SELECTED_PATH: { edge_count: "count" },
  REVEAL_NEXT_NODE_TYPE: { node_type: "nodeType" },
  START_MONSTER_ENCOUNTER: { pool_id: "poolId" },
  RESOURCE_FLAT: { resource_id: "resourceId" },
  RESOURCE_RANGE: { resource_id: "resourceId" },
  RESOURCE_FLAT_CHANCE: { resource_id: "resourceId" },
  RESOURCE_RATE_LOSS: { resource_id: "resourceId", min: "value", max: "valueMax" },
};

const rows = [];
let nextSeq = 0;

function emit(choiceId, phase, operation, parentSeq, weight) {
  const op = operation.op;
  invariant(isKnownOp(op), `${choiceId}.${phase}: unknown op ${op}`);
  const spec = OPS[op];
  const row = { choiceId, phase, seq: String(nextSeq += 1), parentSeq: parentSeq === null ? "" : String(parentSeq),
    weight: weight === null ? "" : String(weight), op };
  for (const column of HEADERS.slice(6)) row[column] = "";

  const rename = RENAMES[op] || {};
  const leftovers = {};
  for (const [key, raw] of Object.entries(operation)) {
    if (key === "op" || key === "entries" || key === "effects") continue;
    const column = rename[key] || key;

    // RESOURCE_RANGE stores value as a [min,max] tuple.
    if (op === "RESOURCE_RANGE" && column === "value" && Array.isArray(raw)) {
      row.value = String(raw[0]);
      row.valueMax = String(raw[1]);
      continue;
    }
    // RUN_MODIFIER / GRANT_FARM_PROFILE_RATE collapse multiple JSON keys into value.
    if (op === "RUN_MODIFIER" && (key === "damage_done_rate" || key === "healing_done_rate")) {
      row.value = String(Math.max(Number(row.value || 0), Number(raw)));
      continue;
    }
    if (HEADERS.includes(column) && typeof raw !== "object") {
      row[column] = String(raw);
    } else {
      leftovers[key] = raw;
    }
  }
  if (Object.keys(leftovers).length > 0) row.extraJson = JSON.stringify(leftovers);
  for (const key of spec.required) {
    invariant(row[key] !== "" && row[key] !== undefined, `${choiceId}.${phase}.${op}: missing required ${key}`);
  }
  rows.push(row);
  const ownSeq = Number(row.seq);

  // WEIGHTED_REWARD children are flattened as parentSeq-linked rows.
  if (op === "WEIGHTED_REWARD") {
    invariant(Array.isArray(operation.entries) && operation.entries.length > 0, `${choiceId}: WEIGHTED_REWARD needs entries`);
    for (const entry of operation.entries) {
      invariant(Array.isArray(entry.effects) && entry.effects.length > 0, `${choiceId}: weighted entry needs effects`);
      for (const child of entry.effects) emit(choiceId, phase, child, ownSeq, entry.weight);
    }
  }
}

const choiceTable = readCsv(path.join(DATA, "EventChoiceData.csv"));
for (const choice of choiceTable.rows) {
  for (const [phase, column] of Object.entries(PHASE_TO_COLUMN)) {
    const text = choice[column] || "[]";
    let decoded;
    try {
      decoded = JSON.parse(text);
    } catch (error) {
      throw new Error(`${choice.choiceId}.${column}: invalid JSON (${error.message})`);
    }
    invariant(Array.isArray(decoded), `${choice.choiceId}.${column} must be an array`);
    for (const operation of decoded) emit(choice.choiceId, phase, operation, null, null);
  }
}

const target = path.join(DATA, "EventEffectData.csv");
const publish = process.argv.includes("--publish");
const text = serializeCsv(HEADERS, rows, existingTextFormat(path.join(DATA, "EventChoiceData.csv"), { bom: true }));
if (publish) fs.writeFileSync(target, text, "utf8");
console.log(`EVENT_EFFECT_EXTRACT_${publish ? "PUBLISHED" : "DRYRUN"} choices=${choiceTable.rows.length} effectRows=${rows.length}`);
