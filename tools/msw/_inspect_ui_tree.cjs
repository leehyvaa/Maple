"use strict";

const { UIBuilder } = require("./builders/lib/project_ui_builder.cjs");

const file = process.argv[2];
const depth = Number(process.argv[3] || 2);
const filter = process.argv[4] || "";
if (!file) throw new Error("usage: node _inspect_ui_tree.cjs <ui> [depth] [contains]");

const builder = UIBuilder.read(file);
let entities = builder.listEntities();
if (filter) entities = entities.filter(entry => entry.path.includes(filter));
const root = builder.root_path + "/";
const counts = new Map();
for (const entry of entities) {
  const relative = entry.path.startsWith(root) ? entry.path.slice(root.length) : entry.path;
  const key = relative.split("/").slice(0, depth).join("/");
  counts.set(key, (counts.get(key) || 0) + 1);
}
process.stdout.write(`TOTAL=${entities.length}\n`);
for (const [key, count] of [...counts.entries()].sort((a, b) => b[1] - a[1])) {
  process.stdout.write(`${count}\t${key}\n`);
}
