"use strict";
// Guards the §17.17.7 touch hit-area cleanup (patch_touch_hit_area.cjs) and the
// detector's TouchArea rule (audit_ui_qa.cjs touchAreaSize).
// - Every target has a valid TouchArea (transparent, raycast, no input component,
//   fixed middle-center, covers the button center) and measures >= 88 effective.
// - The detector ignores look-alikes: visible, input-bearing, disabled or
//   off-center children do not extend the touch size.
// - Removing the TouchAreas and re-running the builder restores every other entity
//   byte-for-byte in JSON (the cleanup only adds TouchArea entities), and a second
//   run is a no-op.
// - A TouchArea never overlaps another control unless that control belongs to an
//   overlay branch with a higher displayOrder (drawn on top, so it keeps its taps).
// - Detector residual stays bounded (<= 63) with zero non-touch failures.
const assert = require("node:assert");
const test = require("node:test");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { auditFiles, effectiveRectSize, touchAreaSize, siblingRect, isDismissBackdrop } = require("../../audit_ui_qa.cjs");
const { UIBuilder } = require("../../../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");
const { HIT_AREAS, apply } = require("../../builders/patch_touch_hit_area.cjs");

const ROOT = path.join(__dirname, "..", "..", "..", "..");
const TRANSFORM = "MOD.Core.UITransformComponent";
const SPRITE = "MOD.Core.SpriteGUIRendererComponent";
const CONTROLS = ["MOD.Core.ButtonComponent", "MOD.Core.TextInputComponent", "MOD.Core.SliderComponent", "MOD.Core.ScrollLayoutGroupComponent"];

function quiet(fn) {
  const log = console.log;
  console.log = () => {};
  try { return fn(); } finally { console.log = log; }
}
const load = (file) => quiet(() => UIBuilder.load(file));

function withCopies(run) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "touch-hit-"));
  try {
    for (const ui of Object.keys(HIT_AREAS)) fs.copyFileSync(path.join(ROOT, "ui", `${ui}.ui`), path.join(dir, `${ui}.ui`));
    return run(dir);
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}

function absFactory(b) {
  const cache = new Map();
  const scale = (p) => { const t = b.getComponent(p, TRANSFORM); return [Math.abs(t?.UIScale?.x ?? 1), Math.abs(t?.UIScale?.y ?? 1)]; };
  function abs(p) {
    if (cache.has(p)) return cache.get(p);
    let r;
    if (p === p.split("/").slice(0, 3).join("/")) {
      const t = b.getComponent(p, TRANSFORM);
      r = { x: [-t.RectSize.x / 2, t.RectSize.x / 2], y: [-t.RectSize.y / 2, t.RectSize.y / 2], s: [1, 1] };
    } else {
      const pp = p.slice(0, p.lastIndexOf("/"));
      const pa = abs(pp);
      const pt = b.getComponent(pp, TRANSFORM);
      const sr = siblingRect(b, { path: p });
      const ps = scale(pp);
      const S = [pa.s[0] * ps[0], pa.s[1] * ps[1]];
      const piv = ["x", "y"].map((a) => pa[a][0] + pt.Pivot[a] * (pa[a][1] - pa[a][0]));
      r = { x: sr.x.map((v) => piv[0] + v * S[0]), y: sr.y.map((v) => piv[1] + v * S[1]), s: S };
    }
    cache.set(p, r);
    return r;
  }
  return abs;
}
const overlaps = (a, c) => Math.min(a.x[1], c.x[1]) - Math.max(a.x[0], c.x[0]) > 0.5
  && Math.min(a.y[1], c.y[1]) - Math.max(a.y[0], c.y[0]) > 0.5;

// True when `other` sits in a sibling branch drawn above the branch holding `mine`.
function drawnAbove(b, mine, other) {
  const a = mine.split("/"), c = other.split("/");
  let i = 0;
  while (i < a.length && i < c.length && a[i] === c[i]) i += 1;
  if (i >= a.length || i >= c.length) return false;
  const orderOf = (p) => b.find(p)?.jsonString.displayOrder ?? 0;
  return orderOf(c.slice(0, i + 1).join("/")) > orderOf(a.slice(0, i + 1).join("/"));
}

function alreadyBlockedByModal(b, abs, hit, control) {
  // A modal's registered full backdrop already intercepts the underlying screen.
  // Enlarging a child target cannot steal taps that were already intercepted there.
  const catalog = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Shared/UIShell/Screen/UIScreenDismissCatalogLogic.mlua"), "utf8");
  const registered = new Set([...catalog.matchAll(/\bdim\s*=\s*"([^"]+)"/g)].flatMap(m => m[1].split("|")));
  return b.entities.some(e => {
    const owner = e.path.slice(0, e.path.lastIndexOf("/"));
    if (!hit.startsWith(owner + "/") || !registered.has(e.path)
        || !b.hasComponent(e.path, "MOD.Core.ButtonComponent")
        || !isDismissBackdrop(b, { path: e.path, name: e.jsonString.name })
        || !drawnAbove(b, control, e.path)) return false;
    const dim = abs(e.path), target = abs(control);
    return ["x", "y"].every(axis => dim[axis][0] <= target[axis][0] && dim[axis][1] >= target[axis][1]);
  });
}

function exclusiveMaintenanceTabs(mine, other) {
  const prefix = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/";
  if (!mine.startsWith(prefix) || !other.startsWith(prefix)) return false;
  const a = mine.slice(prefix.length).split("/")[0], c = other.slice(prefix.length).split("/")[0];
  const exclusive = ["Gallery", "CharacterTab", "InstructorTab", "EquipmentTab", "GrowthTab", "GrowthItemsTab", "SpecialTab"];
  if (a === c || !exclusive.includes(a) || !exclusive.includes(c)) return false;
  // Verify the actual visibility contract before treating sibling tabs as exclusive.
  const view = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Expedition/UI/ExpeditionMaintenanceUILogic.mlua"), "utf8");
  const gallery = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Expedition/UI/MaintenanceDetailLayoutLogic.mlua"), "utf8");
  for (const [field, tab] of [["EquipmentTab", "EQUIPMENT"], ["GrowthTab", "GROWTH"],
    ["GrowthItemsTab", "GROWTH_ITEMS"], ["SpecialTab", "SPECIAL"]])
    assert.ok(view.includes(`self.${field}.Enable = tab == "${tab}"`), `changed ${field} visibility contract`);
  assert.ok(view.includes('self.CharacterTab.Enable = tab == "CHARACTER" and not gallery'));
  assert.ok(view.includes('self.InstructorTab.Enable = false'));
  assert.ok(gallery.includes('(view.GetCurrentTab() == "CHARACTER" or instructor) and self.Mode == "GALLERY"'));
  assert.ok(gallery.includes('gallery.Enable = active'));
  return true;
}

function exclusiveOperatorLayouts(mine, other) {
  const prefix = "/ui/OperationsAdminUI/ScreenRoot/SafeArea/Window/";
  if (!mine.startsWith(prefix) || !other.startsWith(prefix)) return false;
  const a = mine.slice(prefix.length).split("/")[0], c = other.slice(prefix.length).split("/")[0];
  const legacy = ["Content", "OpsCanvas", "LargeScreenSurface", "Intro", "Tutorial", "Invasion", "QuickTitle", "PrimaryAction"];
  const current = ['PageHost','CategoryBar'];
  const hidden = current.includes(a) && legacy.includes(c) ? c : current.includes(c) && legacy.includes(a) ? a : "";
  if (hidden === "") return false;
  const workspace = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Operator/UI/OperatorWorkspaceUILogic.mlua"), "utf8");
  const owner = fs.readFileSync(path.join(ROOT, "RootDesk/MyDesk/Operator/UI/OperationsAdminUILogic.mlua"), "utf8");
  assert.ok(owner.includes('_OperatorWorkspaceUILogic:Enter()'));
  assert.ok(workspace.includes(`_OperatorWorkspaceViewSupportLogic:SetEnabled("${hidden}", false)`));
  assert.ok(workspace.includes('_OperatorWorkspaceViewSupportLogic:SetEnabled("PageHost", true)'));
  return true;
}

test("TouchArea: every target is valid and measures >= 88", () => {
  for (const [ui, list] of Object.entries(HIT_AREAS)) {
    const b = load(path.join(ROOT, "ui", `${ui}.ui`));
    for (const [rel] of list) {
      const p = `/ui/${ui}/${rel}`;
      const size = touchAreaSize(b, { path: p });
      assert.ok(size, `${rel}: TouchArea not recognised`);
      const btn = effectiveRectSize(b, { path: p });
      for (const axis of [0, 1]) assert.ok(Math.max(btn[axis], size[axis]) >= 87.99, `${rel}: axis ${axis} = ${size[axis]}`);
      const sprite = b.getComponent(`${p}/TouchArea`, SPRITE);
      assert.equal(sprite.RaycastTarget, true);
      assert.ok((sprite.Color?.a ?? 1) <= 0.01, `${rel}: TouchArea must be invisible`);
    }
  }
});

test("TouchArea: detector rejects look-alikes", () => {
  withCopies((dir) => {
    const file = path.join(dir, "HeadquartersUI.ui");
    const p = "/ui/HeadquartersUI/ScreenRoot/Window/EnergyPurchaseButton";
    const cases = [
      ["visible", (b) => b.patchComponent(`${p}/TouchArea`, SPRITE, { Color: { r: 1, g: 1, b: 1, a: 0.5 } })],
      ["no raycast", (b) => b.patchComponent(`${p}/TouchArea`, SPRITE, { RaycastTarget: false })],
      ["own button", (b) => b.addComponent(`${p}/TouchArea`, "MOD.Core.ButtonComponent")],
      ["disabled", (b) => b.patch(`${p}/TouchArea`, { enable: false })],
      ["off center", (b) => b.patch(`${p}/TouchArea`, { pos: [200, 0] })],
    ];
    for (const [name, mutate] of cases) {
      const b = load(file);
      quiet(() => mutate(b));
      assert.equal(touchAreaSize(b, { path: p }), null, `accepted look-alike: ${name}`);
    }
  });
});

test("TouchArea: cleanup only adds TouchArea entities and is idempotent", () => {
  withCopies((dir) => {
    const originals = {};
    for (const ui of Object.keys(HIT_AREAS)) {
      const file = path.join(dir, `${ui}.ui`);
      const b = load(file);
      originals[ui] = new Map(b.entities.filter((e) => !e.path.endsWith("/TouchArea")).map((e) => [e.path, JSON.stringify(e.jsonString)]));
      for (const e of b.entities.filter((x) => x.path.endsWith("/TouchArea"))) quiet(() => b.remove(e.path));
      quiet(() => b.write(file));
    }
    quiet(() => apply(dir));
    for (const ui of Object.keys(HIT_AREAS)) {
      const b = load(path.join(dir, `${ui}.ui`));
      const kept = b.entities.filter((e) => !e.path.endsWith("/TouchArea"));
      assert.equal(kept.length, originals[ui].size, `${ui}: entity count changed`);
      for (const e of kept) assert.equal(JSON.stringify(e.jsonString), originals[ui].get(e.path), `${e.path} changed`);
      const added = b.entities.filter((e) => e.path.endsWith("/TouchArea")).map((e) => e.path.slice(0, -"/TouchArea".length)).sort();
      assert.deepEqual(added, HIT_AREAS[ui].map(([rel]) => `/ui/${ui}/${rel}`).sort());
    }
    const snapshot = Object.keys(HIT_AREAS).map((ui) => fs.readFileSync(path.join(dir, `${ui}.ui`), "utf8"));
    quiet(() => apply(dir));
    Object.keys(HIT_AREAS).forEach((ui, i) => {
      assert.equal(fs.readFileSync(path.join(dir, `${ui}.ui`), "utf8"), snapshot[i], `${ui} changed on re-apply`);
    });
  });
});

test("TouchArea: never takes taps from another control", () => {
  for (const ui of Object.keys(HIT_AREAS)) {
    const b = load(path.join(ROOT, "ui", `${ui}.ui`));
    const abs = absFactory(b);
    const controls = b.entities.filter((e) => (e.jsonString["@components"] || []).some((c) => CONTROLS.includes(c["@type"])));
    for (const hit of b.entities.filter((e) => e.path.endsWith("/TouchArea"))) {
      const btn = hit.path.slice(0, hit.path.lastIndexOf("/"));
      const h = abs(hit.path), bt = abs(btn);
      for (const c of controls) {
        if (c.path === btn || btn.startsWith(c.path + "/") || c.path.startsWith(btn + "/")) continue;
        const r = abs(c.path);
        if (!overlaps(h, r) || overlaps(bt, r)) continue;
        if (exclusiveMaintenanceTabs(hit.path, c.path) || exclusiveOperatorLayouts(hit.path, c.path)) continue;
        assert.ok(drawnAbove(b, hit.path, c.path) || alreadyBlockedByModal(b, abs, hit.path, c.path),
          `${hit.path} newly covers ${c.path}`);
      }
    }
  }
});

test("TouchArea: a compact close X passes the dismiss contract only through a valid TouchArea", () => {
  const { auditDismissControl } = require("../../audit_ui_qa.cjs");
  const b = load(path.join(ROOT, "ui", "ExpeditionMaintenanceUI.ui"));
  const close = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/CharacterTab/ReleaseConfirm/FinalConfirm/CloseButton";
  const audit = () => auditDismissControl(b, b.listEntities().find((e) => e.path === close), b.listEntities());
  assert.deepEqual(audit(), []);
  quiet(() => b.patchComponent(`${close}/TouchArea`, SPRITE, { Color: { r: 1, g: 1, b: 1, a: 0.5 } }));
  assert.ok(audit().includes("CLOSE_HIT_TARGET"), "visible look-alike must not count");
  assert.ok(audit().includes("CLOSE_ICON_SIZE"), "compact glyph is only valid with a TouchArea");
  quiet(() => b.remove(`${close}/TouchArea`));
  assert.ok(audit().includes("CLOSE_HIT_TARGET"));
});

test("TouchArea: detector residual bounded, no non-touch failures", () => {
  const r = quiet(() => auditFiles());
  assert.deepEqual(r.failures.filter((f) => !f.includes(":TOUCH_TARGET:")), []);
  const touch = r.failures.filter((f) => f.includes(":TOUCH_TARGET:"));
  assert.ok(touch.length <= 63, `residual TOUCH_TARGET regressed above 63: ${touch.length}`);
});
