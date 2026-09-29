"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { countSilentValidationBails } = require("./lib/audit_mlua_extract.cjs");
const { loadClassRoles, roleOf } = require("./lib/audit_roles.cjs");

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) return walk(file);
    return entry.name.endsWith(".mlua") ? [file] : [];
  });
}

const registry = loadClassRoles();
const rows = [];
for (const file of walk(path.join("RootDesk", "MyDesk"))) {
  const text = fs.readFileSync(file, "utf8");
  const match = text.match(/\bscript\s+([A-Za-z0-9_]+)/);
  if (!match) continue;
  const role = roleOf(match[1], registry);
  const stats = countSilentValidationBails(text, role);
  const gap = stats.bail - stats.diagnostics;
  if (gap > 0) rows.push({ name: match[1], role, file: file.replaceAll("\\", "/"), gap, ...stats });
}
rows.sort((a, b) => b.gap - a.gap || a.name.localeCompare(b.name));
for (const row of rows) process.stdout.write(`${row.gap}\t${row.bail}\t${row.diagnostics}\t${row.role}\t${row.name}\t${row.file}\n`);
process.stdout.write(`files=${rows.length} gap=${rows.reduce((sum, row) => sum + row.gap, 0)}\n`);
