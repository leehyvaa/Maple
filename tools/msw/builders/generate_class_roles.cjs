#!/usr/bin/env node
"use strict";

// class_roles.csv registry maintenance.
//
// 2026-07-27 incident this rewrite exists to prevent: the previous version rebuilt every row from
// inferRoleFromName() and wrote unconditionally, with no read-only mode. A smoke test invoked it as
// `--check`; the unknown flag was ignored, the file was overwritten, and 85 declared roles from
// R-6a/F1-F6 (FACADE, CODEC, UTIL, UISHELL, plus the DOMAIN/PRESENTATION corrections) collapsed back
// into the FACADE_OR_SERVICE fallback. audit_release.cjs stayed ok=true because ROLE_DEPENDENCY is a
// warning, so the loss was invisible: ROLE_DEPENDENCY silently went 1 -> 258.
//
// Two rules follow from that:
//   1. The declared role is authored data, not derived data. Name inference seeds a NEW row only.
//      Inference is what R-6a replaced; re-deriving it discards the decision.
//   2. Read-only is the default. Writing requires --sync explicitly, so no accidental or
//      mis-flagged invocation can touch the registry.
//
// The owner column IS derived (it is the file's folder) and is refreshed on --sync, because
// audit_phase0 fails with ROLE_OWNER_STALE when it disagrees with the tree.

const fs = require("node:fs");
const path = require("node:path");
const { inferRoleFromName } = require("../lib/audit_roles.cjs");
const { stripMluaForScan } = require("../lib/audit_mlua_extract.cjs");

const root = path.resolve(__dirname, "..", "..", "..");
const sourceRoot = path.join(root, "RootDesk", "MyDesk");
const outPath = path.join(root, "tools", "msw", "class_roles.csv");
const NEW_ROW_NOTE = "자동 등록(신규) - 역할 검토 필요";

const args = process.argv.slice(2);
const unknown = args.filter((arg) => arg !== "--check" && arg !== "--sync");
if (unknown.length > 0) {
  console.error(`Unknown option(s): ${unknown.join(" ")}. Use --check (default) or --sync.`);
  process.exit(2);
}
const write = args.includes("--sync");

function walk(directory) {
  return fs.readdirSync(directory, { withFileTypes: true }).flatMap((entry) => {
    const target = path.join(directory, entry.name);
    if (entry.isDirectory()) return walk(target);
    return target.endsWith(".mlua") ? [target] : [];
  });
}

// Split on the first three commas only: `note` is free text and may contain a comma.
function parseRow(line) {
  const cells = [];
  let rest = line;
  for (let index = 0; index < 3; index += 1) {
    const at = rest.indexOf(",");
    if (at < 0) { cells.push(rest); rest = ""; continue; }
    cells.push(rest.slice(0, at));
    rest = rest.slice(at + 1);
  }
  cells.push(rest);
  return cells;
}

const declared = new Map();
let header = "className,role,owner,note";
if (fs.existsSync(outPath)) {
  const lines = fs.readFileSync(outPath, "utf8").replace(/^\ufeff/, "").split(/\r?\n/).filter((line) => line.trim() !== "");
  header = lines[0] || header;
  for (const line of lines.slice(1)) {
    const [className, role, owner, note] = parseRow(line);
    if (className) declared.set(className, { role, owner, note });
  }
}

const actual = new Map();
for (const file of walk(sourceRoot).sort()) {
  // @Struct/@Event-style authored scripts do not necessarily declare `extends`.
  // They are still part of the architecture inventory and must keep their authored
  // class_roles.csv rows instead of being treated as removed during --sync.
  // Strip comments/strings first and anchor at the beginning of a source line so a
  // documentation example cannot manufacture a registry entry.
  const source = stripMluaForScan(fs.readFileSync(file, "utf8"));
  const match = source.match(/^\s*script\s+([A-Za-z0-9_]+)(?:\s+extends\b)?/m);
  if (!match) continue;
  actual.set(match[1], path.relative(root, path.dirname(file)).replaceAll("\\", "/"));
}

const added = [];
const removed = [];
const ownerStale = [];
const rows = [header];
for (const [className, owner] of actual) {
  const previous = declared.get(className);
  if (previous === undefined) {
    added.push(className);
    rows.push([className, inferRoleFromName(className), owner, NEW_ROW_NOTE].join(","));
    continue;
  }
  if (previous.owner !== owner) ownerStale.push(`${className}:declared=${previous.owner}:actual=${owner}`);
  rows.push([className, previous.role, owner, previous.note].join(","));
}
for (const className of declared.keys()) if (!actual.has(className)) removed.push(className);

const drift = added.length + removed.length + ownerStale.length;
if (write) fs.writeFileSync(outPath, `${rows.join("\n")}\n`, "utf8");

console.log(JSON.stringify({
  ok: write || drift === 0,
  mode: write ? "sync" : "check",
  path: path.relative(root, outPath).replaceAll("\\", "/"),
  classes: actual.size,
  declaredRows: declared.size,
  added,
  removedFromTree: removed,
  ownerStale,
  note: write
    ? "Declared roles and notes were preserved; only owner was refreshed and new classes appended."
    : "Read-only. Pass --sync to append new classes and refresh owner. Roles are never re-derived.",
}, null, 2));
if (!write && drift > 0) process.exitCode = 1;
