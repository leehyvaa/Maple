"use strict";

// Class dependency graph and DataStorage call-site inventory shared by the dependency-cycle ratchet
// (Docs/plan/DungeonExplorers_Dependency_Cycle_Resolution_Plan_20260927.md P0). The class graph is
// built exactly like audit_release.cjs (same class declaration regex, same extends edge, same
// extractDependencies), so the ratchet and the release gate always measure the same graph.

const fs = require("node:fs");
const path = require("node:path");
const { extractDependencies, stripMluaForScan, collectMethodBlocks } = require("./audit_mlua_extract.cjs");

function walkMlua(directory) {
  let entries = [];
  try { entries = fs.readdirSync(directory, { withFileTypes: true }); }
  catch (error) {
    if (error?.code === "EPERM" || error?.code === "EACCES") return [];
    throw error;
  }
  return entries.flatMap(entry => {
    const target = path.join(directory, entry.name);
    if (entry.isDirectory()) return walkMlua(target);
    return entry.name.endsWith(".mlua") ? [target] : [];
  });
}

function loadClasses(root) {
  const classes = new Map();
  for (const file of walkMlua(path.join(root, "RootDesk", "MyDesk"))) {
    const text = fs.readFileSync(file, "utf8");
    const match = text.match(/\bscript\s+([A-Za-z0-9_]+)(?:\s+extends\s+([A-Za-z0-9_]+))?/);
    if (!match) continue;
    classes.set(match[1], {
      file: path.relative(root, file).replaceAll("\\", "/"),
      text,
      parent: match[2] || "",
      deps: new Set(),
    });
  }
  const names = new Set(classes.keys());
  for (const [name, entry] of classes) {
    if (classes.has(entry.parent) && entry.parent !== name) entry.deps.add(entry.parent);
    for (const dep of extractDependencies(entry.text, name, names)) entry.deps.add(dep);
  }
  return classes;
}

function adjacencyOf(classes) {
  const adjacency = new Map();
  for (const [name, entry] of classes) adjacency.set(name, new Set(entry.deps));
  return adjacency;
}

function stronglyConnected(adjacency) {
  let index = 0;
  const indices = new Map(), low = new Map(), stack = [], onStack = new Set(), components = [];
  const visit = name => {
    indices.set(name, index); low.set(name, index); index += 1; stack.push(name); onStack.add(name);
    for (const dep of adjacency.get(name) || []) {
      if (!adjacency.has(dep)) continue;
      if (!indices.has(dep)) { visit(dep); low.set(name, Math.min(low.get(name), low.get(dep))); }
      else if (onStack.has(dep)) low.set(name, Math.min(low.get(name), indices.get(dep)));
    }
    if (low.get(name) === indices.get(name)) {
      const component = [];
      let member;
      do { member = stack.pop(); onStack.delete(member); component.push(member); } while (member !== name);
      if (component.length > 1) components.push(component.sort());
    }
  };
  for (const name of adjacency.keys()) if (!indices.has(name)) visit(name);
  return components.sort((a, b) => b.length - a.length || a[0].localeCompare(b[0]));
}

function mutualPairs(adjacency) {
  const pairs = [];
  for (const [name, deps] of adjacency) {
    for (const dep of deps) if (name < dep && adjacency.get(dep)?.has(name)) pairs.push(`${name}<->${dep}`);
  }
  return pairs.sort();
}

function internalEdges(component, adjacency) {
  const members = new Set(component);
  const edges = [];
  for (const name of component) {
    for (const dep of adjacency.get(name) || []) if (members.has(dep)) edges.push(`${name}->${dep}`);
  }
  return edges.sort();
}

// Every native DataStorage request method used by the project. Receivers are not type-resolved,
// so the method-name set is the contract; strings and comments are stripped before matching.
const DATA_STORAGE_CALL = /:((?:Batch|Transact)?(?:Get|Set|Delete|Increase|Update)(?:ByInfo|Sorted|Pages|Versions)?(?:AndWait|Async))\s*\(/g;

function dataStorageSites(root) {
  const sites = [];
  for (const file of walkMlua(path.join(root, "RootDesk", "MyDesk"))) {
    const text = fs.readFileSync(file, "utf8");
    const stripped = stripMluaForScan(text);
    if (!DATA_STORAGE_CALL.test(stripped)) { DATA_STORAGE_CALL.lastIndex = 0; continue; }
    DATA_STORAGE_CALL.lastIndex = 0;
    const className = text.match(/\bscript\s+([A-Za-z0-9_]+)/)?.[1] || path.basename(file, ".mlua");
    const lines = stripped.split(/\r?\n/);
    const blocks = collectMethodBlocks(stripped);
    lines.forEach((line, lineIndex) => {
      for (const match of line.matchAll(DATA_STORAGE_CALL)) {
        // HttpService shares the GetAndWait/PostAndWait names but is not a DataStorage request (2026-10-23).
        if (/(?:^|[^\w])_HttpService\s*$/.test(line.slice(0, match.index))) continue;
        const block = blocks.find(b => lineIndex >= b.bodyStart - 1 && lineIndex <= b.end);
        sites.push({ className, method: block ? block.name : "<file>", api: match[1],
          mode: match[1].endsWith("AndWait") ? "AndWait" : "Async" });
      }
    });
  }
  return sites.sort((a, b) => `${a.className}:${a.method}:${a.api}`.localeCompare(`${b.className}:${b.method}:${b.api}`));
}

module.exports = { walkMlua, loadClasses, adjacencyOf, stronglyConnected, mutualPairs, internalEdges, dataStorageSites };
