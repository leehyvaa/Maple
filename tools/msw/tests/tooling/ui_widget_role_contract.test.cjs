"use strict";
// Responsibility metadata for the existing client recycler family, not all Components.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const roles = require("../../lib/audit_roles.cjs");
const { roleAllows } = require("../../lib/audit_release_rules.cjs");
const { extractDependencies } = require("../../lib/audit_mlua_extract.cjs");
const root = path.resolve(__dirname, "../../../..");
const declared = roles.loadClassRoles(), support = roles.loadSupportContracts();
const permissions = roles.loadRoleDependencies().map;
const widgets = ["RecycleScrollView", "ScrollBar", "ScrollLogic"];
const effective = name => roles.effectiveRoleOf(name, declared, support);
const source = name => fs.readFileSync(path.join(root, declared.owners.get(name), name + ".mlua"), "utf8");

test("only the existing recycler widgets and coordinate helper have UISHELL responsibility", () => {
  assert.equal(declared.map.get("RecycleScrollView"), "UISHELL");
  assert.equal(declared.map.get("ScrollBar"), "UISHELL");
  assert.equal(declared.map.get("ScrollLogic"), "SUPPORT");
  for (const name of widgets) {
    assert.equal(effective(name), "UISHELL", name);
    assert.equal(declared.owners.get(name), "RootDesk/MyDesk/Shared/UIShell/Widgets");
    const text = source(name);
    assert.doesNotMatch(text, /@ExecSpace\("(?:Server|ServerOnly|Client|Multicast)"\)|@Sync|@TargetUserSync/);
    assert.doesNotMatch(text, /_DataStorageService|_PersistenceStoragePortLogic|_PersistenceUnitOfWorkLogic/);
  }
  assert.match(source("RecycleScrollView"), /@Component\s+script RecycleScrollView extends Component/);
  assert.match(source("ScrollBar"), /@Component\s+script ScrollBar extends Component/);
});

test("actual incoming widget lookups and widget-to-helper edges obey the unchanged role table", () => {
  const names = new Set(declared.map.keys());
  const callers = ["UIAudioFeedbackLogic", "DungeonDialogUILogic", ...widgets];
  for (const caller of callers) {
    const dependencies = extractDependencies(source(caller), caller, names);
    if (caller === "UIAudioFeedbackLogic" || caller === "DungeonDialogUILogic") {
      assert.ok(dependencies.has("RecycleScrollView"), caller + " keeps its truthful widget lookup");
    }
    for (const target of dependencies) {
      assert.ok(roleAllows(permissions, effective(caller), effective(target)), caller + "->" + target);
    }
  }
});

test("generic Components and authoritative domain/storage calls remain forbidden", () => {
  assert.equal(roleAllows(permissions, "PRESENTATION", "COMPONENT"), false);
  assert.equal(roleAllows(permissions, "UISHELL", "COMPONENT"), false);
  for (const target of ["APPLICATION", "DOMAIN", "STORAGE", "AGGREGATE", "SERVER_COMPOSITION"]) {
    assert.equal(roleAllows(permissions, "UISHELL", target), false, target);
  }
  const names = new Set([...declared.map.keys(), "GenericComponent"]);
  const injected = source("UIAudioFeedbackLogic") + '\n_GenericComponent:Mutate()\n';
  assert.ok(extractDependencies(injected, "UIAudioFeedbackLogic", names).has("GenericComponent"));
  assert.equal(roleAllows(permissions, effective("UIAudioFeedbackLogic"), "COMPONENT"), false);
});
