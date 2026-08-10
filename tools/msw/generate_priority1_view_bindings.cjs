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
  for (const match of source.matchAll(propertyPattern)) {
    const [, typeName, propertyName, entityId] = match;
    const entityPath = idToPath.get(entityId);
    if (!entityPath) continue;
    const value = typeName === "Entity"
      ? `_EntityService:GetEntityByPath("${entityPath}")`
      : `_EntityService:GetEntityByPath("${entityPath}").${typeName}`;
    assignments.push(`\t\tview.${propertyName} = ${value}`);
  }
  if (assignments.length === 0) throw new Error(`${logicRelative}: no UUID-backed bindings`);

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
    `\tmethod void Bind(${viewType} view)`,
    `\t\t-- Generated from the canonical ${uiName} entity graph; keeps paths out of the view class.`,
    ...assignments,
    `\t\tlog("DE-UI BINDINGS view=${uiName} count=${assignments.length}")`,
    "\tend",
    "",
    "end",
    "",
  ].join(newline);
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  fs.writeFileSync(path.join(OUTPUT_DIR, `${binderName}.mlua`), binder, "utf8");
  return assignments.length;
}

let total = 0;
for (const target of TARGETS) {
  const count = buildTarget(...target);
  total += count;
  console.log(`${target[2]}: ${count} bindings`);
}
console.log(`Priority1 ViewBinding generation: ${TARGETS.length} adapters, ${total} bindings`);
