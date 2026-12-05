"use strict";
// Merged-dungeon ring graph GRAPH_73_MERGED (2026-10-24). Re-running is idempotent: it drops the M-prefixed
// rows it owns and writes them again, leaving the classic N01~N59 graphs untouched.
//   rings (graph units): boss M09 at the centre, A r120 x6 and B r230 x12 (INNER), C r340 x14 (GATE, the
//   mid-boss ring, read as OUTER content), D r450 x16 and E r560 x24 (OUTER; E holds the 8 starts).
//   Authored role counts only matter in total: BuildMergedSessionNodeLayout reseats the two mid-bosses on an
//   opposite pair of ring C and the two chests on opposite sides (one INNER, one OUTER), then shuffles the rest.
// Usage: node tools/msw/builders/build_merged_dungeon_graph.cjs [--check]
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "../../..");
const dir = path.join(root, "RootDesk", "MyDesk", "Data", "Catalogs");
const GRAPH_ID = "GRAPH_73_MERGED";
const BOSS_ID = "M09";
const check = process.argv.includes("--check");

function readCsv(name) {
  const file = path.join(dir, name + ".csv");
  const raw = fs.readFileSync(file);
  const bom = raw[0] === 0xef && raw[1] === 0xbb && raw[2] === 0xbf;
  const text = raw.toString("utf8").replace(/^﻿/, "");
  const eol = text.includes("\r\n") ? "\r\n" : "\n";
  const lines = text.split(/\r?\n/).filter((line) => line !== "");
  for (const line of lines) if (line.includes("\"")) throw new Error(`${name}: quoted cells are not supported`);
  return { file, bom, eol, header: lines[0].split(","), rows: lines.slice(1).map((line) => line.split(",")) };
}

function writeCsv(table, header, rows) {
  const body = [header.join(",")].concat(rows.map((row) => row.join(","))).join(table.eol) + table.eol;
  const next = Buffer.concat([table.bom ? Buffer.from([0xef, 0xbb, 0xbf]) : Buffer.alloc(0), Buffer.from(body, "utf8")]);
  const changed = !fs.readFileSync(table.file).equals(next);
  if (changed && check) throw new Error(`${path.basename(table.file)} is stale; run without --check`);
  if (changed) fs.writeFileSync(table.file, next);
  return changed;
}

function ensureColumn(table, column) {
  // Appends an empty column to every existing row; classic rows keep their meaning with an empty value.
  if (table.header.includes(column)) return;
  table.header.push(column);
  for (const row of table.rows) row.push("");
}

const pad = (value) => String(value).padStart(2, "0");
const rad = (deg) => (deg * Math.PI) / 180;
const nodes = [];
function addNode(nodeType, angle, radius, band, extra) {
  const id = "M" + pad(nodes.length + 1);
  nodes.push(Object.assign({ id, nodeType, angle, radius, band,
    x: Math.round(radius * Math.cos(rad(angle))), y: Math.round(radius * Math.sin(rad(angle))) }, extra || {}));
  return id;
}

// Starts first so startSlot / GraphNodeData.startOrder follow the classic N01~N08 compass order.
const START_ANGLES = [90, 0, 270, 180, 45, 225, 315, 135];
START_ANGLES.forEach((angle) => addNode("START", angle, 560, "OUTER"));
addNode("BOSS", 0, 0, "INNER");
const RING = {
  A: { radius: 120, count: 6, offset: 30, band: "INNER",
    roles: ["MONSTER", "ELITE", "FARMING", "EVENT", "MONSTER", "PORT"] },
  B: { radius: 230, count: 12, offset: 0, band: "INNER",
    roles: ["TREASURE", "MONSTER", "ELITE", "FARMING", "PORT", "MONSTER", "ANCHOR", "FARMING", "ELITE", "MONSTER",
      "PORT", "EVENT"] },
  C: { radius: 340, count: 14, offset: 360 / 28, band: "GATE",
    roles: ["MID_BOSS", "MONSTER", "FARMING", "PORT", "EVENT", "ELITE", "MONSTER", "MID_BOSS", "MONSTER", "FARMING",
      "PORT", "EVENT", "ELITE", "MONSTER"] },
  D: { radius: 450, count: 16, offset: 11.25, band: "OUTER",
    roles: ["MONSTER", "PORT", "SEALED", "ELITE", "MONSTER", "EVENT", "FARMING", "PORT", "MONSTER", "ELITE", "TREASURE",
      "MONSTER", "FARMING", "PORT", "EVENT", "MONSTER"] },
};
const ringIds = {};
for (const [key, ring] of Object.entries(RING)) {
  if (ring.roles.length !== ring.count) throw new Error(`ring ${key} role count`);
  ringIds[key] = ring.roles.map((role, index) => {
    const angle = ring.offset + (360 / ring.count) * index;
    if (role === "ANCHOR") return addNode("EVENT", angle, ring.radius, ring.band, { anchor: true });
    if (role === "SEALED") return addNode("FARMING", angle, ring.radius, ring.band, { site: "SEALED_CHEST" });
    return addNode(role, angle, ring.radius, ring.band);
  });
}
const E_ROLES = ["MONSTER", "FARMING", "PORT", "EVENT", "MONSTER", "ELITE", "FARMING", "PORT", "MONSTER", "EVENT", "EVENT",
  "PORT", "ELITE", "PORT", "MONSTER", "FARMING"];
const leafAngles = [];
for (let k = 0; k < 24; k += 1) if ((k * 15) % 45 !== 0) leafAngles.push(k * 15);
if (leafAngles.length !== E_ROLES.length) throw new Error("ring E role count");
ringIds.E = leafAngles.map((angle, index) => addNode(E_ROLES[index], angle, 560, "OUTER"));
const startIds = nodes.filter((node) => node.nodeType === "START").map((node) => node.id);

const EXPECTED = { START: 8, BOSS: 1, MID_BOSS: 2, TREASURE: 2, PORT: 12, MONSTER: 18, ELITE: 9, FARMING: 11, EVENT: 10 };
const counts = {};
for (const node of nodes) counts[node.nodeType] = (counts[node.nodeType] || 0) + 1;
for (const [type, count] of Object.entries(EXPECTED)) {
  if (counts[type] !== count) throw new Error(`role ${type}: ${counts[type]} != ${count}`);
}
if (nodes.length !== 73) throw new Error(`node count ${nodes.length}`);

const byId = Object.fromEntries(nodes.map((node) => [node.id, node]));
const gap = (a, b) => { const d = Math.abs(((a - b) % 360 + 360) % 360); return Math.min(d, 360 - d); };
function nearest(fromId, candidates) {
  let best = null;
  for (const id of candidates) {
    const d = gap(byId[fromId].angle, byId[id].angle);
    if (best === null || d < best.d - 1e-9) best = { id, d };
  }
  return best.id;
}
const edges = [];
const pairs = new Set();
function link(a, b) {
  const key = a < b ? a + ":" + b : b + ":" + a;
  if (a === b || pairs.has(key)) throw new Error(`duplicate edge ${key}`);
  pairs.add(key);
  edges.push([a, b]);
}
const cycle = (ids) => ids.forEach((id, index) => link(id, ids[(index + 1) % ids.length]));
ringIds.A.forEach((id) => link(BOSS_ID, id));
ringIds.A.forEach((id) => link(id, nearest(id, ringIds.B)));
cycle(ringIds.B);
ringIds.C.forEach((id, index) => { if (index % 2 === 0) link(id, nearest(id, ringIds.B)); });
cycle(ringIds.C);
ringIds.D.forEach((id, index) => { if (index % 2 === 0) link(id, nearest(id, ringIds.C)); });
cycle(ringIds.D);
startIds.concat(ringIds.E).forEach((id) => link(id, nearest(id, ringIds.D)));

// Reachability guard: every start reaches the boss.
const adjacency = Object.fromEntries(nodes.map((node) => [node.id, []]));
for (const [a, b] of edges) { adjacency[a].push(b); adjacency[b].push(a); }
const seen = new Set([BOSS_ID]);
const queue = [BOSS_ID];
while (queue.length) for (const next of adjacency[queue.shift()]) if (!seen.has(next)) { seen.add(next); queue.push(next); }
if (seen.size !== nodes.length) throw new Error("graph is not connected");

const ENCOUNTER = { START: "", BOSS: "E_BOSS", MID_BOSS: "E_MID_BOSS", TREASURE: "E_TREASURE", PORT: "E_PORT",
  MONSTER: "E_MONSTER", ELITE: "E_ELITE", FARMING: "E_FARM", EVENT: "E_EVENT" };
let changed = false;

const nodeTable = readCsv("DungeonNodeData");
ensureColumn(nodeTable, "depthBand");
const nodeRows = nodeTable.rows.filter((row) => !/^M\d+$/.test(row[0]));
const classicOrder = nodeRows.length;
const classicStartSlots = nodeRows.filter((row) => row[1] === "START").length;
let startSlot = classicStartSlots;
nodes.forEach((node, index) => {
  const cells = { nodeId: node.id, nodeType: node.nodeType, x: node.x, y: node.y,
    restDistance: node.nodeType === "PORT" ? 1 : 0,
    startSlot: node.nodeType === "START" ? ++startSlot : 0, encounterId: ENCOUNTER[node.nodeType],
    presentationOrder: classicOrder + index + 1, presentationKey: node.id,
    resourceSiteKind: node.nodeType === "FARMING" ? (node.site || "ORE") : "NONE",
    hiddenBossAnchor: node.anchor === true ? "true" : "false", deterministicSalt: 200001 + index,
    depthBand: node.band };
  nodeRows.push(nodeTable.header.map((column) => {
    if (!(column in cells)) throw new Error(`DungeonNodeData column ${column} has no merged value`);
    return String(cells[column]);
  }));
});
changed = writeCsv(nodeTable, nodeTable.header, nodeRows) || changed;

const edgeTable = readCsv("DungeonEdgeData");
const edgeRows = edgeTable.rows.filter((row) => !/^ME\d+$/.test(row[0]));
const classicEdges = edgeRows.length;
edges.forEach(([from, to], index) => {
  edgeRows.push(["ME" + pad(index + 1), from, to, "1", "true", String(classicEdges + index + 1), "MEdge" + pad(index + 1)]);
});
changed = writeCsv(edgeTable, edgeTable.header, edgeRows) || changed;

const graphTable = readCsv("DungeonGraphData");
ensureColumn(graphTable, "layoutKind");
const graphRows = graphTable.rows.filter((row) => row[1] !== GRAPH_ID);
graphRows.push(graphTable.header.map((column) => ({ sortOrder: String(graphRows.length + 1), graphId: GRAPH_ID,
  sizeClass: "MERGED", partyCount: "8", maxPartyCount: "1000", bossNodeId: BOSS_ID, enabled: "true",
  layoutKind: "MERGED_RING" })[column]));
changed = writeCsv(graphTable, graphTable.header, graphRows) || changed;

const memberTable = readCsv("DungeonGraphNodeData");
const memberRows = memberTable.rows.filter((row) => row[1] !== GRAPH_ID);
nodes.forEach((node) => {
  const startOrder = node.nodeType === "START" ? startIds.indexOf(node.id) + 1 : 0;
  memberRows.push([String(memberRows.length + 1), GRAPH_ID, node.id, startOrder > 0 ? "true" : "false",
    String(startOrder), "true"]);
});
changed = writeCsv(memberTable, memberTable.header, memberRows) || changed;

const encounterTable = readCsv("DungeonEncounterData");
const encounterRows = encounterTable.rows.filter((row) => row[0] !== "E_MID_BOSS");
encounterRows.push(["E_MID_BOSS", "MID_BOSS", "-16", "10", "MID_BOSS", "false"]);
changed = writeCsv(encounterTable, encounterTable.header, encounterRows) || changed;

console.log(JSON.stringify({ ok: true, changed, graphId: GRAPH_ID, nodes: nodes.length, edges: edges.length,
  inner: nodes.filter((node) => node.band === "INNER").length, gate: nodes.filter((node) => node.band === "GATE").length,
  outer: nodes.filter((node) => node.band === "OUTER").length }));
