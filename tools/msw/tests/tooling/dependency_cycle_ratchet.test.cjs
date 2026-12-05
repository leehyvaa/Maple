"use strict";

// Dependency-cycle ratchet (plan 2026-09-27 P0 steps 1-2). Both fixtures record the live state as
// `current` and the immutable P0 ceiling as `p0`. The live repository must equal `current`
// exactly: a regression fails, and an improvement also fails until the fixture is tightened in the
// same change (tools/msw/probes/dependency_cycle_snapshot.cjs --write), so the recorded state can
// only move down. Loosening `current` above `p0` fails regardless.

const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const graph = require("../../lib/dependency_graph.cjs");

const root = path.resolve(__dirname, "..", "..", "..", "..");
const cycleFixture = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/fixtures/dependency_cycle_baseline.json"), "utf8"));
const storageFixture = JSON.parse(fs.readFileSync(path.join(root, "tools/msw/fixtures/data_storage_call_sites.json"), "utf8"));
const classes = graph.loadClasses(root);
const adjacency = graph.adjacencyOf(classes);

test("direct and whole-owner dependency graphs remain acyclic", () => {
  const { stripMluaForScan, extractSelfInjectionSupportEdges } = require('../../lib/audit_mlua_extract.cjs');
  const names = new Set(classes.keys());
  const coupling = graph.adjacencyOf(classes);
  const ownerEdges = [];
  for (const [name, entry] of classes) {
    for (const edge of extractSelfInjectionSupportEdges(entry.text, name, names)) {
      ownerEdges.push(edge);
      const [from, to] = edge.split('->');
      coupling.get(from).add(to);
    }
  }
  assert.deepEqual(graph.stronglyConnected(adjacency), [], 'direct class dependency cycle');
  assert.deepEqual(graph.stronglyConnected(coupling), [], 'hidden whole-owner dependency cycle');
  assert.deepEqual(ownerEdges, [], 'pass values or explicit capabilities instead of whole owners');
  for (const name of ['ManualExplorationViewRegistryLogic', 'ExpeditionPresentationViewRegistryLogic',
                      'ManualExplorationMapGraphPresenterLogic']) {
    const source = stripMluaForScan(classes.get(name).text);
    assert.doesNotMatch(source, /\b(?:RegisterView|GetRegisteredView|RegisteredViews)\b/);
  }
});

test("every direct and whole-owner edge obeys the effective role contract", () => {
  const roles = require('../../lib/audit_roles.cjs');
  const { roleAllows } = require('../../lib/audit_release_rules.cjs');
  const { extractSelfInjectionSupportEdges } = require('../../lib/audit_mlua_extract.cjs');
  const declared = roles.loadClassRoles(), contracts = roles.loadSupportContracts();
  const allowed = roles.loadRoleDependencies();
  assert.ok(declared.loaded && contracts.loaded && allowed.loaded);
  const effective = name => roles.effectiveRoleOf(name, declared, contracts);
  const coupling = graph.adjacencyOf(classes), names = new Set(classes.keys());
  for (const [name, entry] of classes) {
    for (const edge of extractSelfInjectionSupportEdges(entry.text, name, names)) {
      const [from, to] = edge.split('->');
      coupling.get(from).add(to);
    }
  }
  const failures = [];
  for (const [from, dependencies] of coupling) {
    for (const to of dependencies) {
      if (!roleAllows(allowed.map, effective(from), effective(to))) {
        failures.push(`${effective(from)}->${effective(to)}:${from}->${to}`);
      }
    }
  }
  assert.deepEqual(failures.sort(), []);
});

test("strong dependency cycles never grow, merge, move, or appear outside a P0 region", () => {
  const components = graph.stronglyConnected(adjacency);
  const failures = [];
  for (const component of components) {
    const region = cycleFixture.p0.regions.find(candidate => component.every(name => candidate.members.includes(name)));
    if (!region) failures.push(`NEW_OR_MERGED_SCC:${component.join("->")}`);
    const recorded = cycleFixture.current.regions.find(candidate =>
      candidate.members.length === component.length && candidate.members.every(member => component.includes(member.name)));
    if (!recorded) failures.push(`SCC_CHANGED_UPDATE_FIXTURE:${component.length}:${component[0]}`);
    else {
      const edges = graph.internalEdges(component, adjacency).length;
      if (edges > recorded.internalEdges) failures.push(`SCC_EDGES_GREW:${recorded.id}:${recorded.internalEdges}->${edges}`);
      if (edges < recorded.internalEdges) failures.push(`SCC_EDGES_SHRANK_TIGHTEN_FIXTURE:${recorded.id}:${recorded.internalEdges}->${edges}`);
    }
  }
  if (components.length !== cycleFixture.current.regions.length) {
    failures.push(`SCC_COUNT:${cycleFixture.current.regions.length}->${components.length}`);
  }
  assert.deepEqual(failures, []);
});

test("mutual dependency pairs are a subset of P0 and equal the recorded current list", () => {
  const live = graph.mutualPairs(adjacency);
  const p0Classes = new Set(cycleFixture.p0.regions.flatMap(region => region.members));
  assert.deepEqual(live.filter(pair => !pair.split("<->").every(name => p0Classes.has(name))), []);
  assert.deepEqual(live, cycleFixture.current.mutual);
});

test("the recorded current cycle state never exceeds the immutable P0 ceiling", () => {
  const { p0, current } = cycleFixture;
  // A P0 region may split into several smaller SCCs (P3 split S1); splitting is progress, so the
  // ceiling is on cycle classes and internal edges. Every piece must still sit inside one P0 region
  // (first test) and each region's pieces together must stay under that region's P0 ceiling (below).
  assert.ok(current.sccClasses <= p0.sccClasses && current.internalEdges <= p0.internalEdges);
  assert.ok(current.mutual.length <= p0.mutual);
  for (const region of current.regions) {
    const ceiling = p0.regions.find(candidate => candidate.id === region.id);
    assert.ok(ceiling, `region ${region.id} missing from p0`);
    assert.ok(region.size <= ceiling.size && region.internalEdges <= ceiling.internalEdges, region.id);
  }
  const perRegion = new Map();
  for (const region of current.regions) {
    const sum = perRegion.get(region.id) || { size: 0, internalEdges: 0 };
    sum.size += region.size; sum.internalEdges += region.internalEdges;
    perRegion.set(region.id, sum);
  }
  for (const [id, sum] of perRegion) {
    const ceiling = p0.regions.find(candidate => candidate.id === id);
    assert.ok(sum.size <= ceiling.size && sum.internalEdges <= ceiling.internalEdges, `${id} pieces exceed P0`);
  }
});

test("DataStorage request sites equal the reviewed inventory and never exceed P0 per API", () => {
  const live = graph.dataStorageSites(root);
  const key = site => `${site.className}:${site.method}:${site.api}:${site.mode}`;
  assert.deepEqual(live.map(key), storageFixture.current.sites.map(key));
  const byApi = {};
  for (const site of live) byApi[site.api] = (byApi[site.api] || 0) + 1;
  for (const [api, count] of Object.entries(byApi)) {
    assert.ok(count <= (storageFixture.p0.byApi[api] || 0), `${api} ${count} > p0 ${storageFixture.p0.byApi[api] || 0}`);
  }
  assert.ok(live.length <= storageFixture.p0.total);
});

test("DataStorage site scanner ignores strings, comments and HttpService calls and records the enclosing method", () => {
  const { dataStorageSites } = graph;
  const temp = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "de-ds-"));
  const desk = path.join(temp, "RootDesk", "MyDesk");
  fs.mkdirSync(desk, { recursive: true });
  fs.writeFileSync(path.join(desk, "Probe.mlua"), [
    "@Logic", "script ProbeLogic extends Logic", "\tmethod void Save(table storage)",
    "\t\t-- storage:SetAndWait(\"x\", \"y\")", "\t\tlocal text = \"storage:GetAndWait(k)\"",
    "\t\tlocal code = storage:BatchSetAndWait(values)", "\t\tlocal page = _HttpService:GetAndWait(url)",
    "\tend", "end", ""].join("\n"));
  try {
    assert.deepEqual(dataStorageSites(temp), [{ className: "ProbeLogic", method: "Save", api: "BatchSetAndWait", mode: "AndWait" }]);
  } finally { fs.rmSync(temp, { recursive: true, force: true }); }
});


test("composition ports fail closed and become augmented edges; sub-ranks flag upward calls", () => {
  const { evaluatePorts, evaluateSubranks } = require("../../lib/audit_ports.cjs");
  const temp = fs.mkdtempSync(path.join(require("node:os").tmpdir(), "de-port-"));
  fs.mkdirSync(path.join(temp, "tools", "msw"), { recursive: true });
  const classes = new Map([
    ["RootLogic", { text: '_ShellLogic:RegisterBackPort("SHOP", function() _ShopUILogic:Back() end)\n-- _ShellLogic:RegisterBackPort("GHOST", nil)' }],
    ["RogueLogic", { text: '_ShellLogic:RegisterBackPort("SHOP", nil)' }],
    ["ShellLogic", { text: "" }], ["ShopUILogic", { text: "" }],
  ]);
  const roleOf = name => (name === "RootLogic" ? "UI_COMPOSITION" : "UI");
  try {
    let result = evaluatePorts({ root: temp, classes, roleOf });
    assert.deepEqual(result.edges, []);
    assert.ok(result.failures.includes("PORT_REGISTRATION_UNLISTED:RootLogic:ShellLogic:SHOP"));
    assert.ok(result.failures.includes("PORT_REGISTRAR_NOT_COMPOSITION:RogueLogic:ShellLogic:SHOP"));
    assert.ok(!result.failures.some(failure => failure.includes("GHOST")));
    fs.writeFileSync(path.join(temp, "tools", "msw", "ui_composition_ports.csv"),
      "service,key,implementation,note\nShellLogic,SHOP,ShopUILogic,back\nShellLogic,STALE,ShopUILogic,unused\n");
    result = evaluatePorts({ root: temp, classes, roleOf });
    assert.deepEqual(result.edges, ["ShellLogic->ShopUILogic"]);
    assert.ok(result.failures.includes("PORT_LIST_STALE:ShellLogic:STALE"));
    assert.ok(!result.failures.some(failure => failure.startsWith("PORT_REGISTRATION_UNLISTED:RootLogic")));
    fs.writeFileSync(path.join(temp, "tools", "msw", "role_subranks.csv"),
      "className,region,rank,note\nTopLogic,S2,0,\nLowLogic,S2,3,\n");
    const adjacency = new Map([["TopLogic", new Set(["LowLogic"])], ["LowLogic", new Set(["TopLogic"])]]);
    assert.deepEqual(evaluateSubranks({ root: temp, adjacency }).warnings, ["SUBRANK_DIRECTION:S2:LowLogic(3)->TopLogic(0)"]);
    // Instance receivers (a component port) resolve their service from the unique listed key.
    const instance = new Map([
      ["WireLogic", { text: "local bridge = x\nbridge:RegisterLoadPort(function(id) _SessionLogic:RequestLoad(bridge, id) end)" }],
      ["ChannelComponent", { text: "method void RegisterLoadPort(any handler)\n\tself.LoadPort = handler\nend" }],
      ["SessionLogic", { text: "" }],
    ]);
    const composition = name => (name === "WireLogic" ? "BRIDGE_COMPOSITION" : "BRIDGE");
    fs.writeFileSync(path.join(temp, "tools", "msw", "ui_composition_ports.csv"), "service,key,implementation,note\n");
    assert.ok(evaluatePorts({ root: temp, classes: instance, roleOf: composition }).failures
      .includes("PORT_REGISTRATION_UNLISTED:WireLogic:?:Load"));
    fs.writeFileSync(path.join(temp, "tools", "msw", "ui_composition_ports.csv"),
      "service,key,implementation,note\nChannelComponent,Load,SessionLogic,load\n");
    const wired = evaluatePorts({ root: temp, classes: instance, roleOf: composition });
    assert.deepEqual([wired.failures, wired.edges, wired.registrations], [[], ["ChannelComponent->SessionLogic"], 1]);
  } finally { fs.rmSync(temp, { recursive: true, force: true }); }
});

test("UI composition is complete and shell services never name a screen (P3 ratchet)", () => {
  // Static twin of UIScreenShellPortsLogic:VerifyComplete: every screen reached by a shell port,
  // a history adapter or an OpenExclusive route must have a registered lifecycle (or be a BASE screen).
  const read = rel => fs.readFileSync(path.join(root, rel), "utf8");
  const screenDir = "RootDesk/MyDesk/Shared/UIShell/Screen/";
  const coordinator = read(screenDir + "UIScreenCoordinatorLogic.mlua");
  const registered = new Set([...coordinator.matchAll(/_UIScreenRegistryLogic:Register\("([A-Z_]+)"/g)].map(m => m[1]));
  const base = new Set(["HOME", "SQUAD", "NODE", "RESULT"]);
  const wanted = new Set();
  const ports = read("tools/msw/ui_composition_ports.csv").split(/\r?\n/).slice(1).filter(Boolean).map(line => line.split(","));
  for (const [service, key] of ports) {
    if (service === "UIScreenHistoryStateLogic") wanted.add(key);
    const scoped = key.match(/^(?:back|fallback|busy|home|prepare|fadeGate)\.([A-Z_]+)$/);
    if (scoped) wanted.add(scoped[1]);
  }
  for (const file of ["UIScreenCoordinatorLogic.mlua", "UIScreenRouteLogic.mlua"]) {
    for (const match of read(screenDir + file).matchAll(/OpenExclusive\("([A-Z_]+)"\)/g)) wanted.add(match[1]);
  }
  const missing = [...wanted].filter(screen => !registered.has(screen) && !base.has(screen)).sort();
  assert.deepEqual(missing, []);
  // Shell services (role UISHELL) must not reference screens, fixtures, or the composition root.
  const { loadClassRoles, roleOf } = require("../../lib/audit_roles.cjs");
  const roles = loadClassRoles();
  const upward = [];
  for (const [name, deps] of adjacency) {
    if (roleOf(name, roles) !== "UISHELL") continue;
    for (const dep of deps) if (/^(UI|FIXTURE|UI_COMPOSITION)$/.test(roleOf(dep, roles) || "")) upward.push(`${name}->${dep}`);
  }
  assert.deepEqual(upward.sort(), []);
});
