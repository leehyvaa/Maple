"use strict";

// Regenerates the costJson/successJson/failureJson/majorFailureJson columns of
// EventChoiceData.csv from the row-per-effect table EventEffectData.csv.
// EventEffectData.csv is the authoring surface; the JSON columns are generated output.
//
//   node tools/msw/builders/build_event_effect_data.cjs            # dry run (reports drift)
//   node tools/msw/builders/build_event_effect_data.cjs --publish  # writes EventChoiceData.csv

const fs = require("node:fs");
const path = require("node:path");
const { readCsv, serializeCsv, existingTextFormat, invariant } = require("./dataset_generation_support.cjs");
const { OPS, PHASES, PHASE_TO_COLUMN, isKnownOp } = require("./lib/event_effect_ops.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const DATA = path.join(ROOT, "RootDesk/MyDesk/Data/Catalogs");

// Column -> JSON parameter name, per op (inverse of the migration renames).
const EMIT_KEYS = {
  ROLL_EQUIPMENT_DROP_KEEP_HIGHEST: { count: "rolls" },
  REVEAL_NODES: { count: "radius" },
  ENVIRONMENT_DAMAGE_IMMUNITY: { count: "action_count" },
  IGNORE_THEME_MOBILITY_PENALTY: { count: "move_count" },
  MOVE_ALONG_SELECTED_PATH: { count: "edge_count" },
  REVEAL_NEXT_NODE_TYPE: { nodeType: "node_type" },
  START_MONSTER_ENCOUNTER: { poolId: "pool_id" },
  RESOURCE_FLAT: { resourceId: "resource_id" },
  RESOURCE_RANGE: { resourceId: "resource_id" },
  RESOURCE_FLAT_CHANCE: { resourceId: "resource_id" },
  RESOURCE_RATE_LOSS: { resourceId: "resource_id", value: "min", valueMax: "max" },
  RUN_MODIFIER: { value: "damage_done_rate" },
  GRANT_FARM_PROFILE_RATE: { value: "value" },
};

const SCALAR_COLUMNS = ["resourceId", "value", "valueMax", "rate", "count", "grade", "status", "theme", "nodeType", "poolId", "cause"];
const NUMERIC_COLUMNS = new Set(["value", "valueMax", "rate", "count"]);

function validateEffectTable(effectTable, choiceTable) {
  const choiceIds = new Set(choiceTable.rows.map((row) => row.choiceId));
  const rowsBySeq = new Map();
  const childrenBySeq = new Map();

  for (const row of effectTable.rows) {
    invariant(row.seq !== "" && row.seq !== undefined, `EventEffectData: empty seq on choice ${row.choiceId}`);
    const seq = Number(row.seq);
    invariant(Number.isInteger(seq) && seq > 0, `EventEffectData: seq must be positive integer, got ${row.seq}`);
    invariant(!rowsBySeq.has(seq), `EventEffectData: duplicate seq ${seq}`);
    rowsBySeq.set(seq, row);

    invariant(choiceIds.has(row.choiceId), `EventEffectData seq ${row.seq}: unknown choiceId ${row.choiceId}`);
    invariant(PHASES.includes(row.phase), `EventEffectData seq ${row.seq}: invalid phase ${row.phase}`);
    invariant(isKnownOp(row.op), `EventEffectData seq ${row.seq}: unknown op ${row.op}`);

    const opDef = OPS[row.op];
    for (const reqKey of opDef.required) {
      invariant(row[reqKey] !== "" && row[reqKey] !== undefined, `EventEffectData seq ${row.seq}: op ${row.op} missing required ${reqKey}`);
    }

    for (const [col, colType] of Object.entries(opDef.params)) {
      const raw = row[col];
      if (raw === "" || raw === undefined) continue;
      if (colType === "number") {
        const num = Number(raw);
        invariant(Number.isFinite(num), `EventEffectData seq ${row.seq}: col ${col} must be number, got ${raw}`);
      } else if (colType === "integer") {
        const num = Number(raw);
        invariant(Number.isInteger(num), `EventEffectData seq ${row.seq}: col ${col} must be integer, got ${raw}`);
      } else if (colType === "rate") {
        const num = Number(raw);
        invariant(Number.isFinite(num) && num >= 0 && num <= 1, `EventEffectData seq ${row.seq}: rate col ${col} must be in [0, 1], got ${raw}`);
      }
    }

    if (row.parentSeq !== "") {
      const parentSeq = Number(row.parentSeq);
      invariant(Number.isInteger(parentSeq) && parentSeq > 0, `EventEffectData seq ${row.seq}: parentSeq must be positive integer, got ${row.parentSeq}`);
      if (!childrenBySeq.has(parentSeq)) childrenBySeq.set(parentSeq, []);
      childrenBySeq.get(parentSeq).push(row);
    }
  }

  for (const [parentSeq, children] of childrenBySeq.entries()) {
    const parent = rowsBySeq.get(parentSeq);
    invariant(parent !== undefined, `EventEffectData: child references non-existent parentSeq ${parentSeq}`);
    invariant(parent.op === "WEIGHTED_REWARD", `EventEffectData: parentSeq ${parentSeq} op must be WEIGHTED_REWARD, got ${parent.op}`);
    for (const child of children) {
      invariant(child.choiceId === parent.choiceId, `EventEffectData seq ${child.seq}: child choiceId ${child.choiceId} != parent choiceId ${parent.choiceId}`);
      invariant(child.phase === parent.phase, `EventEffectData seq ${child.seq}: child phase ${child.phase} != parent phase ${parent.phase}`);
      const weight = Number(child.weight);
      invariant(Number.isFinite(weight) && weight > 0, `EventEffectData seq ${child.seq}: weight must be positive number, got ${child.weight}`);
    }
  }

  return { childrenBySeq, rowsBySeq };
}

function buildOperation(row, childrenBySeq) {
  const op = row.op;
  invariant(isKnownOp(op), `${row.choiceId}: unknown op ${op}`);
  const operation = { op };
  const emitKeys = EMIT_KEYS[op] || {};

  if (op === "RESOURCE_RANGE") {
    operation.resource_id = row.resourceId;
    operation.value = [Number(row.value), Number(row.valueMax)];
  } else {
    for (const column of SCALAR_COLUMNS) {
      const raw = row[column];
      if (raw === "" || raw === undefined) continue;
      const key = emitKeys[column] || column;
      operation[key] = NUMERIC_COLUMNS.has(column) ? Number(raw) : raw;
    }
  }
  // RUN_MODIFIER mirrors one authored rate onto both runtime keys.
  if (op === "RUN_MODIFIER" && operation.damage_done_rate !== undefined) {
    operation.healing_done_rate = operation.damage_done_rate;
  }
  if (row.extraJson !== "" && row.extraJson !== undefined) {
    Object.assign(operation, JSON.parse(row.extraJson));
  }
  if (op === "WEIGHTED_REWARD") {
    const children = childrenBySeq.get(Number(row.seq)) || [];
    invariant(children.length > 0, `${row.choiceId}: WEIGHTED_REWARD seq ${row.seq} has no child rows`);
    const grouped = new Map();
    for (const child of children) {
      const weight = Number(child.weight);
      invariant(Number.isFinite(weight) && weight > 0, `${child.choiceId} seq ${child.seq}: weight must be > 0`);
      if (!grouped.has(weight)) grouped.set(weight, []);
      grouped.get(weight).push(buildOperation(child, childrenBySeq));
    }
    operation.entries = [...grouped.entries()].map(([weight, effects]) => ({ weight, effects }));
  }
  for (const key of OPS[op].required) {
    invariant(row[key] !== "" && row[key] !== undefined, `${row.choiceId} seq ${row.seq}: ${op} missing ${key}`);
  }
  return operation;
}

function buildEventChoicePlan(effectTable, choiceTable) {
  const { childrenBySeq } = validateEffectTable(effectTable, choiceTable);

const byChoicePhase = new Map();
for (const row of effectTable.rows) {
  if (row.parentSeq !== "") continue; // children are emitted through their parent
  const key = `${row.choiceId}\u0000${row.phase}`;
  if (!byChoicePhase.has(key)) byChoicePhase.set(key, []);
  byChoicePhase.get(key).push(row);
}
for (const list of byChoicePhase.values()) list.sort((a, b) => Number(a.seq) - Number(b.seq));

const rebuilt = choiceTable.rows.map((choice) => {
  const next = { ...choice };
  for (const [phase, column] of Object.entries(PHASE_TO_COLUMN)) {
    const list = byChoicePhase.get(`${choice.choiceId}\u0000${phase}`) || [];
    next[column] = JSON.stringify(list.map((row) => buildOperation(row, childrenBySeq)));
  }
  return next;
});

  const target = path.join(DATA, "EventChoiceData.csv");
  const text = serializeCsv(choiceTable.headers, rebuilt, existingTextFormat(target, { bom: true }));
  const drift = rebuilt.filter((row, index) => Object.values(PHASE_TO_COLUMN)
    .some((column) => JSON.stringify(JSON.parse(row[column] || "[]")) !== JSON.stringify(JSON.parse(choiceTable.rows[index][column] || "[]"))));
  return { text, drift, rebuilt, effectRows: effectTable.rows.length };
}

function runEventEffectBuilder(argv) {
  const effectTable = readCsv(path.join(DATA, "EventEffectData.csv"));
  const choiceTable = readCsv(path.join(DATA, "EventChoiceData.csv"));
  const plan = buildEventChoicePlan(effectTable, choiceTable);
  const target = path.join(DATA, "EventChoiceData.csv");
  if (argv.includes("--publish")) {
    fs.writeFileSync(target, plan.text, "utf8");
    console.log(`EVENT_EFFECT_BUILD_PUBLISHED choices=${plan.rebuilt.length} effectRows=${plan.effectRows}`);
  } else if (argv.includes("--check")) {
    if (fs.readFileSync(target, "utf8") !== plan.text || plan.drift.length > 0) {
      throw new Error(`EVENT_EFFECT_CHECK_FAILED drift=${plan.drift.length}`);
    }
    console.log(`EVENT_EFFECT_BUILD_CHECK choices=${plan.rebuilt.length} effectRows=${plan.effectRows} drift=0`);
  } else {
    console.log(`EVENT_EFFECT_BUILD_DRYRUN choices=${plan.rebuilt.length} effectRows=${plan.effectRows} contentDrift=${plan.drift.length}`);
  }
  return plan;
}

if (require.main === module) runEventEffectBuilder(process.argv);
module.exports = { validateEffectTable, buildEventChoicePlan, runEventEffectBuilder };
