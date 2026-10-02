"use strict";
// Moves unscaled Sliced uses of the four 156px Blue Soft buttons to their 9-slice-safe
// 64x72 copies (SourceAssets/redesign/ui-parts-v1/build-slice-safe-buttons.py).
// Entities authored at UIScale 0.4 (warehouse tabs, dispatch dungeon rows, ...) already
// render the original at its native height and are left untouched, as are invisible hit
// targets and surfaces taller than 100px (their corners keep the original proportion).
// Usage: node tools/msw/builders/migrate_slice_safe_buttons.cjs [--check]
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { SPRITE, TRANSFORM, safeButtonFor } = require("./lib/ui_nine_slice_policy.cjs");

function migrate(builder) {
  const changed = [];
  for (const entity of builder.listEntities()) {
    const sprite = builder.getComponent(entity.path, SPRITE);
    const safe = sprite?.ImageRUID?.DataId && safeButtonFor[sprite.ImageRUID.DataId];
    if (!safe || sprite.Type === 2 || sprite.Type === 3 || sprite.Color?.a === 0 || entity.size[1] > 100) continue;
    const t = builder.getComponent(entity.path, TRANSFORM);
    const scale = t.UIScale || { x: 1, y: 1 };
    if (Math.abs(scale.x - 1) > 0.01 || Math.abs(scale.y - 1) > 0.01) continue;
    builder.patchComponent(entity.path, SPRITE, { ImageRUID: { DataId: safe }, Type: 1 });
    changed.push(entity.path);
  }
  return changed;
}

if (require.main === module) {
  const check = process.argv.includes("--check");
  const summary = {};
  for (const file of fs.readdirSync(path.join(root, "ui")).filter(f => f.endsWith(".ui")).sort()) {
    const full = path.join(root, "ui", file);
    const log = console.log; console.log = () => {};
    const b = UIBuilder.read(full);
    const changed = migrate(b);
    if (changed.length && !check) b.write(full);
    console.log = log;
    if (changed.length) summary[file] = changed.length;
  }
  console.log(JSON.stringify({ mode: check ? "check" : "write", summary }));
  if (check && Object.keys(summary).length) process.exitCode = 1;
}

module.exports = { migrate };
