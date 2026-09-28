const fs = require("fs");
const path = require("path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../..");
const OUTPUT_DIR = path.join(ROOT, "RootDesk/MyDesk/Shared/UIShell/Bindings");
// Cross-screen references remain explicit; do not silently drop the relocated history button.
const EXTERNAL_UI = { HeadquartersUI: ["ExpeditionDispatchUI"] };
const TARGETS = [
  ["RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua", "AutoExplorationUI", "AutoExplorationUIViewBindingLogic", "AutoExplorationUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua", "ExpeditionDispatchUI", "ExpeditionDispatchUIViewBindingLogic", "ExpeditionDispatchUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua", "ExpeditionPresentationUI", "ExpeditionPresentationUIViewBindingLogic", "ExpeditionPresentationUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", "HeadquartersUI", "HeadquartersUIViewBindingLogic", "HeadquartersUILogic"],
  ["RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua", "ManualExplorationUI", "ManualExplorationUIViewBindingLogic", "ManualExplorationUILogic"],
  ["RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", "RewardSummaryUI", "RewardSummaryUIViewBindingLogic", "RewardSummaryUILogic"],
  ["RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", "ShopUI", "ShopUIViewBindingLogic", "ShopUILogic"],
];

function renderBindings(source, idToPath, uiName, binderName) {
  const newline = source.includes("\r\n") ? "\r\n" : "\n";

  source = source.replace(/\t-- PRIORITY1-UI-BINDING-RECOVERY:BEGIN[\s\S]*?\t-- PRIORITY1-UI-BINDING-RECOVERY:END\r?\n\r?\n/g, "");
  source = source.replace(/\r?\n\t\tself:SupportRecoverPriority1UiBindings\(\)/g, "");
  source = source.replace(new RegExp(`^[ \\t]*_${binderName}:Bind\\(self\\)\\r?\\n`, "gm"), "");
  source = source.replace(/^[ \t]*-- PRIORITY1-UI-BINDING-APPLY:BEGIN[\s\S]*?^[ \t]*-- PRIORITY1-UI-BINDING-APPLY:END\r?\n/gm, "");
  source = source.replace(/^[ \t]*-- UI-BINDING-APPLY:BEGIN[\s\S]*?^[ \t]*-- UI-BINDING-APPLY:END\r?\n/gm, "");

  const assignments = [];
  const ownerAssignments = [];
  const propertyPattern = /^\s*property\s+([A-Za-z0-9_.]+)\s+([A-Za-z0-9_]+)\s*=\s*"([0-9a-f-]{36})"/gm;
  let boundCount = 0;
  for (const match of source.matchAll(propertyPattern)) {
    const [, typeName, propertyName, entityId] = match;
    const entityPath = idToPath.get(entityId);
    if (!entityPath) continue;
    boundCount += 1;
    ownerAssignments.push(`\t\tif bindings.${propertyName} ~= nil then self.${propertyName} = bindings.${propertyName} end`);
    if (typeName === "Entity") {
      assignments.push(`\t\te = _EntityService:GetEntity("${entityId}")`);
      assignments.push(`\t\tif isvalid(e) then bindings.${propertyName} = e else ok = false end`);
    } else {
      assignments.push(`\t\te = _EntityService:GetEntity("${entityId}")`);
      assignments.push(`\t\tif isvalid(e) and e.${typeName} ~= nil then bindings.${propertyName} = e.${typeName} else ok = false end`);
    }
  }
  if (boundCount === 0) throw new Error(`${uiName}: no UUID-backed bindings`);
  if (!/\tmethod void OnBeginPlay\(\)\r?\n/.test(source)) throw new Error(`${uiName}: missing OnBeginPlay`);

  source = source.replace(
    /\tmethod void OnBeginPlay\(\)\r?\n/,
    [`\tmethod void OnBeginPlay()`,
      `\t\t-- UI-BINDING-APPLY:BEGIN`,
      `\t\t-- The view owns its properties; the resolver only returns UUID-backed references.`,
      `\t\tlocal bindings = _${binderName}:Resolve()`,
      ...ownerAssignments,
      `\t\t-- UI-BINDING-APPLY:END`, ""].join(newline),
  );

  const binder = [
    "@Logic",
    `script ${binderName} extends Logic`,
    "",
    '\t@ExecSpace("ClientOnly")',
    `\tmethod table Resolve()`,
    `\t\t-- Generated from canonical UI UUIDs; hierarchy/name changes cannot invalidate bindings.`,
    `\t\tlocal bindings = {}`,
    `\t\tlocal e = nil`,
    `\t\tlocal ok = true`,
    ...assignments,
    `\t\tif ok then`,
    `\t\t\tif _DiagnosticLogLogic:ShouldLogClient("UI") then log("DE-UI BINDINGS view=${uiName} count=${boundCount}") end`,
    `\t\telse`,
    `\t\t\tlog_warning("DE-UI BINDINGS_INCOMPLETE view=${uiName}")`,
    `\t\tend`,
    `\t\treturn bindings`,
    "\tend",
    "",
    "end",
    "",
  ].join(newline);
  return { source, binder, boundCount };
}

function buildTarget(logicRelative, uiName, binderName) {
  const logicPath = path.join(ROOT, logicRelative);
  const builder = UIBuilder.read(path.join(ROOT, `ui/${uiName}.ui`));
  const idToPath = new Map(builder.listEntities().map((entity) => [builder.getId(entity.path), entity.path]));
  for (const name of EXTERNAL_UI[uiName] || []) {
    const external = UIBuilder.read(path.join(ROOT, `ui/${name}.ui`));
    for (const entity of external.listEntities()) idToPath.set(external.getId(entity.path), entity.path);
  }
  const { source, binder, boundCount } = renderBindings(fs.readFileSync(logicPath, "utf8"), idToPath, uiName, binderName);
  fs.writeFileSync(logicPath, source, "utf8");
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.writeFileSync(path.join(OUTPUT_DIR, `${binderName}.mlua`), binder, "utf8");
  return boundCount;
}

if (require.main === module) {
let total = 0;
const selectedView = process.argv[2];
const targets = selectedView ? TARGETS.filter(target => target[1] === selectedView) : TARGETS;
if (!targets.length) throw new Error(`Unknown view: ${selectedView}`);
for (const target of targets) {
  const count = buildTarget(...target);
  total += count;
  console.log(`${target[2]}: ${count} bindings`);
}
console.log(`Priority1 ViewBinding generation: ${targets.length} adapters, ${total} bindings`);
}

module.exports = { renderBindings, buildTarget, TARGETS };
