"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../builders/lib/project_ui_builder.cjs");
const { inspectUiStructure, countObservations } = require("../../lib/ui_structure_review.cjs");
const { evaluateStatic, normalizeHistoricalFailure } = require("../../lib/audit_release_select.cjs");

test("UI entity totals remain advisory while independent structure defects fail", () => {
  const b = new UIBuilder("ReviewFixture");
  b.empty("Panel");
  for (let i = 0; i < 700; i++) b.text(`Panel/Text${i}`, "content");
  const clean = inspectUiStructure(b, "ReviewFixture.ui");
  assert.equal(clean.ok, true);
  assert.ok(clean.entities > 682);
  assert.equal(countObservations("ReviewFixture.ui", clean.entities, { default: 130 }).blocking, false);
  assert.equal(countObservations("ReviewFixture.ui", clean.entities, { default: 130 }).severity, "review");
  assert.equal(clean.coverage.cleanup, false);
  assert.equal(clean.coverage.performance, false);
  for (const [code, mutate] of [
    ["DUPLICATE_UUID", rows => { rows[2].id = rows[1].id; }],
    ["DUPLICATE_PATH", rows => { rows[2].path = rows[1].path; }],
    ["PARENT_MISSING", rows => { rows[2].path = "/ui/ReviewFixture/Missing/Child"; }],
    ["TRANSFORM_MISSING", rows => { rows[2].jsonString["@components"] = []; }],
    ["NESTED_UI_GROUP", rows => { rows[2].jsonString["@components"].push({ "@type": "MOD.Core.UIGroupComponent" }); }],
  ]) {
    const broken = structuredClone(b.build());
    mutate(broken.ContentProto.Entities);
    const result = inspectUiStructure({ build: () => broken }, "ReviewFixture.ui");
    assert.ok(result.failures.some(f => f.includes(`:${code}:`)), code);
  }
});

test("maintenance collections require real templates and reject retired cards without imposing a count cap", () => {
  const b = UIBuilder.read("ui/ExpeditionMaintenanceUI.ui");
  const source = structuredClone(b.build());
  const clean = inspectUiStructure(b, "ExpeditionMaintenanceUI.ui");
  assert.equal(clean.ok, true);
  // The seven declared collections each keep exactly one authored template. The warehouse filter
  // dropdown (patch_warehouse_browse_controls.cjs, UIDropdown blueprint) adds an eighth, undeclared
  // GridView that the dropdown fills at runtime from its sibling Filter/Item, so it has no authored child
  // and stays a LIST_BINDING_REVIEW item rather than a template contract.
  const declared = clean.lists.filter(l => l.template);
  assert.equal(declared.length, 7);
  assert.equal(declared.every(l => l.authoredChildren === 1), true);
  const dropdown = "/ui/ExpeditionMaintenanceUI/ScreenRoot/Window/WarehouseBrowse/Filter/GridView";
  assert.deepEqual(clean.lists.filter(l => !l.template).map(l => [l.path, l.authoredChildren]), [[dropdown, 0]]);
  assert.ok(b.hasComponent(dropdown.slice(0, dropdown.lastIndexOf("/")), "script.UIDropdown"));
  assert.ok(clean.reviewItems.some(r => r.code === "LIST_BINDING_REVIEW" && r.path === dropdown));
  assert.deepEqual(b.build(), source, "inspection must not mutate UI");
  b.remove("ScreenRoot/Window/Gallery/RosterGrid/Template");
  assert.ok(inspectUiStructure(b, "ExpeditionMaintenanceUI.ui").failures.some(f => f.includes("COLLECTION_TEMPLATE_MISSING")));
  b.empty("ScreenRoot/Window/Gallery/Card1");
  assert.ok(inspectUiStructure(b, "ExpeditionMaintenanceUI.ui").failures.some(f => f.includes("RETIRED_SURFACE")));
  b.patchComponent("ScreenRoot/Window/Gallery/RosterGrid", "MOD.Core.GridViewComponent", { CellSize: { x: 0, y: 100 } });
  assert.ok(inspectUiStructure(b, "ExpeditionMaintenanceUI.ui").failures.some(f => f.includes("INVALID_CELL_SIZE")));
});

test("selected legacy count selectors use the same replacement structure contract", () => {
  for (const rule of ["UI_STRUCTURE_CONTRACT", "UI_ENTITY_MAX_BUDGET", "UI_STATIC_SLOT_BUDGET"]) {
    const result = evaluateStatic(process.cwd(), rule, "ExpeditionMaintenanceUI.ui");
    assert.equal(result.violates, false);
    assert.equal(result.replacementRule, "UI_STRUCTURE_CONTRACT");
    assert.equal(result.countObservation.blocking, false);
    assert.equal(result.structure.coverage.runtimeOwnership, false);
    assert.ok(result.files.includes("tools/msw/lib/ui_structure_review.cjs"));
    assert.ok(result.files.includes("tools/msw/builders/canonical_ui_registry.json"));
  }
  assert.equal(evaluateStatic(process.cwd(), "UI_STRUCTURE_CONTRACT", "MissingReviewFixture.ui").violates, true);
  assert.deepEqual(normalizeHistoricalFailure("UI_STRUCTURE_CONTRACT:ExpeditionMaintenanceUI.ui:COLLECTION_TEMPLATE_MISSING:/ui/example"),
    { rule: "UI_STRUCTURE_CONTRACT", subject: "ExpeditionMaintenanceUI.ui" });
  const policy = JSON.parse(fs.readFileSync(path.join(process.cwd(), "tools/msw/audit_baseline.json"), "utf8"));
  assert.equal(policy.uiReviewPolicy.countSeverity, "advisory");
  assert.equal(policy.budgets.uiEntityMax, undefined);
  assert.equal(policy.budgets.manualExplorationUiEntities, undefined);
  const phase = fs.readFileSync("tools/msw/lib/audit_phase0.cjs", "utf8");
  assert.match(phase, /failures\.push\(\.\.\.structure\.failures\)/);
  assert.doesNotMatch(phase, /uiEntityBudgetFailures/);
  const priority = fs.readFileSync("tools/msw/audit_priority1_adoption.cjs", "utf8");
  assert.match(priority, /failures\.push\(\.\.\.structure\.failures\)/);
  assert.doesNotMatch(priority, /failures\.push\(`ENTITY_BUDGET/);
});
