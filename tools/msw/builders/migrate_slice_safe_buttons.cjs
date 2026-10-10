"use strict";
// Moves short Sliced panel-content/panel-row chips to their slice-safe copies, and
// unscaled Sliced uses of the four 156px Blue Soft buttons to their 9-slice-safe
// 64x72 copies (SourceAssets/redesign/ui-parts-v1/build-slice-safe-buttons.py).
// Entities authored at UIScale 0.4 (warehouse tabs, dispatch dungeon rows, ...) already
// render the original at its native height and are left untouched, as are invisible hit
// targets and surfaces taller than 100px (110px when already Sliced); their corners keep the
// original proportion.
// Usage: node tools/msw/builders/migrate_slice_safe_buttons.cjs [--check]
const fs = require("node:fs");
const path = require("node:path");
const root = path.resolve(__dirname, "../../..");
const { UIBuilder } = require("./lib/project_ui_builder.cjs");
const { SPRITE, TRANSFORM, safeButtonFor, safePanelFor } = require("./lib/ui_nine_slice_policy.cjs");
const blue = require("../../../Docs/Assets/HomeBlueSoftVolumeAssets.json").assets;
// Panels are only moved where they are already Sliced and the stretchable middle of the large
// source is squeezed more than 2x on screen (under ~200 tall for panel-content); the GPU then
// samples a coarse mip and the outline bleeds out as grey side lines or crosses. Whole-image
// (Simple) surfaces keep the original art.
const PANEL_SOURCE = { [blue.find(a => a.id === "panel-content").ruid]: [479, 312], [blue.find(a => a.id === "panel-row").ruid]: [489, 96] };
const PANEL_BORDER_SPAN = 80;
const PANEL_MAX_MINIFY = 2;
const BUTTON_SLICED_MAX_HEIGHT = 110;

// Stretched entities keep RectSize as authored (often 0x0 from the builder); their on-screen size
// is the parent span plus the offsets. Without this a full-bleed modal skin such as the
// instructor picker PanelFrame (stretch, 0x0 inside a 760x420 window) reads as a 0px chip.
function renderedSize(builder, entity, sizes) {
  if (sizes.has(entity.path)) return sizes.get(entity.path);
  const t = builder.getComponent(entity.path, TRANSFORM);
  const size = [...entity.size];
  const parentPath = entity.path.slice(0, entity.path.lastIndexOf("/"));
  const parent = sizes.entities.get(parentPath);
  if (t && parent) {
    const parentSize = renderedSize(builder, parent, sizes);
    for (const [i, axis] of [[0, "x"], [1, "y"]]) {
      const span = (t.AnchorsMax?.[axis] ?? 0.5) - (t.AnchorsMin?.[axis] ?? 0.5);
      if (Math.abs(span) < 1e-6) continue;
      size[i] = parentSize[i] * span + ((t.OffsetMax?.[axis] ?? 0) - (t.OffsetMin?.[axis] ?? 0));
    }
  }
  sizes.set(entity.path, size);
  return size;
}

function migrate(builder) {
  const changed = [];
  const entities = builder.listEntities();
  const sizes = new Map();
  sizes.entities = new Map(entities.map(e => [e.path, e]));
  for (const listed of entities) {
    const entity = { ...listed, size: renderedSize(builder, listed, sizes) };
    const sprite = builder.getComponent(entity.path, SPRITE);
    const panel = sprite?.ImageRUID?.DataId && safePanelFor[sprite.ImageRUID.DataId];
    if (panel) {
      if (sprite.Type !== 1 || sprite.Color?.a === 0) continue;
      const source = PANEL_SOURCE[sprite.ImageRUID.DataId];
      const scale = builder.getComponent(entity.path, TRANSFORM)?.UIScale || { x: 1, y: 1 };
      const minify = Math.max((source[0] - PANEL_BORDER_SPAN) / Math.max(1, (entity.size[0] - PANEL_BORDER_SPAN) * Math.abs(scale.x)),
        (source[1] - PANEL_BORDER_SPAN) / Math.max(1, (entity.size[1] - PANEL_BORDER_SPAN) * Math.abs(scale.y)));
      if (minify <= PANEL_MAX_MINIFY) continue;
      builder.patchComponent(entity.path, SPRITE, { ImageRUID: { DataId: panel } });
      changed.push(entity.path);
      continue;
    }
    const safe = sprite?.ImageRUID?.DataId && safeButtonFor[sprite.ImageRUID.DataId];
    // Sliced rows up to 110px still squeeze the 76px middle of the 156px original more than 2x
    // (e.g. 106px inquiry rows) and draw grey notches at mid-height; Simple ones only squash.
    if (!safe || sprite.Type === 2 || sprite.Type === 3 || sprite.Color?.a === 0) continue;
    if (entity.size[1] > BUTTON_SLICED_MAX_HEIGHT || (entity.size[1] > 100 && sprite.Type !== 1)) continue;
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
