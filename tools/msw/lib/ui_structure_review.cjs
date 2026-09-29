"use strict";

// Entity totals are observations, not a proxy for correctness or runtime cost.
// These contracts cover known dynamic collections and retired surfaces, not every
// possible UI behavior. Runtime ownership/cleanup/performance require separate evidence.
const COLLECTIONS = {
  "ExpeditionDispatchUI.ui": [
    ["ScreenRoot/Window/Content/MembersStep/MemberScroll", "ItemTemplate", "script.RecycleScrollView"],
    ["ScreenRoot/Window/Content/DungeonStep/DropPopup/List", "ItemTemplate", "script.RecycleScrollView"],
  ],
  "ExpeditionMaintenanceUI.ui": [
    ["ScreenRoot/Window/Gallery/RosterGrid", "Template", "MOD.Core.GridViewComponent"],
    ["ScreenRoot/Window/Gallery/Instructors/RosterGrid", "Template", "MOD.Core.GridViewComponent"],
    ["ScreenRoot/Window/CharacterRail/RosterScroll", "ItemTemplate", "script.RecycleScrollView"],
    ["ScreenRoot/Window/EquipmentTab/EquipmentGridPanel/EquipmentGrid", "EquipmentGridSlot1", "MOD.Core.GridViewComponent"],
    ["ScreenRoot/Window/GrowthItemsTab/GrowthItemScroll", "GrowthItemSlot1", "MOD.Core.GridViewComponent"],
    ["ScreenRoot/ItemDialogs/Picker/Window/CharacterGrid", "Template", "MOD.Core.GridViewComponent"],
    ["ScreenRoot/ItemDialogs/Picker/Window/EquipmentGrid", "Template", "MOD.Core.GridViewComponent"],
  ],
};
const RETIRED = {
  "ExpeditionDispatchUI.ui": [/\/ScreenRoot\/Window\/Content\/SquadStep(?:\/|$)/],
  "ExpeditionMaintenanceUI.ui": [/\/ScreenRoot\/Window\/Gallery\/(?:Instructors\/)?Card[1-8](?:\/|$)/],
};

function countObservations(fileName, count, references = {}) {
  const reference = references[fileName] ?? references.default;
  return { fileName, entities: count, reference: reference ?? null,
    delta: Number.isFinite(reference) ? count - reference : null,
    severity: Number.isFinite(reference) && count > reference ? "review" : "info",
    blocking: false, reason: "Entity growth requires structural review, not count reduction." };
}

function inspectUiStructure(builder, fileName) {
  const entities = builder.build().ContentProto.Entities;
  const failures = [], reviewItems = [], lists = [], ids = new Set(), paths = new Set();
  const root = entities.find(e => e.path.split("/").length === 3)?.path;
  const fail = (code, subject) => failures.push(`UI_STRUCTURE_CONTRACT:${fileName}:${code}:${subject}`);
  if (!root) fail("ROOT_MISSING", "/ui/<group>");
  for (const e of entities) {
    if (ids.has(e.id)) fail("DUPLICATE_UUID", e.id);
    if (paths.has(e.path)) fail("DUPLICATE_PATH", e.path);
    ids.add(e.id); paths.add(e.path);
  }
  for (const e of entities) {
    const components = e.jsonString?.["@components"] || [];
    const types = components.map(c => c["@type"]);
    if (e.path !== root && !paths.has(e.path.slice(0, e.path.lastIndexOf("/")))) fail("PARENT_MISSING", e.path);
    if (!types.includes("MOD.Core.UITransformComponent")) fail("TRANSFORM_MISSING", e.path);
    if (new Set(types).size !== types.length) fail("DUPLICATE_COMPONENT", e.path);
    if (e.path !== root && types.includes("MOD.Core.UIGroupComponent")) fail("NESTED_UI_GROUP", e.path);
    if (e.path === root && !types.includes("MOD.Core.UIGroupComponent")) fail("ROOT_UI_GROUP_MISSING", e.path);
    for (const pattern of RETIRED[fileName] || []) if (pattern.test(e.path)) fail("RETIRED_SURFACE", e.path);
    for (const c of components) {
      if (!/^(?:MOD.Core.GridViewComponent|script.RecycleScrollView)$/.test(c["@type"])) continue;
      const contract = (COLLECTIONS[fileName] || []).find(([p]) => e.path === `${root}/${p}`);
      const children = entities.filter(child => child.path.slice(0, child.path.lastIndexOf("/")) === e.path);
      lists.push({ path: e.path, component: c["@type"], authoredChildren: children.length,
        template: contract ? `${e.path}/${contract[1]}` : null, runtimeBindingVerified: false });
      if (c.CellSize && (!Number.isFinite(c.CellSize.x) || c.CellSize.x <= 0 || !Number.isFinite(c.CellSize.y) || c.CellSize.y <= 0)) fail("INVALID_CELL_SIZE", e.path);
      if (c.FixedCount != null && (!Number.isInteger(c.FixedCount) || c.FixedCount < 1)) fail("INVALID_FIXED_COUNT", e.path);
      if (!contract) reviewItems.push({ code: "LIST_BINDING_REVIEW", path: e.path,
        note: "No declared template contract; verify runtime template binding and recycling." });
    }
  }
  for (const [relativePath, template, component] of COLLECTIONS[fileName] || []) {
    const collectionPath = `${root}/${relativePath}`;
    const collection = entities.find(e => e.path === collectionPath);
    if (!collection) { fail("COLLECTION_MISSING", collectionPath); continue; }
    if (!(collection.jsonString?.["@components"] || []).some(c => c["@type"] === component)) fail("COLLECTION_COMPONENT_MISSING", collectionPath);
    if (!paths.has(`${collectionPath}/${template}`)) fail("COLLECTION_TEMPLATE_MISSING", `${collectionPath}/${template}`);
  }
  return { ok: failures.length === 0, fileName, entities: entities.length, failures, reviewItems, lists,
    coverage: { hierarchy: true, declaredCollections: true, retiredSurfaces: true,
      runtimeOwnership: false, cleanup: false, inputBehavior: false, performance: false },
    completion: "STATIC_ONLY_NOT_RUNTIME_OR_FULL_UI_ACCEPTANCE" };
}

module.exports = { COLLECTIONS, RETIRED, countObservations, inspectUiStructure };
