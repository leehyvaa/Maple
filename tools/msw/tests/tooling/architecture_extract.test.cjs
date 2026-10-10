"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const { extractDependencies, stripMluaForScan, extractSelfInjectionSupportEdges } = require("../../lib/audit_mlua_extract.cjs");
const { effectiveRoleOf, loadRoleDependencies } = require("../../lib/audit_roles.cjs");

test("server composition has finite line and method budgets", () => {
  const {classBudget} = require("../../lib/audit_release_rules.cjs");
  assert.deepEqual(classBudget("ServerApplicationCompositionLogic", "SERVER_COMPOSITION"), {lines:250, methods:20});
});

test("encoded tour locale references require the matching real resolver", () => {
  const { presentationReferencesFromMlua } = require("../../lib/audit_release_rules.cjs");
  const keys = new Set(["ui.ops.tour.example"]);
  const data = 'local preview = [[{"text":"locale:ui.ops.tour.example"}]]';
  assert.equal(presentationReferencesFromMlua(data, keys).references.size, 0);
  const resolver = `method table ResolveLocaleReferences(table values)
    if string.sub(value,1,7)=="locale:" then
      values[key]=_PresentationCopyCatalogLogic:Text(string.sub(value,8))
    end
  end`;
  assert.ok(presentationReferencesFromMlua(data + "\n" + resolver, keys).references.has("ui.ops.tour.example"));
  assert.equal(presentationReferencesFromMlua(data + "\n" + resolver.replace('string.sub(value,8)', 'value'), keys).references.size, 0);
  assert.equal(presentationReferencesFromMlua(data + "\n--[=[\n" + resolver + "\n]=]", keys).references.size, 0);
});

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
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", new Set(["Screen", "PanelSupportLogic"]))], ["PanelSupportLogic->Screen"]);
});

test("whole-owner knowledge survives registry names nested arguments and a local alias", () => {
  const source = `method void OnBeginPlay()
  local owner = self
  _ViewRegistryLogic:Install(BuildKey("default"), owner)
  _MapPresenterLogic:Install(GetOptions(), self)
  _ViewRegistryLogic:Install({ Refresh = function() self:Refresh() end })
end`;
  const classes = new Set(["Screen", "ViewRegistryLogic", "MapPresenterLogic"]);
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)].sort(),
    ["MapPresenterLogic->Screen", "ViewRegistryLogic->Screen"]);
});

test("explicit capabilities and an entity handle are not whole-owner injection", () => {
  const source = `method void OnBeginPlay()
  local owner = self.Entity
  _ViewRegistryLogic:Install(owner)
  _ViewRegistryLogic:Install({ GetRun = function() return self.Run end })
  _ViewRegistryLogic:Install(self:BuildContext())
end`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "ViewRegistryLogic"]))], []);
});

test("local callee aliases and parenthesized owners cannot conceal reverse knowledge", () => {
  const source = `method void Begin()
    local presenter = _PanelLogic
    local second = presenter
    local owner = self
    second:Apply((owner))
    presenter = _OtherLogic
    presenter:Apply(self.Entity)
  end
  method void Later()
    second:Apply(self)
  end`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic"]))], ["PanelLogic->Screen"]);
});

test("field writes cannot erase an owner alias or a callee alias", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const source of [
    `local owner = self
     options.owner = {}
     _PanelLogic:Apply(owner)`,
    `local presenter = _PanelLogic
     options.presenter = nil
     presenter:Apply(self)`,
    `local owner = self
     local presenter = _PanelLogic
     options.nested.owner = nil
     options.nested.presenter = {}
     presenter:Apply(owner)`,
  ]) {
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)],
      ["PanelLogic->Screen"], source);
  }
});

test("field writes cannot invent local owner or callee aliases", () => {
  const source = `local owner = {}
    local presenter = {}
    options.owner = self
    options.presenter = _PanelLogic
    _PanelLogic:Apply(owner)
    presenter:Apply(self)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic"]))], []);
});

test("actual local reassignment still clears owner and callee aliases", () => {
  const source = `local owner = self
    local presenter = _PanelLogic
    owner = {}
    presenter = {}
    _PanelLogic:Apply(owner)
    presenter:Apply(self)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic"]))], []);
});

test("constructor keys cannot erase or invent local aliases", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const source of [
    `local owner = self
     local presenter = _PanelLogic
     local options = {owner = nil, nested = {presenter = {}}}
     presenter:Apply(owner)`,
    `local owner = self
     local presenter = _PanelLogic
     local options = {owner = nil; presenter = nil}
     presenter:Apply(owner)`,
  ]) {
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)],
      ["PanelLogic->Screen"], source);
  }
  assert.deepEqual([...extractSelfInjectionSupportEdges(stripMluaForScan(
    `local options = {owner = self, presenter = _PanelLogic}
     _PanelLogic:Apply(owner)
     presenter:Apply(self)`), "Screen", classes)], []);
});

test("block locals and function parameters do not erase outer aliases", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const shadow of [
    `do local owner = {} local presenter = {} end`,
    `if enabled then local owner = {} local presenter = {} end`,
    `for owner, presenter in pairs(rows) do end`,
    `local callback = function(owner, presenter) end`,
    `local options = {Run = function() local owner = {} local presenter = {} end}`,
  ]) {
    const source = `local owner = self
      local presenter = _PanelLogic
      ${shadow}
      presenter:Apply(owner)`;
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)],
      ["PanelLogic->Screen"], shadow);
  }
});

test("inner locals and function parameters cannot invent outer aliases", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const source of [
    `do local owner = self end
     _PanelLogic:Apply(owner)`,
    `local owner = self
     local callback = function(owner) _PanelLogic:Apply(owner) end`,
    `local presenter = _PanelLogic
     local callback = function(presenter) presenter:Apply(self) end`,
  ]) {
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], [], source);
  }
});

test("constructor callbacks still detect real owner forwarding", () => {
  const source = `local options = {Run = function()
    local owner = self
    local presenter = _PanelLogic
    presenter:Apply(owner)
  end}`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic"]))], ["PanelLogic->Screen"]);
});

test("conditional reassignment preserves possible owner and callee branches", () => {
  const source = `local owner = self
    local presenter = _PanelLogic
    if disabled then owner = {} end
    if alternate then presenter = _OtherLogic end
    presenter:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic"]))].sort(), ["OtherLogic->Screen", "PanelLogic->Screen"]);
});

test("comparison and arithmetic results are not whole-owner aliases", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const expression of ["self == other", "self ~= other", "self + other", "self .. suffix", "self < other"]) {
    const source = `local owner = ${expression}
      _PanelLogic:Apply(owner)`;
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], [], expression);
  }
});

test("guaranteed reassignment clears aliases while deferred callbacks preserve them", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const update of ["do owner = {} end", "if enabled then owner = {} else owner = {} end"]) {
    const source = `local owner = self
      ${update}
      _PanelLogic:Apply(owner)`;
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], [], update);
  }
  const source = `local owner = self
    local callback = function() owner = {} end
    _PanelLogic:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], ["PanelLogic->Screen"]);
});

test("logical expression values and simultaneous assignments keep the correct aliases", () => {
  const source = `local owner, value = self, {}
    _PanelLogic:Apply(owner)
    _OtherLogic:Apply(value)
    owner, value = {}, owner
    _OtherLogic:Apply(owner)
    _ThirdLogic:Apply(value)
    local flag = self and false
    _OtherLogic:Apply(flag)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic", "ThirdLogic"]))].sort(), ["PanelLogic->Screen", "ThirdLogic->Screen"]);
});

test("repeat locals remain in scope throughout the until condition", () => {
  const source = `repeat
    local owner = self
  until _PanelLogic:Apply(owner)
  _OtherLogic:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic"]))], ["PanelLogic->Screen"]);
});

test("literal initializers cannot borrow identifiers from the next statement", () => {
  const source = `local presenter = ""
    _PanelLogic:Apply({})
    presenter:Apply(self)
    -- _OtherLogic:Apply(self)
    local text = [=[ _OtherLogic:Apply(self) ]=]`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic"]))], []);
});

test("literal keywords and delimiters cannot change alias scopes", () => {
  const source = `local owner = self
    local presenter = _PanelLogic
    local options = {key = "}", text = "function"}
    local methodName = "method"
    local block = "end"
    local logical = "not"
    presenter:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic"]))], ["PanelLogic->Screen"]);
});

test("literal argument delimiters cannot conceal an owner or invent one", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const literal of ["(", ")", "{", "}", ","]) {
    assert.deepEqual([...extractSelfInjectionSupportEdges(
      `_PanelLogic:Apply(${JSON.stringify(literal)}, self)`, "Screen", classes)], ["PanelLogic->Screen"], literal);
  }
  assert.deepEqual([...extractSelfInjectionSupportEdges('_PanelLogic:Apply("self")', "Screen", classes)], []);
});

test("named function declarations shadow owner aliases", () => {
  const source = `local owner = self
    local function owner() return self end
    _PanelLogic:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic"]))], []);
});

test("mixed field and local targets retain RHS positions and simultaneous evaluation", () => {
  const classes = new Set(["Screen", "PanelLogic", "OtherLogic"]);
  for (const assignment of [
    "owner, options.value = self, nil",
    "options.value, owner = nil, self",
    'owner, options["value"] = self, nil',
    'options.children[1].value, owner = nil, self',
  ]) {
    const source = `local owner = {}
      ${assignment}
      _PanelLogic:Apply(owner)`;
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], ["PanelLogic->Screen"], assignment);
  }
  const source = `local owner = self
    local copy = {}
    owner, options.value, copy = {}, owner, owner
    _OtherLogic:Apply(owner)
    _PanelLogic:Apply(copy)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], ["PanelLogic->Screen"]);
});

test("local names and parameters can shadow known singleton names", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const source of [
    "local _PanelLogic = {}\n_PanelLogic:Apply(self)",
    "local _PanelLogic\n_PanelLogic:Apply(self)",
    "local callback = function(_PanelLogic) _PanelLogic:Apply(self) end",
    "local _PanelLogic = nil\nlocal owner = _PanelLogic or {}\nowner:Apply(self)",
  ]) assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], [], source);
  const source = `do local _PanelLogic = {} end
    _PanelLogic:Apply(self)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], ["PanelLogic->Screen"]);
});

test("compound reassignment cannot leave a stale owner or callee alias", () => {
  const classes = new Set(["Screen", "PanelLogic"]);
  for (const operator of ["+=", "-=", "*=", "/=", "//=", "%=", "^=", "..=", "&=", "|=", "<<=", ">>="]) {
    const source = `local owner = self
      local presenter = _PanelLogic
      owner ${operator} value
      presenter ${operator} value
      _PanelLogic:Apply(owner)
      presenter:Apply(self)`;
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)], [], operator);
  }
});

test("uninitialized multi-local declarations shadow every name", () => {
  const source = `local owner = self
    do
      local owner, _PanelLogic, unused
      _OtherLogic:Apply(owner)
      _PanelLogic:Apply(self)
    end
    _PanelLogic:Apply(owner)`;
  assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen",
    new Set(["Screen", "PanelLogic", "OtherLogic"]))], ["PanelLogic->Screen"]);
});

test("RHS calls see old bindings until all expressions have been evaluated", () => {
  const classes = new Set(["Screen", "PanelLogic", "OtherLogic"]);
  for (const assignment of [
    "owner = _PanelLogic:Replace(owner)",
    "local owner = _PanelLogic:Replace(owner)",
    "owner = {}, _PanelLogic:Apply(owner)",
    "presenter = presenter:Replace(owner)",
  ]) {
    const source = `local owner = self
      local presenter = _PanelLogic
      ${assignment}
      _OtherLogic:Apply(owner)`;
    const expected = assignment.startsWith("presenter") ? ["OtherLogic->Screen", "PanelLogic->Screen"] : ["PanelLogic->Screen"];
    assert.deepEqual([...extractSelfInjectionSupportEdges(source, "Screen", classes)].sort(), expected, assignment);
  }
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

test("silent validation diagnostics include the real shared emitter but never comments or unrelated calls", () => {
  const { countSilentValidationBails } = require("../../lib/audit_mlua_extract.cjs");
  const plain = countSilentValidationBails("if bad then return false end", "CATALOG");
  assert.equal(plain.bail - plain.diagnostics, 1);
  const delegated = countSilentValidationBails(
    '_ValidationResultLogic:Fail("INVALID", "Data", 1, "column")\nreturn false', "CATALOG");
  assert.equal(delegated.bail - delegated.diagnostics, 0);
  assert.equal(delegated.delegatedDiagnostics, 1);
  const fake = countSilentValidationBails(
    '-- log_error("example")\nlocal sample="_ValidationResultLogic:Fail("\n_OtherLogic:Fail()\nreturn false', "CATALOG");
  assert.equal(fake.diagnostics, 0);
  const emitter = require("node:fs").readFileSync(require("node:path").resolve(__dirname,
    "../../../../RootDesk/MyDesk/Shared/Common/ValidationResultLogic.mlua"), "utf8");
  assert.match(emitter, /method table Fail\([\s\S]*?log_error\(/);
  assert.match(emitter, /method boolean FailFalse\([\s\S]*?self:Fail\(/);
});


test("method boundaries and budgets preserve long stripped literal lines", () => {
  const { collectMethodBlocks, scanMethodLineBudgets } = require("../../lib/audit_mlua_extract.cjs");
  const source = `@Logic
script Example extends Logic
  method table Read(any data)
    local values = decode([=[${"x".repeat(1024 * 1024)}]=])
    return data:GetRow(1)
  end \t
  handler OnChange(ChangeEvent event)
    Apply(event)
  end
end`;
  const stripped = stripMluaForScan(source);
  assert.equal(stripped.length, source.length);
  assert.deepEqual(collectMethodBlocks(stripped).map(block => ({
    name: block.name, params: block.params, bodyStart: block.bodyStart, end: block.end,
  })), [
    { name: "Read", params: "any data", bodyStart: 3, end: 5 },
    { name: "OnChange", params: "ChangeEvent event", bodyStart: 7, end: 8 },
  ]);
  assert.deepEqual(scanMethodLineBudgets(stripped), [
    { name: "Read", startLine: 3, endLine: 6, lines: 4 },
    { name: "OnChange", startLine: 7, endLine: 9, lines: 3 },
  ]);
});
