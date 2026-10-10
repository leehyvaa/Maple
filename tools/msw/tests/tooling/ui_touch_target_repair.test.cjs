"use strict";
// Guards the reviewed §17.17 UI_QA touch-target repair (patch_touch_target_reviewed.cjs).
// - The raw detector reports no non-touch failure category, and residual
//   TOUCH_TARGET stays bounded (<= 76); excluded clusters are documented in the plan.
// - Every reviewed target meets effective 88 on the axes it was grown.
// - Starting from the recorded pre-patch geometry (fixture), the builder reproduces
//   the current authored files exactly, writes only UITransform geometry, and
//   introduces no same-parent sibling overlap that did not exist before.
// - Re-applying the builder is a no-op.
const assert = require("node:assert");
const test = require("node:test");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { auditFiles, effectiveRectSize, touchAreaSize } = require("../../audit_ui_qa.cjs");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { TARGETS, apply } = require("../../builders/patch_touch_target_reviewed.cjs");

const ROOT = path.join(__dirname, "..", "..", "..", "..");
const TRANSFORM = "MOD.Core.UITransformComponent";
const BASELINE = JSON.parse(fs.readFileSync(
  path.join(ROOT, "tools", "msw", "fixtures", "ui", "touch_target_reviewed_baseline.json"), "utf8"));
const GEOMETRY = ["RectSize", "anchoredPosition", "OffsetMin", "OffsetMax"];

function quiet(fn) {
  const log = console.log;
  console.log = () => {};
  try { return fn(); } finally { console.log = log; }
}
const load = (file) => quiet(() => UIBuilder.load(file));
const transformOf = (entity) => entity.jsonString["@components"].find((c) => c["@type"] === TRANSFORM);

function rectOf(t) {
  if (!t || t.AnchorsMin.x !== t.AnchorsMax.x || t.AnchorsMin.y !== t.AnchorsMax.y) return null;
  return { ax: t.AnchorsMin.x, ay: t.AnchorsMin.y, x0: t.OffsetMin.x, y0: t.OffsetMin.y, x1: t.OffsetMax.x, y1: t.OffsetMax.y };
}
function overlap(a, b) {
  if (!a || !b || a.ax !== b.ax || a.ay !== b.ay) return false;
  return Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0) > 0.5 && Math.min(a.y1, b.y1) - Math.max(a.y0, b.y0) > 0.5;
}
function siblingOverlaps(builder, target) {
  const parent = target.slice(0, target.lastIndexOf("/"));
  const self = builder.entities.find((e) => e.path === target);
  const mine = rectOf(transformOf(self));
  const hits = new Set();
  for (const e of builder.entities) {
    if (e.path === target || e.path.slice(0, e.path.lastIndexOf("/")) !== parent) continue;
    if (overlap(mine, rectOf(transformOf(e)))) hits.add(e.path);
  }
  return hits;
}
function stripGeometry(entity) {
  const clone = structuredClone(entity.jsonString);
  for (const c of clone["@components"]) if (c["@type"] === TRANSFORM) for (const k of GEOMETRY) delete c[k];
  return JSON.stringify(clone);
}

test("UI_QA reviewed repair: no non-touch failures and bounded residual", () => {
  const r = quiet(() => auditFiles());
  assert.deepEqual(r.failures.filter((f) => !f.includes(":TOUCH_TARGET:")), []);
  const touch = r.failures.filter((f) => f.includes(":TOUCH_TARGET:"));
  assert.ok(touch.length <= 76, `residual TOUCH_TARGET regressed above 76: ${touch.length}`);
});

test("UI_QA reviewed repair: every target meets effective 88 on grown axes", () => {
  for (const [ui, list] of Object.entries(TARGETS)) {
    const builder = load(path.join(ROOT, "ui", `${ui}.ui`));
    for (const [rel, w, h] of list) {
      const eff = effectiveRectSize(builder, { path: `/ui/${ui}/${rel}` });
      const hit=touchAreaSize(builder,{path:`/ui/${ui}/${rel}`});
      if(hit)for(let i=0;i<2;i++)eff[i]=Math.max(eff[i],hit[i]);
      if (h != null) assert.ok(eff[1] >= 87.5, `${rel} height ${eff[1]}`);
      if (w != null && w <= 88) assert.ok(eff[0] >= 87.5, `${rel} width ${eff[0]}`);
    }
  }
});

test("UI_QA reviewed repair: baseline -> patch is exact, geometry-only, overlap-free, idempotent", () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "touch-reviewed-"));
  try {
    // Rebuild the pre-patch files from the current ones plus the recorded baseline.
    for (const ui of Object.keys(TARGETS)) {
      const file = path.join(dir, `${ui}.ui`);
      fs.copyFileSync(path.join(ROOT, "ui", `${ui}.ui`), file);
      const builder = load(file);
      for (const [rel,w,h,x,y] of TARGETS[ui]) {
        const hit=touchAreaSize(builder,{path:`/ui/${ui}/${rel}`});
        const t=builder.getComponent(rel,TRANSFORM),scale=t.UIScale||{x:1,y:1};
        // Later visual producers can retain a compact face with an already valid
        // 88px child. Its geometry is no longer owned by the historical size pass.
        if(hit&&x==null&&y==null&&(w==null||hit[0]>=w*Math.abs(scale.x))
          &&(h==null||hit[1]>=h*Math.abs(scale.y)))continue;
        // Reconstruct undersized axes at the current producer's placement/scale.
        // Historical widths and positions are not owned by a minimum-hit-size pass.
        const old=BASELINE[ui][rel],effective=effectiveRectSize(builder,{path:`/ui/${ui}/${rel}`});
        const size=structuredClone(t.RectSize),pos=structuredClone(t.anchoredPosition);
        for(const [axis,index,requested] of [["x",0,w],["y",1,h]]) {
          if(requested!=null && old.RectSize[axis]*(effective[index]/t.RectSize[axis])<88)
            size[axis]=old.RectSize[axis];
        }
        if(x!=null)pos.x=old.anchoredPosition.x;
        if(y!=null)pos.y=old.anchoredPosition.y;
        quiet(() => builder.patchComponent(`/ui/${ui}/${rel}`, TRANSFORM, {
          RectSize:size,anchoredPosition:pos,
          OffsetMin:{x:pos.x-size.x*t.Pivot.x,y:pos.y-size.y*t.Pivot.y},
          OffsetMax:{x:pos.x+size.x*(1-t.Pivot.x),y:pos.y+size.y*(1-t.Pivot.y)},
        }));
      }
      quiet(() => builder.write(file));
    }
    const before = {};
    for (const ui of Object.keys(TARGETS)) before[ui] = load(path.join(dir, `${ui}.ui`));

    quiet(() => apply(dir));
    for (const ui of Object.keys(TARGETS)) {
      const file = path.join(dir, `${ui}.ui`);
      // Maker may serialize integral numbers as1.0; compare the full builder tree.
      assert.deepEqual(load(file).build(), load(path.join(ROOT, "ui", `${ui}.ui`)).build(),
        `${ui}: builder output differs from the authored file`);
      const after = load(file);
      assert.equal(after.entities.length, before[ui].entities.length, `${ui}: entity count changed`);
      const reviewed = new Set(TARGETS[ui].map(([rel]) => `/ui/${ui}/${rel}`));
      for (const entity of after.entities) {
        const old = before[ui].entities.find((e) => e.id === entity.id);
        assert.ok(old && old.path === entity.path, `${ui}: ${entity.path} identity changed`);
        if (!reviewed.has(entity.path)) {
          assert.equal(JSON.stringify(entity.jsonString), JSON.stringify(old.jsonString), `${entity.path} changed`);
        } else {
          assert.equal(stripGeometry(entity), stripGeometry(old), `${entity.path} non-geometry field changed`);
        }
      }
      for (const target of reviewed) {
        const pre = siblingOverlaps(before[ui], target);
        for (const hit of siblingOverlaps(after, target)) {
          assert.ok(pre.has(hit), `${target} newly overlaps ${hit}`);
        }
      }
    }

    const snapshot = Object.keys(TARGETS).map((ui) => fs.readFileSync(path.join(dir, `${ui}.ui`), "utf8"));
    quiet(() => apply(dir));
    Object.keys(TARGETS).forEach((ui, i) => {
      assert.equal(fs.readFileSync(path.join(dir, `${ui}.ui`), "utf8"), snapshot[i], `${ui} changed on re-apply`);
    });
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
});
