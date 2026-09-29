"use strict";

// Composition-root ports and sub-rank order (dependency-cycle plan 2026-09-27, section 3 / D1).
//
// Ports: the composition root (role UI_COMPOSITION) plugs callbacks into lower shell services via
// `_Service:Register<Name>Port("key", ...)`. A callback carries no class token, so the class graph
// cannot see that the service ends up calling the implementation. Every registration must be listed
// in tools/msw/ui_composition_ports.csv; the listed rows become service -> implementation edges of
// the augmented graph, so a cycle hidden behind a callback is still detected.
//
// Sub-ranks: roles cannot order classes that share a role (DOMAIN -> DOMAIN, UI -> UI). The optional
// tools/msw/role_subranks.csv assigns a rank inside a region (0 = top). An edge from a higher rank
// number to a lower one is an upward call and is reported (warning first, promoted per region, D2).

const fs = require("node:fs");
const path = require("node:path");
const { stripMluaForScan } = require("./audit_mlua_extract.cjs");

function readCsv(file) {
  if (!fs.existsSync(file)) return { loaded: false, rows: [] };
  const lines = fs.readFileSync(file, "utf8").replace(/^\ufeff/, "").split(/\r?\n/).filter(line => line.trim() !== "");
  const header = (lines.shift() || "").split(",").map(cell => cell.trim());
  const rows = lines.map(line => {
    const cells = line.split(",");
    return Object.fromEntries(header.map((name, index) => [name, (cells[index] || "").trim()]));
  });
  return { loaded: true, rows };
}

function loadPorts(root) {
  const file = path.join(root, "tools", "msw", "ui_composition_ports.csv");
  const table = readCsv(file);
  return { file, loaded: table.loaded, rows: table.rows.filter(row => row.service && row.key && row.implementation) };
}

function loadSubranks(root) {
  const file = path.join(root, "tools", "msw", "role_subranks.csv");
  const table = readCsv(file);
  const map = new Map();
  for (const row of table.rows) {
    if (!row.className || !row.region || row.rank === "") continue;
    map.set(row.className, { region: row.region, rank: Number(row.rank) });
  }
  return { file, loaded: table.loaded, map };
}

const REGISTRATION = /(_?[A-Za-z][A-Za-z0-9_]*)\s*:\s*(Register([A-Za-z0-9_]*)Port)\s*\(/g;

// Returns every `_Service:Register*Port("key", ...)` or `instance:Register<Key>Port(...)` call. A literal
// first argument is the key; otherwise the key is the name between Register and Port. An instance
// receiver carries no class token, so its service is resolved from the unique listed row with that key.
// The literal is read from the original text at the offset of the blanked string, so commented-out
// calls never count. The pattern must not consume whitespace after `(` for the same reason.
function portRegistrations(className, text) {
  const stripped = stripMluaForScan(text);
  const found = [];
  for (const match of stripped.matchAll(REGISTRATION)) {
    if (/^(method|function)$/.test(match[1])) continue;
    const before = stripped.slice(Math.max(0, match.index - 8), match.index);
    if (/method\s*$/.test(before)) continue;
    const keyStart = match.index + match[0].length;
    const literal = text.slice(keyStart).match(/^\s*(?:"([^"]*)"|'([^']*)')/);
    const key = literal ? (literal[1] ?? literal[2]) : match[3];
    found.push({ caller: className, service: match[1].startsWith("_") ? match[1].slice(1) : "", method: match[2], key });
  }
  return found;
}

function evaluatePorts({ root, classes, roleOf }) {
  const ports = loadPorts(root);
  const failures = [];
  const edges = [];
  const registrations = [];
  for (const [name, entry] of classes) registrations.push(...portRegistrations(name, entry.text));
  const listed = new Map(ports.rows.map(row => [`${row.service}:${row.key}`, row]));
  const seen = new Set();
  for (const site of registrations) {
    let service = site.service;
    if (!service) {
      const candidates = ports.rows.filter(row => row.key === site.key);
      service = candidates.length === 1 ? candidates[0].service : "?";
    }
    const id = `${service}:${site.key}`;
    if (!site.key) failures.push(`PORT_KEY_NOT_LITERAL:${site.caller}:${service}`);
    else if (!listed.has(id)) failures.push(`PORT_REGISTRATION_UNLISTED:${site.caller}:${id}`);
    if (!/_COMPOSITION$/.test(roleOf(site.caller) || "")) failures.push(`PORT_REGISTRAR_NOT_COMPOSITION:${site.caller}:${id}`);
    seen.add(id);
  }
  for (const [id, row] of listed) {
    if (!seen.has(id)) failures.push(`PORT_LIST_STALE:${id}`);
    for (const implementation of row.implementation.split("|").map(value => value.trim()).filter(Boolean)) {
      if (!classes.has(row.service) || !classes.has(implementation)) failures.push(`PORT_LIST_UNKNOWN_CLASS:${id}:${implementation}`);
      else edges.push(`${row.service}->${implementation}`);
    }
  }
  return { loaded: ports.loaded, registrations: registrations.length, listed: listed.size, edges: [...new Set(edges)].sort(), failures: [...new Set(failures)].sort() };
}

function evaluateSubranks({ root, adjacency }) {
  const subranks = loadSubranks(root);
  const warnings = [];
  for (const [from, deps] of adjacency) {
    const source = subranks.map.get(from);
    if (!source) continue;
    for (const to of deps) {
      const target = subranks.map.get(to);
      if (!target || target.region !== source.region) continue;
      if (source.rank > target.rank) warnings.push(`SUBRANK_DIRECTION:${source.region}:${from}(${source.rank})->${to}(${target.rank})`);
    }
  }
  return { loaded: subranks.loaded, classes: subranks.map.size, warnings: warnings.sort() };
}

module.exports = { loadPorts, loadSubranks, portRegistrations, evaluatePorts, evaluateSubranks };
