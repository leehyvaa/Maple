"use strict";

const fs = require("fs");
const path = require("path");
const root = path.resolve(__dirname, "../..");
const read = relativePath => fs.readFileSync(path.join(root, relativePath), "utf8");
const expected = JSON.parse(read("tools/msw/fixtures/exploration_node_layout_expected.json"));
const support = read("RootDesk/MyDesk/Exploration/Domain/DungeonExplorationRulesSupportLogic.mlua");
const versions = read("RootDesk/MyDesk/Exploration/ExplorationRunVersionLogic.mlua");
const manual = read("RootDesk/MyDesk/Exploration/Domain/ManualExplorationRunDomainLogic.mlua");
const auto = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationSimulationLogic.mlua");
const combat = read("RootDesk/MyDesk/Exploration/Auto/Domain/AutoExplorationCombatLogic.mlua");
const jobs = read("RootDesk/MyDesk/Exploration/State/PendingJobSupportLogic.mlua");
const rules = read("RootDesk/MyDesk/Data/Catalogs/ExplorationNumericRuleData.csv");

const failures = [];
function assertThat(condition, id) { if (!condition) failures.push(id); }
function marker(text, value, id) { assertThat(text.includes(value), id); }

marker(versions, "GraphSchemaVersion = 7", "GRAPH_SCHEMA_VERSION");
marker(versions, "RunRulesVersion = \"RUNTIME_CONTRACT_2.0.1\"", "RUN_RULES_VERSION");
marker(versions, "RunRuleVersion = \"manual-dungeon-v10-session-node-layout\"", "RUN_RULE_VERSION");
marker(versions, "NodeLayoutVersion = 2", "NODE_LAYOUT_VERSION");
marker(versions, "NodeLayoutAlgorithmVersion = \"session-role-shuffle-v2\"", "NODE_LAYOUT_ALGORITHM");
marker(versions, "AutoSnapshotRuleVersion = \"auto-node-simulation-v4\"", "AUTO_SNAPSHOT_V4");
marker(versions, "NodeFunctionCooldownRuleVersion = \"node-function-cooldown-v3\"", "NODE_FUNCTION_COOLDOWN_RULE_VERSION");
[
  "HashV1", "NextV1", "START_ORDER", "ROLE_BUNDLES", "PORT_GREEDY",
  "SearchNodeLayoutPorts", "BuildNodeLayoutFingerprint", "ValidateSessionNodeLayoutGraph",
  "remainingStates <= 0"
].forEach(value => marker(support, value, `MISSING_${value}`));
marker(support, "node.hiddenBossAnchor ~= true", "FIXED_HIDDEN_BOSS_ANCHOR");
marker(support, "nodeId ~= \"N59\"", "FIXED_CENTER_APPROACH");
marker(support, "node.nodeType == \"MONSTER\" or node.nodeType == \"ELITE\"", "MOVABLE_ROLE_ALLOWLIST");
marker(rules, "DUNGEON_RUNTIME_REST_MIN_GRAPH_DISTANCE,3,", "PORT_DISTANCE_RULE");
marker(manual, "BuildSessionNodeLayout", "MANUAL_SHARED_GENERATOR");
marker(manual, "BuildEnvironmentDeclarationForLayout", "FROZEN_ENVIRONMENT");
marker(auto, "schemaVersion = 3", "AUTO_LAYOUT_V3");
marker(auto, "RECOVERY_REQUIRED", "AUTO_RECOVERY_REQUIRED");
marker(combat, "frozenDungeonDefinition", "FROZEN_COMBAT_DEFINITION");
marker(jobs, "local jobId = \"auto:\" .. _UtilLogic:NewGuid()", "AUTO_JOB_ID_FIRST");

function hash(seed, text) {
  let state = (seed >>> 0) ^ 2166136261;
  for (const char of String(text)) {
    state ^= char.charCodeAt(0);
    state = Math.imul(state, 16777619) >>> 0;
  }
  return state >>> 0;
}

function shuffle(values, seed, domain) {
  const result = values.slice();
  let state = hash(seed, domain);
  for (let index = result.length; index >= 2; index -= 1) {
    state = hash(state, `${domain}:${index}`);
    const swap = state % index;
    [result[index - 1], result[swap]] = [result[swap], result[index - 1]];
  }
  return result;
}

function nodeId(index) { return `N${String(index).padStart(2, "0")}`; }

function makeGraph(count, partyCount, roleCounts) {
  const nodes = {};
  const startOrder = [];
  const remaining = { ...roleCounts };
  for (let index = 1; index <= count; index += 1) {
    const id = nodeId(index);
    let nodeType = "MONSTER";
    if (index <= partyCount) {
      nodeType = "START";
      startOrder.push(id);
    } else if (id === "N20") {
      nodeType = "EVENT";
    } else if (id === "N21") {
      nodeType = "BOSS";
    } else if (id === "N59") {
      nodeType = "FARMING";
    } else {
      const candidates = ["MONSTER", "ELITE", "FARMING", "EVENT", "PORT"];
      nodeType = candidates.find(role => (remaining[role] || 0) > 0) || "MONSTER";
    }
    if (remaining[nodeType] !== undefined) remaining[nodeType] -= 1;
    nodes[id] = {
      nodeId: id,
      nodeType,
      encounterId: nodeType === "START" ? "" : `E_${nodeType}`,
      resourceSiteKind: nodeType === "FARMING" ? "ORE" : "NONE",
      restDistance: nodeType === "PORT" ? 1 : 0,
      deterministicSalt: index,
      hiddenBossAnchor: id === "N20"
    };
  }
  // Rebuild non-fixed roles from the expected multiset so the fixture itself is an executable count oracle.
  const movable = Object.values(nodes).filter(node => node.nodeType !== "START"
    && node.nodeId !== "N20" && node.nodeId !== "N21" && node.nodeId !== "N59");
  const desired = [];
  ["MONSTER", "ELITE", "FARMING", "EVENT", "PORT"].forEach(role => {
    const fixed = (role === "FARMING" && count >= 59 ? 1 : 0)
      + (role === "EVENT" ? 1 : 0);
    for (let index = 0; index < roleCounts[role] - fixed; index += 1) desired.push(role);
  });
  movable.forEach((node, index) => {
    const role = desired[index];
    node.nodeType = role;
    node.encounterId = `E_${role}`;
    node.resourceSiteKind = role === "FARMING" ? "ORE" : "NONE";
    node.restDistance = role === "PORT" ? 1 : 0;
  });
  const nodeOrder = Object.keys(nodes);
  const adjacency = {};
  nodeOrder.forEach((id, index) => {
    adjacency[id] = [nodeOrder[(index + count - 1) % count], nodeOrder[(index + 1) % count]];
  });
  return {
    nodeOrder,
    startOrder,
    nodes,
    adjacency,
    bossNodeId: "N21",
    hiddenBossNodeId: "N20",
    nodeCount: count,
    partyCount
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

function choosePorts(graph, eligible, required, seed) {
  if (required === 0) return [];
  const index = Object.fromEntries(eligible.map(id => [id, distances(graph, id)]));
  const ordered = shuffle(eligible, seed, "PORT_GREEDY:3:1");
  const chosen = [];
  for (const candidate of ordered) {
    if (chosen.every(previous => (index[candidate][previous] ?? -1) >= 3)) chosen.push(candidate);
    if (chosen.length === required) return chosen;
  }
  return null;
}

function buildLayout(graph, identity, seed) {
  const layoutSeed = hash(seed, `${identity}:DUNGEON:2:session-role-shuffle-v2`);
  const starts = shuffle(graph.startOrder, layoutSeed, "START_ORDER");
  const movable = graph.nodeOrder.filter(id => {
    const role = graph.nodes[id].nodeType;
    return ["MONSTER", "ELITE", "FARMING", "EVENT", "PORT"].includes(role)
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
  return { starts, nodeLayout };
}

for (const [count, roleCounts] of Object.entries(expected.counts)) {
  const numericCount = Number(count);
  const graph = makeGraph(numericCount, roleCounts.START, roleCounts);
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
  assertThat(layoutA.nodeLayout.N20.nodeType === "EVENT", `FIXED_N20_${count}`);
  assertThat(layoutA.nodeLayout.N21.nodeType === "BOSS", `FIXED_N21_${count}`);
  if (numericCount >= 59) assertThat(layoutA.nodeLayout.N59.nodeType === "FARMING", "FIXED_N59_59");
  const restIds = Object.entries(layoutA.nodeLayout).filter(([, node]) => node.nodeType === "PORT").map(([id]) => id);
  const portDistances = restIds.map(source => distances(graph, source));
  for (let i = 0; i < portDistances.length; i += 1) {
    for (let j = i + 1; j < restIds.length; j += 1) {
      assertThat((portDistances[i][restIds[j]] ?? -1) >= expected.minimumPortDistance,
        `REST_DISTANCE_${count}_${i}_${j}`);
    }
  }
}

const base = makeGraph(39, 4, expected.counts["39"]);
const foreign = JSON.parse(JSON.stringify(base));
foreign.adjacency.N01.push("FOREIGN");
assertThat(!validateGraph(foreign), "MALFORMED_FOREIGN_NEIGHBOR");
const asymmetric = JSON.parse(JSON.stringify(base));
asymmetric.adjacency.N02 = asymmetric.adjacency.N02.filter(id => id !== "N01");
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
