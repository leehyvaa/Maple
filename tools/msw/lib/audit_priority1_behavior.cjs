"use strict";

const fs = require("node:fs");
const path = require("node:path");

function parseCsv(file) {
  const lines = fs.readFileSync(file, "utf8").replace(/^\uFEFF/, "").trim().split(/\r?\n/);
  const headers = lines.shift().split(",");
  return lines.filter(Boolean).map((line) => {
    const values = line.split(",");
    return Object.fromEntries(headers.map((header, index) => [header, values[index] || ""]));
  });
}

function hash(text) {
  let value = 2166136261;
  for (const char of text) {
    value ^= char.charCodeAt(0);
    value = Math.imul(value, 16777619) >>> 0;
  }
  return value;
}

class StableMinHeap {
  constructor() { this.items = []; this.sequence = 0; }
  push(nodeId, distance) {
    const entry = { nodeId, distance, sequence: this.sequence++ };
    this.items.push(entry);
    let index = this.items.length - 1;
    while (index > 0) {
      const parent = Math.floor((index - 1) / 2);
      if (this.compare(this.items[parent], entry) <= 0) break;
      this.items[index] = this.items[parent];
      index = parent;
    }
    this.items[index] = entry;
  }
  pop() {
    const root = this.items[0];
    const tail = this.items.pop();
    if (this.items.length > 0) {
      let index = 0;
      while (true) {
        const left = index * 2 + 1;
        if (left >= this.items.length) break;
        const right = left + 1;
        let child = left;
        if (right < this.items.length && this.compare(this.items[right], this.items[left]) < 0) child = right;
        if (this.compare(tail, this.items[child]) <= 0) break;
        this.items[index] = this.items[child];
        index = child;
      }
      this.items[index] = tail;
    }
    return root;
  }
  compare(left, right) {
    return left.distance - right.distance
      || left.nodeId.localeCompare(right.nodeId)
      || left.sequence - right.sequence;
  }
  get empty() { return this.items.length === 0; }
}

function buildRoute(previous, startId, targetId, nodeCount) {
  if (startId === targetId) return [startId];
  const route = [];
  let cursor = targetId;
  let guard = 0;
  while (cursor && cursor !== startId && guard <= nodeCount) {
    route.unshift(cursor);
    cursor = previous[cursor];
    guard += 1;
  }
  if (cursor !== startId) return [];
  route.unshift(startId);
  return route;
}

function search(graph, startId, targetId, useHeap) {
  const distance = { [startId]: 0 };
  const first = { [startId]: startId };
  const previous = {};
  const visited = new Set();
  const heap = new StableMinHeap();
  heap.push(startId, 0);
  for (let iteration = 0; iteration <= graph.nodes.length * graph.nodes.length; iteration += 1) {
    let current = "";
    let best = Number.POSITIVE_INFINITY;
    if (useHeap) {
      while (!heap.empty) {
        const entry = heap.pop();
        if (!visited.has(entry.nodeId) && distance[entry.nodeId] === entry.distance) {
          current = entry.nodeId;
          best = entry.distance;
          break;
        }
      }
    } else {
      for (const [nodeId, value] of Object.entries(distance)) {
        if (!visited.has(nodeId) && (value < best || (value === best && (current === "" || nodeId < current)))) {
          current = nodeId;
          best = value;
        }
      }
    }
    if (current === "" || current === targetId) break;
    visited.add(current);
    for (const edge of graph.neighbors.get(current) || []) {
      if (graph.closed.has(edge.edgeId)) continue;
      const candidate = best + edge.cost + graph.risk.get(edge.nodeId);
      const candidateFirst = current === startId ? edge.nodeId : first[current];
      if (distance[edge.nodeId] == null || candidate < distance[edge.nodeId]
          || (candidate === distance[edge.nodeId] && candidateFirst < (first[edge.nodeId] || "~"))) {
        distance[edge.nodeId] = candidate;
        first[edge.nodeId] = candidateFirst;
        previous[edge.nodeId] = current;
        if (useHeap) heap.push(edge.nodeId, candidate);
      }
    }
  }
  return {
    distance: distance[targetId],
    first: first[targetId],
    route: buildRoute(previous, startId, targetId, graph.nodes.length),
  };
}

function makeGraph(nodes, edges, seed) {
  const nodeSet = new Set(nodes);
  const neighbors = new Map(nodes.map((nodeId) => [nodeId, []]));
  const closed = new Set();
  for (const edge of edges) {
    if (!nodeSet.has(edge.fromNodeId) || !nodeSet.has(edge.toNodeId)) continue;
    const cost = Number(edge.cost) * 10;
    neighbors.get(edge.fromNodeId).push({ nodeId: edge.toNodeId, edgeId: edge.edgeId, cost });
    neighbors.get(edge.toNodeId).push({ nodeId: edge.fromNodeId, edgeId: edge.edgeId, cost });
    if (edge.closeable === "true" && seed > 0 && hash(`${seed}:${edge.edgeId}`) % 7 === 0) closed.add(edge.edgeId);
  }
  for (const values of neighbors.values()) values.sort((left, right) => left.nodeId.localeCompare(right.nodeId));
  const risk = new Map(nodes.map((nodeId) => [nodeId, seed > 0 ? hash(`${nodeId}:${seed}`) % 23 : 0]));
  return { nodes, neighbors, closed, risk };
}

function compareGraph(graph, label, failures) {
  let cases = 0;
  for (const startId of graph.nodes) {
    for (const targetId of graph.nodes) {
      const legacy = search(graph, startId, targetId, false);
      const priorityQueue = search(graph, startId, targetId, true);
      cases += 1;
      if (legacy.distance !== priorityQueue.distance || legacy.first !== priorityQueue.first
          || JSON.stringify(legacy.route) !== JSON.stringify(priorityQueue.route)) {
        failures.push(`${label}:${startId}->${targetId}`);
      }
    }
  }
  return cases;
}

function compareSelected(graph, label, pairs, failures) {
  for (const [startId, targetId] of pairs) {
    const legacy = search(graph, startId, targetId, false);
    const priorityQueue = search(graph, startId, targetId, true);
    if (legacy.distance !== priorityQueue.distance || legacy.first !== priorityQueue.first
        || JSON.stringify(legacy.route) !== JSON.stringify(priorityQueue.route)) {
      failures.push(`${label}:${startId}->${targetId}`);
    }
  }
  return pairs.length;
}

function runPriority1BehaviorAudit(root) {
  const data = path.join(root, "RootDesk", "MyDesk", "Data", "Catalogs");
  const graphRows = parseCsv(path.join(data, "DungeonGraphData.csv")).filter((row) => row.enabled === "true");
  const nodeRows = parseCsv(path.join(data, "DungeonGraphNodeData.csv")).filter((row) => row.enabled === "true");
  const edgeRows = parseCsv(path.join(data, "DungeonEdgeData.csv"));
  const failures = [];
  let cases = 0;
  const seeds = [0, 1, 2, 3, 5, 8, 13, 21, 34];
  for (const graphRow of graphRows) {
    const nodes = nodeRows.filter((row) => row.graphId === graphRow.graphId).map((row) => row.nodeId).sort();
    for (const seed of seeds) {
      cases += compareGraph(makeGraph(nodes, edgeRows, seed), `${graphRow.graphId}:seed=${seed}`, failures);
    }
  }

  const syntheticNodes = Array.from({ length: 256 }, (_, index) => `S${String(index + 1).padStart(3, "0")}`);
  const syntheticEdges = [];
  for (let index = 0; index < syntheticNodes.length - 1; index += 1) {
    syntheticEdges.push({ edgeId: `CHAIN_${index}`, fromNodeId: syntheticNodes[index], toNodeId: syntheticNodes[index + 1], cost: "1", closeable: "false" });
    if (index + 8 < syntheticNodes.length) {
      syntheticEdges.push({ edgeId: `SKIP_${index}`, fromNodeId: syntheticNodes[index], toNodeId: syntheticNodes[index + 8], cost: "8", closeable: "false" });
    }
  }
  const syntheticPairs = [];
  for (let index = 0; index < 64; index += 1) {
    syntheticPairs.push([
      syntheticNodes[index],
      syntheticNodes[syntheticNodes.length - 1 - index],
    ]);
  }
  cases += compareSelected(makeGraph(syntheticNodes, syntheticEdges, 55),
    "SYNTHETIC_256", syntheticPairs, failures);
  return { ok: failures.length === 0, graphCount: graphRows.length, seedCount: seeds.length, cases, failures };
}

module.exports = { runPriority1BehaviorAudit };

if (require.main === module) {
  const root = path.resolve(__dirname, "..", "..", "..");
  const result = runPriority1BehaviorAudit(root);
  console.log(JSON.stringify(result, null, 2));
  process.exitCode = result.ok ? 0 : 1;
}
