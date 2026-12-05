"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8");
const expected = JSON.parse(read("tools/msw/fixtures/exploration_node_layout_expected.json"));
const support = read("RootDesk/MyDesk/Exploration/Domain/DungeonExplorationRulesSupportLogic.mlua");
const versions = read("RootDesk/MyDesk/Exploration/Util/ExplorationRunVersionLogic.mlua");
const manual = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua");
const auto = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua");
const combat = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua");
const jobs = read("RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua");
const rules = read("RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv");

const parser = read("RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogParseLogic.mlua");
const loader = read("RootDesk/MyDesk/Exploration/Catalog/DungeonCatalogLoaderLogic.mlua");
const nodeCsv = read("RootDesk/MyDesk/Data/Catalogs/DungeonNodeData.csv");
const edgeCsv = read("RootDesk/MyDesk/Data/Catalogs/DungeonEdgeData.csv");
const graphCsv = read("RootDesk/MyDesk/Data/Catalogs/DungeonGraphData.csv");
const graphNodeCsv = read("RootDesk/MyDesk/Data/Catalogs/DungeonGraphNodeData.csv");

const failures = [];
function assertThat(condition, id) { if (!condition) failures.push(id); }
function marker(text, value, id) { assertThat(text.includes(value), id); }

// Every exploration version constant is owned by ExplorationRunVersionLogic, and the pin lives in
// exploration_node_layout_expected.json. Reading the pin from the fixture keeps ONE place to update
// when the owner advances; the previous form hardcoded the same values here as well, which is how
// this gate drifted a whole generation behind the owner (schema 7 vs 8, v10 vs v13, auto v4 vs v6).
const versionPins = [
  ["GraphSchemaVersion", "graphSchemaVersion", "GRAPH_SCHEMA_VERSION", false],
  ["RunRulesVersion", "runRulesVersion", "RUN_RULES_VERSION", true],
  ["RunRuleVersion", "runRuleVersion", "RUN_RULE_VERSION", true],
  ["NodeLayoutVersion", "nodeLayoutVersion", "NODE_LAYOUT_VERSION", false],
  ["NodeLayoutAlgorithmVersion", "nodeLayoutAlgorithmVersion", "NODE_LAYOUT_ALGORITHM", true],
  ["AutoSnapshotRuleVersion", "autoSnapshotRuleVersion", "AUTO_SNAPSHOT_RULE_VERSION", true],
  ["NodeFunctionCooldownRuleVersion", "nodeFunctionCooldownRuleVersion",
    "NODE_FUNCTION_COOLDOWN_RULE_VERSION", true],
];
for (const [property, pinKey, failureId, quoted] of versionPins) {
  const pinned = (expected.versions || {})[pinKey];
  if (pinned === undefined) {
    failures.push(`VERSION_PIN_MISSING:${pinKey}`);
    continue;
  }
  marker(versions, `${property} = ${quoted ? `"${pinned}"` : pinned}`, failureId);
}
[
  "HashV1", "NextV1", "START_ORDER", "ROLE_BUNDLES", "PORT_GREEDY",
  "SearchNodeLayoutPorts", "BuildNodeLayoutFingerprint", "ValidateSessionNodeLayoutGraph",
  "remainingStates <= 0"
].forEach(value => marker(support, value, `MISSING_${value}`));
marker(support, "node.hiddenBossAnchor ~= true", "FIXED_HIDDEN_BOSS_ANCHOR");
marker(support, "nodeId ~= \"N59\"", "FIXED_CENTER_APPROACH");
marker(support, "node.nodeType == \"MONSTER\" or node.nodeType == \"ELITE\"", "MOVABLE_ROLE_ALLOWLIST");
// The single authored chest role must travel with the session shuffle so its node differs per run.
// Classic runs move their one chest with the role pool; merged runs (2026-10-24) place two chests by ring.
marker(support, "or (node.nodeType == \"TREASURE\" and not merged))", "MOVABLE_TREASURE_ROLE");
marker(support, "PlaceMergedRingRoles", "MERGED_RING_ROLES");
marker(rules, "DUNGEON_RUNTIME_REST_MIN_GRAPH_DISTANCE,3,", "PORT_DISTANCE_RULE");
marker(manual, "BuildSessionNodeLayout", "MANUAL_SHARED_GENERATOR");
marker(manual, "BuildEnvironmentDeclarationForLayout", "FROZEN_ENVIRONMENT");
marker(auto, "schemaVersion = 3", "AUTO_LAYOUT_V3");
marker(auto, "RECOVERY_REQUIRED", "AUTO_RECOVERY_REQUIRED");
marker(combat, "frozenDungeonDefinition", "FROZEN_COMBAT_DEFINITION");
marker(jobs, "local jobId = \"auto:\" .. _UtilLogic:NewGuid()", "AUTO_JOB_ID_FIRST");
marker(loader, "AUTHORED_NODE_COORDINATE_MUTATED", "AUTHORED_NODE_COORDINATE_INVARIANT");
// The mirrored EVENT->ALTAR exchange (placeAltar below) must match the owner's selection rule.
const altar = read("RootDesk/MyDesk/Exploration/Domain/HiddenBossAltarDomainLogic.mlua");
marker(altar, "_DeterministicRandomLogic:HashV1(seed, \"ALTAR_ROLE\") % #candidates", "ALTAR_ROLE_SELECTION");
marker(altar, "node.nodeType == \"EVENT\" then table.insert(candidates, nodeId)", "ALTAR_EVENT_CANDIDATES");
// The mirrored RANDOM fold (convertRandomNodes below) must match the owner's role rule and run after the altar.
marker(support, "return nodeType == \"FARMING\" and (node.resourceSiteKind or \"\") ~= \"SEALED_CHEST\"", "RANDOM_FOLD_ROLES");
marker(support, "self:ConvertLayoutRandomNodes(frozenGraph, nodeLayout, roleCounts,", "RANDOM_FOLD_AFTER_ALTAR");
// v5: the explicit half (selectExplicitSeats below) mirrors the owner's quota and seat draw.
marker(support, "self:SelectExplicitLayoutSeats(frozenGraph, nodeLayout, layoutSeed)", "EXPLICIT_HALF_SELECTION");
marker(support, "local keep = math.min(combat, math.floor(total / 2))", "EXPLICIT_HALF_KEEP");
marker(support, "_DeterministicRandomLogic:HashV1(seed, \"EXPLICIT_ROLE:\" .. kind)", "EXPLICIT_ROLE_SHUFFLE");

// Negative markers for removed procedural generators
assertThat(!parser.includes("AddRuntimeExplorationNodes"), "NO_PARSER_ADD_RUNTIME_NODES");
assertThat(!parser.includes("AppendRuntimeGraphEdge"), "NO_PARSER_APPEND_RUNTIME_EDGE");
assertThat(!parser.includes("AppendRuntimeRingEdges"), "NO_PARSER_APPEND_RING_EDGES");
assertThat(!parser.includes("AppendRuntimeRadialEdges"), "NO_PARSER_APPEND_RADIAL_EDGES");
assertThat(!parser.includes("GetRuntimeStartIds"), "NO_PARSER_GET_RUNTIME_STARTS");
assertThat(!loader.includes("RebuildRuntimeGraph"), "NO_LOADER_REBUILD_RUNTIME_GRAPH");
assertThat(!loader.includes("ExpandRuntimeGraphVariants"), "NO_LOADER_EXPAND_RUNTIME_GRAPH");
assertThat(!loader.includes("SupportBuildRuntimeRingLayout"), "NO_LOADER_BUILD_RING_LAYOUT");
assertThat(!loader.includes("SupportWireRuntimeGraphEdges"), "NO_LOADER_WIRE_RUNTIME_EDGES");

// Authored topology assertions
assertThat(nodeCsv.includes("N01,START,0,500"), "AUTHORED_N01_COORDINATES");
assertThat(nodeCsv.includes("N20,EVENT,0,-160"), "AUTHORED_N20_COORDINATES");
assertThat(nodeCsv.includes("N21,BOSS,0,0"), "AUTHORED_N21_COORDINATES");
assertThat(nodeCsv.includes("N59,FARMING,0,160"), "AUTHORED_N59_COORDINATES");
assertThat(edgeCsv.includes("E83,N59,N21,1,true,83,Edge83"), "AUTHORED_E83_EDGE");

const RNG_MOD = 2147483647;

function hashV1(seed, text) {
  let result = Math.abs(seed % RNG_MOD);
  for (const char of String(text || "")) {
    result = (result * 131 + char.charCodeAt(0)) % RNG_MOD;
  }
  return result;
}

function nextV1(state, salt) {
  return (state * 48271 + salt * 97 + 17) % RNG_MOD;
}

function shuffle(values, seed, domain) {
  const result = values.slice();
  let state = hashV1(seed, domain);
  for (let index = result.length; index >= 2; index -= 1) {
    state = nextV1(state, index);
    const swap = state % index;
    [result[index - 1], result[swap]] = [result[swap], result[index - 1]];
  }
  return result;
}

function parseCsv(text) {
  const lines = text.trim().replace(/^\uFEFF/, "").split(/\r?\n/);
  const headers = lines.shift().split(",");
  return lines.map(line => {
    const values = line.split(",");
    return Object.fromEntries(headers.map((h, i) => [h, values[i]]));
  });
}

const rawNodes = parseCsv(nodeCsv);
const rawEdges = parseCsv(edgeCsv);
const rawGraphs = parseCsv(graphCsv);
const rawGraphNodes = parseCsv(graphNodeCsv);

function loadAuthoredGraph(graphId) {
  const graphRow = rawGraphs.find(g => g.graphId === graphId);
  const memberships = rawGraphNodes.filter(gn => gn.graphId === graphId && gn.enabled === "true");
  const memberSet = new Set(memberships.map(m => m.nodeId));

  const nodes = {};
  memberships.forEach(m => {
    const raw = rawNodes.find(n => n.nodeId === m.nodeId);
    nodes[m.nodeId] = {
      nodeId: raw.nodeId,
      nodeType: raw.nodeType,
      x: Number(raw.x),
      y: Number(raw.y),
      restDistance: Number(raw.restDistance),
      startSlot: Number(raw.startSlot),
      encounterId: raw.encounterId,
      presentationOrder: Number(raw.presentationOrder),
      presentationKey: raw.presentationKey,
      resourceSiteKind: raw.resourceSiteKind,
      hiddenBossAnchor: raw.hiddenBossAnchor === "true",
      deterministicSalt: Number(raw.deterministicSalt)
    };
  });

  const nodeOrder = memberships.map(m => m.nodeId)
    .sort((a, b) => nodes[a].presentationOrder - nodes[b].presentationOrder);
  const startMemberships = memberships.filter(m => m.isStart === "true")
    .sort((a, b) => Number(a.startOrder) - Number(b.startOrder));
  const startOrder = startMemberships.map(m => m.nodeId);

  const adjacency = Object.fromEntries(nodeOrder.map(id => [id, []]));
  rawEdges.forEach(e => {
    if (memberSet.has(e.fromNodeId) && memberSet.has(e.toNodeId)) {
      adjacency[e.fromNodeId].push(e.toNodeId);
      adjacency[e.toNodeId].push(e.fromNodeId);
    }
  });
  nodeOrder.forEach(id => {
    adjacency[id].sort();
  });

  return {
    graphId,
    nodeOrder,
    startOrder,
    nodes,
    adjacency,
    bossNodeId: graphRow.bossNodeId,
    hiddenBossNodeId: "N20",
    nodeCount: nodeOrder.length,
    partyCount: Number(graphRow.partyCount)
  };
}

function distances(graph, source) {
  const result = { [source]: 0 };
  const queue = [source];
  for (let cursor = 0; cursor < queue.length; cursor += 1) {
    const current = queue[cursor];
    for (const next of graph.adjacency[current] || []) {
      if (result[next] === undefined) {
        result[next] = result[current] + 1;
        queue.push(next);
      }
    }
  }
  return result;
}

function validateGraph(graph) {
  if (!graph || !Array.isArray(graph.nodeOrder) || !graph.adjacency) return false;
  const ids = new Set(graph.nodeOrder);
  if (ids.size !== graph.nodeOrder.length) return false;
  for (const id of graph.nodeOrder) {
    const neighbors = graph.adjacency[id];
    if (!Array.isArray(neighbors)) return false;
    for (const next of neighbors) {
      if (!ids.has(next) || next === id || !(graph.adjacency[next] || []).includes(id)) return false;
    }
  }
  return graph.startOrder.every(id => ids.has(id)) && ids.has(graph.bossNodeId);
}

function choosePorts(graph, eligible, required, layoutSeed) {
  if (required === 0) return [];
  const distanceIndex = Object.fromEntries(eligible.map(id => [id, distances(graph, id)]));
  for (let minimumDistance = 3; minimumDistance >= 2; minimumDistance -= 1) {
    for (let restart = 1; restart <= 8; restart += 1) {
      const ordered = eligible.slice();
      let state = hashV1(layoutSeed, `PORT_GREEDY:${minimumDistance}:${restart}`);
      for (let index = ordered.length; index >= 2; index -= 1) {
        state = nextV1(state, index);
        const swap = state % index;
        [ordered[index - 1], ordered[swap]] = [ordered[swap], ordered[index - 1]];
      }
      const chosen = [];
      for (const candidate of ordered) {
        if (chosen.every(prior => (distanceIndex[candidate][prior] ?? -1) >= minimumDistance)) {
          chosen.push(candidate);
        }
        if (chosen.length === required) return chosen;
      }
    }
  }
  return null;
}

// Mirrors HiddenBossAltarDomainLogic:PlaceAltar: after the role shuffle one EVENT role (any EVENT node in
// authored order, including fixed ones) becomes the run's single ALTAR; topology and node count stay.
function placeAltar(graph, nodeLayout, layoutSeed) {
  const candidates = [];
  for (const id of graph.nodeOrder) {
    if (nodeLayout[id].nodeType === "ALTAR") return id;
    if (nodeLayout[id].nodeType === "EVENT") candidates.push(id);
  }
  if (candidates.length === 0) return "";
  const id = candidates[hashV1(layoutSeed, "ALTAR_ROLE") % candidates.length];
  nodeLayout[id].nodeType = "ALTAR";
  return id;
}

function foldsToRandom(node) {
  const role = node.nodeType;
  return role === "MONSTER" || role === "ELITE" || role === "EVENT"
    || (role === "FARMING" && node.resourceSiteKind !== "SEALED_CHEST");
}

// Mirrors DungeonExplorationRulesSupportLogic:SelectExplicitLayoutSeats (v5): floor(half) of the fold seats stay
// explicit MONSTER/FARMING/ELITE nodes by largest-remainder quota (ties MONSTER, FARMING, ELITE), seats drawn by
// a seeded shuffle per role; events always fold.
function selectExplicitSeats(graph, nodeLayout, layoutSeed) {
  const order = ["MONSTER", "FARMING", "ELITE"];
  const byKind = { MONSTER: [], FARMING: [], ELITE: [] };
  let total = 0;
  let combat = 0;
  for (const id of graph.nodeOrder) {
    if (!foldsToRandom(nodeLayout[id])) continue;
    total += 1;
    const seats = byKind[nodeLayout[id].nodeType];
    if (seats) { seats.push(id); combat += 1; }
  }
  const explicit = new Set();
  const keep = Math.min(combat, Math.floor(total / 2));
  if (keep <= 0) return explicit;
  const quota = {};
  let assigned = 0;
  const remainders = order.map((kind, index) => {
    const exact = keep * byKind[kind].length;
    quota[kind] = Math.floor(exact / combat);
    assigned += quota[kind];
    return { kind, rest: exact % combat, index };
  });
  remainders.sort((a, b) => (a.rest !== b.rest ? b.rest - a.rest : a.index - b.index));
  for (let index = 0; index < keep - assigned; index += 1) quota[remainders[index].kind] += 1;
  for (const kind of order) {
    const seats = shuffle(byKind[kind], layoutSeed, `EXPLICIT_ROLE:${kind}`);
    seats.slice(0, quota[kind]).forEach(id => explicit.add(id));
  }
  return explicit;
}

// Mirrors DungeonExplorationRulesSupportLogic:ConvertLayoutRandomNodes: after the altar exchange every
// MONSTER/ELITE/EVENT seat and every non-ruins FARMING seat (fixed N20/N59 included) outside the explicit half
// becomes RANDOM and keeps the landed role as randomOrigin; ruins, rest, boss, altar and the chest keep their seats.
function convertRandomNodes(graph, nodeLayout, explicit) {
  for (const id of graph.nodeOrder) {
    const node = nodeLayout[id];
    const role = node.nodeType;
    if (!foldsToRandom(node) || explicit.has(id)) continue;
    node.randomOrigin = { kind: role, encounterId: node.encounterId, resourceSiteKind: node.resourceSiteKind };
    node.nodeType = "RANDOM";
    node.encounterId = "";
    node.resourceSiteKind = "NONE";
  }
}

function buildLayout(graph, identity, seed) {
  // Same domain string as DungeonExplorationRulesSupportLogic:BuildNodeLayoutSeed, read from the pin.
  const layoutSeed = hashV1(seed, `${identity}:DUNGEON:${expected.versions.nodeLayoutVersion}:${expected.versions.nodeLayoutAlgorithmVersion}`);
  const starts = shuffle(graph.startOrder, layoutSeed, "START_ORDER");
  const movable = graph.nodeOrder.filter(id => {
    const role = graph.nodes[id].nodeType;
    return ["MONSTER", "ELITE", "FARMING", "EVENT", "PORT", "TREASURE"].includes(role)
      && graph.nodes[id].hiddenBossAnchor !== true && id !== "N59";
  });
  const portBundles = movable.filter(id => graph.nodes[id].nodeType === "PORT")
    .map(id => ({ nodeType: "PORT", encounterId: "E_PORT", resourceSiteKind: "NONE", restDistance: 1 }));
  const otherBundles = movable.filter(id => graph.nodes[id].nodeType !== "PORT")
    .map(id => ({ ...graph.nodes[id] }));
  const portIds = choosePorts(graph, movable, portBundles.length, layoutSeed);
  if (portIds === null) return null;
  const portSet = new Set(portIds);
  const remaining = movable.filter(id => !portSet.has(id));
  const shuffledBundles = shuffle(otherBundles, layoutSeed, "ROLE_BUNDLES");
  const nodeLayout = Object.fromEntries(graph.nodeOrder.map(id => [id, { ...graph.nodes[id] }]));
  portIds.forEach((id, index) => Object.assign(nodeLayout[id], portBundles[index % portBundles.length]));
  remaining.forEach((id, index) => Object.assign(nodeLayout[id], shuffledBundles[index]));
  const altarNodeId = placeAltar(graph, nodeLayout, layoutSeed);
  const explicit = selectExplicitSeats(graph, nodeLayout, layoutSeed);
  convertRandomNodes(graph, nodeLayout, explicit);
  return { starts, nodeLayout, altarNodeId, explicit: [...explicit].sort() };
}

const graphIdMap = {
  39: "GRAPH_39_LOWER",
  49: "GRAPH_49_INTERMEDIATE",
  59: "GRAPH_59_UPPER"
};

for (const [count, roleCounts] of Object.entries(expected.counts)) {
  const numericCount = Number(count);
  const graph = loadAuthoredGraph(graphIdMap[numericCount]);
  assertThat(validateGraph(graph), `GRAPH_VALID_${count}`);
  const layoutA = buildLayout(graph, "run-A", 12345);
  const layoutB = buildLayout(graph, "run-A", 12345);
  const layoutC = buildLayout(graph, "run-B", 12345);
  assertThat(layoutA !== null, `LAYOUT_GENERATED_${count}`);
  assertThat(JSON.stringify(layoutA) === JSON.stringify(layoutB), `DETERMINISTIC_${count}`);
  assertThat(JSON.stringify(layoutA) !== JSON.stringify(layoutC), `IDENTITY_VARIATION_${count}`);
  const actual = {};
  Object.values(layoutA.nodeLayout).forEach(node => { actual[node.nodeType] = (actual[node.nodeType] || 0) + 1; });
  assertThat(Object.keys(roleCounts).every(role => actual[role] === roleCounts[role])
    && Object.keys(actual).every(role => roleCounts[role] === actual[role]), `ROLE_COUNTS_${count}`);
  // N20 is excluded from the role shuffle; the altar exchange may still pick it, otherwise it folds to RANDOM.
  // v5 may also keep it as one of the explicit monster/ore seats.
  assertThat(["RANDOM", "ALTAR", "MONSTER", "ELITE", "FARMING"].includes(layoutA.nodeLayout.N20.nodeType), `FIXED_N20_${count}`);
  // Explicit seats carry no draw origin; the fold seats' origins keep every role's run-wide count.
  assertThat(Object.values(layoutA.nodeLayout).every(node => node.nodeType === "RANDOM" || !node.randomOrigin), `EXPLICIT_NO_ORIGIN_${count}`);
  const randomSeats = Object.values(layoutA.nodeLayout).filter(node => node.nodeType === "RANDOM").length;
  const foldTotal = randomSeats + (layoutA.explicit || []).length;
  assertThat((layoutA.explicit || []).length === Math.floor(foldTotal / 2), `EXPLICIT_HALF_${count}`);
  assertThat(Object.values(layoutA.nodeLayout).every(node => node.nodeType !== "RANDOM"
    || (node.encounterId === "" && node.randomOrigin && node.randomOrigin.encounterId !== "")), `RANDOM_ORIGIN_${count}`);
  assertThat(layoutA.altarNodeId !== "" && actual.ALTAR === 1, `SINGLE_ALTAR_${count}`);
  assertThat(layoutA.nodeLayout.N21.nodeType === "BOSS", `FIXED_N21_${count}`);
  if (numericCount >= 59) assertThat((layoutA.nodeLayout.N59.nodeType === "RANDOM"
    && layoutA.nodeLayout.N59.randomOrigin.kind === "FARMING") || layoutA.nodeLayout.N59.nodeType === "FARMING", "FIXED_N59_59");
  const restIds = Object.entries(layoutA.nodeLayout).filter(([, node]) => node.nodeType === "PORT").map(([id]) => id);
  const portDistances = restIds.map(source => distances(graph, source));
  for (let i = 0; i < portDistances.length; i += 1) {
    for (let j = i + 1; j < restIds.length; j += 1) {
      assertThat((portDistances[i][restIds[j]] ?? -1) >= expected.minimumPortDistance,
        `REST_DISTANCE_${count}_${i}_${j}`);
    }
  }
}

const base = loadAuthoredGraph("GRAPH_39_LOWER");
const foreign = JSON.parse(JSON.stringify(base));
foreign.adjacency.N01.push("FOREIGN");
assertThat(!validateGraph(foreign), "MALFORMED_FOREIGN_NEIGHBOR");
const asymmetric = JSON.parse(JSON.stringify(base));
asymmetric.adjacency.N02 = asymmetric.adjacency.N02.slice(1);
assertThat(!validateGraph(asymmetric), "MALFORMED_ASYMMETRIC_EDGE");
const missing = JSON.parse(JSON.stringify(base));
delete missing.adjacency.N01;
assertThat(!validateGraph(missing), "MALFORMED_MISSING_ADJACENCY");
assertThat(choosePorts(base, [], 0, 1).length === 0, "ZERO_PORT_GRAPH");

console.log(JSON.stringify({ ok: failures.length === 0, expected, assertions: {
  graphCounts: Object.keys(expected.counts).length,
  malformedGraphProbes: 3,
  zeroPortProbe: true,
  deterministicIdentityProbe: true
}, failures }, null, 2));
if (failures.length > 0) process.exit(1);
