const fs = require("node:fs");
const path = require("node:path");
const { UIBuilder } = require("../../.agents/skills/msw-ui-system/scripts/msw_ui_builder.cjs");

const UI_DIR = "ui";
const CANVAS = "MOD.Core.CanvasGroupComponent";
const BUTTON = "MOD.Core.ButtonComponent";
const MOTION_COMPONENT = "script.UIMotionComponent";

const ignoredPrefixes = ["WoodReference"];
const files = fs.readdirSync(UI_DIR)
  .filter((name) => name.endsWith(".ui"))
  .filter((name) => !ignoredPrefixes.some((prefix) => name.startsWith(prefix)))
  .map((name) => path.posix.join(UI_DIR, name))
  .sort();

const motionTargets = [
  { file: "ui/ExpeditionPresentationUI.ui", path: "/ui/ExpeditionPresentationUI/SafeArea/ResultScreen", preset: "PANEL_SETTLE" },
  { file: "ui/ExpeditionPresentationUI.ui", path: "/ui/ExpeditionPresentationUI/SafeArea/ResultScreen/Header", preset: "CASCADE_ITEM" },
  { file: "ui/ExpeditionPresentationUI.ui", path: "/ui/ExpeditionPresentationUI/SafeArea/ResultScreen/RewardPanel", preset: "CASCADE_ITEM" },
  { file: "ui/ExpeditionPresentationUI.ui", path: "/ui/ExpeditionPresentationUI/SafeArea/ResultScreen/ResultClaimButton", preset: "CASCADE_ITEM" },
  { file: "ui/ExpeditionPresentationUI.ui", path: "/ui/ExpeditionPresentationUI/SafeArea/SquadScreen", preset: "CROSS_FADE_IN" },
  { file: "ui/CombatReportUI.ui", path: "/ui/CombatReportUI/ScreenRoot", preset: "CROSS_FADE_IN" },
  { file: "ui/CombatReportUI.ui", path: "/ui/CombatReportUI/ScreenRoot/SafeArea/Window", preset: "POP_IN" },
  { file: "ui/RuleCodexUI.ui", path: "/ui/RuleCodexUI/ScreenRoot", preset: "CURTAIN_OPEN" },
  { file: "ui/RewardSummaryUI.ui", path: "/ui/RewardSummaryUI/ScreenRoot/Window", preset: "REWARD_POP" },
  { file: "ui/MotionOverlayGroup.ui", path: "/ui/MotionOverlayGroup/Banner", preset: "BANNER_IN" },
  { file: "ui/MotionOverlayGroup.ui", path: "/ui/MotionOverlayGroup/SkillCard", preset: "SKILL_CARD_IN" },
  { file: "ui/TransitionGroup.ui", path: "/ui/TransitionGroup/TransitionRoot/Backdrop", preset: "PAGE_TURN_COVER" },
];

function readPresetChannels() {
  const csv = fs.readFileSync("RootDesk/MyDesk/Data/Catalogs/UIMotionPresetData.csv", "utf8");
  const lines = csv.split(/\r?\n/).filter(Boolean);
  const header = lines[0].split(",");
  const idIndex = header.indexOf("presetId");
  const channelsIndex = header.indexOf("channels");
  const channels = new Map();
  for (const line of lines.slice(1)) {
    const cells = line.split(",");
    channels.set(cells[idIndex], new Set((cells[channelsIndex] || "").split("|").filter(Boolean)));
  }
  return channels;
}

function ancestorPaths(entityPath) {
  const parts = entityPath.split("/").filter(Boolean);
  const ancestors = [];
  for (let index = 2; index <= parts.length; index += 1) {
    ancestors.push(`/${parts.slice(0, index).join("/")}`);
  }
  return ancestors;
}

function hasButton(builder, entity) {
  return entity.kind === "BTN" || builder.getComponent(entity.path, BUTTON) != null;
}

const presetChannels = readPresetChannels();
const builders = new Map();
const failures = [];
const warnings = [];
const facts = [];

for (const file of files) {
  const builder = UIBuilder.load(file);
  builders.set(file, builder);
  const entities = builder.listEntities();
  const buttons = entities.filter((entity) => hasButton(builder, entity));
  let blockedButtons = 0;

  for (const button of buttons) {
    for (const ancestorPath of ancestorPaths(button.path)) {
      const canvas = builder.getComponent(ancestorPath, CANVAS);
      if (canvas == null) continue;
      if (canvas.BlocksRaycasts === false || canvas.Interactable === false) {
        failures.push(`${file}:BUTTON_ANCESTOR_INPUT_BLOCKED:${button.path}:ancestor=${ancestorPath}:blocks=${canvas.BlocksRaycasts}:interactable=${canvas.Interactable}`);
        blockedButtons += 1;
        break;
      }
    }
  }

  const componentTargets = entities.filter((entity) => builder.getComponent(entity.path, MOTION_COMPONENT) != null);
  for (const entity of componentTargets) {
    const component = builder.getComponent(entity.path, MOTION_COMPONENT);
    const channels = presetChannels.get(component.PresetId);
    if (channels?.has("ALPHA") && builder.getComponent(entity.path, CANVAS) == null) {
      failures.push(`${file}:MOTION_ALPHA_WITHOUT_CANVAS:${entity.path}:preset=${component.PresetId}`);
    }
  }

  facts.push({ file, entities: entities.length, buttons: buttons.length, blockedButtons, motionComponents: componentTargets.length });
}

for (const target of motionTargets) {
  const builder = builders.get(target.file);
  if (builder == null) {
    failures.push(`${target.file}:MOTION_TARGET_FILE_MISSING`);
    continue;
  }
  const targetName = target.path.split("/").filter(Boolean).at(-1);
  const entity = builder.find(target.path)
    || builder.listEntities().find((candidate) => candidate.name === targetName);
  if (entity == null) {
    failures.push(`${target.file}:MOTION_TARGET_MISSING:${target.path}:preset=${target.preset}`);
    continue;
  }
  const resolvedPath = entity.path ?? target.path;
  const channels = presetChannels.get(target.preset);
  const canvas = builder.getComponent(resolvedPath, CANVAS);
  if (channels?.has("ALPHA") && canvas == null) {
    failures.push(`${target.file}:MOTION_ALPHA_WITHOUT_CANVAS:${resolvedPath}:preset=${target.preset}`);
  }
  if (canvas != null && canvas.Interactable === false) {
    warnings.push(`${target.file}:MOTION_TARGET_AUTHORED_NONINTERACTIVE:${resolvedPath}:preset=${target.preset}`);
  }
}

console.log(JSON.stringify({
  ok: failures.length === 0,
  auditedFiles: files.length,
  motionTargets: motionTargets.length,
  facts,
  failures,
  warnings,
}, null, 2));

process.exitCode = failures.length === 0 ? 0 : 1;
