const fs = require("fs");
const path = require("path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const ROOT = path.resolve(__dirname, "../..");
const TARGETS = [
  ["RootDesk/MyDesk/Exploration/Auto/UI/AutoExplorationUILogic.mlua", "AutoExplorationUI"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionDispatchUILogic.mlua", "ExpeditionDispatchUI"],
  ["RootDesk/MyDesk/Expedition/UI/ExpeditionPresentationUILogic.mlua", "ExpeditionPresentationUI"],
  ["RootDesk/MyDesk/Expedition/UI/HeadquartersUILogic.mlua", "HeadquartersUI"],
  ["RootDesk/MyDesk/Exploration/UI/ManualExplorationUILogic.mlua", "ManualExplorationUI"],
  ["RootDesk/MyDesk/Exploration/UI/RewardSummaryUILogic.mlua", "RewardSummaryUI"],
  ["RootDesk/MyDesk/Season/UI/ShopUILogic.mlua", "ShopUI"],
];

const BEGIN = "\t-- PRIORITY1-UI-BINDING-RECOVERY:BEGIN";
const END = "\t-- PRIORITY1-UI-BINDING-RECOVERY:END";

function generate(logicRelative, uiName) {
  const logicPath = path.join(ROOT, logicRelative);
  const uiRelative = `ui/${uiName}.ui`;
  const builder = UIBuilder.read(uiRelative);
  const idToPath = new Map();
  for (const entity of builder.listEntities()) {
    idToPath.set(builder.getId(entity.path), entity.path);
  }

  let source = fs.readFileSync(logicPath, "utf8");
  const newline = source.includes("\r\n") ? "\r\n" : "\n";
  const recoveryBlock = new RegExp(
    `\\t-- PRIORITY1-UI-BINDING-RECOVERY:BEGIN[\\s\\S]*?\\t-- PRIORITY1-UI-BINDING-RECOVERY:END\\r?\\n\\r?\\n`,
    "g",
  );
  source = source.replace(recoveryBlock, "");
  source = source.replace(/\r?\n\t\tself:SupportRecoverPriority1UiBindings\(\)/g, "");

  const assignments = [];
  const propertyPattern = /^\s*property\s+([A-Za-z0-9_.]+)\s+([A-Za-z0-9_]+)\s*=\s*"([0-9a-f-]{36})"/gm;
  for (const match of source.matchAll(propertyPattern)) {
    const [, typeName, propertyName, entityId] = match;
    const entityPath = idToPath.get(entityId);
    if (!entityPath) continue;
    if (typeName === "Entity") {
      assignments.push(`\t\tself.${propertyName} = _EntityService:GetEntityByPath("${entityPath}")`);
    } else {
      assignments.push(`\t\tself.${propertyName} = _EntityService:GetEntityByPath("${entityPath}").${typeName}`);
    }
  }

  if (assignments.length === 0) {
    throw new Error(`${logicRelative}: no UUID-backed properties matched ${uiRelative}`);
  }

  const method = [
    BEGIN,
    '\t@ExecSpace("ClientOnly")',
    "\tmethod void SupportRecoverPriority1UiBindings()",
    "\t\t-- Canonical UI builders may be run outside Maker; resolve the current entity graph by path.",
    ...assignments,
    `\t\tlog("DE-UI BINDINGS recovered=${uiName} count=${assignments.length}")`,
    "\tend",
    END,
    "",
  ].join(newline);

  const onBegin = /\t@ExecSpace\("ClientOnly"\)\r?\n\tmethod void OnBeginPlay\(\)/;
  if (!onBegin.test(source)) {
    throw new Error(`${logicRelative}: ClientOnly OnBeginPlay not found`);
  }
  source = source.replace(onBegin, `${method}${newline}\t@ExecSpace("ClientOnly")${newline}\tmethod void OnBeginPlay()`);
  source = source.replace(
    /\tmethod void OnBeginPlay\(\)\r?\n/,
    `\tmethod void OnBeginPlay()${newline}\t\tself:SupportRecoverPriority1UiBindings()${newline}`,
  );
  fs.writeFileSync(logicPath, source, "utf8");
  return assignments.length;
}

let total = 0;
for (const [logicRelative, uiName] of TARGETS) {
  const count = generate(logicRelative, uiName);
  total += count;
  console.log(`${uiName}: recovered ${count} bindings`);
}
console.log(`Priority1 UI binding recovery: ${TARGETS.length} logics, ${total} bindings`);
