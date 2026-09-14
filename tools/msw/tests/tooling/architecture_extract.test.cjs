"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { extractDependencies, stripMluaForScan, extractSelfInjectionSupportEdges } = require("../../lib/audit_mlua_extract.cjs");
const { effectiveRoleOf, loadRoleDependencies } = require("../../lib/audit_roles.cjs");

test("dependencies include literal component lookup and concrete contract types", () => {
  const source = `@Logic
script Screen extends Logic
  property StateComponent State = ""
  method Result Build(
    ViewController view, table rows)
    local state = entity:GetComponent ( 'script.StateComponent' )
    local children = entity:GetChildComponentsByTypeName("script.ChildComponent", true)
    _PolicyLogic:Check()
    return Result()
  end
end`;
  const classes = new Set(["Screen", "StateComponent", "ChildComponent", "ViewController", "PolicyLogic", "Result"]);
  assert.deepEqual([...extractDependencies(source, "Screen", classes)].sort(), [...classes].filter(x => x !== "Screen").sort());
});

test("comments and strings cannot invent dependencies including Lua long brackets", () => {
  const source = `-- _GhostLogic:Run()
--[=[ entity:GetComponent("script.GhostLogic")
  _GhostLogic:Run() ]=]
local text = [==[ _GhostLogic:Run() ]==]
local quoted = "escaped \\\" _GhostLogic:Run()"
_RealLogic:Run()
`;
  assert.deepEqual([...extractDependencies(source, "Screen", new Set(["GhostLogic", "RealLogic"]))], ["RealLogic"]);
  assert.equal(stripMluaForScan(source).split("\n").length, source.split("\n").length);
});

test("registered whole-view injection is visible regardless of method prefix or argument order", () => {
  const source = `_PanelSupportLogic:RegisterView("default", self)
_PanelSupportLogic:Bind(self)
_PanelSupportLogic:Bind(function() self:Refresh() end)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(stripMluaForScan(source), "Screen", new Set(["Screen", "PanelSupportLogic"]))], ["PanelSupportLogic->Screen"]);
});

test("support contracts constrain callers and callees and fail closed when absent", () => {
  const registry = { loaded: true, map: new Map([["ViewSupport", "SUPPORT"], ["PolicySupport", "SUPPORT"]]) };
  const contracts = { map: new Map([["ViewSupport", "UI"], ["PolicySupport", "POLICY"]]) };
  const permissions = loadRoleDependencies().map;
  assert.equal(effectiveRoleOf("ViewSupport", registry, contracts), "UI");
  assert.equal(effectiveRoleOf("PolicySupport", registry, contracts), "POLICY");
  assert.equal(permissions.get("UI").has("POLICY"), true);
  assert.equal(permissions.get("POLICY").has("UI"), false);
  assert.equal(effectiveRoleOf("ViewSupport", registry, { map: new Map() }), "SUPPORT");
  assert.equal(permissions.get("SUPPORT").size, 0);
});
