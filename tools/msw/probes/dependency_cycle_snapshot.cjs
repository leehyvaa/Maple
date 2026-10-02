"use strict";

// Writes or prints the dependency-cycle ratchet fixtures (plan 2026-09-27 P0).
//   node tools/msw/probes/dependency_cycle_snapshot.cjs            -> print summary only
//   node tools/msw/probes/dependency_cycle_snapshot.cjs --write    -> refresh current state in both fixtures
//   node tools/msw/probes/dependency_cycle_snapshot.cjs --write-cycles-only -> tighten cycles without accepting storage changes
// The immutable P0 ceilings (`p0` blocks) are copied forward unchanged; only `current` moves.
// Tightening is expected after every phase; loosening above P0 is rejected by the ratchet tests.

const fs = require("node:fs");
const path = require("node:path");
const graph = require("../lib/dependency_graph.cjs");
const { loadClassRoles, roleOf } = require("../lib/audit_roles.cjs");

const root = path.resolve(__dirname, "..", "..", "..");
const cycleFixture = path.join(root, "tools/msw/fixtures/dependency_cycle_baseline.json");
const storageFixture = path.join(root, "tools/msw/fixtures/data_storage_call_sites.json");
const REGION_ANCHORS = [
  ["S1", "UIScreenCoordinatorLogic"], ["S2", "DungeonExplorationRulesLogic"], ["S3", "PlayerSaveCoordinatorComponent"],
  ["S4", "GameRequestBridgeComponent"], ["S5", "MagicEngravingUILogic"], ["S6", "UIPagination"],
];

function readJson(file) { return fs.existsSync(file) ? JSON.parse(fs.readFileSync(file, "utf8")) : null; }

function cycleState() {
  const classes = graph.loadClasses(root);
  const adjacency = graph.adjacencyOf(classes);
  const components = graph.stronglyConnected(adjacency);
  const registry = loadClassRoles();
  const previous = readJson(cycleFixture);
  const regions = [];
  for (const component of components) {
    const anchor = REGION_ANCHORS.find(([, name]) => component.includes(name));
    const priorRegion = previous?.p0?.regions?.find(region => component.some(name => region.members.includes(name)));
    const id = anchor?.[0] || priorRegion?.id || `NEW:${component[0]}`;
    regions.push({ id, size: component.length, internalEdges: graph.internalEdges(component, adjacency).length,
      members: component.map(name => ({ name, role: roleOf(name, registry) })) });
  }
  return { classes: classes.size, edges: [...adjacency.values()].reduce((sum, deps) => sum + deps.size, 0),
    scc: regions.length, sccClasses: regions.reduce((sum, region) => sum + region.size, 0),
    internalEdges: regions.reduce((sum, region) => sum + region.internalEdges, 0),
    mutual: graph.mutualPairs(adjacency), regions };
}

function storageState() {
  const sites = graph.dataStorageSites(root);
  const byApi = {};
  for (const site of sites) byApi[site.api] = (byApi[site.api] || 0) + 1;
  return { total: sites.length, byApi: Object.fromEntries(Object.entries(byApi).sort()), sites };
}

const cycles = cycleState();
const storage = storageState();
if (process.argv.includes("--write") || process.argv.includes("--write-cycles-only")) {
  const previousCycle = readJson(cycleFixture);
  const previousStorage = readJson(storageFixture);
  const p0Cycle = previousCycle?.p0 || { measuredAt: new Date().toISOString().slice(0, 10), scc: cycles.scc,
    sccClasses: cycles.sccClasses, internalEdges: cycles.internalEdges, mutual: cycles.mutual.length,
    regions: cycles.regions.map(region => ({ id: region.id, size: region.size, internalEdges: region.internalEdges,
      members: region.members.map(member => member.name) })) };
  fs.writeFileSync(cycleFixture, JSON.stringify({ schemaVersion: 1,
    plan: "Docs/plan/DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md",
    note: "Strong class graph of audit_release.cjs. current must equal the live graph; p0 is the immutable ceiling.",
    p0: p0Cycle, current: cycles }, null, 1) + "\n");
  const p0Storage = previousStorage?.p0 || { measuredAt: new Date().toISOString().slice(0, 10), total: storage.total, byApi: storage.byApi };
  if (!process.argv.includes("--write-cycles-only")) fs.writeFileSync(storageFixture, JSON.stringify({ schemaVersion: 1,
    plan: "Docs/plan/DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md section 4.3-1",
    note: "Native DataStorage request sites. current must equal the live inventory (moves are reviewed as a diff); per-API totals may never exceed p0.",
    p0: p0Storage, current: storage }, null, 1) + "\n");
}
console.log(JSON.stringify({ scc: cycles.regions.map(r => `${r.id}:${r.size}/${r.internalEdges}`), mutual: cycles.mutual.length,
  classes: cycles.classes, edges: cycles.edges, dataStorageSites: storage.total, byApi: storage.byApi }));
