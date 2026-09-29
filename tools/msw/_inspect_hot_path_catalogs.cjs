"use strict";

const fs = require("node:fs");
const path = require("node:path");
const audit = require("./lib/audit_mlua_extract.cjs");

function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const file = path.join(dir, entry.name);
    if (entry.isDirectory()) return walk(file);
    return entry.name.endsWith(".mlua") ? [file] : [];
  });
}

const rows = [];
for (const file of walk(path.join("RootDesk", "MyDesk"))) {
  const text = fs.readFileSync(file, "utf8");
  const detail = audit.countHotPathCatalogLookupsDetail(audit.stripMluaForScan(text));
  if (detail.hoistable > 0) rows.push({ file: file.replaceAll("\\", "/"), ...detail });
}
rows.sort((a, b) => b.hoistable - a.hoistable || a.file.localeCompare(b.file));
for (const row of rows) process.stdout.write(`${row.hoistable}\t${row.total}\t${row.file}\n`);
process.stdout.write(`files=${rows.length} hoistable=${rows.reduce((sum, row) => sum + row.hoistable, 0)}\n`);
