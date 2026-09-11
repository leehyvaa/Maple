const fs = require("fs");
const path = require("path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../..");
const OUTPUT_DIR = path.join(ROOT, "RootDesk/MyDesk/Shared/UIShell/Bindings");
const TARGETS = [
  ["RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua", "AutoExplorationUI", "AutoExplorationUIViewBindingLogic", "AutoExplorationUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua", "ExpeditionDispatchUI", "ExpeditionDispatchUIViewBindingLogic", "ExpeditionDispatchUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua", "ExpeditionPresentationUI", "ExpeditionPresentationUIViewBindingLogic", "ExpeditionPresentationUILogic"],
  ["RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", "HeadquartersUI", "HeadquartersUIViewBindingLogic", "HeadquartersUILogic"],
  ["RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua", "ManualExplorationUI", "ManualExplorationUIViewBindingLogic", "ManualExplorationUILogic"],
  ["RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", "RewardSummaryUI", "RewardSummaryUIViewBindingLogic", "RewardSummaryUILogic"],
  ["RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", "ShopUI", "ShopUIViewBindingLogic", "ShopUILogic"],
];

function buildTarget(logicRelative, uiName, binderName, viewType) {
  const logicPath = path.join(ROOT, logicRelative);
  const builder = UIBuilder.read(`ui/${uiName}.ui`);
  const idToPath = new Map(builder.listEntities().map((entity) => [builder.getId(entity.path), entity.path]));
  let source = fs.readFileSync(logicPath, "utf8");
  const newline = source.includes("\r\n") ? "\r\n" : "\n";

  source = source.replace(/\t-- PRIORITY1-UI-BINDING-RECOVERY:BEGIN[\s\S]*?\t-- PRIORITY1-UI-BINDING-RECOVERY:END\r?\n\r?\n/g, "");
  source = source.replace(/\r?\n\t\tself:SupportRecoverPriority1UiBindings\(\)/g, "");
  source = source.replace(new RegExp(`\\r?\\n\\t\\t_${binderName}:Bind\\(self\\)`, "g"), "");

  const assignments = [];
  const propertyPattern = /^\s*property\s+([A-Za-z0-9_.]+)\s+([A-Za-z0-9_]+)\s*=\s*"([0-9a-f-]{36})"/gm;
  let boundCount = 0;
  for (const match of source.matchAll(propertyPattern)) {
    const [, typeName, propertyName, entityId] = match;
    const entityPath = idToPath.get(entityId);
    if (!entityPath) continue;
    boundCount += 1;
    if (typeName === "Entity") {
      assignments.push(`\t\te = _EntityService:GetEntity("${entityId}")`);
      assignments.push(`\t\tif isvalid(e) then view.${propertyName} = e else ok = false end`);
    } else {
      assignments.push(`\t\te = _EntityService:GetEntity("${entityId}")`);
      assignments.push(`\t\tif isvalid(e) and e.${typeName} ~= nil then view.${propertyName} = e.${typeName} else ok = false end`);
    }
  }
  if (boundCount === 0) throw new Error(`${logicRelative}: no UUID-backed bindings`);

  source = source.replace(
    /\tmethod void OnBeginPlay\(\)\r?\n/,
    `\tmethod void OnBeginPlay()${newline}\t\t_${binderName}:Bind(self)${newline}`,
  );
  fs.writeFileSync(logicPath, source, "utf8");

  const binder = [
    "@Logic",
    `script ${binderName} extends Logic`,
    "",
    '\t@ExecSpace("ClientOnly")',
    `\tmethod boolean Bind(${viewType} view)`,
    `\t\t-- Generated from canonical UI UUIDs; hierarchy/name changes cannot invalidate bindings.`,
    `\t\tif view == nil then return false end`,
    `\t\tlocal e = nil`,
    `\t\tlocal ok = true`,
    ...assignments,
    `\t\tif ok then`,
    `\t\t\tif _DiagnosticLogLogic:ShouldLogClient("UI") then log("DE-UI BINDINGS view=${uiName} count=${boundCount}") end`,
    `\t\telse`,
    `\t\t\tlog_warning("DE-UI BINDINGS_INCOMPLETE view=${uiName}")`,
    `\t\tend`,
    `\t\treturn ok`,
    "\tend",
    "",
    "end",
    "",
  ].join(newline);
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.writeFileSync(path.join(OUTPUT_DIR, `${binderName}.mlua`), binder, "utf8");
  return boundCount;
}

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
