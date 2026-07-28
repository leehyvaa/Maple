#!/usr/bin/env node
"use strict";

// Read-only W12 helper: prove class_roles.csv role column is unchanged while listing
// declared-vs-inferred mismatches for human review. Never writes role values.

const fs = require("node:fs");
const path = require("node:path");
const { inferRoleFromName, loadClassRoles, rolesPath } = require("./lib/audit_roles.cjs");

const root = path.resolve(__dirname, "..", "..");
const args = process.argv.slice(2);
const snapshotPath = path.join(root, "tools", "msw", ".role_column_snapshot");
const writeSnapshot = args.includes("--write-snapshot");
const compareSnapshot = args.includes("--compare-snapshot");

function parseRow(line) {
  const cells = [];
  let rest = line;
  for (let index = 0; index < 3; index += 1) {
    const at = rest.indexOf(",");
    if (at < 0) {
      cells.push(rest);
      rest = "";
      continue;
    }
    cells.push(rest.slice(0, at));
    rest = rest.slice(at + 1);
  }
  cells.push(rest);
  return cells;
}

function readRoleColumn(filePath) {
  const lines = fs.readFileSync(filePath, "utf8").replace(/^\ufeff/, "").split(/\r?\n/).filter((line) => line.trim() !== "");
  const rows = [];
  for (const line of lines.slice(1)) {
    const [className, role] = parseRow(line);
    if (className) rows.push(`${className},${role}`);
  }
  return rows.sort().join("\n");
}

const registry = loadClassRoles();
const mismatches = [];
for (const [className, declared] of registry.map) {
  const inferred = inferRoleFromName(className);
  if (inferred !== declared) mismatches.push({ className, declared, inferred });
}
mismatches.sort((left, right) => left.className.localeCompare(right.className));

if (writeSnapshot) {
  fs.writeFileSync(snapshotPath, `${readRoleColumn(rolesPath)}\n`, "utf8");
}

let roleColumnChanged = false;
if (compareSnapshot && fs.existsSync(snapshotPath)) {
  roleColumnChanged = readRoleColumn(rolesPath) !== fs.readFileSync(snapshotPath, "utf8").replace(/\s+$/, "");
}

const failures = [];
if (compareSnapshot && !fs.existsSync(snapshotPath)) failures.push("ROLE_SNAPSHOT_MISSING:run with --write-snapshot first");
if (compareSnapshot && roleColumnChanged) failures.push("ROLE_COLUMN_CHANGED:class_roles.csv role values differ from snapshot");

console.log(JSON.stringify({
  ok: failures.length === 0,
  mismatches: mismatches.length,
  roleColumnChanged,
  failures,
  items: mismatches,
}, null, 2));

if (failures.length > 0) process.exitCode = 1;
